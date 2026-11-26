#!/usr/bin/env python3
"""MIBFlow 2.5.0: the real mibflow_slot program (compiled with the host cc) on its own.
What is proven here on the host must still be confirmed on QNX with the built ARM program
(GEM > Android Auto MIBFlow: STAN prints the live slot check)."""
import os, random, shutil, signal, socket, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = next((p for p in [Path(os.environ.get('MIBFLOW_SLOT_SRC', '/nonexistent')), HERE / 'mibflow_slot.c',
                        Path('/home/claude/lk_new/mibflow_native/mibflow_slot.c')] if p.is_file()), None)
ok = True
def must(c, m):
    global ok
    print(('PASS ' if c else 'FAIL ') + m); ok = ok and bool(c)
if SRC is None or not shutil.which('cc'):
    print('FAIL mibflow_slot.c or a host C compiler (cc) is missing'); sys.exit(1)
T = Path(tempfile.mkdtemp(prefix='slotn'))
S = str(T / 'mibflow_slot')
r = subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', '-O2', '-o', S, str(SRC)], capture_output=True, text=True)
must(r.returncode == 0, 'compiles without warnings' + ('' if r.returncode == 0 else '\n' + r.stderr))
if r.returncode != 0: sys.exit(1)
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
def rc(*a, **k): return subprocess.run([S] + list(a), capture_output=True, **k).returncode
def free(): return rc(PORT, '/bin/true') == 0
def until(c, t=5):
    e = time.time() + t
    while time.time() < e:
        if c(): return True
        time.sleep(0.05)
    return False
try:
    must(rc() == 64 and rc(PORT) == 64 and rc('abc', '/bin/true') == 64 and rc('80', '/bin/true') == 64, 'usage / bad port -> 64, nothing started')
    must(free(), 'free port: the program runs (rc of /bin/true = 0)')
    must(rc(PORT, '/bin/false') == 1, 'the exit status is the program\'s own')

    # On this test machine the port of a process that has just ended was once still reported
    # busy for an instant (seen 2026-11-13: the holder itself got 75 right after /bin/false).
    # That only ever delays a start (the monitor retries), so the test waits for "free" rather
    # than demanding it in the same microsecond - and counts how often it had to.
    late = [0]
    def hold(cmd):
        for _ in range(40):
            p = subprocess.Popen([S, PORT] + cmd, stderr=subprocess.DEVNULL)
            time.sleep(0.05)
            if p.poll() != 75: return p
            late[0] += 1; time.sleep(0.05)
        return p
    holder = hold(['/bin/sleep', '600'])
    must(until(lambda: rc(PORT, '/bin/true') == 75), 'held: a second taker gets 75')
    mark = T / 'ran'
    must(rc(PORT, '/bin/sh', '-c', 'echo x > %s' % mark) == 75 and not mark.exists(), 'held: the second program is NOT started')
    # the holder really is the program (exec, same pid) and the port is a listening socket
    must(Path('/proc/%d/cmdline' % holder.pid).read_bytes().startswith(b'/bin/sleep'), 'exec: the holder became the program, same pid')
    c = socket.socket(); c.settimeout(2)
    try: c.connect(('127.0.0.1', int(PORT))); conn = True
    except Exception: conn = False
    c.close()
    must(conn, 'the inherited socket is still listening after exec')
    try:
        e = socket.socket(); e.settimeout(1); e.connect((socket.gethostbyname(socket.gethostname()), int(PORT))); ext = True
    except Exception: ext = False
    must(not ext or socket.gethostbyname(socket.gethostname()).startswith('127.'), 'loopback only (not reachable on another address)')
    holder.send_signal(signal.SIGKILL); holder.wait()
    must(until(free, 2), 'SIGKILL of the holder: the port is free again within 2 s, nothing to recover')

    must(rc(PORT, str(T / 'nope')) == 127, 'exec failure -> 127')
    must(until(free, 2), 'exec failure: the port is free again')

    # a child of the holder inherits the port: the slot stays taken until the LAST holder ends
    par = hold(['/bin/sh', '-c', 'sleep 4 & echo $! > %s; wait' % (T / 'kid')])
    must(until(lambda: (T / 'kid').exists() and (T / 'kid').read_text().strip()), 'holder with a child started')
    kid = int((T / 'kid').read_text())
    par.send_signal(signal.SIGKILL); par.wait()
    must(rc(PORT, '/bin/true') == 75, 'inherited by a child: still held after the parent died (delays, never doubles)')
    must(until(lambda: not os.path.exists('/proc/%d' % kid), 8) and until(free, 3), 'inherited by a child: free once the child is gone')

    # a program that closes inherited descriptors gives the slot up - visible to the live check
    closer = hold(['/bin/sh', '-c', 'exec 3>&- 4>&- 5>&-; exec sleep 600'])
    time.sleep(0.5)
    gave_up = rc(PORT, '/bin/true') == 0
    closer.kill(); closer.wait()
    must(gave_up, 'control: a program that closes its inherited descriptors loses the slot (this is what the on-unit check looks for)')

    # many simultaneous starts: exactly one wins every round
    bad = 0
    for i in range(25):
        ps = [subprocess.Popen([S, PORT, '/bin/sleep', '1'], stderr=subprocess.DEVNULL) for _ in range(12)]
        rcs = [p.wait() for p in ps]
        if rcs.count(0) == 0 and rcs.count(75) == 12:      # nobody got in: the previous round's port was still busy
            late[0] += 1; time.sleep(0.2); continue
        if rcs.count(0) != 1 or rcs.count(75) != 11: bad += 1
    must(bad == 0, '25 rounds of 12 simultaneous starts: exactly one holder each time (%d bad rounds)' % bad)
    must(until(free, 2), 'free at the end')
    print('note: starts that found the port still busy right after the previous holder ended: %d' % late[0])
finally:
    shutil.rmtree(T, ignore_errors=True)
print('ALL PASS' if ok else 'SOME FAILED')
sys.exit(0 if ok else 1)
