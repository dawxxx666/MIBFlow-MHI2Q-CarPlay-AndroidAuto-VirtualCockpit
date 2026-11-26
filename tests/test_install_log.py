#!/usr/bin/env python3
"""1.0.1: install log on the SD card (install_log.py), run under dash.

Checks: screen output unchanged, exit code kept, log named _OK / _FAILED,
failed run gets diagnostics, nested scripts write into the same file,
no log for a card under /mnt, unwritable card still installs, signal kill = FAILED.
"""
import os, subprocess, sys, tempfile, stat, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import install_log

SH = "/usr/bin/dash" if os.path.exists("/usr/bin/dash") else "/bin/sh"
fails = []
# the fragment never logs to a card under /tmp (real cards are /fs/sda0, /net/mmx/fs/...),
# so the fake cards live under $HOME even when this test runs from an unzip in /tmp
BASE = tempfile.mkdtemp(prefix="mibflow_install_log_", dir=os.environ.get("MIBFLOW_TEST_TMP", os.path.expanduser("~")))


def check(cond, msg):
    if not cond:
        fails.append(msg)
        print("FAIL:", msg)


def make_card(root, body, card_expr="$CARD"):
    card = os.path.join(root, "fs", "sda0")
    os.makedirs(os.path.join(card, "mod"), exist_ok=True)
    os.makedirs(os.path.join(card, "carplay"), exist_ok=True)
    open(os.path.join(card, "carplay", "VERSION"), "w").write("1.0.1\n")
    script = os.path.join(card, "mod", "custom.sh")
    with open(script, "w") as f:
        f.write("#!/bin/sh\nset -u\n")
        f.write('case $0 in */*) D=${0%/*} ;; *) D=. ;; esac\nD=$(cd "$D" && pwd) || exit 1\n')
        f.write("CARD=${D%/mod}\n")
        f.write(install_log.snippet(card_expr))
        f.write(body)
    return card, script


UNIT_TMP = os.path.join(BASE, "unit_tmp")       # stands in for the unit's /tmp
UNIT_KEEP = os.path.join(BASE, "unit_keep")     # stands in for /mnt/app/root/mibflow_logs
os.makedirs(UNIT_TMP, exist_ok=True)


def run(script, env=None):
    e = dict(os.environ)
    e.pop("MIBFLOW_INSTALL_LOG", None)
    e["MIBFLOW_LOG_TMP"] = UNIT_TMP
    e["MIBFLOW_LOG_KEEP"] = UNIT_KEEP
    if env:
        e.update(env)
    p = subprocess.run([SH, script], capture_output=True, text=True, env=e, timeout=30)
    return p.returncode, p.stdout


def logs(card):
    return sorted(glob.glob(os.path.join(card, "MIBFlow_logs", "install_*.txt")))


# 1. success
with tempfile.TemporaryDirectory(dir=BASE) as t:
    card, s = make_card(t, 'echo "line one"\necho "DONE."\nexit 0\n')
    rc, out = run(s)
    check(rc == 0, "success rc")
    check("line one" in out and "DONE." in out, "success screen output")
    check("Install log saved" not in out, "no log notice on success")
    L = logs(card)
    check(len(L) == 1 and L[0].endswith("_OK.txt"), "success log name %s" % L)
    txt = open(L[0]).read() if L else ""
    check("line one" in txt and "RESULT: exit 0" in txt and "release on card: 1.0.1" in txt, "success log content")
    check("== install journal ==" not in txt, "no diagnostics on success")
    check(not glob.glob(os.path.join(card, "MIBFlow_logs", ".rc.*")), "rc file removed")

# 2. failure keeps the exit code and adds diagnostics
with tempfile.TemporaryDirectory(dir=BASE) as t:
    card, s = make_card(t, 'echo "FAILED: something"\necho "to stderr" >&2\nexit 3\n')
    rc, out = run(s)
    check(rc == 3, "failure rc %s" % rc)
    check("FAILED: something" in out and "to stderr" in out, "failure screen output incl. stderr")
    check("Install log saved on the SD card: MIBFlow_logs/install_" in out, "failure notice")
    L = logs(card)
    check(len(L) == 1 and L[0].endswith("_FAILED.txt"), "failure log name %s" % L)
    txt = open(L[0]).read() if L else ""
    check("to stderr" in txt and "RESULT: exit 3" in txt and "== install journal ==" in txt, "failure log content")

# 3. nested script (installer called by the wrapper) writes into the same file
with tempfile.TemporaryDirectory(dir=BASE) as t:
    card, s = make_card(t, 'echo "outer"\n/bin/sh "$D/inner.sh" || exit 1\necho "after"\n')
    inner = os.path.join(card, "mod", "inner.sh")
    with open(inner, "w") as f:
        f.write("#!/bin/sh\nset -u\nMFL_SRC=%s\n" % os.path.join(card))
        f.write(install_log.snippet("$MFL_SRC"))
        f.write('echo "inner line"\nexit 0\n')
    rc, out = run(s)
    L = logs(card)
    check(rc == 0 and len(L) == 1, "nested: one log, rc %s, %s" % (rc, L))
    txt = open(L[0]).read() if L else ""
    check("outer" in txt and "inner line" in txt and "after" in txt, "nested content in one file")

# 4. card under /mnt -> no log, script still runs
with tempfile.TemporaryDirectory(dir=BASE) as t:
    card, s = make_card(t, 'echo "ran"\nexit 0\n', card_expr="/mnt/app/root")
    rc, out = run(s)
    check(rc == 0 and "ran" in out and not logs(card), "/mnt card: no log, still runs")

# 5. read-only card -> no log, script still runs with its own exit code
if os.geteuid() != 0:
    with tempfile.TemporaryDirectory(dir=BASE) as t:
        card, s = make_card(t, 'echo "ran ro"\nexit 2\n')
        os.chmod(card, stat.S_IRUSR | stat.S_IXUSR)
        rc, out = run(s)
        os.chmod(card, stat.S_IRWXU)
        check(rc == 2 and "ran ro" in out and not logs(card), "read-only card: rc %s" % rc)
else:
    with tempfile.TemporaryDirectory(dir=BASE) as t:   # root ignores chmod: block the log dir with a file
        card, s = make_card(t, 'echo "ran ro"\nexit 2\n')
        open(os.path.join(card, "MIBFlow_logs"), "w").write("x")
        rc, out = run(s)
        check(rc == 2 and "ran ro" in out, "unwritable log dir: rc %s" % rc)

# 5b. 1.0.2 (car, 2026-11-21): the log folder exists but the card takes no new file (locked or
#     damaged card).  ":" is a special built-in: a failed ">>" on it ended the whole script before
#     the install ran ("cannot create .../MIBFlow_logs/install_..."), both from GEM and from M.I.B.
with tempfile.TemporaryDirectory(dir=BASE) as t:
    card, s = make_card(t, 'echo "ran locked"\nexit 0\n')
    os.symlink("/proc/self", os.path.join(card, "MIBFlow_logs"))   # a directory nobody can create files in
    rc, out = run(s)
    check(rc == 0 and "ran locked" in out, "card refuses the log file: install still runs (rc %s)" % rc)
    check("cannot create" not in out and "No such file" not in out and "Permission denied" not in out,
          "card refuses the log file: no shell error on screen (%r)" % out[-200:])

# 5c. 1.0.2: a card that takes no writes -> the log goes to the unit (/tmp + a kept copy), result shown
import shutil as _sh
for d in (UNIT_TMP, UNIT_KEEP):
    _sh.rmtree(d, ignore_errors=True)
os.makedirs(UNIT_TMP)
with tempfile.TemporaryDirectory(dir=BASE) as t:
    card, s = make_card(t, 'echo "ran unit"\nexit 0\n')
    os.symlink("/proc/self", os.path.join(card, "MIBFlow_logs"))
    rc, out = run(s)
    tl = glob.glob(os.path.join(UNIT_TMP, "mibflow_install_*_OK.txt"))
    kl = glob.glob(os.path.join(UNIT_KEEP, "install_*_OK.txt"))
    check(rc == 0 and "ran unit" in out, "unit log: install runs (rc %s)" % rc)
    check(len(tl) == 1 and "ran unit" in open(tl[0]).read(), "unit log: /tmp copy %s" % tl)
    check(len(kl) == 1 and "ran unit" in open(kl[0]).read(), "unit log: kept copy %s" % kl)
    last = os.path.join(UNIT_KEEP, "last_install.txt")
    check(os.path.exists(last) and open(last).read().startswith("OK  release 1.0.1"), "unit log: last_install.txt")
    check("Log kept in the unit" in out and "Result: OK." in out, "unit log: result on screen")

# 5d. 1.0.2: the clock gives the same time every run -> a new file each time, no overwrite
fake = os.path.join(BASE, "fakebin")
os.makedirs(fake, exist_ok=True)
with open(os.path.join(fake, "date"), "w") as f:
    f.write("#!/bin/sh\necho 19700101_000106\n")
os.chmod(os.path.join(fake, "date"), 0o755)
with tempfile.TemporaryDirectory(dir=BASE) as t:
    card, s = make_card(t, 'echo "same clock"\nexit 0\n')
    for _ in range(3):
        run(s, {"PATH": fake + ":" + os.environ["PATH"]})
    L = logs(card)
    check(len(L) == 3, "same clock: 3 runs give 3 files %s" % [os.path.basename(x) for x in L])

# 5e. 1.0.2: the kept copies stay at 5 per kind
for d in (UNIT_KEEP,):
    _sh.rmtree(d, ignore_errors=True)
with tempfile.TemporaryDirectory(dir=BASE) as t:
    card, s = make_card(t, 'echo "x"\nexit 0\n')
    for _ in range(7):
        run(s, {"PATH": fake + ":" + os.environ["PATH"]})
    kl = glob.glob(os.path.join(UNIT_KEEP, "install_*.txt"))
    check(len(kl) == 5, "kept copies limited to 5 (%d)" % len(kl))
    check(len(logs(card)) == 7, "card keeps every run (%d)" % len(logs(card)))

# 5f. 1.0.2: uninstaller log (kind uninstall, no kept copy: it removes that folder)
_sh.rmtree(UNIT_KEEP, ignore_errors=True)
with tempfile.TemporaryDirectory(dir=BASE) as t:
    card = os.path.join(t, "fs", "sda0"); os.makedirs(card)
    s = os.path.join(t, "un.sh")
    with open(s, "w") as f:
        f.write("#!/bin/sh\nset -u\nC=%s\n" % card)
        f.write(install_log.snippet("$C", kind="uninstall", keep=False))
        f.write('echo "removing"\nexit 0\n')
    rc, out = run(s)
    U = glob.glob(os.path.join(card, "MIBFlow_logs", "uninstall_*_OK.txt"))
    check(rc == 0 and len(U) == 1 and "removing" in open(U[0]).read(), "uninstall log %s" % U)
    check(not os.path.exists(UNIT_KEEP), "uninstall: no kept copy")

# 6. installer killed by a signal -> FAILED log
with tempfile.TemporaryDirectory(dir=BASE) as t:
    card, s = make_card(t, 'echo "before kill"\nkill -9 $$\necho "never"\n')
    rc, out = run(s)
    L = logs(card)
    check(rc != 0 and len(L) == 1 and L[0].endswith("_FAILED.txt"), "killed: rc %s %s" % (rc, L))

# 8. a built package: the three entry points carry the fragment once and parse
if len(sys.argv) > 1:
    pkg = sys.argv[1]
    G = "mod/menu/carplay_menu/scripts/carplay"
    for rel in ["mod/custom.sh", "mod/install/custom.sh", G + "/actions/install/custom.sh", G + "/run.sh", G + "/actions/uninstall/custom.sh"]:
        f = os.path.join(pkg, rel)
        body = open(f).read() if os.path.exists(f) else ""
        check(body.count(install_log.MARK) == 1, "package %s has the fragment once" % rel)
        check(subprocess.run([SH, "-n", f]).returncode == 0, "package %s parses" % rel)
        if rel == "mod/custom.sh":
            check('"$@"' not in body.replace('${1+"$@"}', '') and '$*' not in body.replace('${1+$*}', ''),
                  "package mod/custom.sh: no bare $@ / $* (M.I.B. starts it without arguments, set -u)")

# 7. the shipped installer source carries the fragment exactly once
src = open(os.path.join(os.path.dirname(__file__), "..", "payload", "install_custom.sh")).read()
check(src.count(install_log.MARK) == 1, "payload installer has the fragment once")
check(install_log.snippet('$MFL_SRC') in src, "payload installer carries the current fragment (install_log.py), not an old copy")
# 9. 1.0.2-beta17: M.I.B. runs mod/custom.sh without arguments under "set -u"; the QNX shell (pdksh) stops at
#    a bare "$@" / $* then.  The fragment and the payload entry use ${1+"$@"} / ${1+$*} only.
import re as _re
def _bare(body):
    t = body.replace('${1+"$@"}', '').replace('${1+$*}', '')
    return [l for l in t.splitlines() if ('"$@"' in l or '$*' in l) and not l.lstrip().startswith('#')
            and 'for ' not in l]
check(not _bare(install_log.snippet("$CARD")), "fragment: no bare $@ / $* (M.I.B. starts it without arguments)")
check(not [l for l in _bare(src) if 'custom.sh' in l or 'script:' in l or '/bin/sh "$0"' in l],
      "payload entry lines: no bare $@ / $*")
# 8. 1.0.2-beta15: never remount the card from the log fragment - beta14 did, and M.I.B. ->
#    Run Custom Script stopped at once (the script runs from that card; car test 2026-11-22)
for body, name in ((install_log.snippet("$CARD"), "fragment"), (src, "payload installer")):
    check("mount -uw \"$MFL_CARD\"" not in body and "mount -uw $MFL_CARD" not in body,
          "%s does not remount the SD card" % name)

import shutil; shutil.rmtree(BASE, ignore_errors=True)
print("install_log: %s" % ("FAIL (%d)" % len(fails) if fails else "OK"))
sys.exit(1 if fails else 0)
