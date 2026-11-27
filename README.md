# MIBFlow

## Audi MIB2/MHI2Q – CarPlay and Android Auto on the Virtual Cockpit
### Google Maps, Waze and turn-by-turn arrows on the cockpit and HUD – MIBFlow 1.0.3 [P5092 / P5152 / MU1329]

🇵🇱 [Polska wersja: README_PL.md](README_PL.md)

> **Version: MIBFlow 1.0.3.** Built and tested on a 2017 Audi A4 Allroad B9 with
> MHI2Q_ER_AUG22_P5092 / MU1329 (Virtual Cockpit + HUD) – I drive with it every day.
> Other firmware versions are not supported or tested. You install at your own risk –
> read *Important* and *Safety*.

**This is what it looks like in my car:**

| | |
|---|---|
| ![Google Maps from CarPlay on the cockpit](images/carplay_google_maps.jpg) | ![Apple Maps from CarPlay on the cockpit](images/carplay_apple_maps.jpg) |
| CarPlay maps – Google Maps | CarPlay maps – Apple Maps |
| ![Google Maps from Android Auto on the cockpit](images/android_auto_google_maps.jpg) | ![Yanosik from CarPlay in the sport view](images/carplay_yanosik_sport.jpg) |
| Google Maps on Android Auto | Yanosik on CarPlay |

---

## What does it actually give you?

From the factory, Apple CarPlay and Android Auto in an Audi with MIB2/MHI2Q only work on the
centre MMI screen. With MIBFlow installed, the navigation from your phone also shows up on
the **Virtual Cockpit and HUD**.

In practice you get:

- **your phone's map on the Virtual Cockpit**: Google Maps, Waze, Yanosik, Apple Maps (in
  CarPlay and Android Auto),
- **turn-by-turn arrows from your phone on the cockpit and HUD**, including lane guidance,
- **a Quick Menu on the cockpit**: hold the left steering-wheel roller and, without digging
  through menus, change the map, arrows and theme – and in Android Auto also the map zoom,
- **switching the cockpit** between your phone's map and the factory Audi map,
- **5.1 sound in CarPlay** (optional, based on LuKa's work – this only works on systems with
  an **external B&O or Bose amplifier**),
- CarPlay and Android Auto on the MMI screen **keep working as normal**.

You don't add any module or screen and you don't replace the MMI. Everything runs in
software on the factory unit.

**Note:** this package does not enable CarPlay or Android Auto from scratch. If Audi
Smartphone Interface does not work in your car, this package will not make it work. It only
extends a CarPlay / Android Auto that already works to the **Virtual Cockpit**.

## Which firmware does it run on?

The package is built and tested on:

```
MHI2Q_ER_AUG22_P5092
MU 1329
```

I have exactly this firmware and drive with it every day.
The car model matters less than the MMI unit version, so don't go by whether someone has an
A4 B9, an A5 or a Q5. What counts is what the **MMI version information** says.

## 1. Check your firmware version

Open the red menu (instructions with a video are in the
[forum thread](https://a4-klub.pl/topic/508164-audi-mib2mhi2q-carplayandroid-auto-w-virtual-cockpit-google-maps-i-nawigacja-na-zegarach-p5092-mu1329/))
and check two entries:

- **Software train:** `MHI2Q_ER_AUG22_P5092`
- **MU Software:** `1329`

If you have exactly **P5092 + MU1329** – you can use the package.
**P5152 + MU1329** is accepted too: it runs the same main unit software as P5092 (checked file by
file on a P5152 car), and a P5152 owner has confirmed it works there just like on P5092.
If you have a different version – **don't install it just to try**. Best update the MMI
(instructions are on the forum) or post a photo and we'll check. The installer checks the
version itself anyway and changes nothing on any other one.

## 2. Download

Everything is shared **for free**.

- **Here, under [Releases](../../releases):** `MIBFlow_<version>_GITHUB_P5092_P5152_MU1329.zip` –
  MIBFlow on its own, without M.I.B. (M.I.B. is a separate project, so it isn't published
  here). Check the SHA-256 from the release description.
- **The package with M.I.B. included + a step-by-step guide** (install, settings, uninstall
  and what to do when something doesn't work): send me a private message on the forum and
  attach a **photo of "Version information"** or just the version number from the red menu
  right away. If I see `MHI2Q_ER_AUG22_P5092` / `MU 1329` – I'll send you the package.

## 3. Installation

**Before you start:**

- install only on **MHI2Q_ER_AUG22_P5092 (or P5152) / MU 1329** – don't try it on any other version,
- **if you had another package before – you must uninstall it first** with its own
  uninstaller, otherwise my installer won't let the installation through,
- read the guide once in full and go step by step,
- make sure you have **stable power** if your battery is weak (simplest: do it with the
  engine running).

**Install:**

1. Prepare an SD card in **FAT32** with M.I.B. (if you don't have M.I.B. yet: install it
   from the card first via **Red Menu → Update → SD1**).
2. Copy the `carplay` and `mod` folders from the MIBFlow package to the **root of the card**
   (the M.I.B. files stay).
3. **Green menu (NAV + RADIO) → `M.I.B.` → `advanced_settings` → `run_custom_script` →
   select and confirm `Run /mod/custom.sh from m.i.b. SD`.** Wait until the install ends –
   you may scroll, press nothing else. The end is `Result: OK` and
   `… custom.sh execution finished!`.
4. Unplug the phone and restart the MMI – hold **NAV/MAP + RADIO + the centre touchpad
   button** for a few seconds.
5. After the restart, **MIBFlow** appears on the GEM main list.

If you already have the green menu with M.I.B. – skip the M.I.B. install and go straight to
step 3.

Later versions install from the menu: **GEM → MIBFlow → Service → Update MIBFlow from SD**.

**Audio note.** The public package contains no Harman file. The optional 6-channel driver
("Audio LuKa") is made during installation from **your own** factory file (recognised by
signature, verified by checksum). If that isn't possible, the installation continues and
that option is simply unavailable (factory audio).

## 4. Everyday use

### First start

- Connect the phone with a cable. CarPlay / Android Auto starts on the MMI as usual.
- On the cockpit, switch to the map (navigation) tab. The **VIEW** button switches between
  the large and small view.
- Your phone's map appears on the cockpit. When you navigate, arrows appear on the cockpit
  and on the HUD.

![Quick Menu on the cockpit](images/quick_menu.jpg)

### Quick Menu on the cockpit

- **Open:** on the map tab in the large view, hold the **left roller** on the steering
  wheel (about 0.35 s).
- **Pick an entry:** turn the roller up / down.
- **Change:** click the roller. The menu closes and the selected entry moves to its next
  value. To change something again, open the menu again.
  Exception: **MAP ZOOM** in Android Auto – a click changes the level and the menu stays
  open (see below).
- **Close without changes:** hold the roller again.
- The menu only works in the **large map view**. It won't open in the small views (Sport /
  Classic).
- The roller hold time is set in **GEM → MIBFlow → Controls**.

**Quick Menu entries (CarPlay):**

- VC MAP – PHONE / AUDI: the phone's map or the factory Audi map,
- GUIDANCE – VC+HUD / OFF: the phone's arrows on the cockpit and HUD,
- MAP CARDS – HIDDEN / SHOWN: CarPlay maneuver cards on the map while navigating,
- CARD POS. – LEFT / CENTER / RIGHT: where the cards and the arrival time sit,
- WHEN FAR – NEXT TURN / ROAD: for a distant turn, show the next maneuver or a straight arrow,
- THEME – AUTO / DAY / NIGHT: AUTO follows the MMI,
- SMALL VIEW – MAP / CENTER / LEFT / RIGHT: what to show in the small cockpit views.

"More map" (STANDARD / MAP +33%) is in **GEM → MIBFlow → CarPlay** – after a change CarPlay
reconnects by itself. Also there: **"Map in the cluster window" 150 / 175 / 200 / 240 %** – in the
Classic and Sport views the whole phone picture goes into the visible map window (much more map,
smaller text); the small-gauge view stays at +33%.

**Quick Menu entries (Android Auto):**

- VC MAP, GUIDANCE, THEME – same as in CarPlay (the theme changes at once, on the cockpit
  too),
- MAP ZOOM – −1 / NORMAL / +1 / +2 / +3: how close the map on the cockpit is. A click
  changes the level, the menu stays open and shows a note that **AA reconnects after the
  menu**. You can click several times – AA reconnects only once, about 1 s after the menu
  closes. If AA doesn't come back, plug the phone in again.
- LAYOUT – NORMAL / LOWER: the map sits lower on the cockpit (changes at once).

### CarPlay settings in the MMI

**Menu → Settings → Connection manager** → highlight **Audi smartphone interface** → turn
the knob **to the right**. There you find:

- Maps on the instrument cluster (phone map on the cockpit on/off),
- Route guidance (arrows on the cockpit and HUD),
- Cards on the map while navigating, Maneuver card position, Next maneuver preview,
- Console keys open CarPlay (off by default, turn on in the MMI or GEM: NAV → map, MEDIA → player, TEL → phone;
  the same in Android Auto; RADIO always stays the radio),
- Spatial Audio and UpMix (sound).

The Quick Menu, the MMI and GEM change the same settings, so use whichever you like.

### Green menu (GEM) → MIBFlow

The less frequently changed options – and everything that can be switched anywhere else.

- **MIBFlow main** – version, what is switched on, **Restore recommended settings**, menu
  language,
- **CarPlay** – map and arrows on the cockpit, cards, theme, badge position, small views,
  Sport view, arrival time, more map, map zones, refresh the map, reconnect CarPlay,
- **Android Auto** – status, theme, map zoom, map layout, turn card, AA Quick Menu on/off,
  reconnect, console keys, MIBFlow off for AA,
- **Controls** – roller hold time, touchpad gestures in CarPlay, short Voice press = Siri /
  Google Assistant (on by default),
- **Display** – size of CarPlay and Android Auto on the MMI screen,
- **Sound** – 5.1 audio (CarPlay only, meant for systems with an external B&O or Bose
  amplifier, off by default), UpMix, Spatial Audio,
- **Tests** – experiments (e.g. Altscreen),
- **Service** – logs, update from SD, uninstall. If you have a problem – please send me the
  logs (see *Package / help*).

### How to make CarPlay smaller on the MMI screen

1. **GEM → MIBFlow → Display.**
2. Pick a size, e.g. **"CarPlay: 220x103 mm – vehicle tested"**. The bigger the number, the
   smaller the icons and the more content on the screen. "Stock" is the factory size.
3. Unplug and plug the phone back in.

Android Auto works the same way with the **"AA on MMI: …"** entries. AA reconnects by itself
(up to about 40 s).

### Phone, Siri and controls

- Calls, music and messages work as before.
- **Siri / Google Assistant:** a short press of the voice button on the steering wheel
  starts the phone's assistant (default). Prefer the Audi assistant on a short press?
  **GEM → MIBFlow → Controls → Short Voice …: ON/OFF**.
- **MMI touchpad:** swipe to move around CarPlay (on/off in **GEM → Controls**).
- **Console keys** NAV / MEDIA / TEL can open CarPlay / Android Auto screens – off by
  default, turn on in **GEM** (CarPlay also in the MMI CarPlay settings).
- Something stuck on the cockpit? **GEM → MIBFlow → CarPlay → Refresh the cluster map now** or
  **Reconnect CarPlay (no unplugging)** – no unplugging needed.
- Want the defaults back? **GEM → MIBFlow → Restore recommended settings**.

## 5. FAQ

**Have a previous package installed?**
You must uninstall it with its own uninstaller (MIBSI etc.). Exception: LuKa's package –
MIBFlow installs on top of it without uninstalling.

**How do I update MIBFlow when a new version comes out?**
Later versions install from the menu: **GEM → MIBFlow → Service → Update MIBFlow from SD**.

**How do I uninstall?**
**GEM → MIBFlow → Service → Uninstall MIBFlow.** It restores the original files.

## Known limitations

- Changing the Android Auto map zoom needs an AA reconnect, which takes from 4 to about
  40 s. Sometimes it doesn't come back by itself – then unplug and plug the cable back in.
  That's how Android Auto works: the phone takes the map size only when it connects.
- In Android Auto the scroll roller (zoom) doesn't work – that's an Android Auto limitation,
  not MIBFlow's. That's why the zoom is in the Quick Menu. I expect Google to add it
  eventually.
- In CarPlay, the missed-call exclamation mark next to the phone on the cockpit only shows
  calls missed during the current phone connection; just viewing the call list on the
  cockpit doesn't clear it.
- The top card in the small cockpit views can stay empty (cosmetic).
- Wireless adapters are a lottery – one works, another doesn't, and they don't have full
  functionality either. Worth adding: in the community this mod has already been confirmed
  working wirelessly WITHOUT AN ADAPTER – over the car's factory WLAN and BT.

## Important

<u>This is not official Audi software or an Audi update.</u>
Files of the factory MMI unit are modified, so everyone installs it **at their own risk**.
I am not the author of this modification, I'm simply sharing what worked for me, and I take
no responsibility for what works for you and what doesn't.
It works for me and I use it normally, but I can't guarantee how every unit will behave –
especially if other modifications were made to it before.

MIBFlow is not affiliated with or endorsed by Audi, Volkswagen, Harman, e.solutions, Apple
or Google.

## Safety

- Install and test **while parked**, with stable power (engine running or a charger).
- Keep a backup of your SD card and know how to uninstall.
- Never use the green menu while driving.
- **Don't upload the whole `MIBFlow_logs` folder publicly** (older versions: `carplay_logs`) –
  it can contain your VIN, phone names, device addresses and session data. Describe the
  problem in an issue and attach files only when someone asks for them, after checking
  them – or send the archive privately. A public install never puts factory binaries or
  crash dumps into the logs; a private/other install may.

## Credits

MIBFlow builds on the work of other people – huge thanks to them:

- **LuKa** – [mib2q-carplay-rgi](https://github.com/luka-dev/mib2q-carplay-rgi) (CarPlay on
  the cockpit, 5.1 audio): the CarPlay hook, guidance on the cockpit and HUD, renderers, the
  Java patch, the installer, `binpatch.py` and most of the knowledge,
- **wasimlhr** and **chopinwong01** – Android Auto
  ([mib2q-android-auto-cluster](https://github.com/wasimlhr/mib2q-android-auto-cluster),
  based on [mhi2-android-auto-video-vc](https://github.com/chopinwong01/mhi2-android-auto-video-vc),
  OneB1t / chopinwong01),
- **kamgurgul** – the Android Auto port ([mib2q-carplay](https://github.com/kamgurgul/mib2q-carplay))
  and the MMI day/night handling for the AA map,
- **Mr-MIBonk** – M.I.B. (a separate project, not part of this repository),
- tools: [qnx65-armv7-toolchain](https://github.com/luka-dev/qnx65-armv7-toolchain) and
  [jxe2jar](https://github.com/luka-dev/jxe2jar) (LuKa); FFmpeg 6.1.5 (LGPL-2.1-or-later,
  H.264 decoder statically linked into `altscreen_render_aa`), stb_image (public domain /
  MIT); ideas (no code) from fifthBro's mh2p-cluster.

I prepared and tested the whole thing for our firmware. I also added my own parts: the
Quick Menu, settings, the installer and diagnostics.

Details: [NOTICE.md](NOTICE.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Package / help

The package is meant for:

```
MHI2Q_ER_AUG22_P5092
MU 1329
```

**I share the whole thing for free.** Various links can be found online in smaller groups;
I share a solution that definitely works and that I have tested myself.

**If something doesn't work:** GEM → MIBFlow → Service → **"Save full logs to SD"** and
send me what ends up on the SD card in the `MIBFlow_logs` folder, together with a short
description – I'll see what's going on (preferably privately, see *Safety*).

Forum thread (Polish): [a4-klub.pl – Audi MIB2/MHI2Q CarPlay/Android Auto in the Virtual Cockpit](https://a4-klub.pl/topic/508164-audi-mib2mhi2q-carplayandroid-auto-w-virtual-cockpit-google-maps-i-nawigacja-na-zegarach-p5092-mu1329/)
Once everything works, I'd be glad if you posted a photo there.

## Building from source

The source tree (`tree/`) is LuKa's mib2q-carplay-rgi plus the MIBFlow changes (also as a
single patch file against the exact LuKa commit 91e301df).

- **Components** (what you can rebuild from this repository): native parts with LuKa's
  QNX 6.5 toolchain image in Docker (`BUILD_NATIVE.command`), the Java part with
  `build_jar.sh` (JDK 8). You also need, from **your own unit or your own SDK**: the factory
  HMI Java library of your train (`lsd.jar` from `lsd.jxe`, see LuKa's `jxe2jar`) and the
  QNX Screen header (`toolchain/qnx65-abi/include/screen/`, QNX 6.5 SDK).
- **A complete install package** is assembled by `assemble_200.py` on top of an earlier
  MIBFlow package (installer base, GEM resources) that is not part of this repository yet.
  Reproducing a release byte for byte from this repository alone is not possible yet; that
  is planned.

## License

MIBFlow is free software under the **GNU General Public License v3.0 or later**
([LICENSE](LICENSE)). Copyright notices of the upstream authors stay in place. Parts derived
from the vehicle's firmware keep their owners' terms (see NOTICE.md). Audi, MMI, Virtual
Cockpit, Apple, CarPlay, iPhone, Google and Android Auto are trademarks of their owners.
