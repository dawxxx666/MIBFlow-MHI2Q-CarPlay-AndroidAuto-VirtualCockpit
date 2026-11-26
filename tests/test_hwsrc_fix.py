#!/usr/bin/env python3
"""2.6.0: hw_close/hw_suspend must not read a->src (NULL after the tee closed)."""
import re,sys
import os
from pathlib import Path
here=Path(__file__).resolve().parent
cands=[sys.argv[1]] if len(sys.argv)>1 else [str(a/rel/'aa_port/altscreen_render/main.c') for a in [here,*here.parents][:5] for rel in ('.','tree')]+['/home/claude/lk_new/aa_port/altscreen_render/main.c']
if os.environ.get('MIBFLOW_REQUIRE_SOURCE'): sys.argv=sys.argv  # SKIP becomes FAIL below
p=next((c for c in cands if os.path.exists(c)),None)
if p is None:
    print('SKIP test_hwsrc_fix (no source tree in this package)'); sys.exit(1 if os.environ.get('MIBFLOW_REQUIRE_SOURCE') else 0)
s=open(p).read()
bad=0
for fn in ('hw_close','hw_suspend'):
    m=re.search(r'\nstatic void '+fn+r'\(struct app \*a\)\n\{.*?\n\}\n',s,re.S)
    if not m: print('FAIL no',fn); bad+=1; continue
    b=m.group(0)
    if 'a->src' in b: print('FAIL',fn,'uses a->src'); bad+=1
    else: print('PASS',fn,'uses hw_src only')
if 'a.hw_src = a.hw ? s : NULL' not in s: print('FAIL hw_src not set at create'); bad+=1
else: print('PASS hw_src set at create')
hw=open(os.path.join(os.path.dirname(p),'hw_decode.c')).read()
if 'd->cond_clock' in hw and 'static clockid_t g_cond_clock' not in hw and hw.count('clock_gettime(d->cond_clock')==2: print('PASS decoder cond clock is per decoder')
else: print('FAIL decoder cond clock not per decoder'); bad+=1
sys.exit(1 if bad else 0)
