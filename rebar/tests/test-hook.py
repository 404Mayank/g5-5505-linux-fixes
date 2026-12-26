#!/usr/bin/env python3
"""Run initcpio/hooks/g5-rebar under busybox ash against a fake sysfs.

Usage: test-hook.py SSDT13.aml   (the firmware table that defines M371)
"""
import os, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "..", "initcpio", "hooks", "g5-rebar")
TABLE = open(sys.argv[1], "rb").read()
MB = 1 << 20
FW = (0x1f4b0000000, 0x1f4c01fffff)
GOOD = (0x101ffe00000, 0x103ffffffff)


def window(base, limit):
    return struct.pack("<III", ((base >> 16) & 0xfff0) | (limit & 0xfff00000) | 0x10001, base >> 32, limit >> 32)


def bridge(win):
    c = bytearray(4096)
    c[0x24:0x30] = window(*win)
    return bytes(c)


def gpu(size):
    c = bytearray(4096)
    struct.pack_into("<I", c, 0x200, 0x24010015)
    struct.pack_into("<I", c, 0x208, size << 8 | 2 << 5)
    return bytes(c)


# The kernel's side of a write to resource0_resize, reading scenario files
SETTER = r'''
set_size() {
    echo "$1" >>"$SYS/writes"
    [ -e "$SYS/fail-$1" ] && return 1
    cp "$SYS/after-$1/gpu" "$SYS/bus/pci/devices/$GPU/config"
    cp "$SYS/after-$1/port" "$SYS/bus/pci/devices/$GPU_PORT/config"
    cp "$SYS/after-$1/resource" "$SYS/bus/pci/devices/$GPU/resource"
}
say() { echo "$*"; }
'''


def scenario(name, want, writes, *, size=13, status="11\n", table=TABLE, port=FW, win=GOOD, accepted=13,
             driver=False, mask="0000000000003f00\n", fail=False, vendor="0x1002\n", bar=256 * MB):
    with tempfile.TemporaryDirectory() as s:
        def put(path, data):
            path = f"{s}/{path}"
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "wb").write(data if isinstance(data, bytes) else data.encode())
        g = "bus/pci/devices/0000:03:00.0"
        res = lambda start, length: f"{start:#018x} {start + length - 1:#018x} 0x000000000014220c\n"
        put(f"{g}/vendor", vendor); put(f"{g}/device", "0x731f\n"); put(f"{g}/subsystem_vendor", "0x1028\n")
        put(f"{g}/config", gpu(8)); put(f"{g}/resource", res(0x1f4b0000000, bar))
        if mask is not None:
            put(f"{g}/resource0_resize", mask)
        if driver:
            put(f"{g}/driver", "")
        put("bus/pci/devices/0000:00:01.1/config", bridge(port))
        put("bus/pci/devices/0000:00:08.1/config", bridge((0x1f490000000, 0x1f4a01fffff)))
        if status is not None:
            put("bus/acpi/devices/GRB0001:00/status", status)
        put("firmware/acpi/tables/SSDT13", table)
        put("firmware/acpi/tables/SSDT20", open(f"{HERE}/../acpi/g5rebar.aml", "rb").read())
        put("after-13/gpu", gpu(accepted)); put("after-13/port", bridge(win))
        put("after-13/resource", res(0x10200000000, 8192 * MB))
        put("after-8/gpu", gpu(8)); put("after-8/port", bridge((0x1002fe00000, 0x1003fffffff)))
        put("after-8/resource", res(0x10030000000, 256 * MB))
        if fail:
            put("fail-13", "")
        put("conf", f"SIZE={size}\n")
        script = open(HOOK).read().replace("SYS=/sys\n", f"SYS={s}\n").replace(
            "CONF=/etc/g5-rebar/g5-rebar.conf", f"CONF={s}/conf").replace("/run/g5-rebar.log", f"{s}/log")
        put("hook", script + SETTER + "\nrun_hook; echo exit=$?\n")
        path = f"{s}/bin"
        os.makedirs(path)
        for a in "cat cut grep hexdump sha256sum tail cp".split():
            os.symlink("/usr/lib/initcpio/busybox", f"{path}/{a}")
        out = subprocess.run(["/usr/lib/initcpio/busybox", "ash", f"{s}/hook"], env={"PATH": path},
                             capture_output=True, text=True)
        log = open(f"{s}/log").read()
        got = open(f"{s}/writes").read().split() if os.path.exists(f"{s}/writes") else []
        ok = want in log and got == writes and "exit=0" in out.stdout and not out.stderr
        print(("ok    " if ok else "FAIL  ") + name + ("" if ok else f"\n   log: {log}\n   writes: {got}\n   err: {out.stderr}"))
        return ok


flip = bytearray(TABLE); flip[0x1a8] ^= 1
r = [
    scenario("resize to 8 GB", "BAR0 is now 8192 MB", ["13"]),
    scenario("SIZE=0", "resize is off", [], size=0),
    scenario("invalid SIZE", "not valid", [], size="8G"),
    scenario("ACPI table not loaded", "missing or did not apply", [], status=None),
    scenario("ACPI table loaded but refused", "missing or did not apply", [], status="0\n"),
    scenario("other BIOS", "not the known one", [], table=bytes(flip)),
    scenario("window moved at boot", "moved the dGPU's window", [], port=(0x10030000000, 0x100401fffff)),
    scenario("driver bound", "already bound", [], driver=True),
    scenario("dGPU removed", "dGPU not found", [], vendor=""),
    scenario("BAR already large", "not 256 MB, left alone", [], bar=8192 * MB),
    scenario("kernel without resize file", "does not offer", [], mask=None),
    scenario("kernel without the size quirk", "does not offer", [], mask="0000000000000700\n"),
    scenario("kernel refuses the resize", "BAR0 is back at 256 MB", ["13"], fail=True),
    scenario("GPU ignores the size", "BAR0 is back at 256 MB", ["13", "8"], accepted=10),
    scenario("window next to the iGPU", "BAR0 is back at 256 MB", ["13", "8"], win=(0x1f2ffe00000, 0x1f4ffffffff)),
]
print("PASS" if all(r) else "FAILED")
sys.exit(not all(r))
