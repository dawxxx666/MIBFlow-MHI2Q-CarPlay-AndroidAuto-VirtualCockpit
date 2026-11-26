#!/usr/bin/env python3
"""1.0.2-beta5: installer migrations for Android Auto (run under dash in a temp root).
 - an 'always dark' switch left from an older version is removed (the GEM switch is gone)
 - the old Sport window lines of the GEM 'lower' presets move; a hand-made calibration does not"""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "..", "payload", "install_custom.sh")).read()
a = SRC.index("    rm -f /mnt/app/root/mibflow_aa_theme_optin.on\n")
b = SRC.index("    # MIBFlow RC3e/RC3f migration")
BLOCK = SRC[a:b]
SH = "/usr/bin/dash" if os.path.exists("/usr/bin/dash") else "/bin/sh"
fails = []
def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c: fails.append(m)
def run(d):
    p = subprocess.run([SH, "-c", BLOCK.replace("/mnt/app/root", d)], capture_output=True, text=True, timeout=30)
    return p.returncode, p.stdout + p.stderr
ex = lambda d, f: os.path.exists(os.path.join(d, f))

for pre in (True, False):
    d = tempfile.mkdtemp(prefix="mf102_")
    if pre: open(os.path.join(d, "mibflow_aa_daynight.off"), "w").close()
    rc, out = run(d)
    check(rc == 0 and not ex(d, "mibflow_aa_daynight.off") and ex(d, "aa_cluster.daynight"),
          "every install: cluster map follows the theme (old always-dark %s)" % ("present" if pre else "absent"))
    check(("always dark' switch removed" in out) == pre, "install log mentions the removal only when it happened")

for old, new in (("126 128 484 394", "126 98 104 966"), ("110 144 484 394", "110 114 104 966"), ("126 128 108 984", "126 98 104 966"),
                 ("110 144 108 984", "110 114 104 966"), ("126 98 104 966", "126 98 104 966"), ("100 100 484 394", "100 100 484 394"), ("100 100 108 984", "100 100 108 984")):
    d3 = tempfile.mkdtemp(prefix="mf102_")
    open(os.path.join(d3, "aa_cluster.insets"), "w").write("145 128 350 370\n145 128 510 510\n%s\n" % old)
    rc, out = run(d3)
    got = open(os.path.join(d3, "aa_cluster.insets")).read().splitlines()
    check(rc == 0 and got == ["145 128 350 370", "145 128 510 510", new], "sport line %s -> %s" % (old, new))
print("102 migrations: %s" % ("FAIL (%d)" % len(fails) if fails else "OK"))
sys.exit(1 if fails else 0)
