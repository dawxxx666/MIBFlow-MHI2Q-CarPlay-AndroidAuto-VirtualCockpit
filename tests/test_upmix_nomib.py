#!/usr/bin/env python3
"""1.0.2-beta16: a GEM update from a card without M.I.B. keeps MIBFlow's own MMI texts instead of
failing; a unit without them (or with texts changed by someone else) still refuses."""
import os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "..", "payload", "install_custom.sh")).read()
start = src.index("mfu_cksum_line() {")
end = src.index("# ---- transactional installer")
funcs = src[start:end]
fails = []
def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c: fails.append(m)
t = tempfile.mkdtemp(prefix="upmix_")
lang = os.path.join(t, "lang_data.zip"); bdir = os.path.join(t, "b"); os.makedirs(bdir)
open(lang, "wb").write(b"PK patched texts")
def run(patched):
    if patched is None:
        if os.path.exists(os.path.join(bdir, "patched.cksum")): os.remove(os.path.join(bdir, "patched.cksum"))
    else:
        open(os.path.join(bdir, "patched.cksum"), "w").write(patched)
    script = ("LANG_ZIP=%s\nLANG_BACKUP_DIR=%s\nLANG_BACKUP=$LANG_BACKUP_DIR/lang_data.zip.original\n"
              "LANG_BACKUP_CKSUM=$LANG_BACKUP_DIR/original.cksum\nLANG_PATCHED_CKSUM=$LANG_BACKUP_DIR/patched.cksum\n"
              "LANG_OWNERSHIP=$LANG_BACKUP_DIR/ownership\nRES=%s/carplay\nD=%s/mod\nCARPLAY_MICROPYTHON=\nPATH=/usr/bin:/bin\n"
              % (lang, bdir, t, t)) + funcs + "\npatch_upmix_lang; echo rc=$?\n"
    return subprocess.run(["sh", "-c", script], capture_output=True, text=True).stdout
ck = subprocess.run(["cksum", lang], capture_output=True, text=True).stdout.split()
ours = "%s %s\n" % (ck[0], ck[1])
out = run(ours)
check("rc=0" in out and "kept from the previous install" in out, "own texts, no M.I.B.: kept, install goes on")
out = run("1 2\n")
check("rc=1" in out and "WITH_MIB" in out, "texts changed by someone else, no M.I.B.: refuses with a clear hint")
out = run(None)
check("rc=1" in out, "no MIBFlow texts yet, no M.I.B.: refuses")
print("upmix_nomib: %s" % ("FAIL (%d)" % len(fails) if fails else "OK"))
sys.exit(1 if fails else 0)
