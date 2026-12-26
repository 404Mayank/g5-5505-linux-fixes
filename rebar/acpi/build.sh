#!/bin/sh
# Compile g5rebar.asl and pad the table to exactly one page with Noop opcodes.
#
# The kernel puts an initrd-supplied table in reserved memory. Hibernation skips
# that memory in whole pages, but the kernel only reserves the table's length and
# uses the rest of the page itself. With a shorter table, resuming from
# hibernation crashes the kernel (reproduced with 7.3.10 in QEMU).
set -e
cd "$(dirname "$0")"
iasl g5rebar.asl
python3 -I - <<'PY'
b = bytearray(open("g5rebar.aml", "rb").read())
assert len(b) <= 4096
b += b"\xa3" * (4096 - len(b))
b[4:8] = len(b).to_bytes(4, "little")
b[9] = 0
b[9] = -sum(b) & 0xff
open("g5rebar.aml", "wb").write(b)
PY
ls -l g5rebar.aml
