# MIBFlow 1.0.3

🇬🇧 English · 🇵🇱 [Polski niżej](#polski)

For **MHI2Q_ER_AUG22_P5092 / MU 1329** and **P5152 / MU 1329** (same unit software, confirmed working by a P5152 owner). Tested in my own car (Audi A4 Allroad B9).
Read the [README](README.md) before installing – especially *Before you start*.

## Downloads

| File | What it is |
|---|---|
| `MIBFlow_1.0.3_GITHUB_P5092_P5152_MU1329.zip` | The package to install (copy `carplay` and `mod` onto your M.I.B. SD card). M.I.B. is not included. |
| `MIBFlow_1.0.3_GITHUB_SOURCE.zip` | Source code (GPL-3.0-or-later). |

SHA-256 (check it before installing):

```
39d68779df39b75a973bc162b6275fa269618823f7076e72a017f1d3ad8fff56  MIBFlow_1.0.3_GITHUB_P5092_P5152_MU1329.zip
5e11ca8af6fbfa11c672f29dd20e9271f977fd0d257664f79622b18460c9021b  MIBFlow_1.0.3_GITHUB_SOURCE.zip
```

## New since 1.0.2

**CarPlay**
- **Map in the cluster window** (GEM → MIBFlow → CarPlay, off by default): 150 / 175 / 200 / 240 %.
  In the Classic (big gauges) and Sport views the whole phone picture goes into the visible map
  window instead of the whole cluster – much more map, smaller text. The phone is told where the
  window is, so your position arrow stays in the middle (also in apps like Yanosik). The small-gauge
  view stays at +33 % (the most the unit's video decoder takes). Checked in my car;
  200 % looked best to me. Turn it off in GEM if anything looks wrong.
- **Installation steps** in the README/instructions corrected: green menu → `M.I.B.` →
  `advanced_settings` → `run_custom_script` → `Run /mod/custom.sh from m.i.b. SD`; the end is
  `Result: OK` (no more "DONE").
- **No "iPhone is in CarPlay mode" popup** after TEL or MENU → Phone (fix by Kamgurgul, issue #69).
- **Wireless adapter compatibility mode** (GEM → CarPlay, test, off by default) for adapters whose
  connection keeps dropping: MIBFlow then sends the phone no vehicle data and no cluster map profile
  (arrows stay).
- **Console keys:** RADIO now always stays the car's radio. NAV / MEDIA / TEL have one switch
  (MMI CarPlay settings or GEM), factory behaviour by default.

**Android Auto**
- **Sport ↔ Classic cockpit switch** moves the map to the right place without reconnecting.

**Installer and service**
- **Install self-test:** GEM → MIBFlow → Service → "Install self-test" checks, without changing
  anything, that the install is complete. Uninstalling runs it at the end and writes its own log.
- **Free space check** before any change (only refuses when the files clearly can't fit); the log
  shows free space before and after.
- **Install logs are always written** – when the SD card takes no writes, the log stays in the unit
  and GEM → Service → save logs copies it to a working card. The last result is shown in GEM → STATUS.
- Every build checks all shell scripts for problems the unit's QNX shell can't handle; 5 scripts
  that stopped when started from the second CPU are fixed.
- Install, update, self-test and uninstall (back to 100 % stock files) were checked in an emulator
  of the real unit (up to 1.0.3-beta6); 1.0.3 itself was installed and tested in my car.

Full history: `MIBFLOW_1.0.3_CHANGELOG_PL.txt` (Polish) in the package.

## Known limitations
See the [README](README.md#known-limitations).

---

<a id="polski"></a>
# MIBFlow 1.0.3 (PL)

Dla **MHI2Q_ER_AUG22_P5092 / MU 1329** oraz **P5152 / MU 1329** (to samo oprogramowanie modułu, potwierdzone przez właściciela P5152). Sprawdzone w moim aucie (Audi A4 Allroad B9).
Przed instalacją przeczytaj [README_PL](README_PL.md) – szczególnie *Zanim zaczniesz*.

## Pliki

| Plik | Co to jest |
|---|---|
| `MIBFlow_1.0.3_GITHUB_P5092_P5152_MU1329.zip` | Paczka do instalacji (foldery `carplay` i `mod` na kartę SD z M.I.B.). Bez M.I.B. |
| `MIBFlow_1.0.3_GITHUB_SOURCE.zip` | Kod źródłowy (GPL-3.0-or-later). |

SHA-256 – jak wyżej.

## Nowe od 1.0.2

**CarPlay**
- **Mapa w oknie zegarów** (GEM → MIBFlow → CarPlay, domyślnie WYŁ.): 150 / 175 / 200 / 240 %.
  W widoku Klasycznym (duże zegary) i Sport cały obraz z telefonu trafia do widocznego okienka
  mapy zamiast na cały ekran zegarów – dużo więcej mapy, mniejsze napisy. Telefon wie, gdzie jest
  okienko, więc strzałka auta stoi na środku (także w Yanosiku). W widoku z małymi zegarami zostaje
  +33 % (więcej nie przyjmie dekoder wideo MMI). Sprawdzone w moim aucie, mi najlepiej
  pasuje 200 %. Jeśli coś wygląda źle, wyłącz w GEM.
- **Poprawione kroki instalacji** w README i instrukcji: zielone menu → `M.I.B.` →
  `advanced_settings` → `run_custom_script` → `Run /mod/custom.sh from m.i.b. SD`; koniec to
  `Result: OK` (już nie „DONE”).
- **Koniec okienka „iPhone jest w trybie CarPlay”** po TEL albo MENU → Telefon (poprawka Kamgurgula, #69).
- **Tryb zgodności adapterów bezprzewodowych** (GEM → CarPlay, test, domyślnie WYŁ.) dla adapterów,
  które zrywają połączenie: MIBFlow nie wysyła wtedy telefonowi danych auta ani profilu mapy na
  zegary (strzałki zostają).
- **Przyciski konsoli:** RADIO zawsze działa jak radio. NAV / MEDIA / TEL mają jeden przełącznik
  (ustawienia CarPlay w MMI albo GEM), domyślnie fabrycznie.

**Android Auto**
- **Zmiana zegarów Sport ↔ Classic** przesuwa mapę bez ponownego łączenia.

**Instalator i serwis**
- **Test instalacji:** GEM → MIBFlow → Serwis → „Test instalacji” sprawdza (niczego nie zmieniając),
  czy instalacja jest kompletna. Odinstalowanie robi go na końcu i zapisuje własny log.
- **Sprawdzanie wolnego miejsca** przed zmianami (odmawia tylko, gdy pliki na pewno się nie zmieszczą);
  w logu wolne miejsce przed i po.
- **Log instalacji powstaje zawsze** – gdy karta nie przyjmuje zapisu, log zostaje w jednostce,
  a GEM → Serwis → Zapisz logi kopiuje go na działającą kartę. Ostatni wynik widać w GEM → STAN.
- Każde budowanie sprawdza wszystkie skrypty pod kątem powłoki QNX; poprawione 5 skryptów, które
  zatrzymywały się przy uruchomieniu z drugiego procesora.
- Instalacja, aktualizacja, test instalacji i odinstalowanie (powrót do 100 % plików fabrycznych)
  sprawdzone w emulatorze prawdziwej jednostki (do 1.0.3-beta6); samo 1.0.3 zainstalowane
  i sprawdzone w moim aucie.

Pełna historia: `MIBFLOW_1.0.3_CHANGELOG_PL.txt` w paczce.

## Znane ograniczenia
Patrz [README_PL](README_PL.md#znane-ograniczenia).
