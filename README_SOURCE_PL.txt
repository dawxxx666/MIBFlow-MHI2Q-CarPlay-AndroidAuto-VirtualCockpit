MIBFlow 1.0.3 beta2 - zrodla
Baza: LuKa mib2q-carplay-rgi LuKa main 2026-11-11 (91e301df).
MIBFLOW_1.0.3-beta2_vs_LuKa_91e301df.patch: cala roznica MIBFlow (Java + natywne) wzgledem tej bazy LuKi.
release.py: jedyne miejsce z numerem wersji i baza LuKi.
gem/gem_menu_table.py: jedyne miejsce, gdzie definiuje sie menu GEM (gem_menu.py je generuje).
mibflow_classes/: dwie klasy stock (gestosc CarPlay) z MIBFlow 1.3.4, dolaczane do jara.
tree/: CALE drzewo zrodel uzyte do tego wydania (LuKa 91e301df + zmiany MIBFlow).
BUILD_NATIVE.command: hooki + renderery w Dockerze (toolchain LuKi 8.5) z tree/.
build_jar.sh: carplay_hook.jar z tree/ (JDK 8; jar fabryczny Audi z repo LuKi - patrz naglowek).
assemble_200.py: skladanie paczek; sciezki wejsciowe przez zmienne MIBFLOW_* (patrz poczatek pliku).
payload/: skrypty startowe, instalator, biblioteka audio, zasoby LuKi.
host_tests/ + tests/: testy zachowania (Java) i instalatora (piaskownica).
Testy uruchamiane z tej paczki (2.7.2):
  python3 tests/test_mibflow_200.py <rozpakowany WITH_MIB>   - kontrakt paczki
  sh tests/test_runsh_272.sh <rozpakowany WITH_MIB>          - akcje GEM w piaskownicy (restart, motyw)
  sh tests/test_menu_host.sh                                 - Quick Menu z tree/ vs design/qmenu_bake.py
     (gcc, python3 + Pillow + numpy; z tree/ i design/ tej paczki)
  javac/java tests/java/OwnerT.java z carplay_hook.jar        - restart z Quick Menu tylko ze znanym pid sesji
Pelnego skladania (assemble_200.py) i piaskownicy instalatora nie da sie powtorzyc bez paczki bazowej
LuKi i firmware (zmienne MIBFLOW_*): to swiadome ograniczenie, nie brak plikow.
