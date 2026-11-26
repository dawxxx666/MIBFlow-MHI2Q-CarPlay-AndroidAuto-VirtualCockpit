#!/usr/bin/env python3
"""MIBFlow 2.0.8: BEHAVIOUR test of mibflow_vc_status.sh on controlled data.
Runs the real script under dash and bash with a fake /tmp, fake hooks dir, fake pidin and a
fake `sleep` that swaps in the SECOND sample's files - exactly what the 4 s gap sees on the car.
Checks that unknown / reset / black / stale / switching / Audi-map states NEVER give OK.
usage: test_vc_status_behaviour.py [path to mibflow_vc_status.sh]  (default: the shipped carplay/ copy)"""
import os, sys, subprocess, tempfile, shutil

SCRIPT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else
                         os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "carplay", "mibflow_vc_status.sh"))
SHELLS = [s for s in ("/bin/dash", "/bin/bash") if os.path.exists(s)]
fails = checks = 0

def check(ok, msg):
    global fails, checks
    checks += 1
    if not ok: fails += 1
    print(("  ok: " if ok else "  FAIL: ") + msg)

def java(w, applied="80 x", wanted=None, sess=1):
    return "written=%s\nphone_session=%d\nvc_wanted=%s\nvc_applied=%s\n" % (w, sess, wanted or applied, applied)
def hook(w, frames, gen=5, waitidr=0, link=1):
    return "written=%s\ngen=%d\nframes_from_phone=%d\nwaiting_for_idr=%d\nrenderer_link=%d\n" % (w, gen, frames, waitidr, link)
def rend(w, frames=None, showing="phone-video"):
    s = "written=%s\nshowing=%s\n" % (w, showing)
    if frames is not None: s += "video_frames_presented=%d\n" % frames
    return s

GOOD1 = {"java": java("10:00:00"), "hook": hook("10:00:00", 100), "rend": rend("10:00:00", 90)}
GOOD2 = {"java": java("10:00:04"), "hook": hook("10:00:04", 110), "rend": rend("10:00:04", 100)}
NAMES = {"java": "mibflow_vc_java.status", "hook": "mibflow_vc_hook.status", "rend": "mibflow_vc_render.status",
         "mv": "mibflow_maneuver_variant", "refresh": "mibflow_vc_refresh.status"}

def run(shell, first, second=None, installed="red", mr_pid="1234", mode="show"):
    d = tempfile.mkdtemp(prefix="vcst_")
    try:
        t, out, hooks, bin_, s2 = (os.path.join(d, x) for x in ("tmp", "out", "hooks", "bin", "second"))
        for x in (t, out, hooks, bin_, s2): os.makedirs(x)
        for k, body in first.items():
            if body is not None: open(os.path.join(t, NAMES[k]), "w").write(body)
        for k, body in (second if second is not None else first).items():
            open(os.path.join(s2, NAMES[k]), "w").write("" if body is None else body)
            if body is None: os.remove(os.path.join(s2, NAMES[k])); open(os.path.join(s2, NAMES[k] + ".DEL"), "w")
        for n, body in (("maneuver_render.red", "RED"), ("maneuver_render.classic", "CLASSIC")):
            open(os.path.join(hooks, n), "w").write(body)
        open(os.path.join(hooks, "maneuver_render"), "w").write("RED" if installed == "red" else "CLASSIC")
        def stub(name, text):
            p = os.path.join(bin_, name); open(p, "w").write(text); os.chmod(p, 0o755)
        stub("pidin", "#!/bin/sh\necho '     pid tid name               prio STATE       Blocked'\n"
                      "case \"$2\" in maneuver_render) [ -n '%s' ] && echo '    %s   1 maneuver_render 10r RECEIVE 1' ;;\n"
                      "*) echo '    777   1 altscreen_render 10r RECEIVE 1' ;; esac\nexit 0\n" % (mr_pid, mr_pid))
        # fake sleep: the second sample's files appear (deleted ones vanish)
        stub("sleep", "#!/bin/sh\nfor f in %s/*; do case \"$f\" in *.DEL) b=$(basename \"$f\" .DEL); rm -f %s/\"$b\" ;; *) cp \"$f\" %s/ ;; esac; done\n"
                      % (s2, t, t))
        env = dict(os.environ, MIBFLOW_VC_TMP=t, MIBFLOW_VC_OUT=out, MIBFLOW_VC_HOOKS=hooks,
                   PATH=bin_ + ":" + os.environ["PATH"])
        r = subprocess.run([shell, SCRIPT, mode], env=env, capture_output=True, text=True, timeout=30)
        saved = open(os.path.join(out, "vc_status.txt")).read() if os.path.exists(os.path.join(out, "vc_status.txt")) else None
        leftovers = [f for f in os.listdir(out) if ".new" in f]
        return r.stdout, saved, leftovers
    finally:
        shutil.rmtree(d)

def verdict(txt):
    for line in (txt or "").splitlines():
        if line.startswith("WERDYKT:"): return line
    return ""

def V(sh, a, b, **kw): return verdict(run(sh, a, b, **kw)[0])
def mod(base, **kw):
    x = dict(base); x.update(kw); return x

for sh in SHELLS:
    print("--- shell %s" % sh)
    v = V(sh, GOOD1, GOOD2)
    check(v.startswith("WERDYKT: OK"), "all good -> OK (%s)" % v)
    v = V(sh, mod(GOOD1, rend=rend("10:00:00")), mod(GOOD2, rend=rend("10:00:04")))
    check("NIE MOZNA OCENIC" in v, "renderer counter missing -> nie mozna ocenic (%s)" % v)
    v = V(sh, GOOD1, mod(GOOD2, rend=rend("10:00:04", 3)))
    check("NIE MOZNA OCENIC" in v, "renderer counter reset -> nie mozna ocenic (%s)" % v)
    v = V(sh, mod(GOOD1, rend=rend("10:00:00", 90, "black-waiting-frame")), mod(GOOD2, rend=rend("10:00:04", 100, "black-waiting-frame")))
    check(not v.startswith("WERDYKT: OK") and "black-waiting-frame" in v, "black frame with growing counters -> not OK (%s)" % v)
    v = V(sh, GOOD1, mod(GOOD2, hook=hook("10:00:04", 110, gen=6)))
    check("NIE MOZNA OCENIC" in v and "strumien" in v, "hook stream changed -> nie mozna ocenic (%s)" % v)
    # liveness by CHANGE, not by clock
    v = V(sh, GOOD1, mod(GOOD2, java=java("10:00:00")))
    check("NIE MOZNA OCENIC" in v and "Javy" in v, "Java report not moving + growing counters -> nie mozna ocenic (%s)" % v)
    v = V(sh, mod(GOOD1, hook=hook("09:00:00", 100, waitidr=1)), mod(GOOD2, hook=hook("09:00:00", 100, waitidr=1)))
    check("NIE MOZNA OCENIC" in v and "telefon jej nie przysyla" not in v, "hook not moving + waiting IDR -> no firm cause (%s)" % v)
    v = V(sh, GOOD1, mod(GOOD2, rend=rend("10:00:00", 90)))
    check("NIE MOZNA OCENIC" in v and "renderer nie zapisal" in v, "renderer not moving -> no firm cause (%s)" % v)
    v = V(sh, mod(GOOD1, java=java("23:00:00")), mod(GOOD2, java=java("23:00:04")))
    check(v.startswith("WERDYKT: OK"), "Java clock 1 h off (time zone) does not matter (%s)" % v)
    v = V(sh, GOOD1, mod(GOOD2, hook=hook("10:00:04", 100), rend=rend("10:00:04", 90)))
    check("brak NOWYCH klatek" in v, "no growth -> not moving (%s)" % v)
    # VC context
    v = V(sh, mod(GOOD1, java=java("10:00:00", "82 Audi map + CarPlay arrows")), mod(GOOD2, java=java("10:00:04", "82 Audi map + CarPlay arrows")))
    check("MAPE AUDI" in v and not v.startswith("WERDYKT: OK"), "ctx 82 (Audi map) -> never 'OK phone video' (%s)" % v)
    v = V(sh, mod(GOOD1, java=java("10:00:00", "?")), mod(GOOD2, java=java("10:00:04", "?")))
    check("NIE MOZNA OCENIC" in v, "unknown context -> nie mozna ocenic (%s)" % v)
    v = V(sh, mod(GOOD1, java=java("10:00:00", "81 x", "80 x")), mod(GOOD2, java=java("10:00:04", "81 x", "80 x")))
    check("NIE MOZNA OCENIC" in v and "przelacza" in v, "wanted != applied -> nie mozna ocenic (%s)" % v)
    v = V(sh, mod(GOOD1, java=java("10:00:00", "81 x")), mod(GOOD2, java=java("10:00:04", "81 x")))
    check(v.startswith("WERDYKT: OK"), "ctx 81 (CarPlay map, no route) -> OK possible (%s)" % v)
    # save mode: two samples itself, unique tmp, file written
    so, saved, left = run(sh, GOOD1, GOOD2, mode="save")
    check(so == "" and verdict(saved).startswith("WERDYKT: OK") and not left, "save: own two samples, file written, no tmp left")
    so, saved, left = run(sh, GOOD1, mod(GOOD2, java=java("10:00:00")), mode="show_save")
    check("NIE MOZNA OCENIC" in verdict(so) and verdict(so) == verdict(saved), "show_save prints and saves the same verdict")
    # program variant
    mvred = "variant=red\npid=1234\nbuild=MIBFlow 2.0.8 red\n"
    t = run(sh, mod(GOOD1, mv=mvred), mod(GOOD2, mv=mvred))[0]
    check("dziala teraz:  CZERWONY" in t and "UWAGA" not in t, "red installed + red running (self-report pid matches)")
    t = run(sh, GOOD1, GOOD2)[0]
    check("dziala teraz:  NIEPOTWIERDZONY" in t and "UWAGA" in t, "red installed, no self-report -> NIEPOTWIERDZONY + restart hint")
    t = run(sh, GOOD1, GOOD2, mr_pid="")[0]
    check("dziala teraz:  NIE DZIALA" in t, "maneuver_render not running")
    # refresh result
    ref = "written=10:00:00\nresult=no-keyframe-after-5\nrequests=5\ngen=5\n"
    t = run(sh, {"java": java("10:00:00"), "refresh": ref}, {"java": java("10:00:04"), "refresh": ref})[0]
    check("no-keyframe-after-5 (prosby 5" in t, "refresh outcome read from its own file (no hook file present)")
    check("Ostatnie wylaczenie strzalek" not in t, "2.2.1: the guidance-off probe is gone from the summary")

print("vc_status behaviour: %d checks, %d failures" % (checks, fails))
sys.exit(1 if fails else 0)
