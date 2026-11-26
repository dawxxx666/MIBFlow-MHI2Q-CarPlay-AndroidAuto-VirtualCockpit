#!/usr/bin/env python3
"""MIBFlow 2.5.0: CarPlay <-> Android Auto cluster renderer handover in carplay_monitor.sh.

Runs the REAL monitor scripts and the REAL mibflow_slot (compiled here from mibflow_slot.c with
the host cc) against fake renderers and a fake pidin (host sh, no QNX).

Every scenario checks three things, not one:
  * exclusivity - the two cluster renderers never run at the same time. Besides sampling the
    process table, each fake renderer records its own start and reports any other live cluster
    renderer it sees at that moment (events file), so a short overlap between two samples is
    not missed;
  * the RIGHT renderer comes up, within a stated time;
  * it comes BACK after a failure or a quick phone swap, within a stated time.

MONAA_MUTANT=1 swaps mibflow_slot for a program that does not take the port: the run must FAIL
(that is the proof that the tests can see a broken slot). MONAA_ONLY=a,b runs a subset.
"""
import os, random, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAY = next(p for p in [HERE.parent / 'carplay', HERE.parent.parent / 'carplay',
                       Path(os.environ.get('MIBFLOW_PAYLOAD', '/nonexistent'))]
           if (p / 'carplay_monitor.sh').is_file())
SLOT_SRC = next((p for p in [Path(os.environ.get('MIBFLOW_SLOT_SRC', '/nonexistent')), HERE / 'mibflow_slot.c',
                             Path('/home/claude/lk_new/mibflow_native/mibflow_slot.c')] if p.is_file()), None)
MUTANT = bool(os.environ.get('MONAA_MUTANT'))
ONLY = [x for x in os.environ.get('MONAA_ONLY', '').split(',') if x]

# time limits (seconds) - part of the contract, see the changelog
T_AA_UP = 20        # gal started -> AA renderer alone
T_CP_BACK = 30      # gal gone -> CarPlay renderer alone
T_RECOVER = 40      # after a kill / quick swap / pidin outage -> the right renderer alone

ok = True
dumped = False
T = Path(tempfile.mkdtemp(prefix='monaa'))
H = T / 'hooks'; H.mkdir()
B = T / 'bin'; B.mkdir()
(T / 'root').mkdir()
EV = T / 'events'
EV.write_text('')

def dump_logs():
    for lg in sorted(T.glob('*.log')):
        print('--- ' + lg.name); print(lg.read_text()[-4000:])
    print('--- events'); print(EV.read_text()[-4000:])

def must(c, m):
    global ok, dumped
    print(('PASS ' if c else 'FAIL ') + m)
    if not c and not dumped:
        dumped = True
        print('=== first failure: logs at this moment ===')
        try: dump_logs()
        except Exception as e: print('log dump failed', e)
    ok = ok and bool(c)

class SetupFailed(Exception): pass
def need(c, m):
    """a scenario whose starting state could not be reached stops the run at once"""
    must(c, 'setup: ' + m)
    if not c: raise SetupFailed(m)

if SLOT_SRC is None or not shutil.which('cc'):
    print('FAIL mibflow_slot.c or a host C compiler (cc) is missing: the handover tests need the real slot program')
    sys.exit(1)
for f in ['carplay_monitor.sh', 'carplay_processes.sh']:
    shutil.copy2(PAY / f, H / f)
r = subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', '-O2', '-o', str(T / 'mibflow_slot.real'), str(SLOT_SRC)],
                   capture_output=True, text=True)
if r.returncode != 0:
    print('FAIL cannot compile mibflow_slot.c\n' + r.stderr); sys.exit(1)
if MUTANT:
    (H / 'mibflow_slot').write_text('#!/bin/sh\nshift\nexec "$@"\n')      # no port: broken slot
    os.chmod(H / 'mibflow_slot', 0o755)
    print('MUTANT: mibflow_slot does not take the port - this run is expected to FAIL')
else:
    shutil.copy2(T / 'mibflow_slot.real', H / 'mibflow_slot')
def free_port():
    """a loopback port that is free now, below the ephemeral range (other programs' outgoing
    connections must not look like a held slot)"""
    import socket as _s
    for _ in range(200):
        n = random.randint(20000, 32000)
        s = _s.socket()
        try:
            s.bind(('127.0.0.1', n)); s.close(); return str(n)
        except OSError:
            s.close()
    raise SystemExit('FAIL no free loopback port for the test')
PORT = free_port()

# Fake renderers. A cluster renderer announces itself (run.<pid>), then looks for any OTHER live
# cluster renderer: both sides write first and look second, so at least one of two overlapping
# renderers reports it. "ignore_term.<name>" makes it ignore SIGTERM; "die.<name>" makes it exit.
FAKE = '''#!/bin/sh
N=${0##*/}
T="%s"
[ -e "$T/ignore_term.$N" ] && trap '' 15
case "$N" in
  altscreen_render*)
    echo "$N" > "$T/run.$$"
    for f in "$T"/run.*; do
      p=${f##*.}
      [ "$p" = "$$" ] && continue
      # a killed renderer that its parent has not reaped yet is still in /proc (a zombie): it
      # holds no port and draws nothing, so it is noted but is not an overlap
      st=`sed -n 's/^State:[ 	]*\\([A-Za-z]\\).*/\\1/p' /proc/$p/status 2>/dev/null`
      case "$st" in
        '') rm -f "$f" ;;
        Z|X) echo "ZOMBIE $N $$ sees `cat $f 2>/dev/null` $p state=$st" >> "$T/events" ;;
        *) echo "OVERLAP $N $$ sees `cat $f 2>/dev/null` $p state=$st" >> "$T/events" ;;
      esac
    done
    ;;
esac
echo "START $N $$" >> "$T/events"
[ -e "$T/die.$N" ] && { sleep 1; exit 3; }
while :; do sleep 1; done
''' % T
for rn in ['altscreen_render', 'altscreen_render_aa', 'maneuver_render']:
    (H / rn).write_text(FAKE); os.chmod(H / rn, 0o755)
(H / 'libaa_cluster_hook.so').write_text('x')
# the real pidin exits 0 when it answered (a fake that returned the status of the last /proc
# entry made earlier versions of this test fail at random)
(B / 'pidin').write_text('''#!/bin/sh
[ -e "''' + str(T) + '''/pidin.down" ] && exit 1
show() { set -- $1 `tr '\\0' ' ' < /proc/$1/cmdline 2>/dev/null`; case "$2" in */sh|sh) [ -n "$3" ] && echo "$1 $3" ;; '') ;; *) echo "$1 $2" ;; esac; }
# only this run's processes (another run of this test on the same machine must not be "adopted")
show_all() { for d in /proc/[0-9]*; do case "`tr '\\0' ' ' < $d/cmdline 2>/dev/null`" in *"'''+str(T)+'''/"*) show "${d#/proc/}" ;; esac; done; }
if [ "$1" = "-p" ]; then show "$2"; else show_all; fi
exit 0
''')
os.chmod(B / 'pidin', 0o755)
env0 = dict(os.environ, PATH=str(B) + ':' + os.environ['PATH'], H=str(H), CP_SLOT_PORT=PORT,
            CP_MANEUVER_PID_FILE=str(T / 'man.pid'), CP_ALTSCREEN_PID_FILE=str(T / 'alt.pid'),
            CP_ALTSCREEN_AA_PID_FILE=str(T / 'aa.pid'), CP_AA_ACTIVE_FILE=str(T / 'aa.active'),
            CP_AA_ROOT=str(T / 'root'), CP_SETTINGS_FILE=str(T / 'carplay_settings'), CP_SAFE_FILE=str(T / 'safe'))
SETF = T / 'carplay_settings'

def procs(name):
    out = []
    key = '%s/%s ' % (H, name)
    for d in os.listdir('/proc'):
        if not d.isdigit() or int(d) == os.getpid(): continue
        try:
            cl = Path('/proc/%s/cmdline' % d).read_bytes().replace(b'\0', b' ').decode()
        except Exception:
            continue
        if (cl.startswith('/bin/sh ') or cl.startswith('sh ')) and key in cl: out.append(d)
    return out
CP = lambda: procs('altscreen_render')
AA = lambda: procs('altscreen_render_aa')
def only_cp(): return len(CP()) == 1 and not AA()
def only_aa(): return len(AA()) == 1 and not CP()

def wait(cond, t):
    end = time.time() + t
    while time.time() < end:
        if cond(): return True
        time.sleep(0.3)
    return False

seen_overlap = 0
def watch(seconds, cond=None):
    """sample for a while (or until cond); counts samples with both cluster renderers"""
    global seen_overlap
    end = time.time() + seconds
    while time.time() < end:
        if CP() and AA(): seen_overlap += 1
        if cond and cond(): return True
        time.sleep(0.3)
    return cond is None

def overlaps():
    return seen_overlap + EV.read_text().count('OVERLAP')

def exclusive(label, before):
    must(overlaps() == before, label + ': the two cluster renderers never ran together (samples + start events)')

def start_monitor(owner, wlog, pid, aa, extra=None):
    (T / owner).write_text('%d\n' % pid)
    e = dict(env0, WLOG=str(T / wlog), OWNER_FILE=str(T / owner))
    if aa: e['MON_AA'] = '1'
    if extra: e.update(extra)
    return subprocess.Popen(['sh', str(H / 'carplay_monitor.sh'), str(pid)], env=e,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

mons = []; fakes = []
def fake_proc():
    p = subprocess.Popen(['sleep', '900']); fakes.append(p); return p
def end(p):
    p.terminate(); p.wait()
def kill_all(name):
    for pid in procs(name):
        try: os.kill(int(pid), signal.SIGKILL)
        except ProcessLookupError: pass

def want(name): return not ONLY or name in ONLY

try:
    dio = fake_proc()
    cp = start_monitor('cp.owner', 'cp.log', dio.pid, False); mons.append(cp)
    need(wait(lambda: only_cp() and len(procs('maneuver_render')) == 1, 30), 'CarPlay monitor starts altscreen_render + maneuver_render')

    # the slot itself, with the real program, while the renderer runs
    rc = subprocess.run([str(T / 'mibflow_slot.real'), PORT, '/bin/true'], capture_output=True).returncode
    must(rc == 75 or MUTANT, 'slot: while the CarPlay renderer runs a second taker gets 75 (got %d)' % rc)

    if want('handover'):
        o = overlaps()
        gal = fake_proc()
        aa = start_monitor('aa.owner', 'aa.log', gal.pid, True); mons.append(aa)
        must(watch(T_AA_UP, only_aa), 'handover: AA renderer alone within %d s of the phone connecting' % T_AA_UP)
        watch(12)
        must(only_aa(), 'handover: the CarPlay monitor leaves its renderer stopped while AA has the cluster')
        must(len(procs('maneuver_render')) == 1, 'handover: one maneuver_render throughout')
        end(gal)
        must(watch(T_CP_BACK, only_cp), 'handover: CarPlay renderer alone within %d s of the phone leaving' % T_CP_BACK)
        must(not (T / 'aa.active').exists(), 'handover: owner file removed')
        exclusive('handover', o)

    if want('startrace'):
        # AA arrives inside CarPlay's fork->exec window (the child is still a shell / the slot program)
        for off in (5.5, 7.0, 8.5):
            need(wait(only_cp, T_RECOVER), 'CarPlay alone before startrace %.1f' % off)
            o = overlaps()
            end(cp); cp = start_monitor('cp.owner', 'cp.log', dio.pid, False, {'CP_SPAWN_DELAY': '3'}); mons.append(cp)
            kill_all('altscreen_render')
            time.sleep(off)
            gal = fake_proc()
            aa = start_monitor('aa.owner', 'aa_r.log', gal.pid, True); mons.append(aa)
            must(watch(T_RECOVER, only_aa), 'startrace %.1f: AA renderer alone within %d s' % (off, T_RECOVER))
            watch(6)
            end(gal)
            must(watch(T_CP_BACK + 5, only_cp), 'startrace %.1f: CarPlay back' % off)
            exclusive('startrace %.1f' % off, o)
        end(cp); cp = start_monitor('cp.owner', 'cp.log', dio.pid, False); mons.append(cp)

    if want('twostarts'):
        # both monitors want to start a cluster renderer at the same instant (what the old
        # directory lock could not survive after a crash); nobody holds anything beforehand
        for i in range(8):
            need(wait(only_cp, T_RECOVER), 'CarPlay alone before twostarts %d' % i)
            o = overlaps()
            gal = fake_proc()
            kill_all('altscreen_render')
            time.sleep(random.uniform(0.0, 8.0))                 # anywhere in CarPlay's restart cycle
            aa = start_monitor('aa.owner', 'aa_t.log', gal.pid, True); mons.append(aa)
            ok_up = watch(T_RECOVER, only_aa)
            end(gal)
            ok_back = watch(T_CP_BACK + 5, only_cp)
            if not (ok_up and ok_back and overlaps() == o):
                must(False, 'twostarts %d: AA up=%s, CarPlay back=%s, overlaps=%d' % (i, ok_up, ok_back, overlaps() - o)); break
        else:
            must(True, 'twostarts: 8 simultaneous starts - AA up, CarPlay back, never together')

    if want('swap'):
        # quick Android reconnect: the old generation ends while the new one starts
        need(wait(only_cp, T_RECOVER), 'CarPlay alone before swap')
        o = overlaps()
        g1 = fake_proc()
        m1 = start_monitor('aa.owner', 'aa_s1.log', g1.pid, True); mons.append(m1)
        need(watch(T_AA_UP, only_aa), 'first Android generation up')
        g2 = fake_proc()
        m2 = start_monitor('aa.owner', 'aa_s2.log', g2.pid, True); mons.append(m2)
        time.sleep(0.5); end(g1)
        must(watch(T_RECOVER, lambda: only_aa() and (T / 'aa.active').read_text().strip() == str(g2.pid)),
             'swap: after a quick reconnect the AA renderer is back alone within %d s, owned by the new generation' % T_RECOVER)
        watch(10)
        must(only_aa(), 'swap: and it stays (the old monitor does not stop it later)')
        end(g2)
        must(watch(T_CP_BACK, only_cp), 'swap: CarPlay back after the second generation leaves')
        exclusive('swap', o)

    if want('pidin_down'):
        # pidin cannot answer for the whole handover: exclusivity must not depend on it
        need(wait(only_cp, T_RECOVER), 'CarPlay alone before pidin_down')
        o = overlaps()
        (T / 'pidin.down').write_text('')
        gal = fake_proc()
        aa = start_monitor('aa.owner', 'aa_p.log', gal.pid, True); mons.append(aa)
        watch(20)
        must(not (CP() and AA()), 'pidin_down: no second renderer while pidin is silent')
        (T / 'pidin.down').unlink()
        must(watch(T_RECOVER, only_aa), 'pidin_down: once pidin answers, AA gets the cluster within %d s' % T_RECOVER)
        end(gal)
        must(watch(T_CP_BACK, only_cp), 'pidin_down: CarPlay back')
        exclusive('pidin_down', o)

    if want('pidin_flicker'):
        import threading
        need(wait(only_cp, T_RECOVER), 'CarPlay alone before pidin_flicker')
        o = overlaps()
        stop = threading.Event()
        def flicker():
            while not stop.is_set():
                (T / 'pidin.down').write_text(''); stop.wait(0.9)
                try: (T / 'pidin.down').unlink()
                except Exception: pass
                stop.wait(0.6)
        th = threading.Thread(target=flicker, daemon=True); th.start()
        gal = fake_proc()
        aa = start_monitor('aa.owner', 'aa_f.log', gal.pid, True); mons.append(aa)
        up = watch(T_RECOVER + 20, only_aa)
        stop.set(); th.join()
        try: (T / 'pidin.down').unlink()
        except Exception: pass
        must(up, 'pidin_flicker: AA renderer still gets the cluster')
        end(gal)
        must(watch(T_CP_BACK, only_cp), 'pidin_flicker: CarPlay back')
        exclusive('pidin_flicker', o)

    if want('deaf'):
        # the CarPlay renderer ignores SIGTERM: AA may start only after it is really gone
        need(wait(only_cp, T_RECOVER), 'CarPlay alone before deaf')
        o = overlaps()
        (T / 'ignore_term.altscreen_render').write_text('')
        kill_all('altscreen_render')
        need(wait(only_cp, T_RECOVER), 'a TERM-ignoring CarPlay renderer is running')
        gal = fake_proc()
        aa = start_monitor('aa.owner', 'aa_d.log', gal.pid, True); mons.append(aa)
        must(watch(T_RECOVER, only_aa), 'deaf: AA up after the TERM-ignoring CarPlay renderer was killed')
        (T / 'ignore_term.altscreen_render').unlink()
        end(gal)
        must(watch(T_CP_BACK, only_cp), 'deaf: CarPlay back')
        exclusive('deaf', o)

    if want('orphan'):
        # an AA renderer left behind with no registry and no owner file
        need(wait(only_cp, T_RECOVER), 'CarPlay alone before orphan')
        o = overlaps()
        gal = fake_proc()
        aa = start_monitor('aa.owner', 'aa_o.log', gal.pid, True); mons.append(aa)
        need(watch(T_AA_UP, only_aa), 'AA renderer up before orphaning it')
        aa.kill(); aa.wait(); gal.kill(); gal.wait()
        for f in ('aa.pid', 'aa.active'):
            try: (T / f).unlink()
            except Exception: pass
        (T / 'pidin.down').write_text('')
        watch(15)
        must(only_aa(), 'orphan: with pidin silent the orphan stays and CarPlay does NOT start next to it')
        (T / 'pidin.down').unlink()
        must(watch(T_RECOVER, only_cp), 'orphan: once pidin answers the orphan is stopped and CarPlay is back within %d s' % T_RECOVER)
        exclusive('orphan', o)

    if want('crash'):
        # the renderer that has the cluster dies: the same side brings it back
        need(wait(only_cp, T_RECOVER), 'CarPlay alone before crash')
        o = overlaps()
        kill_all('altscreen_render')
        must(watch(T_RECOVER, only_cp), 'crash: CarPlay renderer restarted after SIGKILL')
        gal = fake_proc()
        aa = start_monitor('aa.owner', 'aa_c.log', gal.pid, True); mons.append(aa)
        need(watch(T_AA_UP, only_aa), 'AA up before crash')
        kill_all('altscreen_render_aa')
        must(watch(T_RECOVER, only_aa), 'crash: AA renderer restarted after SIGKILL (CarPlay did not take over)')
        end(gal)
        must(watch(T_CP_BACK, only_cp), 'crash: CarPlay back')
        exclusive('crash', o)

    if want('mmi') :
        # 2.5.1: the ordinary MMI setting switches the AA map at once, both ways, in one session
        need(wait(only_cp, T_RECOVER), 'CarPlay alone before mmi')
        o = overlaps()
        SETF.write_text('spatial=1\naltscreen=1\nrgi=1\n')
        gal = fake_proc()
        aa = start_monitor('aa.owner', 'aa_i.log', gal.pid, True); mons.append(aa)
        need(watch(T_AA_UP, only_aa), 'AA up with altscreen=1')
        SETF.write_text('spatial=1\naltscreen=0\nrgi=1\n')
        must(watch(15, lambda: not AA() and not (T / 'aa.active').exists()), 'mmi: altscreen=0 -> AA renderer stopped and the cluster given back within 15 s')
        must(watch(T_CP_BACK, only_cp), 'mmi: the CarPlay renderer returns meanwhile')
        SETF.write_text('spatial=1\naltscreen=1\nrgi=1\n')
        must(watch(T_RECOVER, only_aa), 'mmi: altscreen=1 -> AA renderer back without reconnecting the phone')
        (T / 'root' / 'aa_map.off').write_text('')
        must(watch(T_RECOVER, only_aa), 'mmi: the retired aa_map.off marker is ignored (AA stays up)')
        (T / 'root' / 'aa_map.off').unlink()
        end(gal)
        must(watch(T_CP_BACK, only_cp), 'mmi: CarPlay back after the phone leaves')
        SETF.unlink()
        exclusive('mmi', o)

    if want('safe'):
        # 2.5.1: an AA renderer that dies right after start is tried 3 times, then left alone
        need(wait(only_cp, T_RECOVER), 'CarPlay alone before safe')
        o = overlaps()
        (T / 'die.altscreen_render_aa').write_text('')
        n0 = EV.read_text().count('START altscreen_render_aa ')
        gal = fake_proc()
        aa = start_monitor('aa.owner', 'aa_x.log', gal.pid, True); mons.append(aa)
        must(wait(lambda: (T / 'safe').exists(), 90), 'safe: safe mode entered (marker written)')
        n1 = EV.read_text().count('START altscreen_render_aa ') - n0
        must(n1 == 3, 'safe: exactly 3 start attempts (%d)' % n1)
        must(watch(T_CP_BACK, only_cp) and not (T / 'aa.active').exists(), 'safe: cluster given back, CarPlay renderer alone')
        watch(20)
        must(EV.read_text().count('START altscreen_render_aa ') - n0 == 3, 'safe: no further attempts in this phone session')
        (T / 'die.altscreen_render_aa').unlink()
        end(gal)
        gal = fake_proc()
        aa = start_monitor('aa.owner', 'aa_y.log', gal.pid, True); mons.append(aa)
        must(watch(T_AA_UP, only_aa) and not (T / 'safe').exists(), 'safe: a new phone session tries again and works')
        end(gal)
        must(watch(T_CP_BACK, only_cp), 'safe: CarPlay back')
        exclusive('safe', o)

    if want('noslot') and not MUTANT:
        # no slot program -> no cluster renderer at all (fail closed); arrows still work
        need(wait(only_cp, T_RECOVER), 'CarPlay alone before noslot')
        os.rename(H / 'mibflow_slot', H / 'mibflow_slot.away')
        kill_all('altscreen_render')
        watch(15)
        must(not CP() and not AA() and len(procs('maneuver_render')) == 1, 'noslot: without mibflow_slot no cluster renderer is started; maneuver_render stays')
        os.rename(H / 'mibflow_slot.away', H / 'mibflow_slot')
        must(watch(T_RECOVER, only_cp), 'noslot: with the program back the CarPlay renderer returns')

    must(overlaps() == 0, 'whole run: no overlap of the two cluster renderers (%d sample hits, %d start events)' % (seen_overlap, EV.read_text().count('OVERLAP')))
except SetupFailed:
    ok = False
finally:
    if os.environ.get('MONAA_DEBUG'):
        dump_logs()
    for m in mons:
        try: m.kill(); m.wait()
        except Exception: pass
    for n in ('altscreen_render', 'altscreen_render_aa', 'maneuver_render'):
        kill_all(n)
    for f in fakes:
        try: f.kill(); f.wait()
        except Exception: pass
    shutil.rmtree(T, ignore_errors=True)

print('ALL PASS' if ok else 'SOME FAILED')
if MUTANT:
    print('MUTANT RESULT: ' + ('NOT DETECTED - the tests are blind' if ok else 'detected (expected)'))
sys.exit(0 if ok else 1)
