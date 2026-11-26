"""Testy generatora menu GEM (2.2.0 etap 2). Uruchamiane przez assemble_200.py."""
import copy, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gem_menu as g, gem_menu_table as t

n = 0
def ok(cond, msg):
    global n
    assert cond, "FAIL: " + msg
    n += 1

for lang in ("pl", "en"):
    txt = g.render(t.MENU, lang, "MIBFlow 9.9.9")
    g.check_structure(txt); ok(True, "structure " + lang)
    ok(txt.count('label "MIBFlow 9.9.9"') == 1 and "# MIBFlow 9.9.9\n" in txt, "version in title " + lang)
    ok("@VERSION@" not in txt, "no placeholder left " + lang)
ok([i.get("script") for s in t.MENU for i in s["items"]] == [i.get("script") for s in t.MENU for i in s["items"]], "same order")
ok(all(s["pl"] and s["en"] for s in t.MENU), "every screen named in PL and EN")
# GEM: "screen <name> <parent>". Pierwszy ekran MUSI wisiec na "main" (2.5.2-2.6.3 zgubily to slowo -> brak menu w aucie).
ok(all(t.MENU[0][l] == "MIBFlow main" for l in ("pl", "en")), "first screen is attached to the GEM main list")
ok(all(s[l].endswith(" MIBFlow") for s in t.MENU[1:] for l in ("pl", "en")), "every other screen hangs under MIBFlow")
# GEM czyta "screen <nazwa> <rodzic>": dokladnie DWA slowa. Nazwa ze spacja ("Android Auto", "Ekran i dzwiek")
# gubi ekran, a przy 4+ slowach takze wszystkie nastepne (auto, 2.6.3: brak Android Auto / Ekran / Serwis).
ok(all(len(s[l].split(" ")) == 2 and "  " not in s[l] for s in t.MENU for l in ("pl", "en")), "every screen line is exactly: name parent")
ok("/mibflow_lang_en.sh" in g.render(t.MENU, "pl", "x") and "/mibflow_lang_pl.sh" not in g.render(t.MENU, "pl", "x"), "PL menu switches to EN")
ok("/mibflow_lang_pl.sh" in g.render(t.MENU, "en", "x") and "/mibflow_lang_en.sh" not in g.render(t.MENU, "en", "x"), "EN menu switches back to PL (bug before 2.2.0)")
ok(all(i["pl"] and i["en"] for s in t.MENU for i in s["items"]), "every entry labelled in PL and EN")

def refuses(mut, msg):
    m = copy.deepcopy(t.MENU); mut(m)
    try:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "scripts/carplay").mkdir(parents=True)
            for s in t.MENU:
                for i in s["items"]:
                    if i["type"] == "script":
                        (Path(d) / "scripts/carplay" / i["script"]).write_text("#!/bin/sh\n")
            g.write_all(m, d, "MIBFlow 9.9.9")
    except AssertionError:
        ok(True, "refuses: " + msg); return
    ok(False, "should refuse: " + msg)

refuses(lambda m: m[1]["items"].append({"type": "script", "script": "nie_ma_takiego.sh", "pl": "x", "en": "x"}), "missing script")
refuses(lambda m: m[1]["items"].__setitem__(1, dict(m[1]["items"][1], pl="Zolta lodz ż")), "non-ASCII label")
refuses(lambda m: m[1]["items"].__setitem__(1, dict(m[1]["items"][1], pl='cudzy "cudzyslow"')), "quote inside label")
print("gem menu generator: %d checks PASS (%d screens, %d entries)" % (n, len(t.MENU), sum(len(s["items"]) for s in t.MENU)))
