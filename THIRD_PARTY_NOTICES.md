# Third-party notices — MIBFlow

| Component | Where in MIBFlow | License / status |
| --- | --- | --- |
| MIBFlow (this project) | all MIBFlow changes; files without another notice | GPL-3.0-or-later, see `LICENSE` |
| [luka-dev/mib2q-carplay-rgi](https://github.com/luka-dev/mib2q-carplay-rgi) (LuKa, @LuKa_dev), base commit `91e301df` | the base of the whole tree: CarPlay hook (`libcarplay_hook_*.so`), route guidance, `maneuver_render`, `altscreen_render`, `carplay_hook.jar`, the `carplay_*.sh` scripts, the installer, `binpatch.py`; files marked `Copyright (c) LuKa (@LuKa_dev)` | GPL-3.0-or-later (upstream `LICENSE` and `NOTICE.md`, kept in `tree/`); keep the copyright lines when redistributing |
| [wasimlhr/mib2q-android-auto-cluster](https://github.com/wasimlhr/mib2q-android-auto-cluster) | Android Auto: `aa_port/aa_hook` (`libaa_cluster_hook.so`), `aa_port/altscreen_render` (`altscreen_render_aa`), `com.luka.carplay.aa` and the rebuilt `androidauto2` classes in `carplay_hook.jar` | GPL-3.0-or-later |
| [chopinwong01/mhi2-android-auto-video-vc](https://github.com/chopinwong01/mhi2-android-auto-video-vc) (OneB1t / chopinwong01) | receiver protocol injection the Android Auto hook adapts | GPL-3.0 |
| [kamgurgul/mib2q-carplay](https://github.com/kamgurgul/mib2q-carplay) | the Android Auto port MIBFlow started from; `de.audi.app.terminalmode.NightDayModeHandler` (MMI day/night for the Android Auto map) | GPL-3.0-or-later |
| [luka-dev/qnx65-armv7-toolchain](https://github.com/luka-dev/qnx65-armv7-toolchain), [luka-dev/jxe2jar](https://github.com/luka-dev/jxe2jar) | build tools (not shipped in the install package) | see their repositories |
| [FFmpeg](https://ffmpeg.org) 6.1.5 | H.264 decoder and parser, statically linked into `altscreen_render_aa` | LGPL-2.1-or-later, see `licenses/FFmpeg-COPYING.LGPLv2.1` |
| [stb_image](https://github.com/nothings/stb) (Sean Barrett) | cover-art decoding in `libcarplay_hook_*.so` | public domain / MIT |
| OpenMAX IL headers (The Khronos Group) | `tree/toolchain/qnx65-abi/include/OMX/` (build only) | MIT-style license in each file |
| OSGi API jars (Apache 2.0), OW2 ASM 9.7 (BSD-3-Clause) | `tree/toolchain/java/` (build only, unchanged from Maven Central) | `licenses/OSGi-Apache-2.0.txt`, `licenses/ASM-BSD-3-Clause.txt` |
| Audi / e.solutions HMI classes | modified `de.audi.*` / `de.esolutions.*` classes inside `carplay_hook.jar` and `tree/java_patch/de/`, `tree/mibflow_classes/` | derived from the vehicle's own firmware; the stock parts remain their owners'; the GPL covers only the changes |
| Harman audio driver `deva-ctrl-qc.so` | **not shipped** in the public package; the optional 6-channel driver is patched on the unit from the unit's own file (`binpatch.py`, by signature, checksum-verified) | Harman |
| Cockpit fonts (AudiType) | `tree/maneuver_render/resources/fonts/` (as in the upstream base), used by `maneuver_render` | their owner |
| QNX Screen header, factory HMI library (`lsd.jar`) | **not included**; needed only to build from source (see README) | their owners |
| Quick Menu bitmaps | rendered by MIBFlow's `qmenu_bake.py` and baked into `maneuver_render` | images: MIBFlow; the font used to draw them belongs to its owner |

Not included and never redistributed by MIBFlow's public packages: M.I.B. – More Incredible Bash
(separate project, install it yourself), AmbientFX, factory firmware files.

## FFmpeg (LGPL)

`altscreen_render_aa` links a minimal static FFmpeg 6.1.5 (H.264 decoder and parser only, no GPL parts).
Source: <https://ffmpeg.org/releases/ffmpeg-6.1.5.tar.gz> (SHA-256 in `tree/scripts/build_aa_native.sh`).
The exact configuration and the build that links it are in `tree/scripts/build_aa_native.sh`, so
`altscreen_render_aa` can be rebuilt (and so relinked) against a modified FFmpeg: the complete source of
`altscreen_render_aa` is in this repository under the GPL.

Written offer (LGPL-2.1 section 6): for three years from the date of each MIBFlow release, the MIBFlow
maintainers will provide the complete corresponding FFmpeg 6.1.5 source used for that release on request
(open an issue in the MIBFlow repository), at no more than the cost of providing it.
