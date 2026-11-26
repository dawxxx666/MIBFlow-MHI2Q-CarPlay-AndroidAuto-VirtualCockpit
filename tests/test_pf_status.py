#!/usr/bin/env python3
"""1.0.1: GEM firewall status line (payload/mibflow_pf_status.sh), run under dash.
Active rules: a real unit with 6031 blocked (friend log 2026-11-18) and the same rules widened."""
import os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "payload", "mibflow_pf_status.sh")
SH = "/usr/bin/dash" if os.path.exists("/usr/bin/dash") else "/bin/sh"
fails = []
def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c: fails.append(m)

blocked = open(os.path.join(HERE, "fixtures", "pfctl_sr_friend_blocked.txt")).read()
assert "carplay0 proto tcp from any to any port = 6030 " in blocked
opened = blocked.replace("carplay0 proto tcp from any to any port = 6030 ", "carplay0 proto tcp from any to any port 6030:6032 ")

def run(rules, form, rc=0):
    t = tempfile.mkdtemp(prefix="mibflow_pfst_")
    for f in ("pf.conf", "pf.ecm0.conf", "pf.mlan0.conf", "pf.ppp0.conf"):
        s = open(os.path.join(HERE, "fixtures", "pf_stock", f)).read()
        if form: s = s.replace(" 6030,", form, 1)
        open(os.path.join(t, f), "w").write(s)
    open(os.path.join(t, "rules"), "w").write(rules)
    fake = os.path.join(t, "pfctl")
    open(fake, "w").write("#!/bin/sh\ncat %s\nexit %d\n" % (os.path.join(t, "rules"), rc))
    os.chmod(fake, 0o755)
    p = subprocess.run([SH, SCRIPT], capture_output=True, text=True,
                       env=dict(os.environ, MIBFLOW_PF_DIR=t, PFCTL=fake), timeout=30)
    shutil.rmtree(t)
    return p.returncode, p.stdout

rc, out = run(blocked, None)
check(rc == 0 and "now: BLOCKED / after MMI restart: BLOCKED in pf.conf pf.ecm0.conf pf.mlan0.conf pf.ppp0.conf" in out and "install MIBFlow 1.0.1 again" in out, "friend unit before the fix: " + out.strip()[:120])
rc, out = run(blocked, " 6030:6032,")
check("now: BLOCKED / after MMI restart: OPEN" in out and "restart the MMI" in out, "installed, not restarted yet")
rc, out = run(opened, " 6030:6032,")
check("now: OPEN / after MMI restart: OPEN" in out and "->" not in out, "fixed and restarted")
rc, out = run(opened, " 6030:6040,")
check("now: OPEN / after MMI restart: OPEN" in out, "foreign covering range counts as open")
rc, out = run("", " 6030:6032,", rc=1)
check(rc == 0 and "now: UNKNOWN" in out, "pfctl unavailable -> UNKNOWN, script still exits 0")
print("pf_status: %s" % ("FAIL (%d)" % len(fails) if fails else "OK"))
sys.exit(1 if fails else 0)
