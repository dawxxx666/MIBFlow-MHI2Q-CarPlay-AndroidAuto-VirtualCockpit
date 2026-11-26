#!/usr/bin/env python3
"""1.0.2-beta6: firmware gate in carplay/mibflow_precheck.sh (EEPROM 0x3A0 train, 0x3B9 MU).
A real P5092 unit padded the 25-byte train field with spaces and was refused
("expected MHI2Q_ER_AUG22_P5092, got MHI2Q_ER_AUG22_P5092").  Padding (00, FF, spaces) is ignored;
anything else must still match exactly.   usage: test_precheck_train.py <package>/carplay/mibflow_precheck.sh"""
import os, subprocess, sys, tempfile
PRE = sys.argv[1]
SH = "/bin/bash"   # 16#hex arithmetic: the MMI shell (QNX ksh) has it, dash does not
fails = []
def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c: fails.append(m)
def reader(d, name, addr, data):
    p = os.path.join(d, name)
    hexs = " ".join("%02x" % b for b in data)
    open(p, "w").write("#!/bin/sh\necho '0x%08x %s'\n" % (addr, hexs))
    os.chmod(p, 0o755); return p
def gate(train, mu=b"1329"):
    d = tempfile.mkdtemp(prefix="mfpre_")
    t = reader(d, "t", 0x3a0, train); m = reader(d, "m", 0x3b9, mu)
    p = subprocess.run([SH, "-c", '. "$1"; pc_target_firmware_gate', "x", PRE], capture_output=True, text=True,
                       env=dict(os.environ, MIBFLOW_E2P_TRAIN_READ=t, MIBFLOW_E2P_MU_READ=m), timeout=60)
    return p.returncode, p.stdout
T = b"MHI2Q_ER_AUG22_P5092"
for pad, name in ((b"\0" * 5, "00"), (b"\xff" * 5, "FF"), (b" " * 5, "spaces (the refused unit)"), (b" \0\0\0\0", "space + 00")):
    rc, out = gate(T + pad)
    check(rc == 0 and "FIRMWARE_GATE=PASS" in out, "train padded with %s: pass" % name)
rc, out = gate(b" " + T + b"    ")
check(rc == 0, "leading and trailing spaces: pass")
for bad in (b"MHI2Q_ER_AUG22_P5093\0\0\0\0\0", b"MHI2Q_ER_AUG22 P5092\0\0\0\0\0", b"MHI2Q_ER_AUG22_P5092X    ", b"\0" * 25):
    rc, out = gate(bad)
    check(rc != 0 and "PREFLIGHT=FAIL" in out, "wrong train %r: refused" % bad.rstrip(b"\0 \xff"))
rc, out = gate(T + b"     ", b"1316")
check(rc != 0 and "expected MU1329" in out, "wrong MU: refused")
rc, out = gate(T + b"     ", b"1329")
check("TARGET_TRAIN=MHI2Q_ER_AUG22_P5092\n" in out, "console shows the train without padding")
P52 = True   # 1.0.2: P5152 accepted
rc, out = gate(b"MHI2Q_ER_AUG22_P5152     ")
check((rc == 0) == P52, "P5152: %s" % ("pass" if P52 else "refused"))
print("precheck train: %s" % ("FAIL (%d)" % len(fails) if fails else "OK"))
sys.exit(1 if fails else 0)
