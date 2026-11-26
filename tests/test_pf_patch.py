#!/usr/bin/env python3
"""1.0.1: CarPlay firewall edit (TCP 6031 = Virtual Cockpit map, 6032 = buffered audio).

Runs pf_check/patch_pf from payload/install_custom.sh under dash against:
  - the factory profiles (fixtures/pf_stock, rule " 6030,") - the 1.0 bug: left closed
  - " 6030:6031," (older mods), " 6030:6032," (LuKa / already open), any form that already
    lets 6031+6032 in (" 6030:6033,", separate ports) - left untouched
  - an unknown rule form and a missing rule: pf_check refuses before any change
"""
import os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "payload", "install_custom.sh")
STOCK = os.path.join(HERE, "fixtures", "pf_stock")
SH = "/usr/bin/dash" if os.path.exists("/usr/bin/dash") else "/bin/sh"
PROFILES = ["pf.conf", "pf.ecm0.conf", "pf.mlan0.conf", "pf.ppp0.conf"]
RULE = "pass in quick on carplay0 proto tcp from any to any port {"
fails = []


def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        fails.append(m)


def functions():
    s = open(SRC).read()
    a = s.index("# ---- CarPlay firewall:")
    b = s.index("patch_dio() {")
    m = re.search(r"^backup_once\(\) \{.*?\}\n", s, re.M)
    u = re.search(r"^unit_cksum\(\) \{.*?\}\n", s, re.M)
    return m.group(0) + u.group(0) + "foreign_mod_hint() { echo HINT; }\n" + s[a:b]


FN = functions()


def run(d, what):
    script = FN + "\n" + what + "\n"
    p = subprocess.run([SH, "-c", script], capture_output=True, text=True,
                       env=dict(os.environ, MIBFLOW_PF_DIR=d), timeout=30)
    return p.returncode, p.stdout + p.stderr


def unit(form=None, missing_rule=False):
    d = tempfile.mkdtemp(prefix="mibflow_pf_")
    for f in PROFILES:
        txt = open(os.path.join(STOCK, f)).read()
        if form is not None:
            txt = txt.replace(" 6030,", form, 1)
        if missing_rule:
            txt = "\n".join(l for l in txt.split("\n") if not l.startswith(RULE)) + "\n"
        open(os.path.join(d, f), "w").write(txt)
    return d


def rule(d, f):
    for l in open(os.path.join(d, f)):
        if l.startswith(RULE):
            return l
    return ""


# the fixtures really are the factory form
for f in PROFILES:
    check(" 6030," in rule(STOCK, f) and "6031" not in rule(STOCK, f), "fixture %s is factory (6030 only)" % f)

# 1. factory profiles: check passes, patch opens 6031+6032 everywhere, keeps a stock backup
d = unit()
rc, out = run(d, "pf_check && patch_pf")
check(rc == 0, "factory: patch ok rc=%d %s" % (rc, out.strip()[-200:]))
for f in PROFILES:
    r = rule(d, f)
    check(" 6030:6032," in r and " 6030," not in r, "factory %s widened" % f)
    check(open(os.path.join(d, f + ".mibflow-stock")).read() == open(os.path.join(STOCK, f)).read(),
          "factory %s backup = stock" % f)
    other = [l for l in open(os.path.join(d, f)) if not l.startswith(RULE)]
    orig = [l for l in open(os.path.join(STOCK, f)) if not l.startswith(RULE)]
    check(other == orig, "factory %s: no other line changed" % f)
# idempotent
rc, out = run(d, "pf_check && patch_pf")
check(rc == 0 and out.count("already open") == 4, "second run: already open")
shutil.rmtree(d)

# 2. other known forms
for form in (" 6030:6031,", " 6030:6032,"):
    d = unit(form)
    rc, out = run(d, "pf_check && patch_pf")
    check(rc == 0 and all(" 6030:6032," in rule(d, f) for f in PROFILES), "form%s -> open" % form)
    if form == " 6030:6032,":
        check(not any(os.path.exists(os.path.join(d, f + ".mibflow-stock")) for f in PROFILES),
              "already open: no backup written")
    shutil.rmtree(d)

# 2b. a foreign form that already lets 6031+6032 in: accepted, left untouched
for form in (" 6030:6033,", " 6030:6040,", " 6030, 6031, 6032,", " 6030, 6031:6032,"):
    d = unit(form)
    before = {f: open(os.path.join(d, f)).read() for f in PROFILES}
    rc, out = run(d, "pf_check && patch_pf")
    check(rc == 0 and all(open(os.path.join(d, f)).read() == before[f] for f in PROFILES),
          "covering form%s accepted unchanged" % form)
    shutil.rmtree(d)

# 3. unknown form: refused before any change
d = unit(" 6040,")
before = {f: open(os.path.join(d, f)).read() for f in PROFILES}
rc, out = run(d, "pf_check")
check(rc != 0 and "unknown form" in out, "unknown form refused by pf_check")
check(all(open(os.path.join(d, f)).read() == before[f] for f in PROFILES), "unknown form: nothing changed")
shutil.rmtree(d)

# 4. rule missing: refused
d = unit(missing_rule=True)
rc, out = run(d, "pf_check")
check(rc != 0, "missing rule refused")
rc, out = run(d, "patch_pf")
check(rc != 0, "missing rule: patch_pf fails (transaction rolls back)")
shutil.rmtree(d)

# 5. only some profiles present (pf.mlan0/ppp0 absent): still fine
d = unit()
for f in ("pf.mlan0.conf", "pf.ppp0.conf"):
    os.remove(os.path.join(d, f))
rc, out = run(d, "pf_check && patch_pf")
check(rc == 0 and " 6030:6032," in rule(d, "pf.ecm0.conf"), "subset of profiles")
shutil.rmtree(d)

# 6. no profiles at all: refused
d = tempfile.mkdtemp(prefix="mibflow_pf_")
rc, out = run(d, "pf_check")
check(rc != 0, "no profiles refused")
shutil.rmtree(d)

# 6b. a profile that fails mid-way: patch_pf stops (the install transaction restores all four)
d = unit()
open(os.path.join(d, "pf.ppp0.conf"), "w").write("# no carplay rule\n")
rc, out = run(d, "patch_pf")
check(rc != 0 and "FAILED" in out, "mid-way failure reported")
s0 = open(SRC).read()
for f in PROFILES:
    check("/mnt/system/etc/%s\n" % f in s0 and "/mnt/system/etc/%s.mibflow-stock\n" % f in s0,
          "%s and its backup are in the install transaction" % f)
shutil.rmtree(d)

# 7. the install path calls pf_check before the transaction and treats patch_pf as mandatory
s = open(SRC).read()
check(s.index("pf_check || return 1") < s.index("verify_payload || {"), "pf_check runs in preflight")
check('patch_pf || { echo "FAILED: firewall' in s, "patch_pf failure stops the install")

print("pf_patch: %s" % ("FAIL (%d)" % len(fails) if fails else "OK"))
sys.exit(1 if fails else 0)
