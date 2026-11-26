#!/usr/bin/env python3
"""MIBFlow 2.x package contract: LuKa MHI2Q-2026-11-04 runtime + MIBFlow layer.

Checks the shipped tree only (no unit needed): payload set, retired 1.x components gone,
audio CRC table == shipped binaries, uninstaller knows every shipped file, GEM menu has no
dead entries, installer/scripts parse, jar carries the MIBFlow layer and the LuKa 10-29 classes.
"""
from pathlib import Path
import os, re, shutil, subprocess, sys, zipfile
# package root: argv[1] / MIBFLOW_PKG (an unpacked WITH_MIB or STANDALONE), else this file's place in a package
R = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('MIBFLOW_PKG', Path(__file__).resolve().parents[2])).resolve()
if not (R / 'VERSION').is_file():
    raise SystemExit('run against an unpacked package: python3 test_mibflow_200.py <WITH_MIB folder> (no VERSION in %s)' % R)
C = R / 'carplay'
G = R / 'mod/menu/carplay_menu/scripts/carplay'
ok = []
def check(cond, msg):
    if not cond:
        raise SystemExit('FAIL: ' + msg)
    ok.append(msg)
def ck(p):
    return tuple(int(x) for x in subprocess.check_output(['cksum', str(p)]).split()[:2])

VER = (R / 'VERSION').read_text().strip()
check(re.fullmatch(r'MIBFlow (2\.\d+\.\d+|1\.\d+(\.\d+)?( beta\d+)?)', VER) is not None, 'VERSION is ' + VER)
esd = (R / 'mod/menu/carplay_menu/mib2q-carplay.esd').read_text()
check(('label "%s"' % VER) in esd, 'GEM title shows ' + VER)

need = ['libcarplay_hook_noaudio.so', 'libcarplay_hook_audio.so', 'libcarplay_apac.so', 'altscreen_render', 'libaa_cluster_hook.so', 'altscreen_render_aa', 'mibflow_slot',
        'carplay_hook.jar', 'carplay_startup.sh', 'carplay_monitor.sh', 'carplay_processes.sh', 'carplay_cleanup.sh',
        'carplay_ncm_cleanup.sh', 'carplay_child.json', 'aa_startup.sh', 'aa_child.json', 'mibflow_audio_lib.sh', 'mibflow_audio_control.sh',
        'deva-ctrl-qc.so.mibflow-audio-patched', 'binpatch.py', 'upmix_lang.py', 'ldzip.py',
        'flag_atlas.rgba', 'scene_masknet_c.bin', 'mibflow_precheck.sh', 'mibflow_variant.txt',
        'ncm/stock/startncm.sh', 'ncm/stock/stopncm.sh', 'ncm/stock/usblauncher_otg.lua',
        'ncm/payload/startncm.sh', 'ncm/payload/stopncm.sh', 'ncm/payload/usblauncher_otg.lua']
PUB = (C / 'MIBFLOW_PUBLIC.txt').is_file()   # 1.0: public (GitHub) package - no Harman binary, made on the unit
if PUB:
    need.remove('deva-ctrl-qc.so.mibflow-audio-patched')
    check(not (C / 'deva-ctrl-qc.so.mibflow-audio-patched').exists() and not list(R.rglob('*.ttf')),
          'public package: no Harman driver, no font files')
check(all((C / n).is_file() for n in need), 'runtime payload complete (%d files)' % len(need))
gone = ['libcarplay_hook.so', 'libaltscreen111_mhi2q.so',
        'libmibflow_maps30.so', 'libmibflow_daynight.so', 'nav_boost', 'root', 'root_payload.list']
check(not any((C / n).exists() for n in gone), 'retired 1.x components not shipped')

# audio CRC table must describe exactly the shipped binaries
lib = (C / 'mibflow_audio_lib.sh').read_text()
def var(n):
    return int(re.search(r'^%s=(\d+)$' % n, lib, re.M).group(1))
for crc, size, f in [('MFA_AUDIO_HOOK_CRC', 'MFA_AUDIO_HOOK_SIZE', 'libcarplay_hook_audio.so'),
                     ('MFA_NOAUDIO_HOOK_CRC', 'MFA_NOAUDIO_HOOK_SIZE', 'libcarplay_hook_noaudio.so'),
                     ('MFA_APAC_CRC', 'MFA_APAC_SIZE', 'libcarplay_apac.so'),
                     ('MFA_SCENE_CRC', 'MFA_SCENE_SIZE', 'scene_masknet_c.bin'),
                     ('MFA_PATCHED_CRC', 'MFA_PATCHED_SIZE', 'deva-ctrl-qc.so.mibflow-audio-patched')]:
    if PUB and f.startswith('deva'):
        check((var(crc), var(size)) == (3581103800, 694904), 'public: audio CRC table keeps the verified on-unit patch result')
        continue
    check(ck(C / f) == (var(crc), var(size)), 'audio CRC table matches %s' % f)
check(var('MFA_OLD_PATCHED_CRC') == 751699153, '1.x 6ch driver still recognised as ours')

# uninstaller removes every shipped runtime file it can identify, and restores LuKa's unit patches
un = (G / 'actions/uninstall/custom.sh').read_text()
for f, dest in [('libcarplay_hook_noaudio.so', 'hooks/'), ('libcarplay_hook_audio.so', 'hooks/'),
                ('libcarplay_apac.so', 'hooks/'), ('altscreen_render', 'hooks/'), ('carplay_startup.sh', 'hooks/'),
                ('carplay_monitor.sh', 'hooks/'), ('carplay_processes.sh', 'hooks/'), ('carplay_cleanup.sh', 'hooks/'),
                ('carplay_ncm_cleanup.sh', 'hooks/'), ('mibflow_audio_lib.sh', 'hooks/'),
                ('mibflow_audio_control.sh', 'hooks/'), ('deva-ctrl-qc.so.mibflow-audio-patched', 'hooks/'),
                ('carplay_hook.jar', 'jars/')]:
    c, s = (3581103800, 694904) if (PUB and f.startswith('deva')) else ck(C / f)
    check(re.search(r'remove_if_ours \S*%s%s %d %d' % (re.escape(dest), re.escape(f), c, s), un) is not None,
          'uninstall knows %s' % f)
for p in ['/mnt/app/eso/bin/apps/smartphone_integrator', '/mnt/app/eso/lib/libairplay.so', '/mnt/app/armle/usr/sbin/mcd',
          '/mnt/system/etc/mcd.conf', '/mnt/system/etc/scripts/startncm.sh', '/mnt/system/etc/usblauncher_otg.lua']:
    check(p in un, 'uninstall restores %s' % p)
code = '\n'.join(l for l in un.split('\n') if not l.lstrip().startswith('#'))
check('.carplay-stock' in code and '*.carplay-stock' not in code and 'find ' not in code,
      'uninstall restores by exact path, never glob/find')

# GEM menu: every script entry exists; no Android Auto / moved settings left
menus = [esd, (G / 'mibflow-menu-pl.txt').read_text(), (G / 'mibflow-menu-en.txt').read_text()]
for m in menus:
    for s in re.findall(r'engdefs/scripts/carplay/([\w.]+\.sh)"', m):
        check((G / s).is_file(), 'menu entry script exists: ' + s)
    check(not re.search(r'/(aa_|mibflow_upmix_|mibflow_phone_map_|mibflow_guidance_(standard|off))', m),
          'menu has no AA / moved entries')
run = (G / 'run.sh').read_text()
check('libcarplay_hook_noaudio.so" ] && { echo "$r"' in run, 'GEM update finds 2.0 releases')
check('phone_map_on' not in run and 'aa_*)' not in run and 'moved to the MMI' not in run, '2.2.1: moved/AA/legacy command tables are gone from run.sh')
check('libcarplay_hook_noaudio.so' in (R / 'mod/custom.sh').read_text(), 'M.I.B. entry recognises a 2.0 card')

# installer copies are identical and parse; every shell script parses
i1 = (R / 'mod/install/custom.sh').read_bytes()
check(i1 == (G / 'actions/install/custom.sh').read_bytes(), 'both installer copies identical')
for sh in [R / 'mod/install/custom.sh', R / 'mod/custom.sh', R / 'mod/menu/custom.sh'] + sorted(C.glob('*.sh')) \
        + sorted(G.glob('*.sh')) + sorted(G.glob('actions/*/custom.sh')):
    r = subprocess.run(['sh', '-n', str(sh)], capture_output=True, text=True)
    check(r.returncode == 0, 'sh -n ' + sh.name + ('' if not r.stderr else ': ' + r.stderr))
inst = i1.decode()
for fn in ['patch_si', 'patch_airplay_decoder', 'patch_mcd', 'patch_mcd_conf', 'patch_ncm', 'patch_otg_cleanup',
           'remove_mibflow1_legacy', 'apply_200_defaults_once', 'mfa_install_prepare']:
    check(re.search(r'^\s+%s\b' % fn, inst, re.M) is not None, 'installer runs ' + fn)

# startup: MIBFlow audio selection on top of LuKa 10-29
st = (C / 'carplay_startup.sh').read_text()
check('mfa_boot_select' in st and 'LD_PRELOAD="$MFA_SELECTED_HOOK"' in st, 'startup selects hook via MIBFlow audio mode')

# jar: MIBFlow layer + LuKa 10-29 classes
z = zipfile.ZipFile(C / 'carplay_hook.jar')
names = set(z.namelist())
for cls in ['com/mibflow/QuickMenu.class', 'com/mibflow/MapGesture.class', 'com/mibflow/InputSurface.class',
            'com/mibflow/FlightLog.class', 'com/mibflow/Features.class', 'com/mibflow/CarPlayDensity.class',
            'com/luka/carplay/connectivity/CarPlaySettingsUi.class', 'com/luka/carplay/core/AltScreenModule.class',
            'com/luka/carplay/tone/SoundControlUi.class']:
    check(cls in names, 'jar has ' + cls)
check(not any(n.startswith('com/mibflow/aa') for n in names), 'jar has no 1.x AA classes (com/mibflow/aa)')
for cls in ['com/luka/carplay/aa/AaBridge.class', 'com/luka/carplay/aa/AaRgState.class',
            'de/audi/app/terminalmode/smartphone/androidauto2/AndroidAuto2ListenerDistributor.class',
            'de/audi/app/terminalmode/smartphone/androidauto2/nav/AndroidAuto2NavHandler.class']:
    check(cls in names, '2.3.0 jar has ' + cls)
for cls in ['de/audi/app/terminalmode/smartphone/androidauto2/AndroidAuto2KeyEventsController.class',
            'com/luka/carplay/aa/AaClusterView.class', 'com/luka/carplay/aa/ClusterGalSink.class',
            'com/luka/carplay/aa/VcMapViewGate.class', 'com/luka/carplay/core/AaRendererWatch.class']:
    check(cls in names, '2.4.0 jar has ' + cls)
blob = b''.join(z.read(n) for n in names if n.endswith('.class'))
check(VER.encode() in blob, 'jar build id ' + VER)
# 2.6.0 presence checks (behaviour is NOT testable on a computer)
check(b'mibflow_aa_quickmenu.off' in blob, '2.6.0: jar has the Android Auto Quick Menu kill marker')
check(b'close: maneuver frame' in blob and b'arrowsHeldAfterClose' in blob and b'stays hidden until the renderer reports one' in blob, '2.6.3: jar has the arrows-plane hold (no time-only release) after a Quick Menu close')
check(b'seq=' in blob and b'aa-renderer-watch' in blob, '2.6.0: jar has the heartbeat seq watcher')
check(b'nanoTime' not in blob, '2.6.4: jar never calls System.nanoTime (the car\'s J9 has none: NoSuchMethodError in 2.6.3, vehicle log 035)')
if shutil.which('javap'):
    out = subprocess.check_output(['javap', '-classpath', str(C / 'carplay_hook.jar'), '-p',
                                   'com.luka.carplay.rgd.RendererServer'], text=True)
    check('publishMibflowMenu' in out and 'mibflowAcquireShared' in out, 'renderer has the Quick Menu bridge')
# ---- 2.0.1 audit fixes ----------------------------------------------------------------------
code = '\n'.join(l for l in un.split('\n') if not l.lstrip().startswith('#'))
check(code.index('LK_PLAN=') < code.index('mfu_lang_restore_preflight || exit 1') < code.index('restore_config_pair ||'),
      'uninstall plans unit-file restore before ANY change')
check('lk_rec" = "$lk_cc $lk_cs $lk_bc $lk_bs"' in code and 'KEEP $lk_f' in code,
      'uninstall restores only files still identical to the MIBFlow record; others kept')
rl = code[code.index('done < "$LK_PLAN"') - 900:code.index('done < "$LK_PLAN"')]
check('exit 1' in rl and 'WARN restore failed' not in code, 'failed/unverified restore stops before runtime removal')
check(code.index('done < "$LK_PLAN"') < code.index('remove_if_ours /mnt/app/root/hooks/'), 'unit restore precedes runtime removal')
check(code.index('carplay-restore.$$" || lk_fail') < code.index('mv -f "$lk_f.carplay-restore.$$" "$lk_f"'),
      'uninstall stages+verifies every stock copy before the first rename (two-phase)')
check('unit_expected "$f" "$exp"' in inst and 'not claimed' in inst, 'installer claims only files proven to be its own patch')
check('HUD-only' not in run and 'hud_normal' not in run and 'hud_only|' not in run and 'hud_only)' not in run, '2.2.1: no HUD-only actions left in run.sh (only the legacy marker clean-up list)')
check(re.search(r'^\s+record_unit_patches \|\|', inst, re.M) is not None and '/mnt/app/root/mibflow_unit_patches.own' in inst,
      'installer records unit-patch ownership (and snapshots it)')
lib2 = (C / 'mibflow_audio_lib.sh').read_text()
sel = lib2[lib2.index('mfa_boot_select() {'):lib2.index('mfa_uninstall_restore() {')]
check('mfa_atomic_word "$MFA_ACTIVE" on ||' not in sel and sel.count('mfa_word_verified "$MFA_ACTIVE"') == 2,
      'audio: pending cleared only after verified active= write')
check(re.search(r'mfa_word_verified "\$MFA_ACTIVE" on; then\s+if \[ "\$MFA_REQUESTED" = on \]; then rm -f "\$MFA_BLOCKED" "\$MFA_PENDING"', sel) is not None,
      'audio: rm pending is inside the verified branch')
if shutil.which('javap'):
    qm = subprocess.check_output(['javap', '-classpath', str(C / 'carplay_hook.jar'), '-p', '-c', 'com.mibflow.QuickMenu'], text=True)
    pc = qm[qm.index('private static void performClose();'):]
    pc = pc[:pc.index('\n\n')]
    check(pc.index('MenuActions.apply') < pc.index('RendererServer.mibflowMenuOff') < pc.index('AltScreenModule.mibflowReconcile'),
          'Quick Menu: guidance OFF applied before renderer release and reconcile')
# ---- 2.0.3: Quick Menu look, loading-screen style, diagnostics ---------------------------------
for f in ['maneuver_render.red', 'mibflow_vc_status.sh']:
    check((C / f).is_file(), '2.0.3 payload has ' + f)
check(not (C / 'maneuver_render').exists() and not (C / 'maneuver_render.classic').exists(), '2.2.1: the 1.3.4 arrows program is not shipped')
for f in ['mibflow_vc_diag.sh']:
    check((G / f).is_file() and f in esd, 'GEM entry + wrapper ' + f)
check('menu_style_red)' in run and 'menu_style_classic' not in run and 'vc_diag)' in run and 'waiting_luka' not in run and 'waiting_mibflow' not in run, 'run.sh handles 2.0.3 commands; beta5: no loading-screen actions')
check(not list(G.glob('mibflow_waiting_*.sh')) and 'mibflow_waiting' not in esd, 'beta5: no loading-screen GEM entries / wrappers')
for t in ['maneuver_render.red', 'mibflow_vc_status.sh']:
    check(re.search(r'\b%s\)' % re.escape(t), inst) is not None or (t + '|') in inst or ('|' + t) in inst, 'installer maps ' + t)
check('mibflow_menu_style' in inst and 'Quick Menu program: RED"' in inst, 'installer applies the red look')
# ---- 2.2.0 menu clean-up (owner's choice 2026-11-10) ------------------------------------------
for f in ['mibflow_menu_style_classic.sh', 'mibflow_menu_style_red.sh', 'mibflow_quickmenu_classic.sh', 'mibflow_quickmenu_on.sh',
          'mibflow_cp_map.sh', 'mibflow_cp_full.sh', 'mibflow_viewfix_on.sh', 'mibflow_viewfix_off.sh',
          'mibflow_maponly_top.sh', 'mibflow_maponly_plain.sh', 'mibflow_maponly_luka.sh', 'lsd.sh']:
    check('/' + f + '"' not in esd, '2.2.0: GEM entry removed ' + f)
check(': > "$QM_ON"' in inst and 'rm -f "$QM_OFF"' in inst, '2.2.0: installer makes the red Quick Menu the left-roller mode')
check('rm -f /mnt/app/root/mibflow_view_refresh.off /mnt/app/root/mibflow_map_only_url' in inst, '2.2.0: installer clears markers of removed options')
check(esd.count('mibflow_hold_fast.sh') == 1 and esd.count('mibflow_hold_slow.sh') == 1 and esd.count('mibflow_hold_native.sh') == 1,
      '2.2.0: roller hold options once, on one screen')
check('hold_fast) rm -f /mnt/app/root/mibflow_menu_hold_slow.on /mnt/app/root/mibflow_hold_native.on' in run
      and 'hold_slow) rm -f /mnt/app/root/mibflow_hold_native.on' in run, '2.2.0: 0.35/0.5 s also leave the stock hold (bug before)')
check(': > /mnt/app/root/mibflow_quickmenu.on' in run and 'menu_style_red >/dev/null' in run, '2.2.0: recommended profile = red Quick Menu')
_en = (G / 'mibflow-menu-en.txt').read_text()
check('/mibflow_lang_pl.sh"' in _en and '/mibflow_lang_en.sh"' not in _en and (G / 'mibflow_lang_pl.sh').is_file(), '2.2.0: EN menu can switch back to Polish (bug before)')
for _f in sorted(G.glob('*.sh')):
    check(_f.name in ('run.sh', 'lsd.sh', 'mibflow_pf_status.sh', 'mibflow_selftest.sh') or ('/' + _f.name + '"') in esd or ('/' + _f.name + '"') in _en, '2.2.0: no unused GEM wrapper ' + _f.name)
c2, s2 = ck(C / 'maneuver_render.red')
check(('remove_if_ours /mnt/app/root/hooks/maneuver_render %d %d' % (c2, s2)) in un, 'uninstall knows the active red program')
check('mibflow_vc_status.sh" save' in (C / 'carplay_monitor.sh').read_text(), 'black box saves the VC summary')
lib3 = (C / 'mibflow_audio_lib.sh').read_text()
check('2. Zaladowany hook (dio)' in lib3 and 'pidin' in lib3, 'audio status shows the hook really loaded')
check(b'mibflow_menu: frame ready' in (C / 'maneuver_render.red').read_bytes(), 'red program carries the new Quick Menu')
check(b'MIBFlow waiting art' not in (C / 'altscreen_render').read_bytes(), 'beta5: renderer carries no MIBFlow loading screen')
for so in ['libcarplay_hook_noaudio.so', 'libcarplay_hook_audio.so']:
    check(b'mibflow_vc_hook.status' in (C / so).read_bytes(), so + ' writes the VC status')
# ---- 2.0.4 audit fixes -----------------------------------------------------------------------
vcs = (C / 'mibflow_vc_status.sh').read_text()
check('grow_f' in vcs and 'BRAK DANYCH' in vcs and 'GAP=4' in vcs and 'sleep $GAP' in vcs, 'VC verdict uses counter growth and tells "no data" apart')
check('OK - w $GAP s' in vcs and 'OK - klatki z telefonu docieraja' not in vcs, 'no "OK" from a single stale sample')
check('maneuver_render.red' in vcs and 'maneuver_render.classic' not in vcs, 'VC summary names the running arrow/menu program')
for so in ['libcarplay_hook_noaudio.so', 'libcarplay_hook_audio.so']:
    check(b'keyframe received after' in (C / so).read_bytes(), so + ': refresh success = keyframe received')
if shutil.which('javap'):
    qm2 = subprocess.check_output(['javap', '-classpath', str(C / 'carplay_hook.jar'), '-p', '-c', 'com.mibflow.QuickMenu'], text=True)
    check('MenuActions.reportResult' in qm2, 'Quick Menu reports the verified OFF outcome')
# ---- 2.0.5 audit fixes -----------------------------------------------------------------------
check('com/mibflow/GuidanceOffProbe.class' not in names and 'com/mibflow/HudBlock.class' not in names and b'/tmp/mibflow_guidance_off.status' not in blob,
      '2.2.1: the guidance-OFF probe and the HUD-only block are not in the jar')
check(b'setting=OFF' in blob and b'visibility: see guidance_off probe' not in blob, 'PRESENCE: Quick Menu OFF report text SAVED')
check('NIE MOZNA OCENIC' in vcs and 'moved "$rw0" "$rw"' in vcs and '"$g0" != "$g1"' in vcs and 'phone-video' in vcs,
      'VC verdict: OK only with real growth, same session, fresh data, phone video shown')
check('mibflow_vc_refresh.status' in vcs and 'mibflow_guidance_off.status' not in vcs, 'VC summary reads the refresh result (no guidance-off probe)')
check('dziala teraz' in vcs and 'mibflow_maneuver_variant' in vcs, 'VC summary shows installed AND running arrow program')
for so in ['libcarplay_hook_noaudio.so', 'libcarplay_hook_audio.so']:
    check(b'/tmp/mibflow_vc_refresh.status' in (C / so).read_bytes(), so + ': refresh result published on every state change')
red = (C / 'maneuver_render.red').read_bytes()
check(b'/tmp/mibflow_maneuver_variant' in red and b' red (LuKa 11-11 + menu)' in red, 'red program reports itself while running')
beh = Path(__file__).resolve().parent / 'test_vc_status_behaviour.py'
if beh.is_file() and (shutil.which('dash') or shutil.which('bash')):
    r = subprocess.run([sys.executable, '-I', '-B', str(beh), str(C / 'mibflow_vc_status.sh')],
                       capture_output=True, text=True, timeout=300)
    check(r.returncode == 0, 'VC diagnostics behaviour on controlled data (unknown/reset/black/stale never OK): '
          + (r.stdout.strip().splitlines() or ['?'])[-1])
# ---- 2.0.6 audit fixes -----------------------------------------------------------------------
check(b'mibflowOpacity' in blob and b'mibflowRecordLock' in blob, 'PRESENCE: opacity recorders in the jar (behaviour: T200)')
check(b'MIBFlowVcStatus' in blob, 'PRESENCE: Java VC status heartbeat thread (behaviour: T200 + vc behaviour test)')
check('raport Javy nie zmienil sie' in vcs and 'NIEPOTWIERDZONY' in vcs and 'OBECNY (z 1.3.4, pid' not in vcs,
      'VC summary: Java freshness checked; unreported running program is "unconfirmed", not guessed')
vi = vcs[vcs.index('# verdict'):]
check(vi.index('moved "$hw0" "$hw"') < vi.index('"$grow_f" = 0') and vi.index('moved "$rw0" "$rw"') < vi.index('"$grow_p" = 0'),
      'VC verdict: freshness checked before any cause is diagnosed')
# ---- 2.0.8 -------------------------------------------------------------------------------------
check(b'fastOffActive' in blob and b'mibflow_fast_guidance_off.on' in blob, 'PRESENCE: fast guidance-OFF test option (behaviour: T200)')
check(not (G / 'mibflow_fastoff_on.sh').exists() and 'mibflow_fastoff_on.sh' not in esd and 'fastoff_on|fastoff_off)' not in run
      and (G / 'mibflow_cluster_plain_on.sh').is_file() and 'cluster_plain_on|cluster_plain_off)' in run
      and 'mibflow_no_shows_instruments.on' in un, 'GEM beta6: fast-OFF test menu entries gone; cluster separate-display test ON/OFF present')
check('mibflow_fast_guidance_off.on' in un, 'uninstall removes the fast-OFF marker')
check('show_save' in run and 'show_save' in vcs and 'moved "$jw0" "$jw"' in vcs and 'age()' not in vcs,
      'VC summary: liveness by stamp change between two samples (no cross-process clock compare)')
check('82*)' in vcs and 'NIE MOZNA OCENIC: nieznany widok VC' in vcs, 'VC summary: Audi map (82) / unknown context never OK')
mon = (C / 'carplay_monitor.sh').read_text()
check('VC_SAVE_N' in mon and 'mibflow_vc_status.sh" save >/dev/null 2>&1 & )' in mon, 'monitor: VC summary in background, every ~5 min')
for so in ['libcarplay_hook_noaudio.so', 'libcarplay_hook_audio.so']:
    check(b'not-started-no-session' in (C / so).read_bytes(), so + ': refresh without session/showUI ends (no endless "requested")')
check(re.search(rb'MIBFlow (2\.\d+\.\d+|1\.\d+(\.\d+)?(-beta\d+)?) red', (C / 'maneuver_render.red').read_bytes()) is not None, 'red program self-reports its version')
rr = subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).resolve().parent / 'run_all_tests.py'), '--self-check'],
                    capture_output=True, text=True, timeout=30)
check(rr.returncode == 0, 'run_all_tests.py runner is usable')
# ---- 2.0.9 -------------------------------------------------------------------------------------
check(b'watchFastOff' in blob, 'PRESENCE: GEM test option re-applied at once by the heartbeat (behaviour: T200)')
check('CZASY NIEPEWNE' not in vcs, '2.2.1: no probe timing text in the VC summary')
check('Works within 2 s' not in run, 'beta6: retired fast-OFF text gone from run.sh')
# ---- 2.1.0 -------------------------------------------------------------------------------------
check(b'writeStatus' in blob and b'com/mibflow/SettingsRequest' in blob, 'PRESENCE: shmem-safe status writer + settings requests (behaviour: T200)')
check(b'menuRows' in blob and b'variant=red' in blob, 'PRESENCE: 5-row menu only when the red program reports itself (behaviour: T200)')
for f in ['mibflow_mappos_left.sh', 'mibflow_mappos_center.sh', 'mibflow_mappos_right.sh', 'mibflow_far_next.sh', 'mibflow_far_road.sh']:
    check((G / f).is_file() and f in esd, 'GEM entry + wrapper ' + f)
check('mappos_left|mappos_center|mappos_right|far_next|far_road|' in run and 'settings_req_done)' in run, 'run.sh: layout / when-far requests')
check(re.search(r'^\s+apply_210_defaults_once \|\|', inst, re.M) is not None and 'carplay_touchpad_dpad.off' in inst
      and 'alt_layout=1 rgi_far=1' in inst, 'installer: one-time 2.1 defaults (touchpad ON, card on top, follow road when far)')
check('[ -f "$HOOKS/maneuver_render.red" ] || { echo "FAILED: red Quick Menu program missing"' in inst and 'Quick Menu program: RED' in inst
      and 'Quick Menu look: CURRENT' not in inst, 'installer: RED Quick Menu is the only program (2.2.1: no CURRENT fallback)')
check('mibflow_settings.req' in un and 'mibflow_210_defaults.done' in un, 'uninstall removes 2.1 request/marker files')
NV = 'MIBFlow ' + (C / 'NATIVE_VERSION').read_text().strip() if (C / 'NATIVE_VERSION').is_file() else VER   # 2.2.0
check(NV.encode() + b' red' in (C / 'maneuver_render.red').read_bytes(), 'red program carries the native build label ' + NV)
check(b'MIBFlowAudiZoom' in blob, 'PRESENCE: hidden Audi map zoom diagnostics')
# ---- 2.1.1 -------------------------------------------------------------------------------------
red = (C / 'maneuver_render.red').read_bytes()
hookn = (C / 'libcarplay_hook_noaudio.so').read_bytes(); hooka = (C / 'libcarplay_hook_audio.so').read_bytes()
check((NV + ' red (LuKa ').encode() in red, 'red program is the %s build (label from release.py)' % NV)
check(b'mibflow_small_cards.off' in hookn and b'mibflow_small_cards.off' in hooka, 'both hooks are the 2.1.1 build (small-view cards opt-in)')
check(b'viewArea-ack' in hookn and b'viewArea-ack' in hooka, 'both hooks carry LuKa 11-04 View re-showUI (viewArea-ack)')
check(b'Apple flight' in (C / 'altscreen_render').read_bytes(), 'altscreen_render is LuKa 11-04 (glass flight)')
check(b'"alt_url"' in blob or b'alt_url' in blob, 'PRESENCE: settings request understands alt_url (behaviour: T200)')
check(b'noteNavOwner' in blob and b'nav_owner=' in blob, 'PRESENCE: passive NAV-owner observer (behaviour: T200)')
check(b'mibflowAudioModePath' in blob, 'PRESENCE: LuKa audio rows also need GEM Audio ON (behaviour: LuKa CarPlaySettingsAvailabilityTest)')
check('cp_map' not in run and 'cp_full' not in run, 'GEM has no own cards switch (MMI / Quick Menu own it); run.sh does not carry one')
check("printf '%s\\n' map >" not in run, 'GEM no longer writes the old map-only word')
check('smallview_map|smallview_center' in run and 'mibflow_small_cards.off' in run, 'run.sh: small-view cards opt-in')
for f in ['mibflow_smallview_map.sh', 'mibflow_smallview_center.sh', 'mibflow_smallview_left.sh', 'mibflow_smallview_right.sh']:
    check((G / f).is_file() and f in esd, 'GEM entry + wrapper ' + f)
check('Informacje na mapie CarPlay' not in esd, 'GEM has no old cards wording')
for f in ['mibflow_eta_on.sh', 'mibflow_eta_off.sh']:
    e = (G / f).read_text()
    check('map)' not in e and 'mibr-alt111-gen2-reacquire' not in e, f + ': only the ETA word, no old map branch')
check(re.search(r'^\s+apply_211_cards_once \|\|', inst, re.M) is not None and 'alt_url=0' in inst,
      'installer: one-time migration GEM cards OFF -> LuKa Ukryte')
check('mibflow_211_cards.done' in un and 'mibflow_small_cards.off' in un, 'uninstall removes 2.1.1 marker files')
check('pidin -p dio_manager env' in lib3 and 'LD_PRELOAD=' in lib3 and '*hook_noaudio.so*' in lib3,
      'audio status reads dio_manager LD_PRELOAD (pidin mem only as 18-char fallback)')
check('Nawigacja wg CarPlay (AppState)' in vcs and 'Karty CarPlay (MMI)' in vcs, 'VC summary shows NAV owner and LuKa cards setting')
ncm = (C / 'ncm/payload/startncm.sh').read_text()
check('NCM_READ_GENERATION}" != "__missing__"' in ncm and 'Generation-aware replacement for the stock MU1316' in ncm,
      'NCM startncm.sh is LuKa 11-04 (cold-boot fast path), still recognised as ours')
check('Sound processing' in (C / 'upmix_lang.py').read_text(), 'MMI texts are LuKa 11-04')
# ---- 2.1.2 -------------------------------------------------------------------------------------
for h, b in (('noaudio', hookn), ('audio', hooka)):
    check(b'mibflow_view_refresh.off' in b and b'mibflow-view-recenter' in b, h + ' hook: re-centre after View (2.1.2)')
    check(b'mibflow_map_only_url' in b and b'maneuverLayout=topAligned' in b, h + ' hook: map-only URL variants (2.1.2)')
check(b'AudiZoom' in blob and b'mibflowKombiZoom' in blob, 'PRESENCE: Audi map zoom kept around the CarPlay map (behaviour: T200 no-op)')
check(b'HUD_ONLY' not in blob and b'MIBFlowHUD' not in blob, '2.2.1: no HUD-only code left in the jar')
check(b'mibflow_menu_hold_slow.on' in blob, 'PRESENCE: Quick Menu hold 0.35 s / 0.5 s (behaviour: T200)')
for f in ['mibflow_hold_fast.sh', 'mibflow_hold_slow.sh', 'mibflow_hold_native.sh']:
    check((G / f).is_file() and f in esd, 'GEM 2.1.2 entry + wrapper ' + f)
# 2.1.7: HUD-only guidance removed from GEM (Kombi draws the VC frame); standard = VC + HUD
for f in ['mibflow_hud_only.sh', 'mibflow_hud_only_v1.sh', 'mibflow_hud_only_v3.sh', 'mibflow_hud_normal.sh']:
    check(f not in esd, '2.1.7: GEM has no HUD-only entry ' + f)
check('mibflow_missed_reset_ts' in (G / 'run.sh').read_text(), '2.1.7: missed-call reset file in the state list')
check(b'mibflow_missed_reset_ts' in blob, '2.1.7: Java persists the VC missed-call reset')
check('hold_fast|hold_slow)' in run and 'viewfix' not in run and 'maponly' not in run, 'run.sh: roller hold actions only (2.2.1: view/map-only variants gone)')
check('Wskazowki tylko na HUD' not in esd, '2.1.7: GEM has no HUD-only label')
for m in ['mibflow_view_refresh.off', 'mibflow_map_only_url', 'mibflow_menu_hold_slow.on', 'mibflow_hud_v1.on', 'mibflow_hud_v3.on']:
    check(m in un and m in inst, 'install TX + uninstall cover ' + m)
# ---- 2.1.3 -------------------------------------------------------------------------------------
for h, b in (('noaudio', hookn), ('audio', hooka)):
    check(b'mibflow_sport_shift.off' in b, h + ' hook: Sport safe frame follows the Sport shift (2.1.3)')
check(b'mibflow_sport_shift.off' in (C / 'altscreen_render').read_bytes(), 'altscreen_render: Sport shift (2.1.3)')
for f in ['mibflow_sportshift_on.sh', 'mibflow_sportshift_off.sh']:
    check((G / f).is_file() and f in esd, 'GEM 2.1.3 entry + wrapper ' + f)
check('sportshift_on|sportshift_off)' in run and 'mibflow_sport_shift.off' in un and 'mibflow_sport_shift.off' in inst, 'run.sh/installer/uninstall: Sport shift marker')
# ---- 2.1.5 -------------------------------------------------------------------------------------
for h, b in (('noaudio', hookn), ('audio', hooka)):
    check(b'mibflow_phys_pct' in b and b'cluster display sent to phone' in b, h + ' hook: VC density profile + negotiated-values log (2.1.5)')
for f in []:   # 2.2.4: VC density options removed from the menu
    check((G / f).is_file() and f in esd, 'GEM 2.1.5 entry + wrapper ' + f)
check('phys_1' not in run.replace('test_phys_', '') and not list(G.glob('mibflow_phys_*.sh')) and 'mibflow_phys_pct' in un and 'rm -f /mnt/app/root/mibflow_phys_pct' in inst, '2.2.4: VC density options gone, installer resets the marker to 100 %')
# ---- 2.7.0: Testowe screen (three independent test options, default OFF) ---------------------------
for f in ['mibflow_test_status.sh', 'mibflow_test_reset.sh', 'mibflow_test_frame_100.sh', 'mibflow_test_frame_125.sh',
          'mibflow_test_frame_133.sh']:
    check((G / f).is_file() and f in esd, 'GEM 2.7.0 Testowe entry + wrapper ' + f)
check(all(m in un and m in inst for m in ('mibflow_frame_pct', 'mibflow_second_maneuver.on')), '2.7.0: uninstall and install clear the test markers (second_maneuver = legacy marker cleanup)')
check(not list(G.glob('mibflow_test_second_*.sh')) and not list(G.glob('mibflow_test_frame_140.sh')) and not list(G.glob('mibflow_test_speed_*.sh')) and not list(G.glob('mibflow_test_compass_*.sh')), 'beta5: second maneuver / 140 % / speed limit / compass tests are gone')
for f in ['mibflow_test_zone_std.sh', 'mibflow_test_zone_low.sh', 'mibflow_test_zone_lower.sh', 'mibflow_test_frame_115.sh', 'mibflow_aa_zone_lower.sh', 'mibflow_test_zone_sd.sh', 'mibflow_cp_reconnect.sh',
          'mibflow_theme_auto.sh', 'mibflow_theme_day.sh', 'mibflow_theme_night.sh',
          'mibflow_aa_size_125.sh', 'mibflow_aa_size_105.sh', 'mibflow_aa_size_150.sh', 'mibflow_aa_size_180.sh', 'mibflow_aa_size_220.sh',
          'mibflow_aa_zone_std.sh', 'mibflow_aa_zone_low.sh', 'mibflow_aa_reconnect.sh']:
    check((G / f).is_file() and f in esd, 'GEM 2.7.2 entry + wrapper ' + f)
check('mf_reconnect()' in run and 'carplay_supervisor.owner' in run and 'aa_supervisor.owner' in run
      and 'theme_day_quiet' in run and 'aa_size_105_quiet' in run and 'aa_cluster.insets' in run,
      'run.sh 2.7.2: theme, AA size/layout (quiet variants for the Quick Menu), reconnect CarPlay/AA')
check('mf_reconnect cp' in run, 'run.sh 2.7.2: tests A/B/D reconnect CarPlay by themselves')
# ---- 1.0 beta3 ------------------------------------------------------------------------------------
check('test_phys' not in run and not list(G.glob('mibflow_test_phys_*.sh')) and 'test_phys' not in esd,
      '1.0 beta3: the old physical-size test is gone (GEM, run.sh)')
for f in ['mibflow_smallview_map.sh', 'mibflow_smallview_center.sh', 'mibflow_smallview_left.sh', 'mibflow_smallview_right.sh']:
    check((G / f).is_file() and f in esd, 'GEM 1.0 beta3 entry + wrapper ' + f)
check(all(m in un and m in inst for m in ('mibflow_small_pos', 'mibflow_show_speedlimit.on', 'mibflow_show_compass.on')) or
      all(m in un for m in ('mibflow_small_pos', 'mibflow_show_speedlimit.on', 'mibflow_show_compass.on')),
      '1.0 beta3: uninstall clears the new markers')
check('mf_reconnect cp || exit 1\n        ;;' in run and 'map_133_quiet' in run,
      '1.0 beta3: Sport shift / loading screen restart the session by themselves')

check('mibflow_aa_daynight.off' in inst and ': > /mnt/app/root/aa_cluster.daynight' in inst,
      '2.7.1 installer: AA day/night default ON unless the user chose always dark')
check(all(m in un and m in inst for m in ('mibflow_safe_low.on', 'mibflow_safe_wide', 'mibflow_aa_daynight.off', 'aa_cluster.dpi',
                                         'aa_cluster.insets', 'mibflow_aa_zone_low.on', 'mibflow_theme')),
      '2.7.1: uninstall/installer know the new markers')
check('de/audi/app/terminalmode/NightDayModeHandler.class' in z.namelist() and
      b'AaClusterTheme' in z.read('de/audi/app/terminalmode/NightDayModeHandler.class'),
      '2.7.1 jar: NightDayModeHandler publishes the MMI day/night design for AA')
check(b'DisplayPrefs' in z.read('de/audi/app/terminalmode/NightDayModeHandler.class') and
      'com/mibflow/DisplayPrefs.class' in z.namelist(), '2.7.2 jar: manual day/night through DisplayPrefs (auto = stock)')
for h, b in (('noaudio', hookn), ('audio', hooka)):
    check(b'mibflow_safe_%s' in b and b'mibflow_safe_low.on' in b, h + ' hook: map zones test (2.7.1)')
check('mibflow_frame_pct' in run and 'second_maneuver' not in run, 'run.sh 2.7.0: test markers handled')
check('Testowe MIBFlow' in esd or 'Tests MIBFlow' in esd, 'GEM 2.7.0: screen Testowe present')
for h, b in (('noaudio', hookn), ('audio', hooka)):
    check(b'mibflow_frame_pct' in b, h + ' hook: more-map frame profile (2.7.0)')
for _h in (hookn, hooka):     # 2.2.0 natives
    if NV.split()[1].startswith('1.') or tuple(int(x) for x in NV.split()[1].split('.')) >= (2, 2, 0):   # 1.x = after the 2026-11-14 renumbering
        check(b'MIBFlow diag: %s' in _h, '2.2.0: hook logs the per-session MIBFlow settings line (WARN)')
_skips = [n for n, t in (('javap (3 jar class checks)', 'javap'), ('dash/bash (VC status behaviour)', None)) if (t and not shutil.which(t)) or (t is None and not (shutil.which('dash') or shutil.which('bash')))]
print('PASS %s package contract (%d checks)%s' % (VER, len(ok), (' - SKIPPED (tool missing): ' + ', '.join(_skips)) if _skips else '; SKIPPED: none'))

# ---- 1.0 beta4 ---------------------------------------------------------------------------------------------------
import subprocess as _sp
_tab = C / 'MIBFLOW_PAYLOAD.cksum'
check(_tab.is_file(), 'beta4: payload checksum table shipped')
_bad = []
for _l in _tab.read_text().splitlines():
    _c, _z, _n = _l.split(' ', 2)
    if not (C / _n).exists():
        # the public packages carry no Harman-derived/red binaries; the installer skips missing table entries
        check((C / 'MIBFLOW_PUBLIC.txt').exists() and (_n.startswith('deva-ctrl-qc') or _n == 'maneuver_render.red'),
              'beta4: payload table lists a file missing from a non-public package: ' + _n)
        continue
    _r = _sp.check_output(['cksum', str(C / _n)]).split()
    if _r[0].decode() != _c or _r[1].decode() != _z:
        _bad.append(_n)
check(not _bad, 'beta4: every file in MIBFLOW_PAYLOAD.cksum matches the real cksum' + (' (bad: %s)' % _bad if _bad else ''))
_ins = (R / 'mod/install/custom.sh').read_text()
check('verify_payload || ' in _ins and 'apply_public_marker || ' in _ins and 'mibflow_eta.on\n/mnt/app/root/mibflow_missed_reset_ts' in _ins
      and 'copy of $f is not identical' in _ins, 'beta4: installer verifies the payload, compares every copy, snapshots eta marker, marker inside the transaction')
_gem = (R / 'mod/menu/custom.sh').read_text()
check('gem_restore' in _gem and 'rm -rf "$DST" && mv "$STAGE"' not in _gem, 'beta4: GEM menu update keeps the old menu until the new one is in place')
for f in ['mibflow_aa_turncard_on.sh', 'mibflow_aa_turncard_off.sh']:
    check((G / f).is_file() and f in esd, 'GEM beta4 entry + wrapper ' + f)
check('aa_cluster.turncard' in un and 'aa_cluster.turncard' in inst, 'beta4: installer/uninstaller know the AA turncard marker')
check(b'aa_cluster.turncard' in (C / 'libaa_cluster_hook.so').read_bytes(), 'beta4: AA hook carries the turncard option')
check('screen Ekran MIBFlow' in esd or 'Ekran MIBFlow' in esd, 'beta4: GEM has a separate Display screen')
check('Dzwiek MIBFlow' in esd and 'Ekran_i_dzwiek' not in esd, 'beta4: GEM has a separate Sound screen, the combined one is gone')
try:
    jar_bytes_aa = zipfile.ZipFile(C / 'carplay_hook.jar').read('de/audi/app/terminalmode/smartphone/androidauto2/AndroidAuto2DSIManager.class')
except KeyError:
    jar_bytes_aa = b''
check(esd.count('mibflow_aa_size_105.sh') == 1, 'beta4: VC AA size options only in the Android_Auto screen (not duplicated)')
for _n in ('stock','202','220','240','260','280','status'):
    check('mibflow_aa_main_%s.sh' % _n in esd, 'beta4: AA MMI density entry ' + _n)
check('aa_main_density_mm' in un and 'aa_main_density_mm' in inst, 'beta4: installer/uninstaller know the AA MMI density marker')
check(b'com/mibflow/AndroidAutoDensity' in jar_bytes_aa, 'beta4: jar patches AndroidAuto2DSIManager through AndroidAutoDensity')
