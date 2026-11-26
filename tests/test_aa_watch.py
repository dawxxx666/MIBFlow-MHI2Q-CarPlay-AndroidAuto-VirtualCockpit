#!/usr/bin/env python3
"""2.6.0: AaRendererWatch judges the renderer heartbeat by its seq counter on the monotonic clock
(old mtime must not matter, a frozen seq = dead, old renderer without seq falls back to mtime).
Needs javac+java and the shipped carplay_hook.jar; skips (exit 0, SKIP) without them."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
here = Path(__file__).resolve().parent
jar = next((p for p in [here.parent.parent / 'carplay/carplay_hook.jar', here.parent.parent / 'carplay_hook.jar'] if p.exists()), None)
if jar is None:
    c = list(here.parent.parent.rglob('carplay_hook.jar'))
    jar = c[0] if c else None
if not (shutil.which('javac') and shutil.which('java')) or jar is None:
    print('SKIP test_aa_watch (javac/java/jar missing)'); sys.exit(0)
d = tempfile.mkdtemp()
try:
    r = subprocess.run(['javac', '-nowarn', '-cp', str(jar), '-d', d, str(here / 'java/WatchT.java')], capture_output=True, text=True)
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)
    r = subprocess.run(['java', '-cp', d + ':' + str(jar), 'com.luka.carplay.core.WatchT'], capture_output=True, text=True)
    out = [l for l in r.stdout.splitlines() if l.startswith(('PASS', 'FAIL'))]
    print('\n'.join(out)); sys.exit(r.returncode)
finally:
    shutil.rmtree(d, ignore_errors=True)
