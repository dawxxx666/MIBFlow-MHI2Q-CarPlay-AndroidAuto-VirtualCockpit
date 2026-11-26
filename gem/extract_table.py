"""Jednorazowo (2.2.0 etap 2): z menu wydanego 2.1.9 tworzy gem_menu_table.py."""
import re, sys, pprint
from pathlib import Path
M = Path(sys.argv[1])   # .../mod/menu/carplay_menu
pl = (M / "scripts/carplay/mibflow-menu-pl.txt").read_text().split("\n")
en = (M / "scripts/carplay/mibflow-menu-en.txt").read_text().split("\n")
assert len(pl) == len(en)
G = M / "scripts/carplay"
WR = re.compile(r'^#!/bin/sh\nexec /bin/sh "\$\{0%/\*\}/run\.sh" (\S+)\n$')
VER = pl[1][2:]
screens = []; i = 3
while i < len(pl) - 1:
    blank_before = False
    if pl[i] == "":
        blank_before = True; i += 1
    assert pl[i].startswith("screen "), (i, pl[i])
    scr = {"pl": pl[i][7:], "en": en[i][7:], "blank_before": blank_before, "blank_after": False, "items": []}
    i += 1
    if pl[i] == "":
        scr["blank_after"] = True; i += 1
    while i < len(pl) - 1 and pl[i] in ("script", "keyValue"):
        lp = re.match(r'    label "(.*)"$', pl[i + 2]).group(1); le = re.match(r'    label "(.*)"$', en[i + 2]).group(1)
        lp = lp.replace(VER, "@VERSION@"); le = le.replace(VER, "@VERSION@")
        if pl[i] == "keyValue":
            scr["items"].append({"type": "kv", "pl": lp, "en": le}); i += 4
        else:
            s = re.search(r'scripts/carplay/([^"]+)"', pl[i + 1]).group(1)
            assert s == re.search(r'scripts/carplay/([^"]+)"', en[i + 1]).group(1)
            it = {"type": "script", "script": s, "pl": lp, "en": le}
            m = WR.match((G / s).read_text())
            if m:
                it["action"] = m.group(1)
            scr["items"].append(it); i += 3
    screens.append(scr)
out = ['"""MENU GEM MIBFlow - JEDYNE miejsce, gdzie zmienia sie menu (2.2.0 etap 2).',
       'Ekran: pl/en = nazwa; items: kv (naglowek) albo script (skrypt, etykiety pl/en,',
       'opcjonalnie action = skrypt powstaje jako "exec run.sh <action>").',
       '@VERSION@ w etykiecie = nazwa wydania z release.py. Tylko znaki ASCII (GEM)."""', "", "MENU = ["]
for s in screens:
    out.append("    {'pl': %r, 'en': %r, 'blank_before': %r, 'blank_after': %r, 'items': [" % (s["pl"], s["en"], s["blank_before"], s["blank_after"]))
    for it in s["items"]:
        out.append("        %r," % it)
    out.append("    ]},")
out.append("]")
Path(sys.argv[2]).write_text("\n".join(out) + "\n")
print(len(screens), "screens,", sum(len(s["items"]) for s in screens), "items")
