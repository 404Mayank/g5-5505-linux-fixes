#!/usr/bin/env python3
"""Replay the D3cold wake of the dGPU root port in ACPICA's acpiexec.

Loads this laptop's own DSDT and SSDTs, runs the real M373/M374/M376/M377
methods and decodes the prefetchable window after every config write.
Hardware is not touched: acpiexec emulates all operation regions.

Takes about 2 minutes. Usage: simulate-wake.py [TABLE_DIR]   (default: read the live tables with sudo)
"""
import os, random, re, shutil, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.join(HERE, "..", "acpi", "g5rebar.aml")
LIVE = "/sys/firmware/acpi/tables"
ROOT_PORT = (1 << 15) | (1 << 12)          # 00:01.1, MMCONFIG base 0 in the emulation
IGPU = (0x1f490000000, 0x1f4a01fffff)      # window of 00:08.1, from /proc/iomem
FIRMWARE = (0x1f4b0000000, 0x1f4c01fffff)  # boot-time window of 00:01.1

ASL = """
DefinitionBlock ("", "SSDT", 2, "TEST", "WAKESIM", 1)
{
    External (\\M020, MethodObj)
    External (\\_SB.PCI0.GPP0.M373, MethodObj)
    External (\\_SB.PCI0.GPP0.M374, MethodObj)
    External (\\_SB.PCI0.GPP0.M376, MethodObj)
    External (\\_SB.PCI0.GPP0.M377, MethodObj)
    Method (WAKE, 3, Serialized)
    {
        M020 (0, 1, 1, 0x04, 0x00100407)
        M020 (0, 1, 1, 0x18, 0x00030100)
        M020 (0, 1, 1, 0x20, 0xD090D080)
        M020 (0, 1, 1, 0x24, Arg0)
        M020 (0, 1, 1, 0x28, Arg1)
        M020 (0, 1, 1, 0x2C, Arg2)
        Debug = "SEQ-START"
        \\_SB.PCI0.GPP0.M373 (0, 1, 1)
        \\_SB.PCI0.GPP0.M374 (0, 1, 1)
        \\_SB.PCI0.GPP0.M376 ()
        \\_SB.PCI0.GPP0.M377 (0, 1, 1)
        Debug = "SEQ-END"
    }
}
"""


def encode(win):
    base, limit = win
    low = ((base >> 16) & 0xfff0) | 1 | (limit & 0xfff00000) | 0x10000
    return low, base >> 32, limit >> 32


def decode(regs):
    base = regs[0x28] << 32 | (regs[0x24] & 0xfff0) << 16
    limit = regs[0x2c] << 32 | (regs[0x24] & 0xfff00000) | 0xfffff
    return (base, limit) if base <= limit else None


def overlaps(a, b):
    return a and a[0] <= b[1] and b[0] <= a[1]


def show(win):
    return "closed" if win is None else f"{win[0]:#x}-{win[1]:#x}"


def swapped(table):
    """M371 with the 0x28 and 0x2C writes exchanged for every caller."""
    a = b"M020hij\x0a\x28M369"
    b = b"M020hij\x0a\x2cM370"
    assert table.count(a + b) == 1
    out = bytearray(table.replace(a + b, b + a))
    out[9] = (out[9] - sum(out)) & 0xff
    return bytes(out)


def run(tables, win):
    cmd = ["acpiexec", "-vr", "-b", "evaluate \\WAKE %#x %#x %#x" % encode(win)] + tables
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    assert "SEQ-END" in out, out[-2000:]
    seq = out.split("SEQ-START")[1].split("SEQ-END")[0]
    regs = dict(zip((0x24, 0x28, 0x2c), encode(win)))
    steps = [(None, None, decode(regs))]
    for val, addr in re.findall(r"SystemMemory Write: Val (\w+) Addr (\w+)", seq):
        reg = int(addr, 16) - ROOT_PORT
        if reg in regs:
            regs[reg] = int(val, 16)
            steps.append((reg, regs[reg], decode(regs)))
    assert len(steps) == 7, f"expected 6 window writes, got {len(steps) - 1}"
    return steps


def check(tables, win, verbose):
    steps = run(tables, win)
    if verbose:
        for reg, val, w in steps[1:]:
            print(f"      {reg:#04x} = {val:#010x}   {show(w)}" + ("   <-- COVERS iGPU" if overlaps(w, IGPU) else ""))
    assert steps[-1][2] == win, "OS window not restored"
    return any(overlaps(s[2], IGPU) for s in steps)


def main():
    tmp = tempfile.mkdtemp()
    try:
        src = sys.argv[1] if len(sys.argv) > 1 else None
        names = os.listdir(src) if src else subprocess.check_output(["sudo", "ls", LIVE], text=True).split()
        names = [n.removesuffix(".aml") for n in names if re.fullmatch(r"(DSDT|SSDT\d+)(\.aml)?", n)]
        names.sort(key=lambda n: (n != "DSDT", int(n[4:] or 0)))
        tables = {}
        for n in names:
            tables[n] = (open(f"{src}/{n}.aml", "rb").read() if src
                         else subprocess.check_output(["sudo", "cat", f"{LIVE}/{n}"]))
        target = [n for n in names if b"\x14" in tables[n] and re.search(rb"\x14..?M371", tables[n], re.S)]
        assert len(target) == 1, f"M371 defined in {target}"
        target = target[0]
        print(f"{len(names)} tables, M371 is in {target}")

        def write(name, data):
            path = f"{tmp}/{name}.aml"
            open(path, "wb").write(data)
            return path

        files = [write(n, tables[n]) for n in names]
        open(f"{tmp}/wake.asl", "w").write(ASL)
        subprocess.run(["iasl", "wake.asl"], cwd=tmp, check=True, capture_output=True)
        sim = f"{tmp}/wake.aml"
        swap = write("swapped", swapped(tables[target]))
        variants = {
            "stock": files + [sim],
            "limit-first for every caller": [swap if f == f"{tmp}/{target}.aml" else f for f in files] + [sim],
            "g5rebar.aml added": files + [ADDON, sim],
        }
        cases = {
            "256 MB, window as now": FIRMWARE,
            "8 GB, window predicted for kernel 7.3": (0x101ffe00000, 0x103ffffffff),
            "8 GB, 2 MB BAR placed after it": (0x10200000000, 0x104001fffff),
        }
        result = {}
        for vname, vt in variants.items():
            print(f"\n{vname}")
            for cname, win in cases.items():
                print(f"   {cname}: {show(win)}")
                result[vname, cname] = check(vt, win, True)
        rnd = random.Random(5505)
        n = 12
        for _ in range(n):
            size = 1 << rnd.randint(28, 36)
            base = rnd.randrange(0x10020200000, 0x1f3ffffffff - size, 1 << 21)
            win = (base, base + size + rnd.choice((0, 1 << 21)) - 1)
            assert not check(variants["g5rebar.aml added"], win, False), show(win)
        print(f"\ng5rebar.aml added: {n} random windows, none covered the iGPU")

        new = {c for (v, c), bad in result.items() if v.startswith("g5") and bad}
        stock = {c for (v, c), bad in result.items() if v == "stock" and bad}
        print("stock covers the iGPU for:", ", ".join(stock) or "none")
        print("with g5rebar.aml:", ", ".join(new) or "none")

        # Everything else in the buffers must be as the firmware left it.
        def value(tabs, name):
            out = subprocess.run(["acpiexec", "-b", f"evaluate \\_SB.PCI0.GPP0.{name}"] + tabs,
                                 capture_output=True, text=True).stdout
            return bytes.fromhex("".join(re.findall(r"^\s+[0-9A-F]{4}: ((?:[0-9A-F]{2} )+)", out, re.M)))
        for name in ("M350", "M351", "M352", "M353"):
            before, after = value(files, name), value(files + [ADDON], name)
            assert before, name
            diff = [i for i in range(len(before)) if before[i] != after[i]]
            print(f"{name}: {len(before)} bytes, changed offsets: {[hex(i) for i in diff] or 'none'}")
            assert all(0x14 <= i <= 0x17 for i in diff) and (name == "M350" or not diff)
        out = subprocess.run(["acpiexec", "-b", "evaluate \\_SB.GRBR._STA"] + files + [ADDON],
                             capture_output=True, text=True).stdout
        print("GRBR._STA:", re.search(r"\[Integer\] = (\w+)", out).group(1))
        assert "Outstanding cache" not in out
        assert not new
        print("PASS")
    finally:
        shutil.rmtree(tmp)


main()
