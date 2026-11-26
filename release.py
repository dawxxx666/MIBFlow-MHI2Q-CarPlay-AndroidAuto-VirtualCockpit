"""MIBFlow: JEDYNE miejsce z numerem wersji i baza LuKi (2.2.0 etap 1).
Wszystko inne (assemble, finalize, testy, paczka Dockera, etykieta natywna, jar) czyta stad.
Nowe wydanie: zmien VERSION (i LUKA_* po wciagnieciu LuKi), dodaj MIBFLOW_<VERSION>_CHANGELOG_PL.txt."""
import re
from pathlib import Path

# 2026-11-14: numeracja od nowa. "1.0-betaN" az do wydania bazowego, potem "1.0", "1.0.1"...
# VERSION trafia do nazw plikow; nazwa wyswietlana (GEM, VERSION, logi) to V = "MIBFlow 1.0 beta1".
VERSION = "1.0.3-beta1"
# Wersja plikow natywnych (hooki, renderery). Zwykle = VERSION. Jesli wydanie zmienia tylko Jave/menu,
# wpisz tu ostatnia zbudowana wersje natywna i uzyj jej NATIVE_BUILT.zip - bez Dockera.
NATIVE_VERSION = "1.0.2-beta15"
LUKA_COMMIT = "91e301df"          # origin/main, na ktorym stoi galaz mibflow225
LUKA_DATE = "2026-11-11"

KIT = Path(__file__).resolve().parent
V = "MIBFlow " + VERSION.replace("-", " ")                 # nazwa wydania: MIBFlow 1.0 beta1
VERSION_US = VERSION.replace(".", "_").replace("-", "_")   # 1_0_beta1 (nazwy plikow Dockera)
LUKA_SHORT = LUKA_DATE[5:]                                 # 11-10
LUKA = "LuKa main %s (%s)" % (LUKA_DATE, LUKA_COMMIT)       # opis bazy w tekstach
RED_LABEL = "MIBFlow %s red (LuKa %s + menu)" % (NATIVE_VERSION, LUKA_SHORT)   # build id maneuver_render
OUT_DIR = KIT / ("final_" + VERSION)                       # final_1.0-beta1
# 1.0.2 (P5152 collector 2026-11-22: lsd.jxe and every patched file byte-identical to P5092):
# MIBFLOW_P5152=1 builds a TEST package whose firmware gate also accepts MHI2Q_ER_AUG22_P5152.
import os as _os
P5152 = True   # 1.0.2: accepted in the release itself
TRAIN_TAG = "P5092_P5152_MU1329"


def vkey(s):
    """1.0-beta1 < 1.0-beta2 < 1.0 < 1.0.1 (2.x = historia przed resetem numeracji, nie porownywana)."""
    m = re.fullmatch(r"(\d+)\.(\d+)(?:\.(\d+))?(?:-beta(\d+))?", s)
    assert m, "zla wersja " + s
    a, b, c, beta = m.groups()
    return (int(a), int(b), int(c or 0), int(beta) if beta else 10 ** 6)


def changelogs():
    """MIBFLOW_<wersja>_CHANGELOG_PL.txt od resetu numeracji (1.0-beta1), od najstarszego, do VERSION."""
    out = []
    for p in KIT.glob("MIBFLOW_*_CHANGELOG_PL.txt"):
        m = re.fullmatch(r"MIBFLOW_(1\.\d+(?:\.\d+)?(?:-beta\d+)?)_CHANGELOG_PL\.txt", p.name)
        if m and vkey(m.group(1)) <= vkey(VERSION):
            out.append(m.group(1))
    out.sort(key=vkey)
    assert out and out[-1] == VERSION, "brak MIBFLOW_%s_CHANGELOG_PL.txt" % VERSION
    return ["MIBFLOW_%s_CHANGELOG_PL.txt" % v for v in out]


def history_changelogs():
    """Historia przed resetem numeracji (MIBFlow 2.x): tylko do SOURCE, katalog changelog/historia_2.x."""
    return sorted(p.name for p in KIT.glob("MIBFLOW_2.*_CHANGELOG_PL.txt"))


def gem_patches():
    """asm_2xx_gem.py w kolejnosci wydan (do etapu 2, potem zastapi je tabela menu)."""
    return sorted((p.name for p in KIT.glob("asm_2*_gem.py")), key=lambda n: int(re.search(r"(\d+)", n).group(1)))
