# MIBFlow 1.0.3-beta2

🇬🇧 English · 🇵🇱 [Polski niżej](#polski)

For **MHI2Q_ER_AUG22_P5092 / MU 1329** (and **P5152 / MU 1329** – same unit software, confirmed working by a P5152 owner). Tested in my own car (Audi A4 Allroad B9).
Read the [README](README.md) before installing – especially *Before you start*.

## Downloads

| File | What it is |
|---|---|
| `MIBFlow_1.0.3-beta2_GITHUB_P5092_P5152_MU1329.zip` | The package to install (copy `carplay` and `mod` onto your M.I.B. SD card). M.I.B. is not included. |
| `MIBFlow_1.0.3-beta2_GITHUB_SOURCE.zip` | Source code (GPL-3.0-or-later). |

SHA-256 (check it before installing):

```
d405d5149db081b11c3d64e4a58da8e7ed1c231b0340cb88bfe1446618ef4eaa  MIBFlow_1.0.3-beta2_GITHUB_P5092_P5152_MU1329.zip
1c1ab81d9f742b35f67a1cd3f334c498639c3c8ca03a5f536ab925e73c1c4061  MIBFlow_1.0.3-beta2_GITHUB_SOURCE.zip
```

## ⚠️ Test version (pre-release)
New fixes below are **not yet tested in a car**. If you want only car-tested changes, wait for the final 1.0.3.

## New in 1.0.3-beta2
- **Install self-test:** GEM → MIBFlow → Service → "Install self-test" checks (without changing
  anything) that the install is complete and prints PASS/FAIL; the report also goes to the card.
  Uninstalling runs the same check at the end and writes the result to its log.
- 5 scripts (GEM menu, save logs, touchpad) no longer stop when started from the second CPU
  without arguments – the same bug class that broke the M.I.B. install in 1.0.2 betas.
- Every build now checks all shell scripts for that bug class and for syntax the QNX shell lacks.

## New in 1.0.3-beta1
- **Android Auto: Sport ↔ Classic cockpit switch** moves the map to the right place without
  reconnecting. Before, a skin change alone could leave the map where the Sport view had put it.
- **CarPlay: no "iPhone is in CarPlay mode" popup** after TEL or MENU → Phone, also when the
  phone app comes back to a remembered screen (fix by Kamgurgul, issue #69).
- **Install logs are always written.** When the SD card takes no writes (LOCK switch, read-only),
  the log stays in the unit and GEM → MIBFlow → Service → save logs copies it to a working card.
  Every run gets its own file (also with a wrong MMI clock), the result is always printed, the
  last install result is shown in GEM → STATUS, and uninstalling writes a log too.
- **GEM → save logs** says what it found (no card / card that takes no writes, with free space)
  and what to check, instead of one generic error.
- P5152 / MU1329 confirmed working by an owner.

## What's new since 1.0.1 (in 1.0.2)

**Android Auto**
- **Map zoom in the Quick Menu** (MAP ZOOM): −1 / NORMAL / +1 / +2 / +3. A click changes
  the level, the menu stays open and shows that AA reconnects after the menu; one reconnect
  about 1 s after the menu closes. Same levels in GEM.
- **Android Auto size on the MMI screen** (GEM → Display → "AA on MMI") now really changes it.
- **Sport cockpit view:** the map window next to the rev counter now has the same size as in
  MIBSI – the Google turn card and the road with your position are visible again.
- **Theme changes at once** (AUTO / DAY / NIGHT), on the cockpit too, without reconnecting.
  The old "always dark" switch is gone (it caused the "map always at night" reports).
- **Console keys** NAV / MEDIA / TEL / RADIO can open Android Auto screens (off by default, GEM → Android Auto).

**CarPlay**
- **Console keys open CarPlay** (from LuKa, PR #109): NAV → map, MEDIA → Now Playing,
  TEL → phone, RADIO → CarPlay home screen. Off by default – turn on in the MMI CarPlay settings
  or GEM; GEM → Controls can keep RADIO as the car's radio. Keys keep working after an Android Auto session.
- **Short Voice press = Siri / Google Assistant** by default (GEM → Controls to turn off).
- **Audio fixes** (from LuKa, PR #110): podcasts after a call and podcast → Apple Music no
  longer drop CarPlay; no more silence at the start of some podcasts.
- **GEM has every MMI CarPlay setting** (map, arrows, cards, console keys, UpMix, Spatial
  Audio).
- "More map" moved from the CarPlay Quick Menu to GEM (it restarts the CarPlay connection,
  which people took for a fault).

**Installer**
- **P5152 / MU1329 accepted** – the same unit software as P5092 (lsd.jxe and every file MIBFlow
  changes are byte-identical); a P5152 owner confirmed it works the same as on P5092.
- Firmware check accepts units that store the version with invisible trailing spaces
  (they were wrongly refused).
- An SD card that takes no writes no longer stops the installation.
- Install from M.I.B. → Run Custom Script works again (it stopped right after the first two
  log lines since 1.0.1).
- An update from GEM with a package without M.I.B. keeps MIBFlow's MMI texts instead of
  failing.

Full history: `MIBFLOW_1.0.3-beta2_CHANGELOG_PL.txt` (Polish) in the package.

## Known limitations
See the [README](README.md#known-limitations).

---

<a id="polski"></a>
# MIBFlow 1.0.3-beta2 (PL)

Dla **MHI2Q_ER_AUG22_P5092 / MU 1329** (oraz **P5152 / MU 1329** – to samo oprogramowanie modułu, potwierdzone przez właściciela P5152). Sprawdzone w moim aucie (Audi A4 Allroad B9).
Przed instalacją przeczytaj [README_PL](README_PL.md) – szczególnie *Zanim zaczniesz*.

## Pliki

| Plik | Co to jest |
|---|---|
| `MIBFlow_1.0.3-beta2_GITHUB_P5092_P5152_MU1329.zip` | Paczka do instalacji (foldery `carplay` i `mod` na kartę SD z M.I.B.). Bez M.I.B. |
| `MIBFlow_1.0.3-beta2_GITHUB_SOURCE.zip` | Kod źródłowy (GPL-3.0-or-later). |

SHA-256 – jak wyżej.

## ⚠️ Wersja testowa (pre-release)
Nowe poprawki niżej **nie były jeszcze testowane w aucie**. Jeśli chcesz tylko zmian sprawdzonych w aucie – poczekaj na finalne 1.0.3.

## Nowe w 1.0.3-beta2
- **Test instalacji:** GEM → MIBFlow → Serwis → „Test instalacji” sprawdza (niczego nie zmieniając),
  czy instalacja jest kompletna, i wypisuje PASS/FAIL; raport trafia też na kartę. Odinstalowanie
  robi ten sam test na końcu i wpisuje wynik do swojego logu.
- 5 skryptów (menu GEM, zapis logów, touchpad) nie zatrzymuje się już przy uruchomieniu z drugiego
  procesora bez argumentów – ta sama klasa błędu, która psuła instalację z M.I.B. w betach 1.0.2.
- Każde budowanie sprawdza teraz wszystkie skrypty pod kątem tej klasy błędów i składni, której
  powłoka QNX nie ma.

## Nowe w 1.0.3-beta1
- **Android Auto: zmiana zegarów Sport ↔ Classic** przesuwa mapę na właściwe miejsce bez
  ponownego łączenia. Wcześniej sama zmiana skórki mogła zostawić mapę w pozycji Sport.
- **CarPlay: koniec okienka „iPhone jest w trybie CarPlay”** po TEL albo MENU → Telefon, także gdy
  telefon wraca do zapamiętanego ekranu (poprawka Kamgurgula, zgłoszenie #69).
- **Log instalacji powstaje zawsze.** Gdy karta nie przyjmuje zapisu (LOCK, tylko do odczytu), log
  zostaje w jednostce, a GEM → MIBFlow → Serwis → Zapisz komplet logów kopiuje go na działającą
  kartę. Każde uruchomienie ma osobny plik (także przy złym zegarze MMI), wynik jest zawsze
  wypisany, wynik ostatniej instalacji widać w GEM → STAN, odinstalowanie też zapisuje log.
- **GEM → Zapisz logi** mówi, co znalazł (brak karty / karta bez możliwości zapisu, z wolnym
  miejscem) i co sprawdzić – zamiast jednego ogólnego błędu.
- P5152 / MU1329 potwierdzony przez właściciela.

## Co nowego od 1.0.1 (w 1.0.2)

**Android Auto**
- **Zoom mapy w Quick Menu** (ZOOM MAPY): −1 / STANDARD / +1 / +2 / +3. Kliknięcie zmienia
  poziom, menu zostaje otwarte i pokazuje, że AA połączy się po zamknięciu menu; jedno
  ponowne połączenie ok. 1 s po zamknięciu menu. Te same poziomy w GEM.
- **Wielkość Android Auto na ekranie MMI** (GEM → Ekran → „AA na MMI”) naprawdę się zmienia.
- **Widok sportowy zegarów:** okno mapy obok obrotomierza ma teraz taki rozmiar jak w MIBSI –
  wraca zielona karta skrętu Google i droga z pozycją auta.
- **Motyw zmienia się od razu** (AUTO / DZIEŃ / NOC), także na zegarach, bez ponownego
  łączenia. Stary przełącznik „zawsze ciemna” usunięty (to on dawał „mapę zawsze nocną”).
- **Przyciski konsoli** NAV / MEDIA / TEL / RADIO mogą otwierać ekrany Android Auto (domyślnie wył., GEM → Android Auto).

**CarPlay**
- **Przyciski konsoli otwierają CarPlay** (od LuKi, PR #109): NAV → mapa, MEDIA → Teraz
  odtwarzane, TEL → telefon, RADIO → ekran główny CarPlay. Domyślnie wył. – włączysz w ustawieniach CarPlay
  w MMI albo w GEM; w GEM → Sterowanie
  RADIO może zostać radiem w aucie. Przyciski działają dalej po sesji Android Auto.
- **Krótki Voice = Siri / Asystent Google** domyślnie (GEM → Sterowanie, żeby wyłączyć).
- **Poprawki dźwięku** (od LuKi, PR #110): podcast po rozmowie i przejście podcast → Apple
  Music nie rozłączają już CarPlay; koniec ciszy na początku niektórych podcastów.
- **W GEM są wszystkie ustawienia CarPlay z MMI** (mapa, strzałki, karty, przyciski konsoli,
  UpMix, Spatial Audio).
- „Więcej mapy” przeniesione z Quick Menu CarPlay do GEM (restartuje połączenie z CarPlay,
  co ludzie brali za awarię).

**Instalator**
- **Przepuszcza P5152 / MU1329** – to samo oprogramowanie modułu co P5092 (lsd.jxe i każdy plik,
  który zmienia MIBFlow, są identyczne bajt w bajt); właściciel P5152 potwierdził, że działa tak samo jak na P5092.
- Sprawdzanie wersji przyjmuje MMI, które zapisują wersję z niewidocznymi spacjami na końcu
  (wcześniej były błędnie odrzucane).
- Karta SD, na którą nie da się zapisać, nie przerywa już instalacji.
- Instalacja z M.I.B. → Run Custom Script znowu działa (od 1.0.1 kończyła się po dwóch
  linijkach logu).
- Aktualizacja z GEM z paczki bez M.I.B. zachowuje teksty MIBFlow w MMI zamiast się przerywać.

Pełna historia: `MIBFLOW_1.0.3-beta2_CHANGELOG_PL.txt` w paczce.

## Znane ograniczenia
Patrz [README_PL](README_PL.md#znane-ograniczenia).
