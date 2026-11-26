#!/usr/bin/env python3
"""MIBFlow shipped test runner: runs every tests/mibflow/test_*.py of THIS package.
Run on a computer (python3), never on the MMI.  --self-check only verifies the runner itself."""
from pathlib import Path
import subprocess, sys
here = Path(__file__).resolve().parent
files = [p for p in sorted(here.glob('test_*.py'))]
if '--self-check' in sys.argv:
    print('runner OK: %d test files' % len(files)); raise SystemExit(0 if files else 1)
failed = []
n_pass = n_fail = 0
sk = []
for p in files:
    print('===', p.name, '===', flush=True)
    r = subprocess.run([sys.executable, '-I', '-B', str(p)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)   # each test finds the shipped files itself
    sys.stdout.write(r.stdout)
    n_pass += r.stdout.count('PASS'); n_fail += r.stdout.count('FAIL')
    if 'SKIP' in r.stdout: sk.append(p.name)
    if r.returncode: failed.append(p.name)
if failed:
    print('FAIL:', ', '.join(failed), '(lines PASS=%d FAIL=%d; SKIPPED: %s)' % (n_pass, n_fail, ', '.join(sk) or 'none')); raise SystemExit(1)
print('PASS ALL %d SHIPPED MIBFlow TESTS (lines PASS=%d FAIL=%d; test files that SKIPPED part of their checks: %s)' % (len(files), n_pass, n_fail, ', '.join(sk) or 'none'))
