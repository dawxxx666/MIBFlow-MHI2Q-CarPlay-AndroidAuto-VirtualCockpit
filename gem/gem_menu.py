"""MIBFlow 2.2.0 etap 2: menu GEM z JEDNEJ tabeli (gem_menu_table.py).
Generuje mib2q-carplay.esd (= menu PL), scripts/carplay/mibflow-menu-pl.txt, -en.txt
oraz proste skrypty-wywolania (exec run.sh <akcja>) dla wpisow z polem action.

Format GEM (sprawdzony w aucie): kazdy wpis to dokladnie 3 linie (script / value / label),
naglowek ekranu to keyValue (4 linie). Wstawienie czegokolwiek miedzy value a label
sprawia, ze GEM po cichu przestaje czytac reszte pliku (blad 2.1.6)."""

PATH = "/mnt/app/eso/hmi/engdefs/scripts/carplay/"
BAR = "#" * 91
def wrapper(action):
    return '#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + action + '\n'


def render(table, lang, version_label):
    """table: lista ekranow z gem_menu_table.MENU; lang: 'pl' / 'en'; version_label: np. 'MIBFlow 2.1.9'."""
    out = [BAR, "# " + version_label, BAR]
    for scr in table:
        if scr.get("blank_before"):
            out.append("")
        out.append("screen " + scr[lang])
        if scr.get("blank_after"):
            out.append("")
        for it in scr["items"]:
            label = it[lang].replace("@VERSION@", version_label)
            if it["type"] == "kv":
                out += ["keyValue", "    value String sys 0x00000000 0", '    label "%s"' % label, "    poll 0"]
            else:
                out += ["script", '    value sys 1 0x0100 "%s%s"' % (PATH, it.get("script_" + lang, it["script"])), '    label "%s"' % label]
    return "\n".join(out) + "\n"


def check_structure(text):
    """Kazdy script ma value+label, kazdy keyValue ma value+label+poll, nic innego w srodku."""
    L = text.split("\n")
    for i, ln in enumerate(L):
        if ln == "script":
            assert L[i + 1].startswith("    value sys ") and L[i + 2].startswith('    label "'), (i + 1, L[i:i + 3])
        elif ln == "keyValue":
            assert L[i + 1].startswith("    value String") and L[i + 2].startswith('    label "') and L[i + 3] == "    poll 0", (i + 1, L[i:i + 4])
        elif ln.startswith("    "):
            prev = L[i - 1]
            ok = (ln.startswith("    value") and prev in ("script", "keyValue")) or \
                 (ln.startswith("    label") and prev.startswith("    value")) or \
                 (ln == "    poll 0" and prev.startswith("    label"))
            assert ok, (i + 1, prev, ln)
        else:
            assert ln == "" or ln.startswith("#") or ln.startswith("screen "), (i + 1, ln)
    import re
    for i, ln in enumerate(L):
        if ln.startswith("    label "):
            assert re.fullmatch(r'    label "[^"]*"', ln), ("label must not contain a quote", i + 1, ln)
        if ln.startswith("    value sys "):
            assert re.fullmatch(r'    value sys 1 0x0100 "[^"]+"', ln), ("bad script value", i + 1, ln)
    for ch in text:
        assert ch == "\n" or 32 <= ord(ch) < 127, "GEM: only ASCII (%r)" % ch


def write_all(table, root, version_label):
    """root = katalog mod/menu/carplay_menu. Zwraca liste uzytych skryptow."""
    import os
    from pathlib import Path
    root = Path(root); G = root / "scripts/carplay"
    texts = {"pl": render(table, "pl", version_label), "en": render(table, "en", version_label)}
    for t in texts.values():
        check_structure(t)
    (root / "mib2q-carplay.esd").write_text(texts["pl"])
    (G / "mibflow-menu-pl.txt").write_text(texts["pl"])
    (G / "mibflow-menu-en.txt").write_text(texts["en"])
    used = []
    for scr in table:
        for it in scr["items"]:
            if it["type"] != "script":
                continue
            used.append(it["script"])
            if it.get("action"):
                p = G / it["script"]
                p.write_text(wrapper(it["action"])); os.chmod(p, 0o755)
            for lang in ("pl", "en"):
                sc = it.get("script_" + lang, it["script"])
                used.append(sc)
                assert (G / sc).is_file(), "menu points to a missing script: " + sc
    return sorted(set(used))


def prune_unused(root, used, keep=()):
    """2.2.0 etap 4: usuwa skrypty-wywolania GEM (scripts/carplay/*.sh), na ktore nie wskazuje
    zadne menu ani zaden inny plik paczki. run.sh i katalog actions/ zostaja."""
    from pathlib import Path
    root = Path(root); G = root / "scripts/carplay"; pkg = root.parents[2]
    import re
    others = [p for p in pkg.rglob("*") if p.is_file() and p.suffix in (".sh", ".esd", ".txt", ".lua")
              and "SHA256SUMS" not in p.name and "MANIFEST" not in p.name]   # checksum lists are rebuilt later
    removed = []
    for f in sorted(G.glob("*.sh")):
        if f.name == "run.sh" or f.name in used or f.name in keep:
            continue
        word = re.compile(r"(?<![\w.-])" + re.escape(f.name))     # reacquire.sh != mibflow_reacquire.sh
        if any(word.search(o.read_text(errors="ignore")) for o in others if o != f and o.exists()):
            continue
        f.unlink(); removed.append(f.name)
    return removed
