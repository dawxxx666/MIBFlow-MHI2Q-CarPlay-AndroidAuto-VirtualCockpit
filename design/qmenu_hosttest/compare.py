#!/usr/bin/env python3
"""Compare test_menu's dump.rgba (premultiplied, from mibflow_menu.c) with qmenu_bake.render()."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import qmenu_bake as qb
raw = open("dump.rgba", "rb").read(); n = 210 * 153 * 4
frames = [raw[i * n:(i + 1) * n] for i in range(len(raw) // n)]
cases = [(0, 'framed', 0, [0, 0, 1, 1, 0], 3), (1, 'floating', 2, [1, 1, 0, 1, 0], 3), (2, 'floating', 1, [0, 2, 1, 1, 0], 3),
         (3, 'framed', 0, [0, 0, 1, 1, 1], 5), (4, 'floating', 3, [0, 0, 1, 2, 0], 5), (5, 'floating', 4, [1, 1, 0, 0, 1], 5),
         (6, 'framed', 0, [0, 0, 0, 1, 0], 3)]
worst = 0
for idx, v, sel, vals, nr in cases:
    px = qb.render(v, 'pl', sel, vals, n=nr).load(); d = frames[idx]; m = 0
    for y in range(153):
        for x in range(210):
            r, g, b, a = px[x, y]; pm = (r * a // 255, g * a // 255, b * a // 255, a); o = (y * 210 + x) * 4
            m = max(m, max(abs(pm[k] - d[o + k]) for k in range(4)))
    worst = max(worst, m)
print("menu pixels vs design: max diff %d/255 over %d frames" % (worst, len(cases)))
sys.exit(0 if worst <= 4 and len(frames) == len(cases) else 1)
