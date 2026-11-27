# MIBFlow

## Audi MIB2/MHI2Q – CarPlay i Android Auto na Virtual Cockpit
### Google Maps, Waze i strzałki nawigacji na zegarach i HUD – MIBFlow 1.0.3 [P5092 / P5152 / MU1329]

🇬🇧 [English version: README.md](README.md)

> **Wersja: MIBFlow 1.0.3.** Przygotowane i sprawdzone na Audi A4 Allroad B9 (2017)
> z MHI2Q_ER_AUG22_P5092 / MU1329 (Virtual Cockpit + HUD) – jeżdżę na tym codziennie.
> Inne wersje oprogramowania nie są obsługiwane ani sprawdzane. Instalujesz na własną
> odpowiedzialność – przeczytaj *Ważne* i *Bezpieczeństwo*.

**Tak wygląda efekt u mnie:**

| | |
|---|---|
| ![Google Maps z CarPlay na zegarach](images/carplay_google_maps.jpg) | ![Apple Maps z CarPlay na zegarach](images/carplay_apple_maps.jpg) |
| Mapy z CarPlay – Google Maps | Mapy z CarPlay – Apple Maps |
| ![Google Maps z Android Auto na zegarach](images/android_auto_google_maps.jpg) | ![Yanosik z CarPlay w widoku sportowym](images/carplay_yanosik_sport.jpg) |
| Google Maps na Android Auto | Yanosik na CarPlay |

---

## Co to właściwie daje?

Fabrycznie w Audi z MIB2/MHI2Q Apple CarPlay i Android Auto działają tylko na środkowym
ekranie MMI. Po instalacji MIBFlow nawigacja z telefonu pojawia się też na **Virtual Cockpit
i HUD**.

W praktyce dostajesz:

- **mapę z telefonu na Virtual Cockpit**: Google Maps, Waze, Yanosik, Mapy Apple (w CarPlay
  i Android Auto),
- **strzałki nawigacji z telefonu na zegarach i HUD**, razem z pasami ruchu,
- **Quick Menu na zegarach**: przytrzymujesz lewą rolkę na kierownicy i bez wchodzenia w menu
  zmieniasz mapę, strzałki, motyw, a w Android Auto także zoom mapy,
- **przełączanie na VC** między mapą z telefonu a fabryczną mapą Audi,
- **dźwięk 5.1 w CarPlay** (opcjonalnie, na bazie rozwiązania LuKi – to działa tylko dla
  systemów z **zewnętrznym wzmacniaczem B&O lub Bose**),
- CarPlay i Android Auto na ekranie MMI **działają dalej normalnie**.

Nie dokładasz żadnego modułu ani ekranu i nie wymieniasz MMI. Wszystko działa programowo
na fabrycznej jednostce.

**Uwaga:** paczka nie włącza CarPlay ani Android Auto od zera. Jeśli w aucie nie działa Audi
Smartphone Interface, ta paczka go nie uruchomi. Rozszerza tylko działający już CarPlay /
Android Auto o **Virtual Cockpit**.

## Na jakiej wersji oprogramowania działa?

Paczka jest przygotowana i sprawdzona na:

```
MHI2Q_ER_AUG22_P5092
MU 1329
```

Mam dokładnie taki soft i jeżdżę na nim codziennie.
Model auta ma mniejsze znaczenie niż wersja jednostki MMI, więc nie sugerujcie się tym, czy
ktoś ma A4 B9, A5 czy Q5. Liczy się to, co jest w **Informacjach o wersji MMI**.

## 1. Sprawdzenie wersji softu

Wejdź w czerwone menu (instrukcja z filmem jest w [temacie na forum](https://a4-klub.pl/topic/508164-audi-mib2mhi2q-carplayandroid-auto-w-virtual-cockpit-google-maps-i-nawigacja-na-zegarach-p5092-mu1329/))
i sprawdź dwie pozycje:

- **Software train:** `MHI2Q_ER_AUG22_P5092`
- **MU Software:** `1329`

Jeżeli masz dokładnie **P5092 + MU1329** – możesz korzystać z paczki.
**P5152 + MU1329** też jest przepuszczany: ma to samo oprogramowanie modułu co P5092 (sprawdzone
plik po pliku z auta z P5152), a właściciel P5152 potwierdził, że działa tak samo jak na P5092.
Jeżeli masz inną wersję – **nie instaluj jej na próbę**. Najlepiej zaktualizuj MMI
(instrukcje są na forum) albo wrzuć zdjęcie, to sprawdzimy. Instalator i tak sam sprawdza
wersję i na innej niczego nie zmieni.

## 2. Pobranie paczki

Całość udostępniam **za darmo**.

- **Tutaj, w zakładce [Releases](../../releases):** `MIBFlow_<wersja>_GITHUB_P5092_P5152_MU1329.zip` –
  sam MIBFlow, bez M.I.B. (M.I.B. to osobny projekt, więc nie wrzucam go tutaj). Sprawdź
  sumę SHA-256 z opisu wydania.
- **Paczka z M.I.B. w zestawie + instrukcja krok po kroku** (instalacja, ustawienia,
  odinstalowanie i co zrobić, gdy coś nie działa): napisz do mnie prywatną wiadomość na
  forum i od razu dołącz **zdjęcie „Informacje o wersji”** albo sam numer wersji z czerwonego
  menu. Jeżeli widzę `MHI2Q_ER_AUG22_P5092` / `MU 1329` – odeślę Ci paczkę.

## 3. Instrukcja instalacji

**Zanim zaczniesz:**

- instaluj tylko na **MHI2Q_ER_AUG22_P5092 (lub P5152) / MU 1329** – na innej wersji nie próbuj,
- **jeżeli wcześniej miałeś inną paczkę – musisz ją najpierw odinstalować** dołączonym do
  niej deinstalatorem, inaczej mój instalator nie przepuści instalacji,
- przeczytaj instrukcję raz w całości i rób krok po kroku,
- zadbaj o **stabilne zasilanie**, jeżeli masz słaby akumulator (najlepiej po prostu rób to
  na włączonym silniku).

**Instalacja:**

1. Przygotuj kartę SD w **FAT32** z M.I.B. (jeśli nie masz jeszcze M.I.B.: najpierw
   instalujesz go z karty przez **Czerwone Menu → Aktualizacja → SD1**).
2. Skopiuj foldery `carplay` i `mod` z paczki MIBFlow do **głównego katalogu karty**
   (pliki M.I.B. zostają).
3. **Zielone menu (NAV + RADIO) → `M.I.B.` → `advanced_settings` → `run_custom_script` →
   wybierz i zatwierdź `Run /mod/custom.sh from m.i.b. SD`.** Poczekaj na koniec instalacji –
   możesz tylko przewijać, nic nie naciskaj. Koniec to `Result: OK` i
   `… custom.sh execution finished!`.
4. Odłącz telefon i zrestartuj MMI – przytrzymaj kilka sekund **NAV/MAP + RADIO +
   środkowy przycisk touchpada**.
5. Po restarcie na głównej liście GEM pojawia się pozycja **MIBFlow**.

Jeżeli masz już zielone menu z M.I.B. – możesz pominąć instalację M.I.B. i od razu przejść
do kroku 3.

Kolejne wersje instalujesz już z menu: **GEM → MIBFlow → Serwis → Aktualizacja MIBFlow z SD**.

**Uwaga o dźwięku.** Paczka publiczna nie zawiera żadnego pliku Harmana. Opcjonalny
sterownik 6-kanałowy („Audio LuKa”) powstaje w trakcie instalacji z **Twojego własnego**
pliku fabrycznego (rozpoznanego po sygnaturze, sprawdzanego sumą kontrolną). Jeśli się nie
da, instalacja idzie dalej, a ta opcja po prostu jest niedostępna (dźwięk fabryczny).

## 4. Jak tego używać na co dzień?

### Pierwsze uruchomienie

- Podłącz telefon kablem. CarPlay / Android Auto startuje na MMI jak zwykle.
- Na zegarach przełącz się na zakładkę mapy (nawigacji). Przyciskiem **VIEW** zmieniasz duży
  i mały widok.
- Na VC pojawia się mapa z telefonu. Gdy prowadzisz trasę, strzałki pojawiają się na zegarach
  i na HUD.

![Quick Menu na zegarach](images/quick_menu.jpg)

### Quick Menu na zegarach – obsługa

- **Otwarcie:** na zakładce mapy w dużym widoku przytrzymaj **lewą rolkę** na kierownicy
  (ok. 0,35 s).
- **Wybór pozycji:** kręć rolką w górę / w dół.
- **Zmiana:** kliknij rolkę. Menu się zamyka, a wybrana pozycja przechodzi na następną
  wartość. Żeby zmienić coś jeszcze raz, otwórz menu ponownie.
  Wyjątek: **ZOOM MAPY** w Android Auto – kliknięcie zmienia poziom, a menu zostaje otwarte
  (patrz niżej).
- **Zamknięcie bez zmian:** przytrzymaj rolkę jeszcze raz.
- Menu działa tylko w **dużym widoku mapy**. W małych widokach (Sport / Klasyczny) się nie
  otworzy.
- Czas przytrzymania rolki zmienisz w **GEM → MIBFlow → Sterowanie**.

**Co jest w Quick Menu (CarPlay):**

- MAPA VC – TELEFON / AUDI: mapa z telefonu albo fabryczna mapa Audi,
- STRZAŁKI – VC+HUD / WYŁ.: strzałki nawigacji z telefonu na zegarach i HUD,
- KARTY – UKRYTE / WIDOCZNE: karty manewrów CarPlay na mapie podczas prowadzenia,
- POZ. KART – LEWO / ŚRODEK / PRAWO: gdzie stoją karty i godzina dojazdu,
- GDY DALEKO – MANEWR / DROGA: przy dalekim skręcie pokaż następny manewr albo strzałkę prosto,
- MOTYW – AUTO / DZIEŃ / NOC: AUTO zmienia się razem z MMI,
- MAŁY WIDOK – MAPA / ŚRODEK / LEWO / PRAWO: co pokazać w małych widokach zegarów.

„Więcej mapy” (STANDARD / MAPA +33%) jest w **GEM → MIBFlow → CarPlay** – po zmianie
CarPlay sam połączy się ponownie. Tam też **„Mapa w oknie zegarów” 150 / 175 / 200 / 240 %**:
w widoku Klasycznym i Sport cały obraz z telefonu trafia do widocznego okienka mapy
(dużo więcej mapy, mniejsze napisy); w widoku z małymi zegarami zostaje +33%.

**Co jest w Quick Menu (Android Auto):**

- MAPA VC, STRZAŁKI, MOTYW – tak samo jak w CarPlay (motyw zmienia się od razu, także na
  zegarach),
- ZOOM MAPY – −1 / STANDARD / +1 / +2 / +3: jak blisko jest mapa na zegarach. Kliknięcie
  zmienia poziom, menu zostaje otwarte i pokazuje napis, że **AA połączy się ponownie po
  zamknięciu menu**. Możesz kliknąć kilka razy – AA łączy się ponownie tylko raz, ok. 1 s
  po zamknięciu menu. Jeśli AA nie wróci, podłącz telefon jeszcze raz.
- UKŁAD – STANDARD / NIŻEJ: mapa niżej na zegarach (zmiana od razu).

### Ustawienia CarPlay w MMI

**Menu → Ustawienia → Menedżer połączeń** → podświetl **Audi smartphone interface** →
przekręć pokrętło **w prawo**. Tam są:

- Mapy na zestawie wskaźników (mapa z telefonu na VC wł./wył.),
- Prowadzenie do celu (strzałki na VC i HUD),
- Karty na mapie podczas prowadzenia, Pozycja kart manewrów, Podgląd następnego manewru,
- Przyciski konsoli otwierają CarPlay (domyślnie WYŁ., włączysz w MMI albo GEM: NAV → mapa, MEDIA → odtwarzacz,
  TEL → telefon; w Android Auto tak samo; RADIO zawsze zostaje radiem),
- Spatial Audio i UpMix (dźwięk).

Quick Menu, MMI i GEM zmieniają te same ustawienia, więc możesz używać jednego albo drugiego.

### Zielone menu (GEM) → MIBFlow

Tu są rzadziej zmieniane opcje – i wszystko, co da się przełączyć gdziekolwiek indziej.

- **MIBFlow main** – wersja, podgląd co jest włączone, **Przywróć ustawienia zalecane**,
  zmiana języka menu,
- **CarPlay** – mapa i strzałki na zegarach, karty, motyw, położenie plakietki, małe widoki,
  widok Sport, godzina dojazdu, więcej mapy, strefy mapy, odświeżenie mapy, ponowne
  połączenie CarPlay,
- **Android Auto** – stan, motyw, zoom mapy, układ mapy, karta zakrętu, Quick Menu AA
  wł./wył., ponowne połączenie, przyciski konsoli, wyłączenie MIBFlow dla AA,
- **Sterowanie** – czas przytrzymania rolki, gesty touchpada w CarPlay, krótki przycisk
  Voice = Siri / Asystent Google (domyślnie WŁ.),
- **Ekran** – wielkość CarPlay i Android Auto na ekranie MMI,
- **Dźwięk** – audio 5.1 (tylko CarPlay, przeznaczone dla systemów z zewnętrznym
  wzmacniaczem B&O lub Bose, domyślnie wyłączone), UpMix, Spatial Audio,
- **Testowe** – eksperymenty (np. Altscreen),
- **Serwis** – logi, aktualizacja z SD, odinstalowanie. Jak masz problem – koniecznie
  podeślij mi logi (patrz *Paczka / pomoc*).

### Jak pomniejszyć obraz CarPlay na ekranie MMI

1. **GEM → MIBFlow → Ekran.**
2. Wybierz rozmiar, np. **„CarPlay: 220×103 mm – sprawdzone”**. Im większa liczba, tym
   mniejsze ikony i więcej treści na ekranie. „Stock” to rozmiar fabryczny.
3. Odłącz i podłącz telefon.

Android Auto zmieniasz tak samo, pozycjami **„AA na MMI: …”**. AA połączy się ponownie samo
(do ok. 40 s).

### Telefon, Siri i sterowanie

- Rozmowy, muzyka i wiadomości działają jak dotąd.
- **Siri / Asystent Google:** krótkie naciśnięcie przycisku głosowego na kierownicy
  uruchamia asystenta telefonu (domyślnie). Wolisz asystenta Audi na krótkie naciśnięcie?
  **GEM → MIBFlow → Sterowanie → Krótki Voice …: WŁ./WYŁ.**
- **Touchpad MMI:** przesuwaniem palca poruszasz się po CarPlay (wł./wył. w **GEM →
  Sterowanie**).
- **Przyciski konsoli** NAV / MEDIA / TEL mogą otwierać ekrany CarPlay / Android Auto –
  domyślnie wył., włączysz w **GEM** (CarPlay także w ustawieniach CarPlay w MMI).
- Coś się zawiesiło na zegarach? **GEM → MIBFlow → CarPlay → Odśwież mapę na zegarach**
  albo **Połącz CarPlay ponownie** – bez odpinania kabla.
- Chcesz wrócić do ustawień domyślnych? **GEM → MIBFlow → Przywróć ustawienia zalecane**.

## 5. FAQ

**Masz poprzednią paczkę?**
Musisz ją odinstalować dołączonym do niej instalatorem (MIBSI itp.). Wyjątek: paczka LuKi –
MIBFlow instaluje się na nią bez odinstalowywania.

**Jak zrobić aktualizację MIBFlow, jak pojawi się nowa wersja?**
Kolejne wersje instalujesz już z menu: **GEM → MIBFlow → Serwis → Aktualizacja MIBFlow z SD**.

**Jak odinstalować paczkę?**
**GEM → MIBFlow → Serwis → Odinstaluj MIBFlow.** Przywraca oryginalne pliki.

## Znane ograniczenia

- Zmiana zoomu mapy Android Auto wymaga ponownego połączenia AA, co trwa od 4 do ok. 40 s.
  Czasem nie wraca samo – wtedy odepnij i wepnij kabel. Tak działa Android Auto: telefon
  przyjmuje wielkość mapy tylko przy podłączeniu.
- W Android Auto nie działa rolka przewijania (zoom) – to ograniczenie Android Auto, nie
  samego MIBFlow. Dlatego zoom jest w Quick Menu. Zakładam, że Google w końcu to doda.
- W CarPlay wykrzyknik nieodebranego połączenia przy telefonie na zegarach pokazuje tylko
  połączenia nieodebrane w trakcie bieżącego połączenia z telefonem; samo obejrzenie listy
  połączeń na zegarach go nie kasuje.
- Górna karta w małych widokach zegarów bywa pusta (kosmetyka).
- Adaptery bezprzewodowe – to loteria, z jednym działa, z drugim nie, nie mają też pełnej
  funkcjonalności. Warto dodać, że w środowisku mają już potwierdzone działanie takiej
  przeróbki bezprzewodowo BEZ ADAPTERA – po fabrycznym WLAN auta oraz BT.

## Ważne

<u>To nie jest oficjalne oprogramowanie ani aktualizacja Audi.</u>
Modyfikowane są pliki fabrycznej jednostki MMI, więc każdy wykonuje instalację **na własną
odpowiedzialność**. Nie jestem autorem tej modyfikacji, po prostu udostępniam co u mnie
zadziałało i nie biorę odpowiedzialności za to, co u Was zadziała, a co nie.
U mnie rozwiązanie działa i korzystam z niego normalnie, ale nie jestem w stanie
zagwarantować zachowania każdej jednostki – szczególnie jeśli wcześniej były w niej robione
inne modyfikacje.

MIBFlow nie jest powiązany z Audi, Volkswagen, Harman, e.solutions, Apple ani Google, ani
przez nich wspierany.

## Bezpieczeństwo

- Instaluj i testuj **na postoju**, ze stabilnym zasilaniem (silnik włączony albo ładowarka).
- Miej kopię karty SD i wiedz, jak odinstalować.
- Nigdy nie używaj zielonego menu w czasie jazdy.
- **Nie wrzucaj publicznie całego folderu `MIBFlow_logs`** (starsze wersje: `carplay_logs`) –
  mogą w nim być VIN, nazwy telefonów, adresy urządzeń i dane sesji. Opisz problem w
  zgłoszeniu (Issues), a pliki dołącz dopiero, gdy ktoś o nie poprosi, po ich przejrzeniu –
  albo wyślij archiwum prywatnie. Instalacja publiczna nigdy nie wkłada do logów
  fabrycznych binarek ani zrzutów awarii; instalacja prywatna/inna może.

## Podziękowania

MIBFlow bazuje na pracy innych osób, wielkie dzięki dla nich:

- **LuKa** – [mib2q-carplay-rgi](https://github.com/luka-dev/mib2q-carplay-rgi) (CarPlay na
  zegarach, audio 5.1): hook CarPlay, prowadzenie na zegarach i HUD, renderery, łatka Javy,
  instalator, `binpatch.py` i większość wiedzy,
- **wasimlhr** i **chopinwong01** – Android Auto
  ([mib2q-android-auto-cluster](https://github.com/wasimlhr/mib2q-android-auto-cluster),
  na bazie [mhi2-android-auto-video-vc](https://github.com/chopinwong01/mhi2-android-auto-video-vc),
  OneB1t / chopinwong01),
- **kamgurgul** – port Android Auto ([mib2q-carplay](https://github.com/kamgurgul/mib2q-carplay))
  i obsługa dnia/nocy MMI na mapie AA,
- **Mr-MIBonk** – M.I.B. (osobny projekt, nie ma go w tym repozytorium),
- narzędzia: [qnx65-armv7-toolchain](https://github.com/luka-dev/qnx65-armv7-toolchain)
  i [jxe2jar](https://github.com/luka-dev/jxe2jar) (LuKa); FFmpeg 6.1.5 (LGPL-2.1-or-later,
  dekoder H.264 statycznie w `altscreen_render_aa`), stb_image (public domain / MIT);
  pomysły (bez kodu) z mh2p-cluster (fifthBro).

Ja przygotowałem i przetestowałem całość pod nasz firmware. Dołożyłem też swoje rzeczy:
Quick Menu, ustawienia, instalator i diagnostykę.

Szczegóły: [NOTICE.md](NOTICE.md) i [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Paczka / pomoc

Paczka jest przeznaczona dla:

```
MHI2Q_ER_AUG22_P5092
MU 1329
```

**Całość udostępniam za darmo.** Różne linki są do znalezienia w Internecie na mniejszych
grupach, ja udostępniam rozwiązanie, które na pewno działa i które sam testowałem.

**Gdyby coś nie działało:** GEM → MIBFlow → Serwis → **„Zapisz komplet logów na SD”** i podeślij
mi to, co zapisze się na karcie SD w folderze `MIBFlow_logs`, razem z krótkim opisem –
zobaczę, co się dzieje (najlepiej prywatnie, patrz *Bezpieczeństwo*).

Temat na forum: [a4-klub.pl – Audi MIB2/MHI2Q CarPlay/Android Auto w Virtual Cockpit](https://a4-klub.pl/topic/508164-audi-mib2mhi2q-carplayandroid-auto-w-virtual-cockpit-google-maps-i-nawigacja-na-zegarach-p5092-mu1329/)
Jak wszystko ruszy, będzie mi miło, jeśli wrzucisz tam zdjęcie.

## Budowanie ze źródeł

Drzewo źródeł (`tree/`) to mib2q-carplay-rgi LuKi plus zmiany MIBFlow (także jako jedna łatka
względem dokładnego commita LuKi 91e301df).

- **Elementy** (co da się zbudować z tego repozytorium): części natywne toolchainem QNX 6.5
  LuKi w Dockerze (`BUILD_NATIVE.command`), część Java przez `build_jar.sh` (JDK 8). Potrzebne
  są też, **z własnej jednostki albo własnego SDK**: fabryczna biblioteka Java HMI dla Twojej
  wersji (`lsd.jar` z `lsd.jxe`, patrz `jxe2jar` LuKi) i nagłówek QNX Screen
  (`toolchain/qnx65-abi/include/screen/`, SDK QNX 6.5).
- **Pełną paczkę instalacyjną** składa `assemble_200.py` na bazie wcześniejszej paczki MIBFlow
  (baza instalatora, zasoby GEM), której jeszcze nie ma w tym repozytorium. Odtworzenie wydania
  bajt w bajt z samego repozytorium nie jest jeszcze możliwe; jest to w planach.

## Licencja

MIBFlow to wolne oprogramowanie na licencji **GNU General Public License v3.0 lub
nowszej** ([LICENSE](LICENSE)). Informacje o prawach autorskich autorów bazowych projektów
zostają na miejscu. Części pochodzące z oprogramowania auta zachowują warunki ich właścicieli
(patrz NOTICE.md). Audi, MMI, Virtual Cockpit, Apple, CarPlay, iPhone, Google i Android Auto
to znaki towarowe ich właścicieli.
