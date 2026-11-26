#!/usr/bin/env python3
"""MIBFlow 2.0.0 install / upgrade / uninstall on a fake MMI unit in a DISPOSABLE Linux container.

The unit is built under the real /mnt (/mnt/app, /mnt/system, /mnt/persist) from the owner's
car config captures (MIBFlow logs: smartphone_integrator.json, dio_manager.json, pf*.conf, NCM
scripts), LuKa's stock P5092 deva driver and a synthetic lang_data.zip.  Binaries the patchers
recognise by signature (SI, libairplay, mcd) are dummies, so those patchers must leave them alone.
/bin/sh is pointed at bash for the run (QNX sh is ksh: 16#xx arithmetic), micropython = python3.

  MIBFLOW_SANDBOX=1 python3 test_install_sandbox_200.py <WITH_MIB 2.0> <unit fixture dir> <stock deva> [<WITH_MIB 1.3.4>]
"""
import hashlib, os, shutil, subprocess, sys, tempfile
from pathlib import Path

if os.environ.get('MIBFLOW_SANDBOX') != '1' or os.geteuid() != 0:
    print('SKIP (needs MIBFLOW_SANDBOX=1 and root in a throw-away container: it writes /mnt and /bin/sh)')
    raise SystemExit(0)
PKG, CFGD, DEVA = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
OLD = Path(sys.argv[4]) if len(sys.argv) > 4 else None
sys.path.insert(0, str(PKG / 'carplay'))
import ldzip  # noqa: E402

T = Path(tempfile.mkdtemp(prefix='mibflow200-'))
fails = []
def must(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

MP = T / 'micropython'
MP.write_text('#!/bin/bash\n[ "$1" = -X ] && shift 2\nexec python3 "$@"\n')
MP.chmod(0o755)
E2P_T = T / 'e2p_train'
E2P_T.write_text("#!/bin/bash\nprintf '0x000003a0 '; printf 'MHI2Q_ER_AUG22_P5092\\0\\0\\0\\0\\0' | od -An -tx1 | tr -s ' \\n' ' '; echo\n")
E2P_M = T / 'e2p_mu'
E2P_M.write_text("#!/bin/bash\nprintf '0x000003b9 '; printf '1329' | od -An -tx1 | tr -s ' \\n' ' '; echo\n")
E2P_A = T / 'e2p_amp'
E2P_A.write_text("#!/bin/bash\necho '0x000000fc 02'\n")   # B&O external amplifier
for f in (E2P_T, E2P_M, E2P_A):
    f.chmod(0o755)

def table(n, off='Off'):
    s = ['s%d' % i for i in range(n)]
    s[303] = off
    return ldzip.d_pack(s, bytearray(n))

STOCK = {}
def unit():
    for d in ('/mnt/app', '/mnt/system', '/mnt/persist'):
        shutil.rmtree(d, ignore_errors=True)
    for p in glob_tmp():
        p.unlink()
    for d in ['mnt/app/eso/hmi/lsd/jars', 'mnt/app/eso/hmi/engdefs', 'mnt/app/eso/bin/apps', 'mnt/app/eso/lib',
              'mnt/app/armle/lib/dll', 'mnt/app/armle/usr/sbin', 'mnt/app/root', 'mnt/system/etc/eso/production',
              'mnt/system/etc/scripts', 'mnt/persist/var/app']:
        Path('/' + d).mkdir(parents=True, exist_ok=True)
    prod = Path('/mnt/system/etc/eso/production')
    shutil.copy2(CFGD / 'smartphone_integrator.json', prod)
    shutil.copy2(CFGD / 'dio_manager.json', prod)
    for f in ('pf.conf', 'pf.ecm0.conf', 'usblauncher_otg.lua'):
        shutil.copy2(CFGD / f, '/mnt/system/etc/' + f)
    for f in ('startncm.sh', 'stopncm.sh'):
        shutil.copy2(CFGD / f, '/mnt/system/etc/scripts/' + f)
    shutil.copy2(DEVA, '/mnt/app/armle/lib/dll/deva-ctrl-qc.so')
    for p, fx, n in [('/mnt/app/eso/bin/apps/smartphone_integrator', 'smartphone_integrator.bin', 4096),
                     ('/mnt/app/eso/lib/libairplay.so', 'libairplay.so', 2048), ('/mnt/app/armle/usr/sbin/mcd', None, 1024)]:
        if fx and (CFGD / fx).is_file():
            shutil.copy2(CFGD / fx, p)      # a real stock binary: its patcher must apply
        else:
            Path(p).write_bytes(os.urandom(n))   # unknown build: its patcher must leave it alone
    Path('/mnt/system/etc/mcd.conf').write_text('# not the P5092 mcd.conf\n')
    names, meta, raw = [], {}, {}
    for name, body in [('resources/HMIToneEvoHigh/strings_pl_PL.data', table(897, 'Wyl.')),
                       ('resources/HMIConnectivityEvoHigh/strings_pl_PL.data', table(1228)),
                       ('resources/HMICarEvoHigh/strings_pl_PL.data', table(400))]:
        names.append(name); raw[name] = body; meta[name] = (0, ldzip.crc32(body), len(body))
    Path('/mnt/app/eso/hmi/lsd/jars/lang_data.zip').write_bytes(ldzip.zip_write(names, meta, raw))
    STOCK.clear()
    for p in watched():
        STOCK[p] = sha(p)

def watched():
    return ['/mnt/system/etc/eso/production/smartphone_integrator.json', '/mnt/system/etc/eso/production/dio_manager.json',
            '/mnt/system/etc/pf.conf', '/mnt/system/etc/pf.ecm0.conf', '/mnt/system/etc/usblauncher_otg.lua',
            '/mnt/system/etc/scripts/startncm.sh', '/mnt/system/etc/scripts/stopncm.sh',
            '/mnt/app/armle/lib/dll/deva-ctrl-qc.so', '/mnt/app/eso/bin/apps/smartphone_integrator',
            '/mnt/app/eso/lib/libairplay.so', '/mnt/app/armle/usr/sbin/mcd', '/mnt/system/etc/mcd.conf',
            '/mnt/app/eso/hmi/lsd/jars/lang_data.zip']

def glob_tmp():
    return [p for p in Path('/tmp').glob('*') if p.is_file() and (p.name.startswith('carplay') or p.name.startswith('mibflow')
            or p.name.startswith('mibr-'))]

def card(pkg):
    c = T / ('card_' + pkg.parent.parent.name)
    shutil.rmtree(c, ignore_errors=True)
    shutil.copytree(pkg, c, symlinks=True)
    return c

ENV = dict(os.environ, CARPLAY_MICROPYTHON=str(MP), MIBFLOW_SAVE_WAIT='0',
           MIBFLOW_E2P_TRAIN_READ=str(E2P_T), MIBFLOW_E2P_MU_READ=str(E2P_M), MFA_E2P_AMP_READ=str(E2P_A),
           E2P_READ=str(E2P_T), E2P_AMP_READ=str(E2P_A))   # LuKa's installer (scenario E)
def gsh(gem, script, name):
    """2.2.0: GEM wrappers of options removed from the menu are gone, the run.sh actions stay.
    Run the wrapper when it exists, otherwise the same action through run.sh."""
    w = gem / script
    if w.exists():
        return sh([w], name)
    return sh([gem / 'run.sh', script[len('mibflow_'):-len('.sh')]], name)


def sh(args, name):
    r = subprocess.run(['/bin/sh'] + [str(a) for a in args], env=ENV, capture_output=True, text=True, timeout=600)
    (T / (name + '.log')).write_text(r.stdout + '\n--- stderr ---\n' + r.stderr)
    return r

def hooks(n):
    return Path('/mnt/app/root/hooks') / n

sh_link = Path('/bin/sh')
old_target = os.readlink(sh_link)
os.unlink(sh_link); os.symlink('bash', sh_link)
try:
    # ---------------- A: fresh 2.0 install on a stock unit ----------------
    unit()
    c2 = card(PKG)
    r = sh([c2 / 'mod/custom.sh'], 'A_install')
    must(r.returncode == 0 and 'DONE. MIBFlow' in r.stdout, 'A fresh install DONE (log %s)' % (T / 'A_install.log'))
    for n in ['libcarplay_hook_noaudio.so', 'libcarplay_hook_audio.so', 'libcarplay_apac.so', 'altscreen_render',
              'carplay_startup.sh', 'carplay_ncm_cleanup.sh', 'mibflow_audio_lib.sh']:
        must(hooks(n).is_file() and sha(hooks(n)) == sha(c2 / 'carplay' / n), 'A installed hooks/' + n)
    # 2.1.0: the RED program is the default look (CURRENT only after an explicit GEM choice)
    _inst = (c2 / 'mod/install/custom.sh').read_text()
    red_only = 'RED is the only look offered' in _inst                       # 2.2.0
    red_default = (c2 / 'carplay/maneuver_render.red').is_file() and ('GEM can switch to CURRENT' in _inst or red_only)
    want = 'carplay/maneuver_render.red' if red_default else 'carplay/maneuver_render'
    must(sha(hooks('maneuver_render')) == sha(c2 / want), 'A installed hooks/maneuver_render (%s)' % ('RED default' if red_default else 'CURRENT'))
    if red_default:
        req = Path('/mnt/app/root/mibflow_settings.req')
        must(req.is_file() and 'alt_layout=1' in req.read_text() and 'rgi_far=1' in req.read_text()
             and Path('/mnt/app/root/mibflow_210_defaults.done').exists(), 'A 2.1 defaults requested once (card on top, follow road)')
        must(not Path('/mnt/app/carplay_touchpad_dpad.off').exists(), 'A 2.1 defaults: touchpad gestures ON')
    must(sha('/mnt/app/eso/hmi/lsd/jars/carplay_hook.jar') == sha(c2 / 'carplay/carplay_hook.jar'), 'A jar installed')
    must(not hooks('libcarplay_hook.so').exists(), 'A no legacy single hook')
    must(sha('/mnt/app/armle/lib/dll/deva-ctrl-qc.so') == STOCK['/mnt/app/armle/lib/dll/deva-ctrl-qc.so'],
         'A audio driver stays stock (Audio LuKa OFF after install)')
    must(Path('/mnt/app/root/mibflow_luka_audio_mode').read_text().strip() == 'off', 'A audio mode off')
    for p, fx in [('/mnt/app/eso/bin/apps/smartphone_integrator', 'smartphone_integrator.bin'),
                  ('/mnt/app/eso/lib/libairplay.so', 'libairplay.so'), ('/mnt/app/armle/usr/sbin/mcd', None),
                  ('/mnt/system/etc/mcd.conf', None)]:
        if fx and (CFGD / fx).is_file():
            must(sha(p) != STOCK[p] and sha(p + '.carplay-stock') == STOCK[p], 'A real stock binary patched, backup kept: ' + p)
        else:
            must(sha(p) == STOCK[p] and not Path(p + '.carplay-stock').exists(), 'A unknown binary left alone: ' + p)
    for f in ('startncm.sh', 'stopncm.sh'):
        p = '/mnt/system/etc/scripts/' + f
        must(sha(p) == sha(c2 / 'carplay/ncm/payload' / f) and sha(p + '.carplay-stock') == STOCK[p],
             'A NCM patched with stock backup: ' + f)
    p = '/mnt/system/etc/usblauncher_otg.lua'
    must(sha(p + '.carplay-stock') == STOCK[p] and sha(p) != STOCK[p], 'A usblauncher_otg.lua patched, stock kept')
    si = Path('/mnt/system/etc/eso/production/smartphone_integrator.json').read_text()
    must('carplay_startup.sh' in si and 'aa_startup.sh' in si, 'A SI json: carplay child + MIBFlow AA wrapper child (2.3.0)')
    must(not Path('/mnt/app/carplay_aa.disabled').exists() and not Path('/mnt/app/root/mibflow_aa.off').exists(), 'A Android Auto MIBFlow default ON (no kill switch after a fresh install)')
    must(hooks('libaa_cluster_hook.so').is_file() and hooks('altscreen_render_aa').is_file() and os.access(str(hooks('mibflow_slot')), os.X_OK), 'A AA hook + renderer + mibflow_slot (executable) installed')
    must(not Path('/mnt/app/root/aa_map.off').exists(), 'A AA map and arrows default ON once AA is enabled')
    lz = ldzip.zip_read(Path('/mnt/app/eso/hmi/lsd/jars/lang_data.zip').read_bytes())
    cm = ldzip.d_unpack(lz[2]['resources/HMIConnectivityEvoHigh/strings_pl_PL.data'])[0]
    must(cm[1500] == 'Ustawienia CarPlay', 'A MMI CarPlay settings texts (PL) in lang_data.zip')
    if red_only:
        must(Path('/mnt/app/root/mibflow_quickmenu.on').exists() and not Path('/mnt/app/root/mibflow_quickmenu.off').exists(),
             'A roller: red Quick Menu (2.2.0, only mode)')
    else:
        must(Path('/mnt/app/root/mibflow_quickmenu.off').exists(), 'A roller default Phone<->Audi')
    must(Path('/mnt/app/root/mibr-carplay111-nav.surface').read_text().strip() == 'base', 'A map information ON')
    must(Path('/mnt/app/root/mibflow_200_defaults.done').exists(), 'A 2.0 migration marker')
    must(not Path('/mnt/app/root/mibflow_waiting_screen.on').exists(), 'A loading screen OFF')
    VER = (PKG / 'VERSION').read_text().strip()
    must(Path('/mnt/app/eso/hmi/engdefs/mib2q-carplay.esd').read_text().count(VER) >= 1, 'A GEM menu ' + VER)
    gem = Path('/mnt/app/eso/hmi/engdefs/scripts/carplay')
    must(not list(gem.glob('aa_*.sh')) and (gem / 'run.sh').is_file(), 'A GEM scripts without AA')
    r = sh([gem / 'run.sh', 'status'], 'A_status')
    must(VER in r.stdout and 'Audio' in r.stdout, 'A GEM status runs')
    r = sh([gem / 'run.sh', 'phone_map_on'], 'A_moved')
    must(r.returncode == 2 and 'usage' in r.stdout, 'A removed action answers with the usage line (2.2.1: legacy tables gone)')
    if (gem / 'mibflow_menu_style_red.sh').exists() or red_only:
        _style = (lambda look, tag: sh([gem / 'run.sh', 'menu_style_' + look], tag)) if red_only else \
                 (lambda look, tag: sh([gem / ('mibflow_menu_style_%s.sh' % look)], tag))
        r = _style('red', 'A_style_red')
        must(r.returncode == 0 and sha(hooks('maneuver_render')) == sha(c2 / 'carplay/maneuver_render.red'), 'A GEM look RED switches the program')
        _style('red', 'A_style_red2')
        # 2.2.1: an older release left the 1.3.4 arrows program in hooks/ - the update removes it
        old_classic = hooks('maneuver_render.classic'); old_classic.write_bytes(b'OLD-1.3.4-PROGRAM')
        r = sh([c2 / 'mod/custom.sh'], 'A_reinstall_red')
        must(r.returncode == 0 and sha(hooks('maneuver_render')) == sha(c2 / 'carplay/maneuver_render.red'), 'A reinstall keeps the RED look')
        must(not old_classic.exists() and not (c2 / 'carplay/maneuver_render.classic').exists()
             and not (c2 / 'carplay/maneuver_render').exists(), 'A update removes the 1.3.4 arrows program from the unit (2.2.1)')
        Path('/mnt/app/root/mibflow_menu_style').write_text('classic\n')
        if red_default:
            r = sh([c2 / 'mod/custom.sh'], 'A_reinstall_classic')
            must(r.returncode == 0 and sha(hooks('maneuver_render')) == sha(c2 / 'carplay/maneuver_render.red')
                 and Path('/mnt/app/root/mibflow_menu_style').read_text().strip() == 'red',
                 'A reinstall migrates an old CURRENT choice to RED (2.2.0)')
            Path('/mnt/app/root/mibflow_settings.req').unlink(missing_ok=True)
            r = gsh(gem, 'mibflow_mappos_left.sh', 'A_mappos_left')
            r2 = gsh(gem, 'mibflow_far_next.sh', 'A_far_next')
            req = Path('/mnt/app/root/mibflow_settings.req').read_text()
            must(r.returncode == 0 and r2.returncode == 0 and req == 'alt_layout=0\nrgi_far=0\n', 'A GEM layout / when-far requests written')
            r = sh([gem / 'run.sh', 'settings_req_done'], 'A_req_done')
            must(not Path('/mnt/app/root/mibflow_settings.req').exists(), 'A request removed after Java applied it')
            if (gem / 'mibflow_smallcards_off.sh').exists():      # 2.1.1: LuKa alt_url rules the cards
                surf = Path('/mnt/app/root/mibr-carplay111-nav.surface'); reqp = Path('/mnt/app/root/mibflow_settings.req')
                must(Path('/mnt/app/root/mibflow_211_cards.done').exists(), 'A 2.1.1 cards migration marker on a fresh install')
                must(not (gem / 'mibflow_cp_map.sh').exists() and surf.read_text().strip() in ('base', 'eta'), 'A GEM has no own cards switch (2.2.0), surface keeps only ETA')
                reqp.unlink(missing_ok=True)
                r = gsh(gem, 'mibflow_smallcards_off.sh', 'A_small_off')
                must(r.returncode == 0 and Path('/mnt/app/root/mibflow_small_cards.off').exists(), 'A GEM small views: map only (marker)')
                r = gsh(gem, 'mibflow_smallcards_luka.sh', 'A_small_luka')
                must(r.returncode == 0 and not Path('/mnt/app/root/mibflow_small_cards.off').exists(), 'A GEM small views: LuKa centred card')
                r = gsh(gem, 'mibflow_eta_on.sh', 'A_eta_on'); e1 = surf.read_text().strip()
                r2 = gsh(gem, 'mibflow_eta_off.sh', 'A_eta_off'); e2 = surf.read_text().strip()
                must(r.returncode == 0 and r2.returncode == 0 and (e1, e2) == ('eta', 'base'), 'A GEM ETA on/off writes only the ETA word')
                r = sh([gem / 'run.sh', 'status'], 'A_status_211')
                must('CarPlay map cards (MMI alt_url)' in r.stdout and 'Small VC views' in r.stdout, 'A GEM status shows cards + small views')
                if True:      # run.sh actions that remain in the menu
                    R = Path('/mnt/app/root')
                    steps = [('mibflow_hold_slow.sh', lambda: (R / 'mibflow_menu_hold_slow.on').exists()),
                             ('mibflow_sportshift_off.sh', lambda: (R / 'mibflow_sport_shift.off').exists()),
                             ('mibflow_sportshift_on.sh', lambda: not (R / 'mibflow_sport_shift.off').exists()),
                             ('mibflow_hold_fast.sh', lambda: not (R / 'mibflow_menu_hold_slow.on').exists())]
                    for f, ok in steps:
                        r = gsh(gem, f, 'A_' + f)
                        must(r.returncode == 0 and ok(), 'A GEM 2.1.2 ' + f)
                    r = sh([gem / 'run.sh', 'status'], 'A_status_212')
                    must('Roller long press: red Quick Menu after 0.35 s' in r.stdout and 'HUD-only' not in r.stdout
                         and 'map without cards' not in r.stdout and 'Quick Menu look' not in r.stdout and 'Android Auto MIBFlow: ON' in r.stdout and 'not in 2.0' not in r.stdout,
                         'A GEM status shows the current roller mode and no stale lines (2.2.1)')
                    gsh(gem, 'mibflow_hold_native.sh', 'A_hold_native'); r = sh([gem / 'run.sh', 'status'], 'A_status_native')
                    must('Roller long press: stock' in r.stdout, 'A GEM status shows the stock roller mode')
                    gsh(gem, 'mibflow_hold_slow.sh', 'A_hold_slow2'); r = sh([gem / 'run.sh', 'status'], 'A_status_slow')
                    must('Roller long press: red Quick Menu after 0.5 s' in r.stdout, 'A GEM status shows the 0.5 s roller mode')
                    gsh(gem, 'mibflow_hold_fast.sh', 'A_hold_fast2')
                # migration from 2.0.x/2.1.0: old GEM "information OFF" (map) -> LuKa Ukryte, once
                surf.write_text('map\n'); Path('/mnt/app/root/mibflow_211_cards.done').unlink()
                r = sh([c2 / 'mod/custom.sh'], 'A_reinstall_migrate')
                must(r.returncode == 0 and surf.read_text().strip() == 'base' and 'alt_url=0' in reqp.read_text()
                     and Path('/mnt/app/root/mibflow_211_cards.done').exists(), 'A reinstall migrates map -> base + alt_url=0 once')
                reqp.unlink(); surf.write_text('map\n')
                r = sh([c2 / 'mod/custom.sh'], 'A_reinstall_nomigrate')
                must(r.returncode == 0 and not (reqp.exists() and 'alt_url' in reqp.read_text()), 'A migration runs only once')
                surf.write_text('base\n'); reqp.unlink(missing_ok=True)
        for f, ok in [('mibflow_aa_menu_off.sh', lambda: (Path('/mnt/app/root') / 'mibflow_aa_quickmenu.off').exists()),
                      ('mibflow_aa_menu_on.sh', lambda: not (Path('/mnt/app/root') / 'mibflow_aa_quickmenu.off').exists())]:
            r = gsh(gem, f, 'A_' + f)
            must(r.returncode == 0 and ok(), 'A GEM 2.4.0 ' + f)
        r = sh([gem / 'run.sh', 'aa_status'], 'A_aa_status')
        must('Cluster map: ON' in r.stdout and 'AA hook: installed' in r.stdout, 'A GEM AA status shows map, arrows and hook')
        must('AA Quick Menu: ON' in r.stdout, 'A GEM AA status shows the AA Quick Menu switch (default ON)')
        r = gsh(gem, 'mibflow_vc_diag.sh', 'A_vc_diag')
        must('WERDYKT' in r.stdout and Path('/mnt/app/root/mibflow_logs/vc_status.txt').exists(), 'A VC diagnostics summary + saved copy')
        r = sh([gem / 'run.sh', 'audio_status'], 'A_audio_status')
        must('PODSUMOWANIE' in r.stdout and 'WERDYKT' in r.stdout, 'A audio status summary')
    r = sh([gem / 'run.sh', 'audio_on'], 'A_audio_on')
    _deva_ref = c2 / 'carplay/deva-ctrl-qc.so.mibflow-audio-patched'
    if not _deva_ref.is_file():   # 1.0 public package: the driver is made on the unit; compare with the private build
        _deva_ref = Path(os.environ['MIBFLOW_DEVA_REF'])
    must(r.returncode == 0 and sha('/mnt/app/armle/lib/dll/deva-ctrl-qc.so') == sha(_deva_ref),
         'A GEM audio_on stages the 6ch driver')
    r = sh([gem / 'run.sh', 'audio_off'], 'A_audio_off')
    must(r.returncode == 0 and sha('/mnt/app/armle/lib/dll/deva-ctrl-qc.so') == STOCK['/mnt/app/armle/lib/dll/deva-ctrl-qc.so'],
         'A GEM audio_off restores the stock driver')
    # 2.5.1: Android Auto is on by default; only an explicit GEM "off" keeps it off, across updates
    r = sh([gem / 'run.sh', 'aa_off'], 'A_aa_off')
    must(r.returncode == 0 and Path('/mnt/app/carplay_aa.disabled').exists() and Path('/mnt/app/root/mibflow_aa.off').exists(),
         'A GEM aa_off: kill switch + remembered choice')
    # same card again = update over itself
    r = sh([c2 / 'mod/custom.sh'], 'A_reinstall')
    must(r.returncode == 0, 'A reinstall over itself DONE')
    must(Path('/mnt/app/carplay_aa.disabled').exists() and Path('/mnt/app/root/mibflow_aa.off').exists(),
         'A update does NOT switch Android Auto back on for a user who switched it off')
    r = sh([gem / 'run.sh', 'aa_on'], 'A_aa_on')
    must(r.returncode == 0 and not Path('/mnt/app/carplay_aa.disabled').exists() and not Path('/mnt/app/root/mibflow_aa.off').exists(),
         'A GEM aa_on: kill switch and remembered choice removed')
    for f in ('startncm.sh', 'stopncm.sh'):
        p = '/mnt/system/etc/scripts/' + f
        must(sha(p + '.carplay-stock') == STOCK[p], 'A reinstall keeps the true stock backup: ' + f)
    # uninstall
    r = sh([gem / 'actions/uninstall/custom.sh'], 'A_uninstall')
    must(r.returncode == 0, 'A uninstall exit 0')
    for p in watched():
        must(Path(p).is_file() and sha(p) == STOCK[p], 'A uninstall restored ' + p)
        must(not Path(p + '.carplay-stock').exists(), 'A no backup left: ' + p)
    left = sorted(str(q) for q in Path('/mnt/app/root/hooks').rglob('*') if q.is_file()) if Path('/mnt/app/root/hooks').exists() else []
    must(not left, 'A hooks dir empty after uninstall %s' % left)
    must(not Path('/mnt/app/eso/hmi/lsd/jars/carplay_hook.jar').exists(), 'A jar removed')

    # ---------------- B: 1.3.4 installed, then 2.0 over it, then uninstall ----------------
    if OLD:
        unit()
        c1 = card(OLD)
        r = sh([c1 / 'mod/custom.sh'], 'B_install_134')
        must(r.returncode == 0, 'B 1.3.4 installed (setup)')
        Path('/mnt/app/root/mibflow_quickmenu.on').write_text('')
        Path('/mnt/app/root/mibflow_quickmenu.off').unlink(missing_ok=True)
        Path('/mnt/app/root/carplay_density_220.on').write_text('')
        r = sh([c2 / 'mod/custom.sh'], 'B_install_200')
        must(r.returncode == 0 and 'DONE. MIBFlow' in r.stdout, 'B 2.0 over 1.3.4 DONE')
        for n in ['libcarplay_hook.so', 'libaltscreen111_mhi2q.so', 'libmibflow_maps30.so', 'libmibflow_daynight.so',
                  'nav_boost']:
            must(not hooks(n).exists(), 'B retired 1.x file removed: ' + n)
        must(hooks('libaa_cluster_hook.so').is_file() and hooks('altscreen_render_aa').is_file() and os.access(str(hooks('mibflow_slot')), os.X_OK), 'B AA hook + renderer + mibflow_slot (executable) installed')
        si = Path('/mnt/system/etc/eso/production/smartphone_integrator.json').read_text()
        must('aa_startup.sh' in si and 'carplay_startup.sh' in si, 'B SI json: MIBFlow AA wrapper child (2.3.0)')
        must(Path('/mnt/app/root/mibflow_quickmenu.on').exists(), 'B Quick Menu opt-in kept')
        must(Path('/mnt/app/root/carplay_density_220.on').exists(), 'B density choice kept')
        r = sh([Path('/mnt/app/eso/hmi/engdefs/scripts/carplay/run.sh'), 'audio_on'], 'B_audio_on')
        must(r.returncode == 0 and sha('/mnt/app/armle/lib/dll/deva-ctrl-qc.so') != STOCK['/mnt/app/armle/lib/dll/deva-ctrl-qc.so'],
             'B Audio LuKa ON before uninstall (6ch driver active)')
        r = sh([Path('/mnt/app/eso/hmi/engdefs/scripts/carplay/actions/uninstall/custom.sh')], 'B_uninstall')
        must(r.returncode == 0, 'B uninstall exit 0')
        for p in watched():
            must(Path(p).is_file() and sha(p) == STOCK[p], 'B uninstall restored ' + p)
        left = sorted(str(q) for q in Path('/mnt/app/root/hooks').rglob('*') if q.is_file()) if Path('/mnt/app/root/hooks').exists() else []
        must(not left, 'B hooks dir empty after uninstall %s' % left)
        print('INFO left in /mnt/app/root after uninstall:', sorted(str(q.relative_to('/mnt/app/root')) for q in Path('/mnt/app/root').rglob('*')))
    # ---------------- E (1.0.1): LuKa installed, then MIBFlow over it, then MIBFlow uninstall ----------------
    LUKA = os.environ.get('MIBFLOW_LUKA_CARD')
    if LUKA:
        unit()
        cl = T / 'card_luka'
        shutil.rmtree(cl, ignore_errors=True)
        shutil.copytree(LUKA, cl, symlinks=True)
        r = sh([cl / 'mod/custom.sh'], 'E_install_luka')
        if r.returncode != 0:   # LuKa refuses an unverified train / foreign mod once per power cycle
            r = sh([cl / 'mod/custom.sh'], 'E_install_luka_2')
        must(r.returncode == 0, 'E LuKa installed (setup)')
        changed = [p for p in watched() if not Path(p).is_file() or sha(p) != STOCK[p]]
        print('INFO LuKa changed:', changed)
        backups = sorted(str(q) for q in list(Path('/mnt/app').rglob('*.carplay-stock')) + list(Path('/mnt/system').rglob('*.carplay-stock')))
        print('INFO LuKa backups:', backups)
        r = sh([c2 / 'mod/custom.sh'], 'E_install_mibflow')
        must(r.returncode == 0 and 'DONE. MIBFlow' in r.stdout, 'E MIBFlow over LuKa DONE')
        must('another CarPlay' not in r.stdout and 'FAILED' not in r.stdout, 'E no refusal / failure over LuKa')
        r = sh([Path('/mnt/app/eso/hmi/engdefs/scripts/carplay/actions/uninstall/custom.sh')], 'E_uninstall')
        must(r.returncode == 0, 'E MIBFlow uninstall exit 0')
        for p in watched():
            must(Path(p).is_file() and sha(p) == STOCK[p], 'E uninstall restored stock (from LuKa backups) ' + p)
        must(not Path('/mnt/app/eso/hmi/lsd/jars/carplay_hook.jar').exists(), 'E no CarPlay jar left after uninstall')
        left = sorted(str(q) for q in Path('/mnt/app/root/hooks').rglob('*') if q.is_file()) if Path('/mnt/app/root/hooks').exists() else []
        must(not left, 'E hooks dir empty after uninstall %s' % left)
        # back to LuKa: LuKa's own installer on the unit MIBFlow left behind
        r = sh([cl / 'mod/custom.sh'], 'E_reinstall_luka')
        if r.returncode != 0:
            r = sh([cl / 'mod/custom.sh'], 'E_reinstall_luka_2')
        must(r.returncode == 0, 'E back to LuKa: LuKa installs again after MIBFlow uninstall')
        must(Path('/mnt/app/eso/hmi/lsd/jars/carplay_hook.jar').is_file() and hooks('libcarplay_hook.so').is_file(),
             'E back to LuKa: LuKa jar + hook in place')
    # ---------------- C: a unit file changed after install by "another mod" ----------------
    unit()
    r = sh([c2 / 'mod/custom.sh'], 'C_install')
    must(r.returncode == 0, 'C install DONE')
    own = Path('/mnt/app/root/mibflow_unit_patches.own')
    must(own.is_file() and '/mnt/system/etc/scripts/stopncm.sh' in own.read_text(), 'C ownership record written')
    foreign = '/mnt/system/etc/scripts/stopncm.sh'
    with open(foreign, 'a') as fh:
        fh.write('# changed by another mod\n')
    fsha = sha(foreign)
    r = sh([Path('/mnt/app/eso/hmi/engdefs/scripts/carplay/actions/uninstall/custom.sh')], 'C_uninstall')
    must(r.returncode == 0 and 'KEEP ' + foreign in r.stdout, 'C uninstall reports the foreign file')
    must(sha(foreign) == fsha and sha(foreign + '.carplay-stock') == STOCK[foreign], 'C foreign file not overwritten, backup kept')
    for p in watched():
        if p == foreign:
            continue
        must(sha(p) == STOCK[p] and not Path(p + '.carplay-stock').exists(), 'C other files restored: ' + p)
    must(not own.exists(), 'C ownership record removed')
    # ------- D: install -> foreign change -> REINSTALL -> uninstall (audit 2.0.1) -------
    unit()
    r = sh([c2 / 'mod/custom.sh'], 'D_install')
    must(r.returncode == 0, 'D install DONE')
    foreign = '/mnt/system/etc/scripts/stopncm.sh'
    # another mod REPLACES the script with its own (no MIBFlow/LuKa marker inside)
    Path(foreign).write_text('#!/bin/sh\n# other mod: own NCM stop script\nslay -f io-pkt-v6-hc 2>/dev/null\nexit 0\n')
    fsha = sha(foreign)
    r = sh([c2 / 'mod/custom.sh'], 'D_reinstall')
    must(r.returncode == 0 and 'NOTE ' + foreign in r.stdout, 'D reinstall does not claim the foreign file')
    must(foreign not in Path('/mnt/app/root/mibflow_unit_patches.own').read_text(), 'D ownership record excludes it')
    must('/mnt/system/etc/scripts/startncm.sh' in Path('/mnt/app/root/mibflow_unit_patches.own').read_text(),
         'D own files still recorded after reinstall')
    r = sh([Path('/mnt/app/eso/hmi/engdefs/scripts/carplay/actions/uninstall/custom.sh')], 'D_uninstall')
    must(r.returncode == 0 and sha(foreign) == fsha and sha(foreign + '.carplay-stock') == STOCK[foreign],
         'D uninstall keeps the foreign file and its backup')
    for p in watched():
        if p != foreign:
            must(sha(p) == STOCK[p], 'D other files restored: ' + p)
finally:
    os.unlink(sh_link); os.symlink(old_target, sh_link)
    for d in ('/mnt/app', '/mnt/system', '/mnt/persist'):
        shutil.rmtree(d, ignore_errors=True)

print('logs:', T)
if fails:
    print('FAILED %d: %s' % (len(fails), '; '.join(fails)))
    raise SystemExit(1)
print('PASS MIBFlow 2.0.x sandbox install/upgrade/uninstall')
