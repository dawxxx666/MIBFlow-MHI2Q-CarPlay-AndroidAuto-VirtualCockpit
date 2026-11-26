#!/usr/bin/env python3
"""2.6.3: after a Quick Menu close the arrows plane (98) stays transparent until the renderer reports
a frame NEWER than the menu-off packet (real ClusterLayerController writing to a fake display manager):
normal close, renderer late > 600 ms, frame arriving during the close, stale frame, session stop.
Needs javac+java, the shipped carplay_hook.jar AND the stock HMI jar, which is Audi's and is NOT in
any MIBFlow package: set MIBFLOW_STOCK_JAR=/path/to/lsd.jar (LuKa's repo: java_stock/US_MU1316_lsd.jar)
and MIBFLOW_OSGI_JARS=a.jar:b.jar (LuKa's repo: toolchain/java/org.osgi.*.jar; in SOURCE: tree/toolchain/java).
Without them this test SKIPs (exit 0, reported by run_all_tests.py)."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
here = Path(__file__).resolve().parent
jar = next(iter(sorted(here.parent.parent.rglob('carplay_hook.jar'))), None)
stock = os.environ.get('MIBFLOW_STOCK_JAR') or '/home/claude/lk_new/java_stock/US_MU1316_lsd.jar'
osgi = os.environ.get('MIBFLOW_OSGI_JARS')
if not osgi:
    for base in [*(a / 'tree/toolchain/java' for a in [here, *here.parents][:5]), Path('/home/claude/lk_new/toolchain/java')]:
        js = sorted(base.glob('org.osgi.*.jar')) if base.is_dir() else []
        if js: osgi = ':'.join(map(str, js)); break
if not (shutil.which('javac') and shutil.which('java')) or jar is None or not os.path.exists(stock) or not osgi:
    print('SKIP test_menu_hold (needs javac/java, carplay_hook.jar, MIBFLOW_STOCK_JAR and MIBFLOW_OSGI_JARS)'); sys.exit(0)
d = tempfile.mkdtemp()
try:
    cp = ':'.join([str(jar), stock, osgi])
    r = subprocess.run(['javac', '-nowarn', '-cp', cp, '-d', d, str(here / 'java/HoldT.java')], capture_output=True, text=True)
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)
    r = subprocess.run(['java', '-cp', d + ':' + cp, 'com.mibflow.HoldT'], capture_output=True, text=True, timeout=120)
    out = [l for l in r.stdout.splitlines() if l.startswith(('PASS', 'FAIL'))]
    print('\n'.join(out)); sys.exit(1 if r.returncode or len(out) != 12 else 0)
finally:
    shutil.rmtree(d, ignore_errors=True)
