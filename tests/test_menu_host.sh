#!/bin/sh
# 2.7.2: the RED Quick Menu compose() (row ids, 5-row AA / 6-row CarPlay lists) against the bake reference.
set -e
# Runs from the SOURCE package (tests/, tree/, design/) or from the author's tree; override with
# MIBFLOW_TREE (the tree with maneuver_render/) and MIBFLOW_QMENU (folder with qmenu_bake.py).
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
D=$(cd "$(dirname "$0")" && pwd)
H=$D/menu_host
if [ -n "${MIBFLOW_TREE:-}" ]; then TR=$MIBFLOW_TREE; elif [ -d "$D/../tree/maneuver_render" ]; then TR=$(cd "$D/../tree" && pwd); else TR=/home/claude/lk_new; fi
if [ -n "${MIBFLOW_QMENU:-}" ]; then QB=$MIBFLOW_QMENU; elif [ -f "$D/../design/qmenu_bake.py" ]; then QB=$(cd "$D/../design" && pwd); else QB=/home/claude/m2/qmenu; fi
L=$TR/maneuver_render
export MIBFLOW_FONTS="$L/resources/fonts/" QB
gcc -std=gnu99 -w -fpermissive -DPLATFORM_QNX -I"$H" -I"$L" -I"$TR" -o "$T/mt" "$H/menu_host_test.c" \
    -no-pie -Wl,--unresolved-symbols=ignore-all -lm   # -no-pie: GCC 14 PIE + ignored symbols = unexpected PLT reloc
( cd "$T" && ./mt >/dev/null && python3 - <<'PY'
import os, sys; sys.path.insert(0, os.environ['QB'])
import qmenu_bake as q, numpy as np
def ref(v, sel, vals, ids):
    im = np.array(q.render(v, 'pl', sel, vals, ids=ids)).astype(np.int32); a = im[..., 3:4]; im[..., :3] = im[..., :3] * a // 255; return im
w = 0
for sel in range(8):
    c = np.fromfile('c_cp_%d.rgba' % sel, dtype=np.uint8).reshape(153, 210, 4).astype(np.int32)
    w = max(w, np.abs(c - ref('framed', sel, [0, 0, 1, 1, 1, 0, 1, 1, 2, 1], [0, 1, 2, 3, 4, 5, 8, 9])).max())
for sel in range(5):
    c = np.fromfile('c_aa_%d.rgba' % sel, dtype=np.uint8).reshape(153, 210, 4).astype(np.int32)
    w = max(w, np.abs(c - ref('floating', sel, [0, 0, 1, 1, 1, 1, 2, 0, 1, 0], [0, 1, 5, 6, 7])).max())
for sel in range(7):
    c = np.fromfile('c_cp7_%d.rgba' % sel, dtype=np.uint8).reshape(153, 210, 4).astype(np.int32)
    w = max(w, np.abs(c - ref('framed', sel, [0, 0, 1, 1, 1, 0, 1, 1, 2, 1], [0, 1, 2, 3, 4, 5, 8])).max())
for sel in range(4):
    c = np.fromfile('c_aa4_%d.rgba' % sel, dtype=np.uint8).reshape(153, 210, 4).astype(np.int32)
    w = max(w, np.abs(c - ref('floating', sel, [0, 0, 1, 1, 1, 1, 2, 0, 1, 0], [0, 1, 5, 7])).max())
for sel in range(5):
    c = np.fromfile('c_aan_%d.rgba' % sel, dtype=np.uint8).reshape(153, 210, 4).astype(np.int32)
    im = np.array(q.render('floating' if sel % 2 == 0 else 'framed', 'pl', sel, [0, 0, 1, 1, 1, 0, 4, 1, 1, 0], ids=[0, 1, 5, 6, 7], notice=1)).astype(np.int32)
    a = im[..., 3:4]; im[..., :3] = im[..., :3] * a // 255
    w = max(w, np.abs(c - im).max())
assert w <= 3, w
print('PASS menu host: 7/8-row CarPlay + 4/5-row AA lists + AA zoom notice match the reference (max diff %d)' % w)
PY
)
