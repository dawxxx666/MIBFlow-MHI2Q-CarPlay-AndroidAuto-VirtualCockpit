#!/usr/bin/env python3
"""1.0.1 (audit F-beta3-02): MIBSI gate - an active MIBSI (library loaded) is always refused,
leftovers (library file present, not loaded) install, unknown state = refused once."""
import os, subprocess, sys, tempfile
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH = "/usr/bin/dash" if os.path.exists("/usr/bin/dash") else "/bin/sh"
src = open(os.path.join(K, "payload/install_custom.sh")).read()
funcs = src[src.index('MIBSI_LIBS='):src.index('# 1.0.1: say in plain words why')]
bad = []
def run(t, lib, pidin, runs):
    f = funcs.replace('/mnt/app/eso/lib/', t + '/lib/').replace('/tmp/mibflow_', t + '/tmp_mibflow_')
    os.makedirs(t + '/lib', exist_ok=True); os.makedirs(t + '/bin', exist_ok=True)
    if lib: open(t + '/lib/libmhi2qcarplaycluster.so', 'w').write('x')
    if pidin is not None:
        open(t + '/bin/pidin', 'w').write('#!/bin/sh\n[ "$1" = mem ] && printf "%s\\n" "' + pidin + '"\n')
        os.chmod(t + '/bin/pidin', 0o755)
    open(t + '/g.sh', 'w').write(f + '\nmibsi_gate\n')
    env = dict(os.environ, PATH=t + '/bin:/usr/bin:/bin')
    return [subprocess.run([SH, t + '/g.sh'], env=env, capture_output=True, text=True).returncode for _ in range(runs)]
def case(name, lib, pidin, want):
    with tempfile.TemporaryDirectory() as t:
        got = run(t, lib, pidin, len(want))
        ok = got == want
        print(('PASS ' if ok else 'FAIL ') + name + ' ' + str(got))
        if not ok: bad.append(name)
case("no MIBSI files -> install", False, "", [0])
case("MIBSI loaded -> refused, also on the second run", True, "  libmhi2qcarplaycluster.so @ 78000000", [1, 1])
case("MIBSI files but not loaded (leftovers) -> install", True, "  libc.so.3 @ 1000", [0])
case("no pidin -> refused once, second run installs", True, None, [1, 0])
print("mibsi_gate: " + ("OK" if not bad else "FAIL %d" % len(bad)))
sys.exit(1 if bad else 0)
