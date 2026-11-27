#!/usr/bin/env python3
"""MIBFlow 2.x assembler: LuKa runtime + MIBFlow layer (version and LuKa base: release.py).

Inputs: the MIBFlow 1.3.4 WITH_MIB tree (M.I.B. card + GEM structure), the 2.0 payload
(/home/claude/m2/payload: scripts, installer, jar, LuKa resources) and the native build
returned from the user's Docker (hooks, APAC, altscreen_render).
"""
import hashlib, os, re, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release as R   # 2.2.0 etap 1: jedyne zrodlo wersji
V = R.V
BASE = Path(os.environ.get("MIBFLOW_BASE_134", "/home/claude/v134/final/WITH_MIB"))  # MIBFlow 1.3.4 WITH_MIB tree
PAY = Path(os.environ.get("MIBFLOW_PAYLOAD", "/home/claude/m2/payload"))
LK = Path(os.environ.get("MIBFLOW_TREE", "/home/claude/lk_new"))
NATIVEKIT = Path(os.environ.get("MIBFLOW_NATIVEKIT", "/home/claude/m2/nativekit/MIBFlow_%s_NATIVE_BUILD" % R.NATIVE_VERSION))   # the kit of the LAST native build
NATIVECMD = "BUILD_MIBFLOW_%s_NATIVE.command" % R.NATIVE_VERSION.replace(".", "_").replace("-", "_")
KIT = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else KIT / "final"
W = OUT / "WITH_MIB"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
ck = lambda p: tuple(int(x) for x in subprocess.check_output(["cksum", str(p)]).split()[:2])

if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(BASE, W, symlinks=True)

# ---- 2.2.1 W1: the foreign "CarPlay Maps VC" mod (VW/Skoda, omonob) is not part of MIBFlow ----------
# Its M.I.B. menu entries (esd) could be run on a car that has MIBFlow and fight over the same VC files.
for _esd in ("esd/Launcher-sda0.esd", "esd/Launcher-MHIG-sda0.esd"):
    _b = (W / _esd).read_bytes()
    _a = _b.find(b"# Main -> M.I.B. -> CarPlay -> Maps in VC")
    if _a < 0:
        continue
    _a = _b.rfind(b"#" * 40, 0, _a)                    # the ##### line above the header
    _n = _b.find(b"# Main -> M.I.B. -> CarPlay -> AndroidAuto Dev", _a)
    assert _n > _a, "esd: block after Maps in VC not found"
    _n = _b.rfind(b"#" * 40, _a, _n)                   # the ##### line above the next header
    assert _n > _a
    _blk = _b[_a:_n]
    assert b"cpmap_" in _blk and b"screen maps_in_vc" in _blk and _blk.count(b"screen ") == 1
    (W / _esd).write_bytes(_b[:_a] + _b[_n:])
    assert b"cpmap" not in (W / _esd).read_bytes() and b"maps_in_vc" not in (W / _esd).read_bytes()
for _f in (W / "esd/scripts").glob("cpmap_*.sh"):
    _f.unlink()
shutil.rmtree(W / "mod/carplay_maps_vc")

SKIPPED_RUN_EDITS = []
def edit(rel, old, new, cnt=1):
    p = W / rel
    s = p.read_text()
    if rel.endswith("/run.sh") and s.count(old) == 0 and cnt == 1 and SKIP_RUN_OK:
        SKIPPED_RUN_EDITS.append(old.strip().splitlines()[0][:100])    # 2.2.1: old chain edit of an arm that no longer exists
        return
    assert s.count(old) == cnt, (rel, old[:80], s.count(old))
    p.write_text(s.replace(old, new))
SKIP_RUN_OK = False

G = "mod/menu/carplay_menu/scripts/carplay"
U = G + "/actions/uninstall/custom.sh"
ESD = "mod/menu/carplay_menu/mib2q-carplay.esd"
C = W / "carplay"

# ---- 1. runtime payload -----------------------------------------------------------
for f in ["aa_child.json", "aa_startup.sh", "libaa_cluster_hook.so", "libaltscreen111_mhi2q.so",
          "libaltscreen111_mhi2q.instant.so", "libaltscreen111_mhi2q.smooth.so",
          "libaltscreen111_mhi2q.jtest.instant.so", "libaltscreen111_mhi2q.jtest.smooth.so",
          "libmibflow_daynight.so", "libmibflow_maps30.so", "nav_boost", "libcarplay_hook.so",
          "root_payload.list"]:
    (C / f).unlink()
shutil.rmtree(C / "root")
shutil.rmtree(C / "__pycache__", ignore_errors=True)
for f in ["libcarplay_hook_noaudio.so", "libcarplay_hook_audio.so", "libcarplay_apac.so", "altscreen_render",
          "libaa_cluster_hook.so", "altscreen_render_aa", "mibflow_slot", "carplay_hook.jar", "carplay_startup.sh", "carplay_monitor.sh", "carplay_processes.sh",
          "carplay_cleanup.sh", "carplay_ncm_cleanup.sh", "carplay_child.json", "mibflow_audio_lib.sh",
          "deva-ctrl-qc.so.mibflow-audio-patched", "binpatch.py", "upmix_lang.py", "ldzip.py",
          "mibflow_vc_status.sh", "maneuver_render.red", "aa_startup.sh", "aa_child.json"]:
    shutil.copy2(PAY / f, C / f)
# 2.2.1 W4: the 1.3.4 arrows program (maneuver_render / .classic, 2 x 376 KB) is no longer shipped;
# the red program is the only one.  Its checksum stays known to the uninstaller (below).
CLASSIC_TUPLE = ck(C / "maneuver_render")
(C / "maneuver_render").unlink()
shutil.copytree(PAY / "ncm", C / "ncm")
for f in ["carplay_startup.sh", "carplay_monitor.sh", "carplay_processes.sh", "carplay_cleanup.sh",
          "carplay_ncm_cleanup.sh", "mibflow_audio_lib.sh", "altscreen_render", "libcarplay_hook_noaudio.so",
          "libcarplay_hook_audio.so", "libcarplay_apac.so", "mibflow_vc_status.sh", "maneuver_render.red", "aa_startup.sh",
          "libaa_cluster_hook.so", "altscreen_render_aa", "mibflow_slot"]:
    os.chmod(C / f, 0o755)
(C / "VERSION").write_text(V + " (" + R.LUKA + " + MIBFlow layer) / P5092 MU1329\n")
(C / "mibflow_variant.txt").write_text(V + " (P5092 MU1329)\n")
(C / "NATIVE_VERSION").write_text(R.NATIVE_VERSION + "\n")   # natives may come from an earlier build
# audio control: UpMix moved to the MMI CarPlay settings
edit("carplay/mibflow_audio_control.sh",
     '''  upmix_status) mfa_read_upmix; echo "CarPlay UpMix: $(mfa_upmix_name "$MFA_UPMIX_LEVEL") ($MFA_UPMIX_LEVEL)" ;;
  upmix_0|upmix_1|upmix_2|upmix_3|upmix_4) mfa_set_upmix "${cmd#upmix_}" ;;
  defaults) mfa_set_upmix 2; echo 'LuKa audio user settings restored: UpMix NORMAL.' ;;''',
     '''  upmix_status|upmix_0|upmix_1|upmix_2|upmix_3|upmix_4|defaults)
     echo 'MIBFlow 2.0: UpMix (Off / Normal / Intense) and Spatial Audio are set in the MMI:'
     echo 'Ustawienia > Menedzer polaczen > Audi smartphone interface > (pokretlo w prawo) > Ustawienia CarPlay.'
     [ -r /tmp/carplay_settings ] && cat /tmp/carplay_settings ;;''')

# ---- 2. installer (both copies are identical by design) ------------------------------
for rel in ["mod/install/custom.sh", G + "/actions/install/custom.sh"]:
    shutil.copy2(PAY / "install_custom.sh", W / rel)
    os.chmod(W / rel, 0o755)

# ---- 3. uninstaller --------------------------------------------------------------------
edit(U, "# M.I.B. / MIBFlow canonical uninstaller for P5092/MU1329 (L1.2.1 vehicle-test build).",
     "# M.I.B. / MIBFlow canonical uninstaller for P5092/MU1329 (MIBFlow 2.0 + all 1.x builds).")
edit(U, '''    if [ $# -ge 2 ] && [ "$1" = 751699153 ] && [ "$2" = 694904 ]; then''',
     '''    if [ $# -ge 2 ] && { [ "$1" = 751699153 ] || [ "$1" = 3581103800 ]; } && [ "$2" = 694904 ]; then''')
LUKA_PLAN = r"""
# MIBFlow 2.0.1: LuKa 10-29 in-place unit patches - PREFLIGHT (nothing is changed here).
# Exact known paths only (never a glob).  A file is restored only while it is byte-identical
# to what the MIBFlow installer left (ownership record), a file already equal to its stock copy
# just loses the backup, anything else (changed later by another mod or an update, or no
# MIBFlow record) is NOT overwritten and keeps its backup.
LK_OWN=/mnt/app/root/mibflow_unit_patches.own
LK_PLAN=/tmp/mibflow_unit_restore.$$
: > "$LK_PLAN" || { echo 'FAILED: cannot plan the unit-file restore; nothing was changed.'; exit 1; }
for lk_f in /mnt/app/eso/bin/apps/smartphone_integrator /mnt/app/eso/lib/libairplay.so \
            /mnt/app/armle/usr/sbin/mcd /mnt/system/etc/mcd.conf \
            /mnt/system/etc/scripts/startncm.sh /mnt/system/etc/scripts/stopncm.sh \
            /mnt/system/etc/usblauncher_otg.lua; do
    [ -e "$lk_f.carplay-stock" ] || continue
    set -- $(cksum "$lk_f.carplay-stock" 2>/dev/null); lk_bc=${1:-x}; lk_bs=${2:-x}
    set -- $(cksum "$lk_f" 2>/dev/null); lk_cc=${1:-none}; lk_cs=${2:-none}
    lk_rec=
    if [ -r "$LK_OWN" ]; then
        while read -r lk_p lk_1 lk_2 lk_3 lk_4; do
            [ "$lk_p" = "$lk_f" ] && { lk_rec="$lk_1 $lk_2 $lk_3 $lk_4"; break; }
        done < "$LK_OWN"
    fi
    if [ "$lk_cc $lk_cs" = "$lk_bc $lk_bs" ]; then
        echo "$lk_f drop $lk_bc $lk_bs" >> "$LK_PLAN" || exit 1
    elif [ -n "$lk_rec" ] && [ "$lk_rec" = "$lk_cc $lk_cs $lk_bc $lk_bs" ]; then
        echo "$lk_f restore $lk_bc $lk_bs" >> "$LK_PLAN" || exit 1
    else
        echo "  KEEP $lk_f: not the file MIBFlow installed (other mod/update or no record) - left as is, backup kept"
    fi
done
"""
LUKA_RESTORE = r"""
# MIBFlow 2.0.2: restore the planned unit files in two phases.
#  A) stage: copy every planned stock copy next to its target and verify it - any failure
#     removes the staged copies and stops here: NOTHING has been changed yet;
#  B) commit: atomic renames of the verified copies, then drop the backups.
# Runtime files are removed only after both phases succeeded.
lk_fail() { while read -r lk_f lk_act lk_c lk_s; do rm -f "$lk_f.carplay-restore.$$"; done < "$LK_PLAN"; rm -f "$LK_PLAN"; echo "FAILED: $1; nothing restored, runtime files preserved - run uninstall again."; exit 1; }
while read -r lk_f lk_act lk_c lk_s; do
    [ "$lk_act" = restore ] || continue
    cp -p "$lk_f.carplay-stock" "$lk_f.carplay-restore.$$" || lk_fail "cannot stage $lk_f"
    set -- $(cksum "$lk_f.carplay-restore.$$" 2>/dev/null)
    [ "${1:-} ${2:-}" = "$lk_c $lk_s" ] || lk_fail "staged copy of $lk_f does not verify"
done < "$LK_PLAN"
while read -r lk_f lk_act lk_c lk_s; do
    case $lk_act in
        restore)
            mv -f "$lk_f.carplay-restore.$$" "$lk_f" || { echo "FAILED: rename onto $lk_f; runtime files preserved - run uninstall again."; exit 1; }
            rm -f "$lk_f.carplay-stock"
            echo "  restored $lk_f" ;;
        drop)
            rm -f "$lk_f.carplay-stock"
            echo "  $lk_f already stock" ;;
    esac
done < "$LK_PLAN"
rm -f "$LK_PLAN" "$LK_OWN"
rm -rf /mnt/persist/var/app/luka_carplay_altscreen
rm -f /mnt/app/root/mibflow_200_defaults.done /mnt/app/root/mibflow_menu_style /mnt/app/root/mibflow_waiting_style \
      /mnt/app/root/mibflow_fast_guidance_off.on /mnt/app/root/mibflow_settings.req /mnt/app/root/mibflow_210_defaults.done \
      /mnt/app/root/mibflow_211_cards.done /mnt/app/root/mibflow_small_cards.off \
      /mnt/app/root/mibflow_adapter_compat.on /mnt/app/root/mibflow_window_pct /mnt/app/root/mibflow_view_refresh.off /mnt/app/root/mibflow_map_only_url /mnt/app/root/mibflow_menu_hold_slow.on /mnt/app/root/mibflow_hud_v1.on /mnt/app/root/mibflow_hud_v3.on /mnt/app/root/mibflow_sport_shift.off /mnt/app/root/mibflow_phys_pct /mnt/app/root/mibflow_small_pos /mnt/app/root/mibflow_show_speedlimit.on /mnt/app/root/mibflow_show_compass.on /mnt/app/root/mibflow_frame_pct /mnt/app/root/mibflow_second_maneuver.on /mnt/app/root/mibflow_safe_low.on /mnt/app/root/mibflow_safe_lower.on /mnt/app/root/mibflow_safe_wide /mnt/app/root/mibflow_safe_classic /mnt/app/root/mibflow_safe_sport /mnt/app/root/mibflow_aa_daynight.off /mnt/app/root/aa_cluster.dpi /mnt/app/root/aa_cluster.insets /mnt/app/root/mibflow_aa_zone_low.on /mnt/app/root/mibflow_aa_zone_lower.on /mnt/app/root/aa_cluster.turncard /mnt/app/root/aa_main_density_mm /mnt/app/root/mibflow_theme /mnt/app/root/mibflow_public.on /mnt/app/root/mibflow_missed_reset_ts /mnt/app/root/mibflow_map_audi.on /mnt/app/root/mibflow_aa_assist_short.on /mnt/app/root/mibflow_aa_console_keys.on /mnt/app/root/mibflow_core_seen.txt /mnt/app/root/mibflow_aa_assist_short.off /mnt/app/root/mibflow_aa_console_keys.off /mnt/app/root/mibflow_siri_short.off /mnt/app/root/mibflow_radio_key_car.on \
      /tmp/mibflow_vc_hook.status /tmp/mibflow_vc_render.status /tmp/mibflow_vc_java.status
"""
edit(U, "mfu_lang_restore_preflight || exit 1\n", LUKA_PLAN + "mfu_lang_restore_preflight || exit 1\n")
edit(U, "mfu_lang_restore || { echo 'FAILED: lang_data restore failed; runtime files preserved.'; exit 1; }\n",
     "mfu_lang_restore || { echo 'FAILED: lang_data restore failed; runtime files preserved.'; exit 1; }\n" + LUKA_RESTORE)
tuples = []
for name, dest in [("libcarplay_hook_noaudio.so", "/mnt/app/root/hooks/libcarplay_hook_noaudio.so"),
                   ("libcarplay_hook_audio.so", "/mnt/app/root/hooks/libcarplay_hook_audio.so"),
                   ("libcarplay_apac.so", "/mnt/app/root/hooks/libcarplay_apac.so"),
                   ("altscreen_render", "/mnt/app/root/hooks/altscreen_render"),
                   ("carplay_startup.sh", "/mnt/app/root/hooks/carplay_startup.sh"),
                   ("aa_startup.sh", "/mnt/app/root/hooks/aa_startup.sh"),
                   ("libaa_cluster_hook.so", "/mnt/app/root/hooks/libaa_cluster_hook.so"),
                   ("altscreen_render_aa", "/mnt/app/root/hooks/altscreen_render_aa"),
                   ("mibflow_slot", "/mnt/app/root/hooks/mibflow_slot"),
                   ("carplay_monitor.sh", "/mnt/app/root/hooks/carplay_monitor.sh"),
                   ("carplay_processes.sh", "/mnt/app/root/hooks/carplay_processes.sh"),
                   ("carplay_cleanup.sh", "/mnt/app/root/hooks/carplay_cleanup.sh"),
                   ("carplay_ncm_cleanup.sh", "/mnt/app/root/hooks/carplay_ncm_cleanup.sh"),
                   ("mibflow_audio_lib.sh", "/mnt/app/root/hooks/mibflow_audio_lib.sh"),
                   ("mibflow_audio_control.sh", "/mnt/app/root/hooks/mibflow_audio_control.sh"),
                   ("deva-ctrl-qc.so.mibflow-audio-patched", "/mnt/app/root/hooks/deva-ctrl-qc.so.mibflow-audio-patched"),
                   ("carplay_hook.jar", "/mnt/app/eso/hmi/lsd/jars/carplay_hook.jar"),
                   ("mibflow_vc_status.sh", "/mnt/app/root/hooks/mibflow_vc_status.sh"),
                   ("maneuver_render.red", "/mnt/app/root/hooks/maneuver_render.red"),
                   ("maneuver_render.red", "/mnt/app/root/hooks/maneuver_render")]:
    c, s = ck(C / name)
    tuples.append("remove_if_ours %s %d %d" % (dest, c, s))
# the 1.3.4 program installed by earlier releases (hooks/maneuver_render.classic, and maneuver_render before 2.1.0)
tuples.append("remove_if_ours /mnt/app/root/hooks/maneuver_render.classic %d %d" % CLASSIC_TUPLE)
tuples.append("remove_if_ours /mnt/app/root/hooks/maneuver_render %d %d" % CLASSIC_TUPLE)
edit(U, "# 2. Remove generic installed files only when they are byte-identifiable as this release.\n",
     "# 2. Remove generic installed files only when they are byte-identifiable as this release.\n"
     "# " + V + "\n" + "\n".join(tuples) + "\n# MIBFlow 2.0.1\n" + (KIT / "hist_201_tuples.txt").read_text() + "# MIBFlow 2.0.0\n" + (KIT / "hist_200_tuples.txt").read_text())

# ---- 4. GEM menu: generated from ONE table (2.2.0 etap 2) -----------------------------------
# gem/gem_menu_table.py is the only place the menu is defined; gem/gem_menu.py writes the ESD,
# the PL/EN copies (language switch) and the simple "exec run.sh <action>" wrappers.  The old
# chain (1.3.4 menu transformed here + asm_2xx insertions) is gone: it caused the 2.1.6 bug.
edit(G + "/run.sh", """        echo 'DONE. L1.2.1 recommended profile restored:'
        echo 'Phone map CP+AA ON / badges ON / VC+HUD guidance ON / touchpad ON.'
        echo 'Classic Phone<->Audi roller / 210x153 Quick Menu slot / loader OFF.'
        echo 'CarPlay and Android Auto MMI density profiles were preserved.'""",
     """        echo 'DONE. MIBFlow 2.0 recommended profile restored:'
        echo 'Map information ON (ETA OFF) / touchpad ON / HUD-only OFF.'
        echo 'Classic Phone<->Audi roller / 210x153 Quick Menu slot.'
        echo 'Map on VC, guidance and UpMix stay as set in MMI > CarPlay settings.'
        echo 'CarPlay MMI density profile was preserved.'""")
SKIP_RUN_OK = True
for _gp in R.gem_patches():
    exec(open(KIT / _gp).read())
SKIP_RUN_OK = False
print("old run.sh chain edits skipped (arm gone):", len(SKIPPED_RUN_EDITS)); [print("   -", x) for x in SKIPPED_RUN_EDITS]
sys.path.insert(0, str(KIT / "gem"))
import gem_menu, gem_menu_table
subprocess.check_call([sys.executable, "-B", str(KIT / "gem/test_gem_menu.py")], stdout=subprocess.DEVNULL)
_used = gem_menu.write_all(gem_menu_table.MENU, W / "mod/menu/carplay_menu", V)   # checks structure + scripts
_pruned = gem_menu.prune_unused(W / "mod/menu/carplay_menu", _used)   # 2.2.0 etap 4: dead GEM wrappers
print("GEM: %d menu scripts, %d unused wrappers removed" % (len(_used), len(_pruned)))
# 1.0.1 (friend log 2026-11-18, black VC map): read-only firewall TCP 6031 helper for the GEM status
# page and every log save.  Copied after write_all (which rebuilds the menu folder).
shutil.copy2(KIT / "payload/mibflow_pf_status.sh", W / G / "mibflow_pf_status.sh")
# release detection: 2.0 has no libcarplay_hook.so (two-hook layout only)
edit(G + "/run.sh", '[ -f "$r/libcarplay_hook.so" ] && { echo "$r"; return 0; }',
     '[ -f "$r/libcarplay_hook_noaudio.so" ] && { echo "$r"; return 0; }')
edit("mod/custom.sh", '[ -f "$CARD/carplay/libcarplay_hook.so" ] || {', '[ -f "$CARD/carplay/libcarplay_hook_noaudio.so" ] || {')
edit(G + "/run.sh", "#   install      - the release (libcarplay_hook.so ...)", "#   install      - the release (libcarplay_hook_noaudio.so ...)")
# 1.0.1: everything an install/update prints is also saved on the SD card (install_log.py)
import install_log
edit("mod/custom.sh", 'CARD=${D%/mod}\n', 'CARD=${D%/mod}\n' + install_log.snippet('$CARD'))
# 1.0.2-beta17: M.I.B. starts mod/custom.sh WITHOUT arguments and the script runs with "set -u"; the QNX
# shell (pdksh) then stops at "$@" / "$*" ("parameter not set") - installs from M.I.B. ended right after
# the first two log lines (car logs 2026-11-22, two cars).  ${1+"$@"} is the portable form.
edit("mod/custom.sh", 'exec on -f mmx /bin/sh "$D/custom.sh" "$@"', 'exec on -f mmx /bin/sh "$D/custom.sh" ${1+"$@"}')
edit(G + "/run.sh", '        if [ -n "$CARD_ROOT" ] && [ -f "$CARD_ROOT/mod/install/custom.sh" ]; then\n',
     install_log.snippet('$CARD_ROOT', 'install') +
     '        if [ -n "$CARD_ROOT" ] && [ -f "$CARD_ROOT/mod/install/custom.sh" ]; then\n')
# 1.0.2: the uninstaller writes its own log (card when it takes writes, else the unit's /tmp; no kept
# copy: it removes /mnt/app/root/mibflow_logs).  Same set -u trap as mod/custom.sh: ${1+"$@"}.
edit(U, 'if [ ! -d /mnt/app/eso/hmi/lsd ] && [ -d /net/mmx/mnt/app/eso/hmi/lsd ]; then\n    exec on -f mmx /bin/sh "$D/custom.sh" "$@"\nfi\n',
     'if [ ! -d /mnt/app/eso/hmi/lsd ] && [ -d /net/mmx/mnt/app/eso/hmi/lsd ]; then\n    exec on -f mmx /bin/sh "$D/custom.sh" ${1+"$@"}\nfi\n'
     'MFL_UCARD=\nfor mfl_c in /fs/sda0 /fs/sdb0 /fs/usb0_0; do [ -d "$mfl_c" ] && { MFL_UCARD=$mfl_c; break; }; done\n'
     + install_log.snippet('$MFL_UCARD', kind='uninstall', keep=False)
     + 'cp -f /mnt/app/root/mibflow_stock.ref /tmp/mibflow_stock.ref 2>/dev/null   # 1.0.3-beta1: for the self-test at the end\n')
edit(G + "/actions/logging/custom.sh", "/mnt/app/root/hooks/libcarplay_hook.so /mnt/app/root/hooks/altscreen_render",
     "/mnt/app/root/hooks/libcarplay_hook_noaudio.so /mnt/app/root/hooks/libcarplay_hook_audio.so "
     "/mnt/app/root/hooks/libcarplay_apac.so /mnt/app/root/hooks/altscreen_render")
# unused GEM wrapper scripts: removed by gem_menu.prune_unused() above (2.2.0)
GD = W / G
# 2.2.1 W3: run.sh keeps only the actions that a wrapper script or the Java side calls; status text rewritten (W2)
import prune_run
_rn, _removed = prune_run.prune((GD / "run.sh").read_text(), prune_run.wrapper_actions(GD), V, R.LUKA)
(GD / "run.sh").write_text(_rn)
print("run.sh: %d dead actions removed, %d lines left" % (len(_removed), len(_rn.splitlines())))
for d in ("aa_cluster_on", "aa_cluster_off", "altscreen_on", "altscreen_off", "altscreen_grid", "altscreen_safearea",
          "extract_lsd", "rgd_enable", "rgd_disable"):
    shutil.rmtree(GD / "actions" / d)

# 1.0.2: install / uninstall logs that could not go to the card (install_log.py keeps them in /tmp)
edit(G + "/actions/logging/custom.sh", "# ---- 1.3.3 flight recorder (persistent, includes the previous MMI boot) ----\n",
     "# ---- 1.0.2: install / uninstall logs kept in the unit's RAM (the card took no writes then) ----\n"
     "for f in /tmp/mibflow_install_*.txt /tmp/mibflow_uninstall_*.txt; do\n"
     "    [ -f \"$f\" ] || continue\n"
     "    mkdir -p \"$OUT/install\" 2>/dev/null && cp \"$f\" \"$OUT/install/\" 2>/dev/null\n"
     "done\n"
     "# ---- 1.3.3 flight recorder (persistent, includes the previous MMI boot) ----\n")
edit(G + "/actions/logging/custom.sh", "# ---- 1.3.3 flight recorder (persistent, includes the previous MMI boot) ----\n",
     "cp /tmp/carplay_settings \"$OUT/carplay_settings.txt\" 2>/dev/null\n"
     "cp /tmp/aa_tee_stats \"$OUT/aa_tee_stats.txt\" 2>/dev/null\n"
     "# 1.0 (idea: kamgurgul e9bd3ad, issue #62 'black screen, MMI restarts' on P5092): the HMI's own\n"
     "# error dumps (j9 -DErrorDumpDir, persistent flash). At most 1 MB per file and 16 MB in all.\n"
     "ERRDUMP=${CP_ERRDUMP_DIR:-/mnt/ota/system/logs}\n"
     "ls -la \"$ERRDUMP\" > \"$OUT/errdump_ls.txt\" 2>&1\n"
     "if [ -d \"$ERRDUMP\" ]; then\n"
     "    mkdir -p \"$OUT/errdump\"; ed_total=0\n"
     "    for f in \"$ERRDUMP\"/*; do\n"
     "        [ -f \"$f\" ] || continue\n"
     "        sz=$(wc -c < \"$f\" 2>/dev/null); sz=${sz##* }\n"
     "        case $sz in ''|*[!0-9]*) continue ;; esac\n"
     "        [ \"$sz\" -gt 1048576 ] && sz=1048576\n"
     "        if [ $((ed_total + sz)) -gt 16777216 ]; then echo \"errdump: 16 MB reached at ${f##*/}\" >> \"$OUT/info.txt\"; break; fi\n"
     "        dd if=\"$f\" of=\"$OUT/errdump/${f##*/}\" bs=4096 count=256 2>/dev/null || echo \"errdump: dd failed ${f##*/}\" >> \"$OUT/info.txt\"\n"
     "        ed_total=$((ed_total + sz))\n"
     "    done\n"
     "fi\n"
     "# ---- 1.3.3 flight recorder (persistent, includes the previous MMI boot) ----\n")

# 1.0.1 (after the errdump block above exists):
PFST = "/mnt/app/eso/hmi/engdefs/scripts/carplay/mibflow_pf_status.sh"
# Log save: the small, decisive evidence first, so a save interrupted during the long errdump
# copy (the friend's 001 stopped there: no config/, no core/) still carries it.  Crash dumps of the
# CarPlay process (dio_manager*) are copied here, private installs only, at most 8 MB.
edit(G + "/actions/logging/custom.sh", "# 1.0 (idea: kamgurgul e9bd3ad, issue #62", '''# ---- 1.0.1: decisive evidence first (firewall, configs, CarPlay crash dumps) ----
/bin/sh ''' + PFST + ''' > "$OUT/firewall_6031.txt" 2>&1
mkdir -p "$OUT/config"
for f in /mnt/system/etc/pf.conf /mnt/system/etc/pf.ecm0.conf /mnt/system/etc/pf.mlan0.conf \\
         /mnt/system/etc/pf.ppp0.conf /mnt/system/etc/pf.*.mibflow-stock /mnt/system/etc/pf.*.carplay-stock; do
    [ -f "$f" ] && cp "$f" "$OUT/config/" 2>/dev/null
done
mkdir -p "$OUT/core"
ls -la ${CP_CORE_SRC:-/mnt/ota/system/core} > "$OUT/core/ls.txt" 2>&1
if [ ! -e /mnt/app/root/mibflow_public.on ]; then
    cd_total=0
    for f in ${CP_CORE_SRC:-/mnt/ota/system/core}/dio_manager*; do
        [ -f "$f" ] && [ -s "$f" ] || continue
        sz=$(wc -c < "$f" 2>/dev/null); sz=${sz##* }
        case $sz in ''|*[!0-9]*) continue ;; esac
        [ $((cd_total + sz)) -gt 8388608 ] && { echo "core: 8 MB reached at ${f##*/}" >> "$OUT/info.txt"; break; }
        cp "$f" "$OUT/core/" 2>/dev/null && cd_total=$((cd_total + sz))
    done
fi
sync
# 1.0 (idea: kamgurgul e9bd3ad, issue #62''')
edit(G + "/actions/logging/custom.sh", 'mkdir "$OUT/core"\n', 'mkdir -p "$OUT/core"\n')
edit(G + "/actions/logging/custom.sh", 'mkdir "$OUT/config"\n', 'mkdir -p "$OUT/config"\n')
edit(G + "/actions/logging/custom.sh", '''    p=$PREV/core/${f##*/}
''', '''    [ -f "$OUT/core/${f##*/}" ] && continue   # 1.0.1: already saved by the early block
    p=$PREV/core/${f##*/}
''')

# ---- 5. version / docs ---------------------------------------------------------------------
# 1.x history docs describe components 2.0 no longer has: drop them, ship fresh 2.0 docs.
import fnmatch
OLD_DOCS = ["00_CURRENT_RELEASE_FIX*", "00_L1_READ_FIRST_PL.txt", "CARPLAY_DENSITY_LAB_V1_PL.txt", "MIBFLOW_1.3.*",
            "MIBFLOW_FIX*", "MIBFLOW_L12*", "MIBFLOW_MENU_FIX*", "MIBFLOW_P0_*", "MIBFLOW_R6_*", "MIBFLOW_R7_*",
            "MIBFLOW_INSTALLER_DIAGNOSTIC_MODE_PL.txt", "MIBFLOW_LUKA_AUDIO_FUNCTIONS_PL.txt", "MIBFLOW_README_INSTALL_UPDATE_*",
            "MIBFLOW_RELEASE_NOTES.txt", "RELEASE_NOTES.txt", "MIBFLOW_VALIDATION.txt", "VALIDATION.txt",
            "REGRESSION_PLAN_PL.txt", "MIBFLOW_REPORT_TEMPLATE_PL.txt", "REPORT_TEMPLATE_PL.txt"]
for q in sorted(W.iterdir()):
    if q.is_file() and any(fnmatch.fnmatch(q.name, pat) for pat in OLD_DOCS):
        q.unlink()
for f in ["00_START_HERE_MIBFLOW_PL.txt", "00_START_HERE_MIBFLOW_EN.txt", "README_INSTALL_UPDATE_PL.txt",
          "README_INSTALL_UPDATE_EN.txt"]:
    (W / f).write_text((KIT / "docs" / f).read_text().replace("@VERSION@", V).replace("@LUKA@", R.LUKA).replace("@VER@", R.VERSION))
    assert "@" not in (W / f).read_text()
# 1.0: MIBFlow's own third-party notices (were the base package's) + the FFmpeg LGPL text, in every package
_tp = (KIT / "public/THIRD_PARTY_NOTICES.md").read_text().replace("@LUKA_COMMIT@", R.LUKA_COMMIT)
for f in ["THIRD_PARTY_NOTICES.md", "MIBFLOW_THIRD_PARTY_NOTICES.md"]:
    (W / f).write_text(_tp)
shutil.copytree(KIT / "public/licenses", W / "licenses", dirs_exist_ok=True)
lineage = R.LUKA + " + MIBFlow layer (from MIBFlow 1.3.4)"
for f in ["MIBFLOW_RELEASE", "MIBFLOW_RELEASE.txt"]:
    (W / f).write_text(V + " (P5092 MU1329)\nBuild lineage: " + lineage + "\n")
(W / "VERSION").write_text(V + "\n")
(W / "MIBFLOW_PACKAGE_TYPE.txt").write_text(V + " WITH_MIB V3.8.0 P5092 MU1329\n")
(W / "PACKAGE_TYPE.txt").write_text(V + " WITH_MIB V3.8.0 P5092 MU1329\n")
_CL = R.changelogs()
(W / "00_CURRENT_RELEASE_PL.txt").write_text("Aktualna wersja: %s. Zmiany: %s; starsze opisy: docs/changelog/.\n" % (V, _CL[-1]))
shutil.copy2(KIT / _CL[-1], W / _CL[-1])                      # 2.2.1: only the current one in the root
(W / "docs/changelog").mkdir(parents=True)
for cl in _CL[:-1]:
    shutil.copy2(KIT / cl, W / "docs/changelog" / cl)
for old in ["MIBFLOW_LUKA_AUDIO_SOURCE_PROVENANCE.txt"]:
    (W / old).write_text("MIBFlow native source: " + R.LUKA + " + MIBFlow delta (SOURCE package, tree/).\n"
                         "Audio: " + R.LUKA + " hook/audio unchanged; NOAUDIO = HOOK_AUDIO=0 of the same tree.\n")

# ---- 6. tests -------------------------------------------------------------------------------
TD = W / "tests/mibflow"
for t in sorted(TD.glob("test_*.py")):
    t.unlink()
shutil.rmtree(TD / "ui103h", ignore_errors=True)
shutil.copy2(KIT / "tests/test_mibflow_200.py", TD / "test_mibflow_200.py")
shutil.copy2(KIT / "tests/test_vc_status_behaviour.py", TD / "test_vc_status_behaviour.py")
shutil.copy2(KIT / "tests/test_monitor_aa.py", TD / "test_monitor_aa.py")
shutil.copy2(KIT / "tests/test_slot_native.py", TD / "test_slot_native.py")
shutil.copy2(LK / "mibflow_native/mibflow_slot.c", TD / "mibflow_slot.c")   # the handover test compiles the real slot program
shutil.copy2(KIT / "tests/test_hwsrc_fix.py", TD / "test_hwsrc_fix.py")
shutil.copy2(KIT / "tests/test_aa_watch.py", TD / "test_aa_watch.py")
shutil.copy2(KIT / "tests/test_menu_hold.py", TD / "test_menu_hold.py")
shutil.rmtree(TD / "java", ignore_errors=True)
shutil.copytree(KIT / "tests/java", TD / "java")
shutil.copy2(KIT / "tests/run_all_tests.py", TD / "run_all_tests.py")
(TD / "README.md").unlink(missing_ok=True)
shutil.rmtree(TD / "fixtures", ignore_errors=True)   # 1.3.4 fixtures, used by no 2.0 test
shutil.copy2(KIT / "tests/README_TESTS.md", TD / "README.md")

# ---- 1.0 beta4: GEM menu update is atomic (the old menu + esd stay until the new ones are in place) -------------
edit("mod/menu/custom.sh", '''rm -rf "$DST" && mv "$STAGE" "$DST" || { echo "FAILED: installing $DST"; exit 1; }

cp "$SRC/mib2q-carplay.esd" "$ESD.new.$$" && chmod 644 "$ESD.new.$$" && mv "$ESD.new.$$" "$ESD" \\
    || { echo "FAILED: installing $ESD"; rm -f "$ESD.new.$$"; exit 1; }
''', '''# 1.0 beta4: the old menu folder and esd are only set aside; any failure below puts them back.
OLD=$DST.old.$$
ESD_OLD=$ESD.old.$$
# beta7: a power cut between "set aside" and "activate" of an earlier run leaves the only good copy in *.old.*;
# put it back before anything is cleaned up.
if [ ! -d "$DST" ]; then for o in "$DST".old.*; do [ -d "$o" ] && mv "$o" "$DST" && break; done; fi
if [ ! -f "$ESD" ]; then for o in "$ESD".old.*; do [ -f "$o" ] && mv -f "$o" "$ESD" && break; done; fi
rm -rf "$DST".old.* "$ESD".old.* 2>/dev/null
gem_restore() {
    rm -rf "$DST" "$STAGE" "$ESD.new.$$"
    [ -d "$OLD" ] && mv "$OLD" "$DST"
    [ -f "$ESD_OLD" ] && mv -f "$ESD_OLD" "$ESD"
    echo "FAILED: $1 - the previous GEM menu was restored"
    exit 1
}
if [ -d "$DST" ]; then mv "$DST" "$OLD" || { rm -rf "$STAGE"; echo "FAILED: cannot set the old menu aside"; exit 1; }; fi
if [ -f "$ESD" ]; then cp -p "$ESD" "$ESD_OLD" || gem_restore "cannot keep the old $ESD"; fi
mv "$STAGE" "$DST" || gem_restore "installing $DST"
cp "$SRC/mib2q-carplay.esd" "$ESD.new.$$" && chmod 644 "$ESD.new.$$" && mv -f "$ESD.new.$$" "$ESD" \\
    || gem_restore "installing $ESD"
rm -rf "$OLD" "$ESD_OLD"
''')

# 1.0.1: installing / updating the GEM menu keeps the language chosen in GEM (marker
# /mnt/app/root/mibflow_lang.en, set by "lang_en"); 1.0 always put the Polish page back.
edit("mod/menu/custom.sh", '''cp "$SRC/mib2q-carplay.esd" "$ESD.new.$$" && chmod 644 "$ESD.new.$$" && mv -f "$ESD.new.$$" "$ESD" \\
    || gem_restore "installing $ESD"''', '''GEM_PAGE=$SRC/mib2q-carplay.esd
if [ -e "${CP_LANG_MARK:-/mnt/app/root/mibflow_lang.en}" ] && [ -f "$DST/mibflow-menu-en.txt" ]; then
    GEM_PAGE=$DST/mibflow-menu-en.txt   # 1.0.1: keep the English menu chosen earlier in GEM
    echo "custom.sh: keeping the English MIBFlow menu"
fi
cp "$GEM_PAGE" "$ESD.new.$$" && chmod 644 "$ESD.new.$$" && mv -f "$ESD.new.$$" "$ESD" \\
    || gem_restore "installing $ESD"''')

# ---- 1.0 beta4: payload checksum table read by the installer before it changes anything ---------------------------
def _posix_cksum(data):
    crc = 0
    for b in data:
        crc ^= b << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
    n = len(data)
    while n:
        crc ^= (n & 0xFF) << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
        n >>= 8
    return (~crc) & 0xFFFFFFFF
(C / "MIBFLOW_PAYLOAD.cksum").unlink(missing_ok=True)
_tab = []
for _q in sorted(C.iterdir()):
    if _q.is_file() and not _q.is_symlink():
        _d = _q.read_bytes()
        _tab.append("%d %d %s\n" % (_posix_cksum(_d), len(_d), _q.name))
(C / "MIBFLOW_PAYLOAD.cksum").write_text("".join(_tab))

# ---- 7. sums, STANDALONE, SOURCE -------------------------------------------------------------
# 1.0.3-beta1 (tools/lint_qnx_sh.py, rule U1): every RCC -> MMX forward passes its arguments with
# ${1+"$@"}.  A bare "$@" under set -u stops the QNX shell when the script got no arguments
# (the 1.0.2-beta10..17 M.I.B. install bug); these copies only run on a manual RCC start.
for _p in W.rglob("*.sh"):
    _t = _p.read_text(errors="replace")
    _n = _t.replace('exec on -f mmx /bin/sh "$D/custom.sh" "$@"', 'exec on -f mmx /bin/sh "$D/custom.sh" ${1+"$@"}')
    if _n != _t:
        _p.write_text(_n)
        print("  forward ${1+\"$@\"}: %s" % _p.relative_to(W))

SK = ("SHA256SUMS.txt", "MIBFLOW_SHA256SUMS.txt", "BUNDLE_SHA256SUMS.txt")
def sums(root, skip):
    names = sorted(str(q.relative_to(root)) for q in root.rglob("*") if q.is_file() and q.name not in skip)
    return "".join("%s  %s\n" % (sha(root / n), n) for n in names)
for f in SK:
    (W / f).write_text(sums(W, SK))
MIB_TOP = {"esd", "apps", "patches", "Launcher", "config", "backup", ".github"}
MIB_FILES = {"start", "metainfo2.txt", "bash.png", "GEM.png", "README.md", "_Swdlautorun.txt", "Password_List_V4.0.pdf",
             "PATCH COMPATIBILITY TABLE.pdf", "M.I.B. - More Incredible Bash - Mibsolution Wiki.url",
             "NOT FOR COMMERCIAL USE - IF YOU BOUGHT THIS YOU GOT RIPPED OFF.txt",
             ".git-blame-ignore-revs", ".gitattributes", ".gitignore"} | set(SK)
def keep(rel):
    parts = rel.split("/")
    if len(parts) == 1:
        return rel not in MIB_FILES
    if parts[0] in MIB_TOP or "__pycache__" in parts:
        return False
    if parts[0] == "mod":
        return any(rel == k or rel.startswith(k) for k in ("mod/menu/", "mod/install/", "mod/custom.sh", "mod/command.sh"))
    return parts[0] in ("carplay", "tests", "licenses")
SA = OUT / "STANDALONE"
for q in sorted(W.rglob("*")):
    if q.is_file() and keep(str(q.relative_to(W))):
        d = SA / q.relative_to(W)
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(q, d)
(SA / "MIBFLOW_PACKAGE_TYPE.txt").write_text(V + " STANDALONE P5092 MU1329 (requires existing M.I.B. card)\n")
(SA / "PACKAGE_TYPE.txt").write_text(V + " STANDALONE P5092 MU1329 (requires existing M.I.B. card)\n")
for f in SK:
    (SA / f).write_text(sums(SA, SK))

S = OUT / "SOURCE"
S.mkdir()
# 2.0.8: the patch is LuKa base -> the EXACT tree shipped below (working tree, not a branch
# tip), and the release refuses to build with untracked/uncommitted sources it would miss.
_dirty = subprocess.check_output(["git", "-C", str(LK), "status", "--porcelain", "--", "java_patch", "hook",
                                  "maneuver_render", "altscreen_render", "common", "scripts"], text=True).strip()
assert not _dirty, "uncommitted sources in the tree - commit them first:\n" + _dirty
subprocess.check_call(["git", "-C", str(LK), "merge-base", "--is-ancestor", R.LUKA_COMMIT, "HEAD"])  # base really merged
PATCH = "MIBFLOW_%s_vs_LuKa_%s.patch" % (R.VERSION, R.LUKA_COMMIT)
subprocess.check_call(["git", "-C", str(LK), "diff", R.LUKA_COMMIT, "HEAD", "--", ".",
                       ":(exclude)mibflow_classes"], stdout=open(S / PATCH, "w"))
TREE = S / "tree"
TREE.mkdir()
for d in ["java_patch", "java_resources", "mibflow_classes", "aa_port", "mibflow_native", "altscreen_render", "apac_decoder", "common", "hook",
          "maneuver_render", "scripts", "toolchain"]:
    shutil.copytree(LK / d, TREE / d, ignore=shutil.ignore_patterns("build", "*.o", "__pycache__"))
for f in ["LICENSE", "NOTICE.md"]:
    shutil.copy2(LK / f, TREE / f)
# 1.0 (audits beta8/1.0): the host tests that the SOURCE tests/*.sh compile ship with the tree
(TREE / "tests").mkdir()
for f in ["aa_uiconfig_test.c", "aa_tee_stats_test.c"]:
    shutil.copy2(LK / "tests" / f, TREE / "tests" / f)
# 2.6.5 (audit 14): the Java-API check named in the changelog ships with the sources
(S / "tools").mkdir(exist_ok=True)
shutil.copy2(KIT / "tools/api_check.py", S / "tools/api_check.py")
shutil.copy2(KIT / "tools/api_check_jcl.py", S / "tools/api_check_jcl.py")
shutil.copy2(KIT / "tools/lint_qnx_sh.py", S / "tools/lint_qnx_sh.py")          # 1.0.3-beta2: release gate
(S / "selftest").mkdir(exist_ok=True)
for _f in ("mibflow_selftest.sh", "mibflow_selftest_gem.sh"):
    shutil.copy2(KIT / "selftest" / _f, S / "selftest" / _f)
cmd = (NATIVEKIT / NATIVECMD).read_text().replace('cd "$HERE"', 'cd "$HERE"\n# SOURCE layout: the tree lives in ./tree (the kit calls it ./src)\n[ -e src ] || ln -s tree src')
(S / "BUILD_NATIVE.command").write_text(cmd)
os.chmod(S / "BUILD_NATIVE.command", 0o755)
shutil.copy2(KIT / "build_jar_portable.sh", S / "build_jar.sh")
os.chmod(S / "build_jar.sh", 0o755)
shutil.copytree(PAY, S / "payload", ignore=shutil.ignore_patterns("*.so", "altscreen_render", "altscreen_render_aa", "mibflow_slot", "*.jar", "__pycache__",
                                                                    "deva-ctrl-qc.so.*"))
shutil.copytree(KIT / "harness", S / "host_tests", ignore=shutil.ignore_patterns("cls*", "*.class"))
shutil.copytree(KIT / "tests", S / "tests")
os.makedirs(S / "design", exist_ok=True)
shutil.copy2(KIT / "qmenu" / "qmenu_bake.py", S / "design" / "qmenu_bake.py")
shutil.copytree(KIT / "qmenu" / "hosttest", S / "design" / "qmenu_hosttest",
                ignore=shutil.ignore_patterns("t", "dump*", "inc"))
for f in ["assemble_200.py", "install_log.py", "release.py", "hist_200_tuples.txt", "hist_201_tuples.txt"] + R.changelogs()[-1:] + R.gem_patches():
    shutil.copy2(KIT / f, S / f)
(S / "changelog").mkdir()
for f in R.changelogs()[:-1]:
    shutil.copy2(KIT / f, S / "changelog" / f)
(S / "changelog" / "historia_2.x").mkdir()                     # 1.0-beta1: numbering restarted
for f in R.history_changelogs():
    shutil.copy2(KIT / f, S / "changelog" / "historia_2.x" / f)
shutil.copytree(KIT / "gem", S / "gem", ignore=shutil.ignore_patterns("__pycache__"))   # menu table + generator
(S / "README_SOURCE_PL.txt").write_text(
    V + " - zrodla\n"
    "Baza: LuKa mib2q-carplay-rgi " + R.LUKA + ".\n"
    + PATCH + ": cala roznica MIBFlow (Java + natywne) wzgledem tej bazy LuKi.\n"
    "release.py: jedyne miejsce z numerem wersji i baza LuKi.\n"
    "gem/gem_menu_table.py: jedyne miejsce, gdzie definiuje sie menu GEM (gem_menu.py je generuje).\n"
    "mibflow_classes/: dwie klasy stock (gestosc CarPlay) z MIBFlow 1.3.4, dolaczane do jara.\n"
    "tree/: CALE drzewo zrodel uzyte do tego wydania (LuKa " + R.LUKA_COMMIT + " + zmiany MIBFlow).\n"
    "BUILD_NATIVE.command: hooki + renderery w Dockerze (toolchain LuKi 8.5) z tree/.\n"
    "build_jar.sh: carplay_hook.jar z tree/ (JDK 8; jar fabryczny Audi z repo LuKi - patrz naglowek).\n"
    "assemble_200.py: skladanie paczek; sciezki wejsciowe przez zmienne MIBFLOW_* (patrz poczatek pliku).\n"
    "payload/: skrypty startowe, instalator, biblioteka audio, zasoby LuKi.\n"
    "host_tests/ + tests/: testy zachowania (Java) i instalatora (piaskownica).\n"
    "Testy uruchamiane z tej paczki (2.7.2):\n"
    "  python3 tests/test_mibflow_200.py <rozpakowany WITH_MIB>   - kontrakt paczki\n"
    "  sh tests/test_runsh_272.sh <rozpakowany WITH_MIB>          - akcje GEM w piaskownicy (restart, motyw)\n"
    "  sh tests/test_menu_host.sh                                 - Quick Menu z tree/ vs design/qmenu_bake.py\n"
    "     (gcc, python3 + Pillow + numpy; z tree/ i design/ tej paczki)\n"
    "  javac/java tests/java/OwnerT.java z carplay_hook.jar        - restart z Quick Menu tylko ze znanym pid sesji\n"
    "Pelnego skladania (assemble_200.py) i piaskownicy instalatora nie da sie powtorzyc bez paczki bazowej\n"
    "LuKi i firmware (zmienne MIBFLOW_*): to swiadome ograniczenie, nie brak plikow.\n")
(S / "SHA256SUMS.txt").write_text(sums(S, ("SHA256SUMS.txt",)))
print("assembled", V, "files WITH_MIB=%d STANDALONE=%d SOURCE=%d" % (
    sum(1 for q in W.rglob("*") if q.is_file()), sum(1 for q in SA.rglob("*") if q.is_file()),
    sum(1 for q in S.rglob("*") if q.is_file())))
