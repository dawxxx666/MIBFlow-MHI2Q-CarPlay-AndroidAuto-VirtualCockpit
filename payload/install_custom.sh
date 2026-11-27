#!/bin/sh
# M.I.B. -> Advanced Settings -> Run Custom Script.
# MIBFlow 2.x QNX INSTALLER: LuKa MHI2Q-2026-11-04 runtime + MIBFlow layer, transactional.
# QNX 6.5 /bin/sh is ksh (pdksh) - this script stays inside its portable subset.
# Copy into /mod/ on the M.I.B. SD; resources live in /mod/carplay/.
#
# Install:
#   - our files: the hook .so, maneuver_render, its flag atlas, the carplay_*.sh
#     scripts and the jar. No stock file is replaced. Two layouts, both accepted:
#       * flat: the release assets dropped straight into carplay/ - each known
#         name goes to its fixed on-unit path (see flat_dest);
#       * tree: carplay/root/<on-unit path> copied onto "/".
#   - in-place runtime patches (per-unit / stock-dependent), done here:
#       * smartphone_integrator.json  - replace the "carplay" child by path, and the
#                                       "gal" (Android Auto) child when the release has it
#       * dio_manager.json            - register the iAP2 route-guidance message IDs
# No CRC gymnastics, no lock dir. Atomic renames. Upgrade-safe: a stock backup of
# each edited config is kept once so uninstall restores the original.
# Copyright (c) 2026 LuKa (@LuKa_dev)
set -u
PATH=/proc/boot:/bin:/usr/bin:/usr/sbin:/sbin:/mnt/app/armle/bin:/mnt/app/armle/usr/bin
export PATH

mibflow_save_wait() {
    MIBFLOW_WAIT=${MIBFLOW_SAVE_WAIT:-20}
    case "$MIBFLOW_WAIT" in ''|*[!0-9]*) MIBFLOW_WAIT=20 ;; esac
    sync
    if [ "$MIBFLOW_WAIT" -gt 0 ]; then
        echo "Making sure changes are saved (${MIBFLOW_WAIT} s)..."
        sleep "$MIBFLOW_WAIT"
    fi
    sync
}
MIBFLOW_INCOMING_PRELOAD=${LD_PRELOAD-}
unset LD_PRELOAD

case $0 in */*) D=${0%/*} ;; *) D=. ;; esac
D=$(cd "$D" && pwd) || exit 1

# GEM runs on MMX. Forward a manual RCC launch (the MMX-local check below is false
# once we are on MMX, so this never loops).
if [ ! -d /mnt/app/eso/hmi/lsd ] && [ -d /net/mmx/mnt/app/eso/hmi/lsd ]; then
    exec on -f mmx /bin/sh "$D/custom.sh" ${1+"$@"}
fi

RES=${CP_INSTALL_RES:-$D/carplay}  # resources (carplay_child.json, flat release assets);
                               # the GEM CarPlay menu points this at the release on the card
ROOT=$RES/root                 # optional "/" tree
ACTION=${1:-install}

MFL_SRC=
if [ "$ACTION" = install ]; then
    case $RES in
        */mod/carplay) MFL_SRC=${RES%/mod/carplay} ;;
        */carplay)     MFL_SRC=${RES%/carplay} ;;
    esac
fi
# MIBFlow 1.0.1: install log on the SD card (also when the install fails).
if [ -z "${MIBFLOW_INSTALL_LOG:-}" ]; then
    MFL_CARD=$MFL_SRC
    case $MFL_CARD in ''|/mnt/*|/tmp/*|/dev/*) MFL_CARD= ;; esac
    MFL_TMP=${MIBFLOW_LOG_TMP:-/tmp}
    MFL_KEEP=${MIBFLOW_LOG_KEEP:-/mnt/app/root/mibflow_logs}
    MFL_STAMP=$(date +%Y%m%d_%H%M%S 2>/dev/null) || MFL_STAMP=
    case $MFL_STAMP in ''|*[!0-9_]*) MFL_STAMP=run$$ ;; esac
    mfl_free() {
        mfl_i=1
        mfl_n=$1/$2_$MFL_STAMP
        while [ -e "$mfl_n.txt" ] || [ -e "${mfl_n}_OK.txt" ] || [ -e "${mfl_n}_FAILED.txt" ]; do
            mfl_i=$((mfl_i + 1))
            mfl_n=$1/$2_${MFL_STAMP}_$mfl_i
            [ "$mfl_i" -lt 100 ] || break
        done
        echo "$mfl_n.txt"
    }
    MIBFLOW_INSTALL_LOG=
    MFL_WHERE=
    if [ -n "$MFL_CARD" ] && [ -d "$MFL_CARD" ] && mkdir -p "$MFL_CARD/MIBFlow_logs" 2>/dev/null; then
        MFL_F=$(mfl_free "$MFL_CARD/MIBFlow_logs" install)
        if ( : >> "$MFL_F" ) 2>/dev/null; then MIBFLOW_INSTALL_LOG=$MFL_F; MFL_WHERE="SD card"; fi
    fi
    if [ -z "$MIBFLOW_INSTALL_LOG" ] && [ -d "$MFL_TMP" ]; then
        MFL_F=$(mfl_free "$MFL_TMP" mibflow_install)
        if ( : >> "$MFL_F" ) 2>/dev/null; then MIBFLOW_INSTALL_LOG=$MFL_F; MFL_WHERE=unit; fi
    fi
    if [ -n "$MIBFLOW_INSTALL_LOG" ]; then
            export MIBFLOW_INSTALL_LOG
            MFL_RC=$MFL_TMP/mibflow_install_rc.$$   # 1.0.2: not on the card (it may stop taking writes)
            rm -f "$MFL_RC"
            MFL_REL=$(cat "$MFL_CARD/carplay/VERSION" 2>/dev/null || echo unknown)
            if [ "$MFL_WHERE" = unit ]; then
                echo "Log: no SD card that takes writes - the log is kept in the unit."
            fi
            {
                echo "MIBFlow install log"
                echo "status: STARTED (renamed _OK / _FAILED at the end; a name without them = interrupted)"
                echo "date: $(date 2>/dev/null)"
                echo "script: $0 ${1+$*}"
                echo "card: ${MFL_CARD:-none}  log on: $MFL_WHERE"
                echo "release on card: $MFL_REL"
                echo "installed before: $(cat /mnt/app/root/hooks/mibflow_variant.txt 2>/dev/null || echo none)"
                echo "----"
            } 2>/dev/null >> "$MIBFLOW_INSTALL_LOG"
            { /bin/sh "$0" ${1+"$@"}; echo $? > "$MFL_RC"; } 2>&1 |
            while IFS= read -r mfl_line || [ -n "$mfl_line" ]; do
                echo "$mfl_line"
                echo "$mfl_line" 2>/dev/null >> "$MIBFLOW_INSTALL_LOG"
            done
            mfl_rc=$(cat "$MFL_RC" 2>/dev/null)
            rm -f "$MFL_RC"
            case $mfl_rc in ''|*[!0-9]*) mfl_rc=1 ;; esac
            {
                echo "----"
                echo "RESULT: exit $mfl_rc"
                if [ "$mfl_rc" -ne 0 ]; then
                    echo "== install journal =="
                    cat /mnt/app/root/mibflow_install.journal 2>&1
                    echo "== transaction dir =="
                    ls -l /mnt/app/root/.mibflow-install-tx 2>&1
                    echo "== hooks =="
                    ls -l /mnt/app/root/hooks 2>&1
                    echo "== free space =="
                    df /mnt/app /mnt/system 2>&1
                    echo "== card =="
                    ls -l "${MFL_CARD:-/fs/sda0}" "${MFL_CARD:-/fs/sda0}/carplay" 2>&1
                fi
            } 2>/dev/null >> "$MIBFLOW_INSTALL_LOG"
            if [ "$mfl_rc" -eq 0 ]; then mfl_end=OK; else mfl_end=FAILED; fi
            mfl_final=${MIBFLOW_INSTALL_LOG%.txt}_$mfl_end.txt
            mv -f "$MIBFLOW_INSTALL_LOG" "$mfl_final" 2>/dev/null || mfl_final=$MIBFLOW_INSTALL_LOG
            mfl_base=${mfl_final##*/}
            sync
            if mkdir -p "$MFL_KEEP" 2>/dev/null && cp -f "$mfl_final" "$MFL_KEEP/install_${mfl_base#*install_}" 2>/dev/null; then
                mfl_k=0
                for mfl_f in $(ls -t "$MFL_KEEP"/install_*.txt 2>/dev/null); do
                    mfl_k=$((mfl_k + 1))
                    [ "$mfl_k" -le 5 ] || rm -f "$mfl_f"
                done
                echo "$mfl_end  release $MFL_REL  log $mfl_base ($MFL_WHERE)  $(date 2>/dev/null)" > "$MFL_KEEP/last_install.txt" 2>/dev/null
                sync
            fi
            echo ""
            if [ "$MFL_WHERE" = unit ]; then
                echo "Result: $mfl_end. Log kept in the unit (no SD card that takes writes)."
                echo "GEM -> MIBFlow -> Serwis -> save logs copies it to a working card (do not restart first if the install failed)."
            elif [ "$mfl_rc" -ne 0 ]; then
                echo "Install log saved on the SD card: MIBFlow_logs/$mfl_base"
                echo "Send this file (and a photo of this screen) to the MIBFlow author."
            else
                echo "Result: OK. Log on the SD card: MIBFlow_logs/$mfl_base"
            fi
            exit "$mfl_rc"
    fi
fi

HOOKS=/mnt/app/root/hooks
JARS=/mnt/app/eso/hmi/lsd/jars
# Flat release asset -> on-unit path. Anything else in carplay/ is ignored.
flat_dest() {
    case $1 in
        libcarplay_hook.so|libcarplay_hook_noaudio.so|libcarplay_hook_audio.so|libcarplay_apac.so|scene_masknet_c.bin|deva-ctrl-qc.so.mibflow-audio-patched|mibflow_audio_lib.sh|mibflow_audio_control.sh|maneuver_render|flag_atlas.rgba|mibflow_variant.txt) echo "$HOOKS/$1" ;;
        maneuver_render.red|mibflow_vc_status.sh) echo "$HOOKS/$1" ;;
        carplay_startup.sh|carplay_monitor.sh|carplay_processes.sh|carplay_cleanup.sh|carplay_ncm_cleanup.sh|aa_startup.sh) echo "$HOOKS/$1" ;;
        carplay_hook.jar) echo "$JARS/$1" ;;
        altscreen_render|altscreen_render_aa|libaa_cluster_hook.so|mibflow_slot) echo "$HOOKS/$1" ;;
        *) return 1 ;;
    esac
}
CFG=/mnt/system/etc/eso/production/smartphone_integrator.json
DIO=/mnt/system/etc/eso/production/dio_manager.json

mode_for() {
    case $1 in
        */deva-ctrl-qc.so.mibflow-audio-patched) echo 644 ;;
        *.so|*.so.*)        echo 755 ;;
        */maneuver_render|*/maneuver_render.red)  echo 755 ;;
        */altscreen_render|*/altscreen_render_aa|*/mibflow_slot|*/nav_boost) echo 755 ;;
        *.sh)               echo 755 ;;
        *)                  echo 644 ;;  # atlas, .jar
    esac
}
# count occurrences of $2 in $1 (ksh-safe, no external tools)
count_char() { n=0; rest=$1; while :; do case $rest in *"$2"*) rest=${rest#*"$2"}; n=$((n+1)) ;; *) break ;; esac; done; echo "$n"; }

backup_once() { [ -e "$2" ] || cp -p "$1" "$2" || { echo "FAILED backup $2"; return 1; }; }

# ---- MMI Sound -> CarPlay UpMix language integration -------------------------
# The JAR uses tone lang_data slots 1000..1005.  Patch them transactionally and
# keep an ownership record so uninstall never overwrites a later foreign edit.
LANG_ZIP=/mnt/app/eso/hmi/lsd/jars/lang_data.zip
LANG_BACKUP_DIR=$HOOKS/mibflow_upmix_lang_backup
LANG_BACKUP=$LANG_BACKUP_DIR/lang_data.zip.original
LANG_BACKUP_CKSUM=$LANG_BACKUP_DIR/original.cksum
LANG_PATCHED_CKSUM=$LANG_BACKUP_DIR/patched.cksum
LANG_OWNERSHIP=$LANG_BACKUP_DIR/ownership

mfu_cksum_line() {
    [ -f "$1" ] || return 1
    set -- $(cksum "$1" 2>/dev/null)
    [ $# -ge 2 ] || return 1
    printf '%s %s\n' "$1" "$2"
}

mfu_lang_backup_valid() {
    [ -f "$LANG_BACKUP" ] && [ -f "$LANG_BACKUP_CKSUM" ] || return 1
    mfu_now=$(mfu_cksum_line "$LANG_BACKUP") || return 1
    IFS= read -r mfu_saved < "$LANG_BACKUP_CKSUM" || return 1
    [ "$mfu_now" = "$mfu_saved" ]
}

mfu_lang_backup_once() {
    [ -f "$LANG_ZIP" ] || { echo "FAILED: no $LANG_ZIP for CarPlay UpMix MMI labels"; return 1; }
    if [ -e "$LANG_BACKUP" ]; then
        mfu_lang_backup_valid || { echo 'FAILED: UpMix lang_data baseline backup is corrupt'; return 1; }
        return 0
    fi
    mkdir -p "$LANG_BACKUP_DIR" || return 1
    # 1.0.1: over a plain LuKa install lang_data.zip already carries LuKa's UpMix texts and
    # LuKa kept the original as lang_data.zip.carplay-stock: that original is the baseline,
    # so uninstall gives back the stock file and not LuKa's edit (sandbox scenario E).
    mfu_src=$LANG_ZIP
    if [ -f "$LANG_ZIP.carplay-stock" ]; then
        mfu_src=$LANG_ZIP.carplay-stock
        echo '  MMI Sound: using the stock lang_data.zip kept by the previous install as the baseline'
    fi
    cp -p "$mfu_src" "$LANG_BACKUP.new.$$" || { rm -f "$LANG_BACKUP.new.$$"; return 1; }
    mv -f "$LANG_BACKUP.new.$$" "$LANG_BACKUP" || { rm -f "$LANG_BACKUP.new.$$"; return 1; }
    mfu_cksum_line "$LANG_BACKUP" > "$LANG_BACKUP_CKSUM.new.$$" || return 1
    mv -f "$LANG_BACKUP_CKSUM.new.$$" "$LANG_BACKUP_CKSUM" || return 1
    return 0
}

find_mfu_mp() {
    mp=${CARPLAY_MICROPYTHON:-}
    [ -n "$mp" ] && [ -f "$mp" ] && return 0
    mfu_pkg=
    case "$RES" in */carplay) mfu_pkg=${RES%/carplay} ;; esac
    for c in "$mfu_pkg/apps/sbin/beta/micropython" \
             "$D/../../apps/sbin/beta/micropython" \
             "$D/../../../apps/sbin/beta/micropython" \
             "$(command -v micropython 2>/dev/null)"; do
        [ -n "$c" ] && [ -f "$c" ] && { mp=$c; return 0; }
    done
    return 1
}

patch_upmix_lang() {
    if ! find_mfu_mp; then
        # 1.0.2-beta16: a GEM update from a card without M.I.B. (STANDALONE / GITHUB package) failed here
        # although the MMI texts were already ours (log 2026-11-22).  Texts this MIBFlow wrote earlier
        # and nobody changed since: keep them; only a unit without them still needs M.I.B.
        if [ -f "$LANG_PATCHED_CKSUM" ] && [ -f "$LANG_ZIP" ]; then
            mfu_now=$(mfu_cksum_line "$LANG_ZIP") || mfu_now=
            IFS= read -r mfu_saved < "$LANG_PATCHED_CKSUM" || mfu_saved=
            if [ -n "$mfu_now" ] && [ "$mfu_now" = "$mfu_saved" ]; then
                echo '  MMI Sound: CarPlay texts kept from the previous install (no M.I.B. on this card; new texts come with an update from an M.I.B. card)'
                return 0
            fi
        fi
        echo 'FAILED: M.I.B. micropython not found; refusing unlabeled CarPlay UpMix MMI row'
        echo 'Use the MIBFlow package WITH M.I.B. (..._WITH_MIB_...zip) on the card. Nothing was changed.'
        return 1
    fi
    [ -f "$RES/upmix_lang.py" ] && [ -f "$RES/ldzip.py" ] || { echo 'FAILED: UpMix lang patch resources missing'; return 1; }
    mfu_lang_backup_once || return 1
    rm -f "$LANG_ZIP.carplay-new"
    "$mp" -X heapsize=32M "$RES/upmix_lang.py" "$LANG_ZIP" || \
    "$mp" "$RES/upmix_lang.py" "$LANG_ZIP" || {
        rm -f "$LANG_ZIP.carplay-new"
        echo 'FAILED: CarPlay UpMix texts not installed; transaction will restore lang_data.zip'
        return 1
    }
    mfu_after=$(mfu_cksum_line "$LANG_ZIP") || return 1
    IFS= read -r mfu_original < "$LANG_BACKUP_CKSUM" || return 1
    printf '%s\n' "$mfu_after" > "$LANG_PATCHED_CKSUM.new.$$" || return 1
    mv -f "$LANG_PATCHED_CKSUM.new.$$" "$LANG_PATCHED_CKSUM" || return 1
    if [ "$mfu_after" = "$mfu_original" ]; then
        printf '%s\n' unchanged > "$LANG_OWNERSHIP.new.$$" || return 1
    else
        printf '%s\n' changed > "$LANG_OWNERSHIP.new.$$" || return 1
    fi
    mv -f "$LANG_OWNERSHIP.new.$$" "$LANG_OWNERSHIP" || return 1
    echo '  MMI Sound: CarPlay UpMix labels installed (ownership recorded)'
    return 0
}


# ---- transactional installer --------------------------------------------------
# Snapshot every file that this install may replace before the first mutation.
# A persistent journal lets the next install recover an interrupted update after
# power loss.  Normal shell errors/signals roll back immediately via the EXIT trap.
TX_DIR=${MIBFLOW_TX_DIR:-/mnt/app/root/.mibflow-install-tx}
TX_JOURNAL=${MIBFLOW_TX_JOURNAL:-/mnt/app/root/mibflow_install.journal}
TX_ACTIVE=0
# Persistent user/migration state changed by this installer. Keeping it in the
# same snapshot makes late-stage failures reversible as well, not only runtime/config.
TX_STATE_PATHS="
/mnt/system/etc/pf.conf
/mnt/app/eso/hmi/lsd/jars/NavActiveIgnore.jar
/mnt/app/eso/hmi/lsd/jars/navignore_audi.jar
/mnt/app/eso/hmi/lsd/jars/navignore_vw.jar
/mnt/system/etc/pf.ecm0.conf
/mnt/system/etc/pf.mlan0.conf
/mnt/system/etc/pf.ppp0.conf
/mnt/system/etc/pf.conf.mibflow-stock
/mnt/system/etc/pf.ecm0.conf.mibflow-stock
/mnt/system/etc/pf.mlan0.conf.mibflow-stock
/mnt/system/etc/pf.ppp0.conf.mibflow-stock
/mnt/app/root/mibflow_maps30.on
/mnt/app/root/mibflow_nav_boost.on
/mnt/app/root/mibflow_domain_rescue.on
/mnt/app/root/mibflow_alt_early.on
/mnt/app/root/mibflow_geometry_j.on
/mnt/app/root/aa_cluster.daynight
/mnt/app/root/mibflow_aa_theme_optin.on
/mnt/app/root/mibflow_maps30.off
/mnt/app/root/carplay_nav_boost.off
/mnt/app/root/carplay_domain_rescue.off
/mnt/app/root/mibflow_j2_defaults.done
/mnt/app/root/mibr-carplay111-nav.surface
/mnt/app/root/mibr-carplay111-url-map.enabled
/mnt/app/root/mibr-carplay111-rgi-url.disabled
/mnt/app/root/mibr-carplay111-nav-query.enabled
/mnt/app/root/mibr-carplay111-fps
/mnt/app/root/mibr-carplay111-physical
/mnt/app/root/mibflow_rc4d_test_baseline.done
/mnt/app/root/mibflow_rc5b_product_defaults.done
/mnt/app/root/mibflow_hud_only.on
/mnt/app/root/mibflow_waiting_screen.on
/mnt/app/root/mibflow_luka_audio_mode
/mnt/app/root/mibflow_luka_audio_active
/mnt/app/root/mibflow_luka_audio_pending_restart
/mnt/app/root/mibflow_luka_audio_blocked
/mnt/app/root/mibflow_luka_audio_amp_state
/mnt/app/root/mibflow_luka_upmix_level
/mnt/app/root/hooks/mibflow_audio_backup/deva-ctrl-qc.so.original
/mnt/app/root/hooks/mibflow_audio_backup/deva-ctrl-qc.cksum
/mnt/app/eso/hmi/lsd/jars/lang_data.zip
/mnt/app/root/hooks/mibflow_upmix_lang_backup/lang_data.zip.original
/mnt/app/root/hooks/mibflow_upmix_lang_backup/original.cksum
/mnt/app/root/hooks/mibflow_upmix_lang_backup/patched.cksum
/mnt/app/root/hooks/mibflow_upmix_lang_backup/ownership
/mnt/app/armle/lib/dll/deva-ctrl-qc.so
/mnt/app/root/mibflow_rc5d_loader_defaults.done
/mnt/app/root/mibr-carplay111-viewareas.single
/mnt/app/root/altscreen_render.hwdecode.off
/mnt/app/root/altscreen_render.aa.hwdecode.off
/mnt/app/root/altscreen_render.hwdecode.delayed
/mnt/app/root/mibflow_rc6_integrated_defaults.done
/mnt/app/root/mibflow_rc6d8b_loader_off.done
/mnt/app/root/mibflow_102_map_only_surface.done
/mnt/app/root/mibflow_102_badges_on.done
/mnt/app/root/mibflow_102_live_guidance.done
/mnt/app/root/mibflow_guidance_visible.off
/mnt/app/root/mibflow_fix6c_defaults.done
/mnt/app/root/mibflow_quickmenu.on
/mnt/app/root/mibflow_quickmenu.off
/mnt/app/root/mibflow_fix7_presentation_defaults.done
/mnt/app/root/mibflow_cp_daynight.mode
/mnt/app/mibr-carplay111.noadvertise
/mnt/app/carplay_rgd.disabled
/mnt/app/carplay_aa.disabled
/mnt/app/root/mibflow_aa.on
/mnt/app/root/mibflow_aa.off
/mnt/app/root/aa_map.off
/mnt/app/root/mibflow_aa_quickmenu.off
/mnt/app/root/aa_cluster.off
/mnt/app/carplay_touchpad_dpad.off
/mnt/app/carplay_touchpad_absolute.on
/mnt/app/carplay_siri_short.on
/mnt/app/root/hooks/mibflow_base.jar
/mnt/app/root/hooks/mibflow_phone.jar
/mnt/app/root/hooks/libmibflow_phone.so
/mnt/app/root/hooks/mibflow_on.token
/mnt/app/mibflow_phone.on
/mnt/app/mibflow_phone.off
/mnt/app/mibflow_vc_guidance.disabled
/mnt/app/mibflow_menu_language.en
/mnt/app/eso/hmi/engdefs/scripts/carplay/.mibflow_cp_physical320
/mnt/app/eso/bin/apps/smartphone_integrator
/mnt/app/eso/bin/apps/smartphone_integrator.carplay-stock
/mnt/app/eso/lib/libairplay.so
/mnt/app/eso/lib/libairplay.so.carplay-stock
/mnt/app/armle/usr/sbin/mcd
/mnt/app/armle/usr/sbin/mcd.carplay-stock
/mnt/system/etc/mcd.conf
/mnt/system/etc/mcd.conf.carplay-stock
/mnt/system/etc/scripts/startncm.sh
/mnt/system/etc/scripts/startncm.sh.carplay-stock
/mnt/system/etc/scripts/stopncm.sh
/mnt/system/etc/scripts/stopncm.sh.carplay-stock
/mnt/system/etc/usblauncher_otg.lua
/mnt/system/etc/usblauncher_otg.lua.carplay-stock
/mnt/app/root/hooks/libcarplay_hook.so
/mnt/app/root/hooks/libaltscreen111_mhi2q.so
/mnt/app/root/hooks/libaltscreen111_mhi2q.instant.so
/mnt/app/root/hooks/libaltscreen111_mhi2q.smooth.so
/mnt/app/root/hooks/libaltscreen111_mhi2q.jtest.instant.so
/mnt/app/root/hooks/libaltscreen111_mhi2q.jtest.smooth.so
/mnt/app/root/hooks/libmibflow_daynight.so
/mnt/app/root/hooks/libmibflow_maps30.so
/mnt/app/root/hooks/nav_boost
/mnt/app/root/hooks/libaa_cluster_hook.so
/mnt/app/root/hooks/aa_startup.sh
/mnt/app/root/hooks/r7/altscreen_render
/mnt/app/root/mibflow_200_defaults.done
/mnt/app/root/mibflow_unit_patches.own
/mnt/app/root/mibflow_menu_style
/mnt/app/root/mibflow_waiting_style
/mnt/app/root/mibflow_fast_guidance_off.on
/mnt/app/root/mibflow_settings.req
/mnt/app/root/mibflow_210_defaults.done
/mnt/app/root/mibflow_211_cards.done
/mnt/app/root/mibflow_small_cards.off
/mnt/app/root/mibflow_view_refresh.off
/mnt/app/root/mibflow_map_only_url
/mnt/app/root/mibflow_menu_hold_slow.on
/mnt/app/root/mibflow_hud_v1.on
/mnt/app/root/mibflow_hud_v3.on
/mnt/app/root/mibflow_sport_shift.off
/mnt/app/root/mibflow_phys_pct
/mnt/app/root/mibflow_frame_pct
/mnt/app/root/mibflow_small_pos
/mnt/app/root/mibflow_show_speedlimit.on
/mnt/app/root/mibflow_show_compass.on
/mnt/app/root/mibflow_second_maneuver.on
/mnt/app/root/mibflow_safe_low.on /mnt/app/root/mibflow_safe_lower.on
/mnt/app/root/mibflow_safe_wide
/mnt/app/root/mibflow_safe_classic
/mnt/app/root/mibflow_safe_sport
/mnt/app/root/mibflow_aa_daynight.off
/mnt/app/root/aa_cluster.dpi
/mnt/app/root/aa_cluster.insets
/mnt/app/root/mibflow_aa_zone_low.on /mnt/app/root/mibflow_aa_zone_lower.on /mnt/app/root/aa_cluster.turncard /mnt/app/root/aa_main_density_mm
/mnt/app/root/mibflow_theme
/mnt/app/root/mibflow_public.on
/mnt/app/root/mibflow_eta.on
/mnt/app/root/mibflow_missed_reset_ts
/mnt/app/root/mibflow_map_audi.on
/mnt/app/root/mibflow_aa_assist_short.on
/mnt/app/root/mibflow_aa_console_keys.on
/mnt/app/root/mibflow_aa_assist_short.off /mnt/app/root/mibflow_aa_console_keys.off
/mnt/app/root/mibflow_siri_short.off /mnt/app/root/mibflow_radio_key_car.on
/mnt/app/root/mibflow_adapter_compat.on
/mnt/app/root/mibflow_window_pct
/mnt/app/carplay_touchpad_dpad.off
"

tx_write_phase() {
    tx_phase=$1
    tx_jtmp=$TX_JOURNAL.new.$$
    printf '%s\n' "$tx_phase" > "$tx_jtmp" || { echo "FAILED: cannot write install journal"; rm -f "$tx_jtmp"; return 1; }
    mv -f "$tx_jtmp" "$TX_JOURNAL" || { echo "FAILED: cannot activate install journal"; rm -f "$tx_jtmp"; return 1; }
    sync
    echo "  install journal: $tx_phase"
    return 0
}

tx_snapshot_path() {
    tx_path=$1; tx_key=$2
    if [ -e "$tx_path" ]; then
        cp -p "$tx_path" "$TX_DIR/snap/$tx_key" || { echo "FAILED: snapshot $tx_path"; return 1; }
        tx_state=present
    else
        tx_state=absent
    fi
    printf '%s|%s|%s\n' "$tx_key" "$tx_state" "$tx_path" >> "$TX_DIR/manifest" \
        || { echo "FAILED: snapshot manifest"; return 1; }
    return 0
}

tx_restore_snapshot() {
    [ -s "$TX_DIR/manifest" ] || { echo "CRITICAL: transaction manifest missing; automatic rollback unavailable"; return 1; }
    tx_failed=0
    while IFS='|' read -r tx_key tx_state tx_path; do
        [ -n "$tx_path" ] || continue
        if [ "$tx_state" = present ]; then
            tx_parent=${tx_path%/*}
            mkdir -p "$tx_parent" || { echo "CRITICAL: rollback mkdir $tx_parent"; tx_failed=1; continue; }
            tx_tmp=$tx_path.mibflow-rollback.$$
            cp -p "$TX_DIR/snap/$tx_key" "$tx_tmp" \
                && mv -f "$tx_tmp" "$tx_path" \
                || { echo "CRITICAL: rollback restore failed: $tx_path"; rm -f "$tx_tmp"; tx_failed=1; }
        else
            rm -f "$tx_path" || { echo "CRITICAL: rollback remove failed: $tx_path"; tx_failed=1; }
        fi
    done < "$TX_DIR/manifest"
    [ "$tx_failed" = 0 ] || return 1
    sync
    echo "  transaction rollback restored pre-install runtime/config state"
    return 0
}

tx_cleanup() {
    rm -rf "$TX_DIR" 2>/dev/null || true
    rm -f "$TX_JOURNAL" 2>/dev/null || true
}

recover_pending_transaction() {
    if [ -e "$TX_JOURNAL" ]; then
        tx_old_phase=
        IFS= read -r tx_old_phase < "$TX_JOURNAL" || true
        case "$tx_old_phase" in
            COMMITTED)
                echo "  cleaning committed install journal from previous run"
                tx_cleanup
                return 0
                ;;
            PREPARED|PAYLOAD_DONE|CONFIG_DONE|SETTINGS_DONE)
                echo "  interrupted install detected ($tx_old_phase); restoring snapshot before update"
                [ -d "$TX_DIR" ] || { echo "FAILED: interrupted install journal exists but snapshot is missing"; return 1; }
                tx_restore_snapshot || { echo "FAILED: interrupted install rollback failed; journal retained"; return 1; }
                tx_cleanup
                return 0
                ;;
            ROLLED_BACK)
                tx_cleanup
                return 0
                ;;
            *)
                echo "FAILED: unknown install journal state '$tx_old_phase'; refusing to modify runtime"
                return 1
                ;;
        esac
    fi
    # A snapshot without PREPARED means no mutation was allowed to start yet.
    if [ -d "$TX_DIR" ]; then
        echo "  removing stale pre-journal transaction snapshot"
        rm -rf "$TX_DIR" || return 1
    fi
    return 0
}

tx_begin() {
    rm -rf "$TX_DIR" || return 1
    mkdir -p "$TX_DIR/snap" || { echo "FAILED: cannot create transaction snapshot"; return 1; }
    : > "$TX_DIR/manifest" || return 1

    tx_snapshot_path "$CFG" cfg_current || return 1
    tx_snapshot_path "$DIO" dio_current || return 1
    tx_snapshot_path "$CFG.carplay-stock" cfg_backup || return 1
    tx_snapshot_path "$DIO.carplay-stock" dio_backup || return 1

    tx_i=0
    while IFS='|' read -r tx_src tx_dest; do
        [ -n "$tx_dest" ] || continue
        tx_i=$((tx_i+1))
        tx_snapshot_path "$tx_dest" runtime_$tx_i || return 1
    done < "$LIST"

    tx_s=0
    for tx_state_path in $TX_STATE_PATHS; do
        tx_s=$((tx_s+1))
        tx_snapshot_path "$tx_state_path" state_$tx_s || return 1
    done

    tx_write_phase PREPARED || return 1
    TX_ACTIVE=1
    return 0
}

tx_commit() {
    sync
    tx_write_phase COMMITTED || return 1
    TX_ACTIVE=0
    tx_cleanup
    sync
    return 0
}

tx_exit_handler() {
    tx_rc=$?
    if [ "$TX_ACTIVE" = 1 ]; then
        echo "FAILED: install aborted after PREPARED; starting automatic rollback"
        if tx_restore_snapshot; then
            tx_write_phase ROLLED_BACK >/dev/null 2>&1 || true
            tx_cleanup
        else
            echo "CRITICAL: automatic rollback incomplete. Keep $TX_JOURNAL and $TX_DIR for recovery; DO NOT REBOOT."
        fi
    fi
    return $tx_rc
}
trap 'tx_exit_handler' 0
trap 'echo "FAILED: install interrupted by signal"; exit 1' 1 2 15

# The release assets, dropped flat into carplay/.  All or nothing: a partly copied
# release would pair a new carplay_startup.sh with an old monitor, so it stops here.
FLAT_ASSETS="libcarplay_hook_noaudio.so libcarplay_hook_audio.so libcarplay_apac.so scene_masknet_c.bin deva-ctrl-qc.so.mibflow-audio-patched mibflow_audio_lib.sh mibflow_audio_control.sh altscreen_render flag_atlas.rgba mibflow_variant.txt carplay_startup.sh
carplay_monitor.sh carplay_processes.sh carplay_cleanup.sh carplay_ncm_cleanup.sh carplay_hook.jar aa_startup.sh
maneuver_render.red mibflow_vc_status.sh libaa_cluster_hook.so altscreen_render_aa mibflow_slot"

# Payload as "source|destination" lines into $1.  Flat assets are checked by name,
# never by walking the card.  The optional root/ tree needs find: QNX fs-dos cannot
# stat ".." inside the folders of some FAT cards, so find reports
# "./dir/..: Filename too long" and exits 1 although the list is complete.  Tolerate
# exactly that error; anything else (or an empty list) still fails.
list_payload() {
    : > "$1" || { echo "FAILED create $1"; return 1; }
    missing=
    for a in $FLAT_ASSETS; do
        if [ -f "$RES/$a" ]; then printf '%s|%s\n' "$RES/$a" "$(flat_dest "$a")" >> "$1"
        elif [ "$a" = deva-ctrl-qc.so.mibflow-audio-patched ] && [ -f "$RES/MIBFLOW_PUBLIC.txt" ]; then
            :   # 1.0 public package: no Harman binary shipped, made from this unit's own file (public_deva)
        else missing="$missing $a"; fi
    done
    if [ -s "$1" ] && [ -n "$missing" ]; then
        echo "FAILED release incomplete, missing in $RES:$missing"; rm -f "$1"; return 1
    fi
    # 2.2.1: the red program is the only arrows/Quick Menu program; it is installed under both names
    # (maneuver_render.red = kept copy, maneuver_render = the one that runs).  No tree payload, no
    # optional assets (do not walk a FAT card with find(1) on QNX).
    if [ -f "$RES/maneuver_render.red" ]; then
        printf '%s|%s\n' "$RES/maneuver_render.red" "$HOOKS/maneuver_render" >> "$1"
    fi
    [ -s "$1" ] || { echo "no payload in $RES (release files or root/ tree)"; rm -f "$1"; return 1; }
}

# ---- smartphone_integrator.json: replace a child by path ----------------------
# patch_child <child> <fragment> <launcher>: replace children.<child> with the
# fragment. <launcher> names our wrapper, so a config that already runs it is not
# taken as the stock backup.
patch_child() {
    CHILD=$1; FRAG=$2; LAUNCHER=$3
    [ -f "$CFG" ]  || { echo "  WARN no SI config at $CFG - skipping json"; return 0; }
    [ -f "$FRAG" ] || { echo "  WARN no ${FRAG##*/} resource - skipping json"; return 0; }
    tmp=$CFG.carplay-new.$$
    : > "$tmp" || { echo "FAILED create $tmp"; return 1; }
    state=copy; hits=0; depth=0
    while IFS= read -r line || [ -n "$line" ]; do
        if [ "$state" = copy ]; then
            case $line in
                *"\"$CHILD\""*:*)
                    set -f; set -- $line; set +f
                    compact=; for part in "$@"; do compact=$compact$part; done
                    [ "$compact" = "\"$CHILD\":{" ] || { echo "  WARN unsupported $CHILD layout"; rm -f "$tmp"; return 1; }
                    hits=$((hits+1)); state=skip; depth=0 ;;
                *) printf '%s\n' "$line" >> "$tmp"; continue ;;
            esac
        fi
        opens=$(count_char "$line" '{'); closes=$(count_char "$line" '}')
        depth=$((depth + opens - closes))
        if [ "$depth" -le 0 ]; then
            printf '        "%s": ' "$CHILD" >> "$tmp"
            cat "$FRAG" >> "$tmp"
            rest=${line##*\}}                                 # keep the trailing comma;
            [ -z "$rest" ] || printf '%s\n' "$rest" >> "$tmp"  # nothing else: no blank line
            state=copy
        fi
    done < "$CFG"
    [ "$hits" = 1 ] && [ "$state" = copy ] || { echo "  WARN expected one $CHILD child (hits=$hits)"; rm -f "$tmp"; return 1; }
    o=$(grep -c '"exec"' "$CFG"); n=$(grep -c '"exec"' "$tmp")
    [ "$o" = "$n" ] || { echo "  WARN SI child count changed ($o->$n)"; rm -f "$tmp"; return 1; }
    already_patched=0
    if grep -q 'carplay_startup.sh' "$CFG" || grep -q 'aa_startup.sh' "$CFG"; then
        already_patched=1
    fi
    if [ "$already_patched" = 1 ] && [ ! -e "$CFG.carplay-stock" ]; then
        echo "FAILED: SI is already MIBFlow-patched but no trusted rollback baseline exists"
        rm -f "$tmp"
        return 1
    fi
    if [ ! -e "$CFG.carplay-stock" ]; then
        backup_once "$CFG" "$CFG.carplay-stock" || { rm -f "$tmp"; return 1; }
    fi
    grep -q "$LAUNCHER" "$CFG" || [ -e "$CFG.carplay-stock" ] || {
        echo "  WARN $CHILD child left as is: no $CFG.carplay-stock to restore it from"; rm -f "$tmp"; return 1; }
    chmod 644 "$tmp" || { echo "FAILED chmod $tmp"; rm -f "$tmp"; return 1; }
    mv -f "$tmp" "$CFG" || { echo "FAILED activate $CFG"; rm -f "$tmp"; return 1; }
    echo "  SI json: $CHILD child patched"
}

# extract_child <child> <config> <out>: the JSON object of children.<child> (stock layout).
extract_child() {
    X_CHILD=$1; X_SRC=$2; X_OUT=$3
    : > "$X_OUT" || return 1
    x_state=find; x_depth=0
    while IFS= read -r x_line || [ -n "$x_line" ]; do
        if [ "$x_state" = find ]; then
            case $x_line in
                *"\"$X_CHILD\""*:*)
                    set -f; set -- $x_line; set +f
                    x_c=; for x_p in "$@"; do x_c=$x_c$x_p; done
                    [ "$x_c" = "\"$X_CHILD\":{" ] || return 1
                    printf '{\n' >> "$X_OUT"; x_state=copy; x_depth=1; continue ;;
                *) continue ;;
            esac
        fi
        x_depth=$((x_depth + $(count_char "$x_line" '{') - $(count_char "$x_line" '}')))
        if [ "$x_depth" -le 0 ]; then
            printf '%s}\n' "${x_line%\}*}" >> "$X_OUT"
            return 0
        fi
        printf '%s\n' "$x_line" >> "$X_OUT"
    done < "$X_SRC"
    return 1
}

patch_json() {
    patch_child carplay "$RES/carplay_child.json" carplay_startup.sh || return 1
    # MIBFlow 2.3.0: the Android Auto child ("gal") runs aa_startup.sh, which always ends in the
    # stock gal. With MIBFlow Android Auto OFF (default, /mnt/app/carplay_aa.disabled) it does
    # nothing else. The stock child is restored from the pre-MIBFlow baseline on uninstall.
    patch_child gal "$RES/aa_child.json" aa_startup.sh || return 1
    patch_otg_cleanup || return 1
    return 0
}


# ==== LuKa MHI2Q-2026-10-29 in-place patches (from LuKa's installer, unchanged logic) ====
mode_for_luka() { mode_for "$1"; }
# SI's usb.otgStackCleanupScript tears NCM down after every session with no identity;
# point it at our wrapper, which passes the ended session's NCM generation to stopncm.sh.
OTG_CLEANUP=/mnt/app/root/hooks/carplay_ncm_cleanup.sh
patch_otg_cleanup() {
    grep -q "\"otgStackCleanupScript\":\"$OTG_CLEANUP\"" "$CFG" && { echo "  SI otg cleanup already ours"; return 0; }
    [ "$(grep -c '"otgStackCleanupScript":"/etc/scripts/stopncm.sh"' "$CFG")" = 1 ] ||
        { echo "  WARN SI otgStackCleanupScript not the stock stopncm.sh - left as-is"; return 0; }
    tmp=$CFG.carplay-new.$$; : > "$tmp" || { echo "FAILED create $tmp"; return 1; }
    while IFS= read -r line || [ -n "$line" ]; do
        case $line in *'"otgStackCleanupScript":"/etc/scripts/stopncm.sh"'*)
            line=${line%%/etc/scripts/stopncm.sh*}$OTG_CLEANUP${line#*/etc/scripts/stopncm.sh} ;;
        esac
        printf '%s\n' "$line" >> "$tmp"
    done < "$CFG"
    grep -q "\"otgStackCleanupScript\":\"$OTG_CLEANUP\"" "$tmp" || { echo "  WARN SI otg cleanup edit failed"; rm -f "$tmp"; return 1; }
    chmod 644 "$tmp"; mv -f "$tmp" "$CFG" && echo "  SI otg cleanup -> $OTG_CLEANUP"
}

# ---- NCM fence: generation-aware startncm/stopncm + usblauncher_otg.lua ------
# Fixes the fast-replug race where a late teardown destroys the new carplay0
# (docs/connect-and-usb/USB_REPLUG_RECOVERY.md).  The two scripts are whole files, so only over
# the exact stock they were written against (MU1316 P5087) or our own copy; usblauncher_otg.lua
# gets only its two NCM command lines patched, so stock, our current fence and any older one
# all end the same.  Anything else is left alone - the scripts and the Lua work independently,
# so a skip is never half-broken.  The unit has no cmp: compare as text.  An older copy of our
# own scripts (marker line) counts as ours, so a script update still installs.  The scripts'
# stock copy for uninstall comes from the bundled original with the file's mode, so it is exact
# and executable even if an older install already replaced the file.
NCM_SCRIPTS="/mnt/system/etc/scripts/startncm.sh /mnt/system/etc/scripts/stopncm.sh"
NCM_LUA=/mnt/system/etc/usblauncher_otg.lua
NCM_FILES="$NCM_SCRIPTS $NCM_LUA"
NCM_MARK='Generation-aware replacement for the stock MU1316'
same_text() { [ -f "$1" ] && [ -f "$2" ] && [ "$(cat "$1")" = "$(cat "$2")" ]; }
ncm_known() {   # $1 = on-unit script: stock, current payload, or an older copy of ours
    same_text "$1" "$RES/ncm/stock/${1##*/}" || same_text "$1" "$RES/ncm/payload/${1##*/}" ||
        grep -q "$NCM_MARK" "$1" 2>/dev/null
}
# ncm_lua <in> <out>: the start command gets the USB generation args, the stop command the
# CarLife-aware block (kept if already there).  Fails unless each line is found exactly once.
ncm_lua() {
    n_start=0; n_stop=0; block=0
    grep -q 'stopncm.sh carplay0' "$1" && block=1
    while IFS= read -r line || [ -n "$line" ]; do
        ind=${line%%[! ]*}
        case ${line#"$ind"} in      # the whole statement only: anything else on the line is not ours to edit
            'return ("/etc/scripts/startncm.sh " .. Device_Stack.path .. " " .. interface .. " " .. iopkt_instance)'|\
            'return ("/etc/scripts/startncm.sh " .. Device_Stack.path .. " " .. interface .. " " .. iopkt_instance .. " $(busno) $(devno) $(iface)")')
                n_start=$((n_start + 1))
                line=$ind'return ("/etc/scripts/startncm.sh " .. Device_Stack.path .. " " .. interface .. " " .. iopkt_instance .. " $(busno) $(devno) $(iface)")' ;;
            'return "/etc/scripts/stopncm.sh"')
                if [ $block = 0 ]; then
                    n_stop=$((n_stop + 1))
                    # one %s per line: the unit's printf does not reuse the format for extra args
                    printf '%s\n%s\n%s\n%s\n%s\n' "${ind}if not posix.stat(\"/tmp/carlife_active\") then" \
                        "$ind    "'return "/etc/scripts/stopncm.sh carplay0 $(busno) $(devno) $(iface)"' \
                        "${ind}else" "$ind    "'return "/etc/scripts/stopncm.sh"' "${ind}end"
                    continue
                fi ;;
        esac
        printf '%s\n' "$line"
    done < "$1" > "$2" || return 1
    [ $n_start = 1 ] && { [ $block = 1 ] || [ $n_stop = 1 ]; }
}
patch_ncm() {
    ok=1
    for dest in $NCM_SCRIPTS; do
        n=${dest##*/}
        [ -f "$RES/ncm/stock/$n" ] && [ -f "$RES/ncm/payload/$n" ] || { echo "  WARN no NCM resources - NCM scripts skipped"; ok=0; break; }
        sh -n "$RES/ncm/payload/$n" || { echo "  WARN $n on the card is damaged - NCM scripts skipped (copy mod/ again)"; ok=0; break; }
        ncm_known "$dest" || { echo "  WARN $dest is not the known stock - NCM scripts skipped (firmware differs)"; ok=0; break; }
    done
    [ $ok = 1 ] && for dest in $NCM_SCRIPTS; do
        n=${dest##*/}
        if [ ! -e "$dest.carplay-stock" ]; then
            cp "$RES/ncm/stock/$n" "$dest.carplay-stock" && chmod $(mode_for_luka "$dest") "$dest.carplay-stock" ||
                { echo "FAILED backup $dest"; rm -f "$dest.carplay-stock"; return 1; }
        fi
        if same_text "$dest" "$RES/ncm/payload/$n"; then echo "  $dest already fenced"; continue; fi
        tmp=$dest.carplay-new.$$
        cp "$RES/ncm/payload/$n" "$tmp" && chmod $(mode_for_luka "$dest") "$tmp" && mv -f "$tmp" "$dest" ||
            { echo "FAILED install $dest"; rm -f "$tmp"; return 1; }
        echo "  $dest"
    done
    dest=$NCM_LUA; tmp=$dest.carplay-new.$$
    # the stock backup when the unit's copy does not patch: the 10-14 release left a broken one (#39)
    { [ -f "$dest" ] && ncm_lua "$dest" "$tmp"; } || { [ -f "$dest.carplay-stock" ] && ncm_lua "$dest.carplay-stock" "$tmp"; } ||
        { rm -f "$tmp"; echo "  WARN $dest has no single NCM start/stop command - its fence skipped (firmware differs)"; return 0; }
    if same_text "$tmp" "$dest"; then rm -f "$tmp"; echo "  $dest already fenced"; return 0; fi
    if [ ! -e "$dest.carplay-stock" ]; then
        # the unit's own file when untouched; a fence of ours was only ever made over the bundled stock
        src=$dest   # (QNX grep has no alternation: one pattern per call)
        grep -q 'stopncm.sh carplay0' "$dest" && src=$RES/ncm/stock/${dest##*/}
        grep -q 'iopkt_instance .. " $(busno)' "$dest" && src=$RES/ncm/stock/${dest##*/}
        cp "$src" "$dest.carplay-stock" && chmod $(mode_for_luka "$dest") "$dest.carplay-stock" ||
            { echo "FAILED backup $dest"; rm -f "$tmp" "$dest.carplay-stock"; return 1; }
    fi
    chmod $(mode_for_luka "$dest") "$tmp" && mv -f "$tmp" "$dest" || { echo "FAILED install $dest"; rm -f "$tmp"; return 1; }
    echo "  $dest (NCM commands patched)"
}

# ---- smartphone_integrator: SI error re-arm, patched into THIS unit's own binary --------
# carplay/binpatch.py (deploy/binpatch/ in the repo) finds the one instruction by its surrounding code, so every train
# whose SI has that code gets the fix (P5087, P5092 and K1004 do) and anything else keeps
# its stock SI.  It always patches the stock copy (.carplay-stock once it exists).
SI_BIN=/mnt/app/eso/bin/apps/smartphone_integrator
patch_si() {
    find_mfu_mp || { echo "  smartphone_integrator left stock (the USB reconnect fix needs M.I.B. micropython)"; return 0; }
    [ -f "$SI_BIN" ] || { echo "  WARN no $SI_BIN"; return 0; }
    src=$SI_BIN
    rm -f "$SI_BIN.carplay-new"
    # the SI is read whole (0.8 MB): default micropython heaps are smaller (MemoryError on the unit)
    # binpatch's own messages are for a manual run; the lines below say the same in plain words
    "$mp" -X heapsize=8M "$RES/binpatch.py" smartphone_integrator "$src" "$SI_BIN.carplay-new" > /dev/null; rc=$?
    case $rc in
        0) backup_once "$SI_BIN" "$SI_BIN.carplay-stock" || { rm -f "$SI_BIN.carplay-new"; return 1; }
           chmod 755 "$SI_BIN.carplay-new" && mv -f "$SI_BIN.carplay-new" "$SI_BIN" ||
               { rm -f "$SI_BIN.carplay-new"; echo "FAILED activate $SI_BIN"; return 1; }
           echo "  $SI_BIN (USB reconnect fix added)" ;;
        3) echo "  $SI_BIN already has the USB reconnect fix" ;;
        *) rm -f "$SI_BIN.carplay-new"; echo "  smartphone_integrator left stock (no USB reconnect fix for this firmware)" ;;
    esac
    return 0
}

# ---- libairplay: both decoder command queues 4 -> 2 on the unit's own library --------
# Shared text cannot be made writable on production QNX. Patch on disk instead;
# existing mappings keep their old inode until the next CarPlay process starts.
AIRPLAY_LIB=/mnt/app/eso/lib/libairplay.so
patch_airplay_decoder() {
    find_mfu_mp || { echo "  WARN no M.I.B. micropython - decoder queues stay stock"; return 0; }
    [ -f "$AIRPLAY_LIB" ] || { echo "  WARN no $AIRPLAY_LIB"; return 0; }
    src=$AIRPLAY_LIB
    rm -f "$AIRPLAY_LIB.carplay-new"
    "$mp" -X heapsize=8M "$RES/binpatch.py" airplay_decoder "$src" "$AIRPLAY_LIB.carplay-new"; rc=$?
    case $rc in
        0) backup_once "$AIRPLAY_LIB" "$AIRPLAY_LIB.carplay-stock" || { rm -f "$AIRPLAY_LIB.carplay-new"; return 1; }
           chmod 755 "$AIRPLAY_LIB.carplay-new" && mv -f "$AIRPLAY_LIB.carplay-new" "$AIRPLAY_LIB" ||
               { rm -f "$AIRPLAY_LIB.carplay-new"; echo "FAILED activate $AIRPLAY_LIB"; return 1; }
           echo "  $AIRPLAY_LIB (decoder queues 4 -> 2)" ;;
        3) echo "  $AIRPLAY_LIB already has depth-2 decoder queues" ;;
        *) rm -f "$AIRPLAY_LIB.carplay-new"; echo "  WARN decoder queues unchanged (unsupported library)" ;;
    esac
    return 0
}

# ---- mcd: detector fan-out coalescing, patched into THIS unit's own binary ------------
# Same signature patcher as the SI fix; mcd is byte-identical on P5087/P5092/K1004, so one
# patch covers all three.  Replaces the detector loop's sigwaitinfo wait with delay(200),
# capping media-watch scans at ~5 Hz/thread.  Non-fatal: mcd stays stock if it does not match.
MCD_BIN=/mnt/app/armle/usr/sbin/mcd
patch_mcd() {
    find_mfu_mp || { echo "  WARN no M.I.B. micropython - mcd stays stock (no fan-out coalescing)"; return 0; }
    [ -f "$MCD_BIN" ] || { echo "  WARN no $MCD_BIN"; return 0; }
    src=$MCD_BIN
    rm -f "$MCD_BIN.carplay-new"
    "$mp" -X heapsize=8M "$RES/binpatch.py" mcd "$src" "$MCD_BIN.carplay-new"; rc=$?
    case $rc in
        0) backup_once "$MCD_BIN" "$MCD_BIN.carplay-stock" || { rm -f "$MCD_BIN.carplay-new"; return 1; }
           chmod 755 "$MCD_BIN.carplay-new" && mv -f "$MCD_BIN.carplay-new" "$MCD_BIN" ||
               { rm -f "$MCD_BIN.carplay-new"; echo "FAILED activate $MCD_BIN"; return 1; }
           echo "  $MCD_BIN (detector fan-out coalescing patched in)" ;;
        3) echo "  $MCD_BIN already carries the fan-out coalescing" ;;
        *) rm -f "$MCD_BIN.carplay-new"; echo "  WARN mcd stays stock (no fan-out coalescing)" ;;
    esac
    return 0
}

# ---- mcd.conf: lower detector-thread priority (11,10 -> 11,3) so media-watch scans run on
# slack CPU.  In-place sed, idempotent, train-agnostic: only the active Priority lines are
# rewritten; the device list, commented lines and everything else stay exactly stock.
MCD_CONF=/mnt/system/etc/mcd.conf
patch_mcd_conf() {
    [ -f "$MCD_CONF" ] || { echo "  WARN no $MCD_CONF"; return 0; }
    grep -q '^Priority[[:space:]]*=[[:space:]]*11,10$' "$MCD_CONF" ||
        { echo "  $MCD_CONF already at lowered detector priority"; return 0; }
    backup_once "$MCD_CONF" "$MCD_CONF.carplay-stock" || return 1
    tmp=$MCD_CONF.carplay-new.$$
    sed 's/^\(Priority[[:space:]]*=[[:space:]]*11\),10$/\1,3/' "$MCD_CONF" > "$tmp" &&
        chmod 644 "$tmp" && mv -f "$tmp" "$MCD_CONF" ||
        { rm -f "$tmp"; echo "FAILED patch $MCD_CONF"; return 1; }
    echo "  $MCD_CONF (detector priority 11,10 -> 11,3)"
}



# ---- MIBFlow 2.0.1: ownership record of the LuKa unit patches ------------------------
# One line per file that has a .carplay-stock: "<path> <cksum> <size> <stock cksum> <stock size>"
# as left by THIS install.  The uninstaller restores a file only while it still matches.
UNIT_OWN=/mnt/app/root/mibflow_unit_patches.own
LUKA_UNIT_FILES="/mnt/app/eso/bin/apps/smartphone_integrator /mnt/app/eso/lib/libairplay.so
/mnt/app/armle/usr/sbin/mcd /mnt/system/etc/mcd.conf /mnt/system/etc/scripts/startncm.sh
/mnt/system/etc/scripts/stopncm.sh /mnt/system/etc/usblauncher_otg.lua"
unit_cksum() { set -- $(cksum "$1" 2>/dev/null); [ $# -ge 2 ] && printf '%s %s\n' "$1" "$2"; }
# unit_expected <file> <out>: what MIBFlow's own patch of the STOCK copy looks like (0 = produced)
unit_expected() {
    rm -f "$2"
    case $1 in
        "$SI_BIN")      find_mfu_mp && "$mp" -X heapsize=8M "$RES/binpatch.py" smartphone_integrator "$1.carplay-stock" "$2" >/dev/null 2>&1 ;;
        "$AIRPLAY_LIB") find_mfu_mp && "$mp" -X heapsize=8M "$RES/binpatch.py" airplay_decoder "$1.carplay-stock" "$2" >/dev/null 2>&1 ;;
        "$MCD_BIN")     find_mfu_mp && "$mp" -X heapsize=8M "$RES/binpatch.py" mcd "$1.carplay-stock" "$2" >/dev/null 2>&1 ;;
        "$MCD_CONF")    sed 's/^\(Priority[[:space:]]*=[[:space:]]*11\),10$/\1,3/' "$1.carplay-stock" > "$2" ;;
        */startncm.sh|*/stopncm.sh) cp "$RES/ncm/payload/${1##*/}" "$2" ;;
        "$NCM_LUA")     ncm_lua "$1.carplay-stock" "$2" ;;
        *) return 1 ;;
    esac
    [ -f "$2" ]
}
record_unit_patches() {
    # A file is recorded as MIBFlow's ONLY when its current bytes are proven ours:
    #   (a) equal to MIBFlow's patch of the stock copy, or
    #   (b) unchanged since the previous MIBFlow record (an older payload of ours).
    # Anything else (another mod / an update changed it, even before this reinstall) is not
    # recorded, so uninstall will leave that file and its backup alone.
    tmp=$UNIT_OWN.new.$$
    : > "$tmp" || { echo "FAILED create $tmp"; return 1; }
    for f in $LUKA_UNIT_FILES; do
        [ -f "$f" ] && [ -f "$f.carplay-stock" ] || continue
        cur=$(unit_cksum "$f"); stk=$(unit_cksum "$f.carplay-stock")
        [ -n "$cur" ] && [ -n "$stk" ] || { rm -f "$tmp"; echo "FAILED cksum $f"; return 1; }
        [ "$cur" = "$stk" ] && continue                     # still stock: nothing to own
        ours=0
        exp=/tmp/mibflow_unit_expected.$$
        if unit_expected "$f" "$exp" && [ "$(unit_cksum "$exp")" = "$cur" ]; then ours=1; fi
        rm -f "$exp"
        if [ $ours = 0 ] && [ -r "$UNIT_OWN" ]; then
            while read -r o_p o_c o_s o_bc o_bs; do
                [ "$o_p" = "$f" ] && [ "$o_c $o_s" = "$cur" ] && [ "$o_bc $o_bs" = "$stk" ] && { ours=1; break; }
            done < "$UNIT_OWN"
        fi
        if [ $ours = 1 ]; then
            printf '%s %s %s\n' "$f" "$cur" "$stk" >> "$tmp" || { rm -f "$tmp"; return 1; }
        else
            echo "  NOTE $f was changed outside MIBFlow - not claimed; uninstall will leave it as is"
        fi
    done
    mv -f "$tmp" "$UNIT_OWN" || { rm -f "$tmp"; echo "FAILED write $UNIT_OWN"; return 1; }
    echo "  unit patch ownership recorded ($UNIT_OWN)"
}

# M.I.B. NavActiveIgnore breaks CarPlay app-state ownership (LuKa): remove it.
remove_navactiveignore() {
    # 1.0 (audits F03, round 3): two phases. 1) every conflicting jar present gets a VERIFIED backup
    # (cksum) - the backup always holds the copy from just before THIS install, so uninstall restores
    # the latest state; 2) only then are the originals removed. Any failure in phase 1 removes nothing
    # and stops the install; a failure in phase 2 puts back what was already removed and stops.
    # (The three jars are also in TX_STATE_PATHS, so the install's own rollback covers them too.)
    NAI_BK=/mnt/app/root/mibflow_navignore_backup
    NAI_J="NavActiveIgnore.jar navignore_audi.jar navignore_vw.jar"
    nai_any=0
    for j in $NAI_J; do
        f=/mnt/app/eso/hmi/lsd/jars/$j
        [ -e "$f" ] || continue
        nai_any=1
        mkdir -p "$NAI_BK" && cp -p "$f" "$NAI_BK/$j.tmp" \
            && [ "$(cksum < "$f")" = "$(cksum < "$NAI_BK/$j.tmp")" ] && mv -f "$NAI_BK/$j.tmp" "$NAI_BK/$j" || {
            rm -f "$NAI_BK/$j.tmp"
            echo "FAILED: cannot back up $f (other M.I.B. mod) - nothing removed"; return 1; }
        echo "  backed up $f to $NAI_BK (restored by uninstall)"
    done
    [ "$nai_any" = 1 ] || return 0
    for j in $NAI_J; do
        f=/mnt/app/eso/hmi/lsd/jars/$j
        [ -e "$f" ] || continue
        if rm -f "$f" && [ ! -e "$f" ]; then
            echo "  removed $f (M.I.B. NavActiveIgnore conflicts with CarPlay app state)"
        else
            echo "FAILED: cannot remove $f (other M.I.B. mod, conflicts with CarPlay) - putting the removed ones back"
            for k in $NAI_J; do
                [ -e "/mnt/app/eso/hmi/lsd/jars/$k" ] || [ ! -f "$NAI_BK/$k" ] || cp -p "$NAI_BK/$k" "/mnt/app/eso/hmi/lsd/jars/$k"
            done
            return 1
        fi
    done
    return 0
}

# ---- MIBFlow 2.0: retire 1.x components that LuKa 10-29 replaces ----------------
remove_mibflow1_legacy() {
    # The boot-scoped nav_boost job must restore priorities before its helper goes away.
    if [ -x "$HOOKS/nav_boost" ]; then
        : > /mnt/app/root/carplay_nav_boost.off 2>/dev/null
        nb_wait=0
        while [ -e /tmp/carplay_nav_boost.running ] && [ "$nb_wait" -lt 8 ]; do sleep 1; nb_wait=$((nb_wait+1)); done
        if [ -f /tmp/carplay_nav_boost.state ]; then "$HOOKS/nav_boost" -r /tmp/carplay_nav_boost.state || echo "  WARN nav_boost restore failed (reboot clears it)"; fi
    fi
    for f in libcarplay_hook.so libaltscreen111_mhi2q.so libaltscreen111_mhi2q.instant.so libaltscreen111_mhi2q.smooth.so \
             libaltscreen111_mhi2q.jtest.instant.so libaltscreen111_mhi2q.jtest.smooth.so libmibflow_daynight.so \
             libmibflow_maps30.so nav_boost r7/altscreen_render; do
        [ -e "$HOOKS/$f" ] || continue
        rm -f "$HOOKS/$f" && echo "  removed MIBFlow 1.x component $HOOKS/$f" || { echo "FAILED remove $HOOKS/$f"; return 1; }
    done
    rmdir "$HOOKS/r7" 2>/dev/null
    return 0
}

# One-time 2.0 settings: LuKa's MMI "CarPlay settings" now owns Maps on Cluster, Route
# Guidance, cards during guidance, UpMix and Spatial Audio.  Old GEM-only markers that
# would contradict it are cleared once; MIBFlow-only choices (ETA, Quick Menu, roller,
# touchpad, Siri, density, loading screen) are kept.
# MIBFlow 2.5.1: Android Auto bridge default ON. Only an explicit GEM choice
# (/mnt/app/root/mibflow_aa.off) keeps it off, and that choice survives updates. Versions
# up to 2.5.0 had it off by default and no way to tell "never touched" from "switched off",
# so an update from them turns it on once.
apply_aa_default() {
    rm -f /mnt/app/root/mibflow_aa.on
    if [ -e /mnt/app/root/mibflow_aa.off ]; then : > /mnt/app/carplay_aa.disabled || return 1
    else rm -f /mnt/app/carplay_aa.disabled; fi
    return 0
}
apply_200_defaults_once() {
    B=/mnt/app/root/mibflow_200_defaults.done
    [ -e "$B" ] && { echo "  2.0 settings migration already applied"; return 0; }
    rm -f /mnt/app/mibr-carplay111.noadvertise /mnt/app/root/aa_cluster.off \
          /mnt/app/root/mibflow_guidance_visible.off /mnt/app/carplay_rgd.disabled /tmp/carplay_rgd.disabled \
          /mnt/app/root/mibflow_maps30.on /mnt/app/root/mibflow_maps30.off /mnt/app/root/mibflow_nav_boost.on \
          /mnt/app/root/carplay_nav_boost.off /mnt/app/root/mibflow_alt_early.on /mnt/app/root/mibflow_geometry_j.on \
          /mnt/app/root/aa_cluster.daynight /mnt/app/root/mibflow_aa_theme_optin.on /mnt/app/root/mibflow_cp_daynight.mode \
          /mnt/app/root/mibflow_view_transition.smooth /tmp/carplay_upmix_level || return 1
    [ -r /mnt/app/root/mibr-carplay111-nav.surface ] || printf '%s\n' base > /mnt/app/root/mibr-carplay111-nav.surface || return 1
    : > "$B" || return 1
    echo "  2.0 settings: MMI CarPlay settings own maps/guidance/UpMix; MIBFlow GEM choices kept"
    return 0
}

# One-time 2.1.0 defaults (user feedback 2026-10-31): touchpad gestures ON, map centred on the
# cluster, "follow road when far" (no far-away roundabout hanging for km).  Map position and
# "when far" are LuKa's MMI settings: Java applies the request file at the next CarPlay start
# and removes it; later choices (MMI, GEM, Quick Menu) are never overridden again.
apply_210_defaults_once() {
    B=/mnt/app/root/mibflow_210_defaults.done
    [ -e "$B" ] && { echo "  2.1 defaults already applied"; return 0; }
    rm -f /mnt/app/carplay_touchpad_dpad.off || return 1
    printf '%s\n%s\n' alt_layout=1 rgi_far=1 >> /mnt/app/root/mibflow_settings.req || return 1
    : > "$B" || return 1
    echo "  2.1 defaults: touchpad gestures ON, map centred, follow road when far (once)"
    return 0
}

# One-time 2.1.1 cards migration: LuKa's MMI setting "Karty na mapie podczas prowadzenia"
# (alt_url) is now the ONLY cards switch (MMI, Quick Menu and GEM all change it).  The old
# MIBFlow word "map" (GEM "Informacje na mapie CarPlay: WYL.") becomes LuKa "Ukryte" once;
# the surface file keeps only the ETA choice.  Java applies the request at the next start.
apply_211_cards_once() {
    B=/mnt/app/root/mibflow_211_cards.done
    [ -e "$B" ] && { echo "  2.1.1 cards migration already applied"; return 0; }
    SURF=/mnt/app/root/mibr-carplay111-nav.surface
    if [ -r "$SURF" ] && [ "$(cat "$SURF" 2>/dev/null)" = map ]; then
        printf '%s\n' base > "$SURF" || return 1
        printf '%s\n' alt_url=0 >> /mnt/app/root/mibflow_settings.req || return 1
        echo "  2.1.1: GEM cards OFF -> LuKa 'Karty na mapie: Ukryte' (once)"
    else
        echo "  2.1.1: CarPlay cards follow LuKa's MMI setting (nothing to migrate)"
    fi
    : > "$B" || return 1
    return 0
}

# ---- dio_manager.json: register the route-guidance message IDs ----------------
# The Cinemo iAP2 SDK passes only listed messages. The hook's Identify patch makes
# iOS offer route guidance but does not touch these lists. The file carries "##"
# comment lines, so it is edited as text: IDs are appended before the list's "]".
add_ids() {   # $1 = line holding one list, rest = IDs; prints the new line
    l=$1; shift
    for id in "$@"; do
        case $l in *"\"$id\""*) continue ;; esac
        head=${l%%]*}; tail=${l#*]}
        body=${head#*[}
        compact=$(printf '%s' "$body" | tr -d ' \t\r')
        if [ -z "$compact" ]; then l=$head'"'$id'"]'$tail; else l=$head', "'$id'"]'$tail; fi
    done
    printf '%s\n' "$l"
}
# Remove only exact quoted tokens from this one list (including compact lists).
# Keep foreign tokens and the rest of the line. No rewrite when nothing moves.
del_ids() {
    l=$1; shift
    pre=${l%%[*}; body=${l#*[}; tail=${body#*]}; body=${body%%]*}
    rebuilt=; moved=0
    oldifs=$IFS; IFS=,
    set -f
    for item in $body; do
        token=$(printf '%s' "$item" | tr -d ' \t\r')
        drop=0
        for id in "$@"; do [ "$token" = "\"$id\"" ] && drop=1; done
        if [ "$drop" = 1 ]; then moved=1; continue; fi
        [ -n "$token" ] || continue
        if [ -n "$rebuilt" ]; then rebuilt="$rebuilt, $token"; else rebuilt=$token; fi
    done
    set +f; IFS=$oldifs
    if [ "$moved" = 1 ]; then printf '%s[%s]%s\n' "$pre" "$rebuilt" "$tail"; else printf '%s\n' "$l"; fi
}
# Every iAP2 message the hook relies on, stock ones included: each is added only when missing,
# so a dio_manager.json that something else trimmed is repaired too; an ID found in the wrong
# list is moved (0x5203 among the received IDs kept CarPlay from starting, issue #23).  iOS identifies a feature
# only when every REQUIRED message of its group is declared, and rejects the group otherwise
# (accessoryd 27.0 __checkIdentificationInfo.kMsg*List, same rule in 26.1); required = *:
#   now playing (cover art)  sent 0x5000* 0x5002*          received 0x5001*
#   power (phone battery)    sent 0xAE00* 0xAE02*          received 0xAE01*
#   location (PASCD)         sent 0xFFFB*                  received 0xFFFA* 0xFFFC*
#   call state / comms       sent 0x4154* 0x4157*          received 0x4155* 0x4158*
#   call control             sent 0x415B 0x415C 0x415D 0x415F 0x4160 (Accept/End/Swap/Hold/Mute)
#   list updates             sent 0x4170*                  received 0x4171*
#   route guidance           sent 0x5200* 0x5203*          received 0x5201* 0x5202* 0x5204
#   vehicle status           sent 0xA101*                  received 0xA100* 0xA102*
DIO_SENT_IDS="0x5000 0x5002 0xAE00 0xAE02 0xFFFB 0x4154 0x4157 0x415B 0x415C 0x415D 0x415F 0x4160 0x4170 0x5200 0x5203 0xA101"
DIO_RECV_IDS="0x5001 0xAE01 0xFFFA 0xFFFC 0x4155 0x4158 0x4171 0x5201 0x5202 0x5204 0xA100 0xA102"
# "nmea":"0xNNNN" is the NMEA bitmask dio advertises in Identify (LocationInformationComponent).
# Bit 0x08 = PASCD (VehicleSpeedData): the hook supplies the wheel-speed sentences.
add_nmea_speed() {   # $1 = line; prints the new line
    l=$1; pre=${l%%\"nmea\":\"*}; v=${l#*\"nmea\":\"}; rest=${v#*\"}; v=${v%%\"*}
    case $v in 0x[0-9A-Fa-f]*) printf '%s"nmea":"0x%04X"%s\n' "$pre" $((v | 8)) "$rest" ;; *) printf '%s\n' "$l" ;; esac
}
# 1.0.1: a unit that had MIBSI (another CarPlay cluster mod) has the route-guidance IDs in
# dio_manager.json but no .carplay-stock, so updates were refused forever.  The stock file of
# P5092/MU1329 is known (shipped as ncm/stock/dio_manager.json.P5092_MU1329, checked by its
# cksum here because verify_payload runs later).  It becomes the baseline ONLY when the unit's
# file differs from it in nothing but the two message lists and the nmea mask (what route
# guidance mods change) and still carries every stock ID.  Anything else: refuse as before.
DIO_KNOWN_STOCK_CKSUM="3241944262 15838"
dio_filter_lists() {   # the file without the lines route-guidance mods edit
    while IFS= read -r dfl || [ -n "$dfl" ]; do
        case $dfl in
            *'"MessagesSentByAccessory":['*|*'"MessagesReceivedFromDevice":['*|*'"nmea":"0x'*) ;;
            *) printf '%s\n' "$dfl" ;;
        esac
    done < "$1"
}
dio_stock_ids() {      # every "0xNNNN" on the two list lines of $1
    while IFS= read -r dsl || [ -n "$dsl" ]; do
        case $dsl in
            *'"MessagesSentByAccessory":['*|*'"MessagesReceivedFromDevice":['*)
                while :; do
                    case $dsl in *'"0x'*) ;; *) break ;; esac
                    dsl=${dsl#*\"0x}; printf '0x%s\n' "${dsl%%\"*}"; dsl=${dsl#*\"}
                done ;;
        esac
    done < "$1"
}
rebuild_dio_baseline() {
    known=$RES/ncm/stock/dio_manager.json.P5092_MU1329
    [ -f "$known" ] || return 1
    set -- $(cksum "$known" 2>/dev/null)
    [ "$1 $2" = "$DIO_KNOWN_STOCK_CKSUM" ] || { echo "  known stock DIO on the card is damaged"; return 1; }
    a=/tmp/mibflow_dio_cur.$$; b=/tmp/mibflow_dio_stock.$$
    dio_filter_lists "$DIO" > "$a" && dio_filter_lists "$known" > "$b" || { rm -f "$a" "$b"; return 1; }
    set -- $(cksum "$a"); ca="$1 $2"; set -- $(cksum "$b"); cb="$1 $2"
    rm -f "$a" "$b"
    [ "$ca" = "$cb" ] || { echo "  dio_manager.json differs from stock outside the message lists"; return 1; }
    for id in $(dio_stock_ids "$known"); do
        grep -q "\"$id\"" "$DIO" || { echo "  dio_manager.json lost the stock ID $id"; return 1; }
    done
    cp "$known" "$DIO.carplay-stock.new.$$" && chmod 644 "$DIO.carplay-stock.new.$$" \
        && mv -f "$DIO.carplay-stock.new.$$" "$DIO.carplay-stock" \
        || { rm -f "$DIO.carplay-stock.new.$$"; return 1; }
    sync
    echo "  dio_manager.json: stock baseline rebuilt from the known P5092/MU1329 file (only the message lists were changed)"
    return 0
}

# 1.0.1: MIBSI (another CarPlay cluster mod) - two cluster mods cannot run together.
# Audit F-beta3-02: a second run must not bypass a MIBSI that is really active.  Its library
# is checked in the memory maps of the running processes (pidin mem):
#   loaded      -> MIBSI is active: always refused,
#   not loaded  -> only leftovers of an uninstall (lost SD card, LuKa issue #87): install,
#   no pidin    -> cannot tell: refused once per power cycle, a second run installs (LuKa's rule).
MIBSI_LIBS="libmhi2qcarplaycluster.so libmhi2qaacluster.so"
MIBSI_OK_MARK=/tmp/mibflow_mibsi_ok
mibsi_files() {
    for l in $MIBSI_LIBS; do [ -e "/mnt/app/eso/lib/$l" ] && return 0; done
    return 1
}
mibsi_loaded() {   # 0 loaded, 1 not loaded, 2 unknown
    command -v pidin >/dev/null 2>&1 || return 2
    pidin mem > /tmp/mibflow_pidin_mem.$$ 2>/dev/null || { rm -f /tmp/mibflow_pidin_mem.$$; return 2; }
    [ -s /tmp/mibflow_pidin_mem.$$ ] || { rm -f /tmp/mibflow_pidin_mem.$$; return 2; }
    ml=1
    for l in $MIBSI_LIBS; do grep -q "$l" /tmp/mibflow_pidin_mem.$$ && ml=0; done
    rm -f /tmp/mibflow_pidin_mem.$$
    return $ml
}
mibsi_refuse() {
    echo "FAILED: MIBSI (another CarPlay cluster mod) is still installed"
    echo ""
    echo "NIC NIE ZOSTALO ZMIENIONE - MMI jest w takim stanie jak przed instalacja."
    echo "Na MMI jest MIBSI. Dwie modyfikacje zegarow nie moga dzialac razem."
    echo "Odinstaluj MIBSI jego deinstalatorem (MIBSI-Cluster-Bridge-uninstall, czerwone menu),"
    echo "zrob restart MMI i zainstaluj MIBFlow ponownie."
}
mibsi_gate() {
    mibsi_files || return 0
    mibsi_loaded; mrc=$?
    case $mrc in
        0)  mibsi_refuse; echo "(MIBSI dziala teraz w MMI - jego biblioteka jest zaladowana.)"; return 1 ;;
        1)  echo "  MIBSI files found but not running (leftovers of an uninstall) - continuing"; return 0 ;;
    esac
    [ -e "$MIBSI_OK_MARK" ] && { echo "  MIBSI library present, state unknown - installing anyway (second run)"; return 0; }
    : > "$MIBSI_OK_MARK" 2>/dev/null
    mibsi_refuse
    echo "Jesli MIBSI jest juz odinstalowany, a to tylko pozostalosci: uruchom instalacje"
    echo "MIBFlow jeszcze raz teraz, bez restartu MMI."
    return 1
}

# 1.0.1: say in plain words why (car test 2026-11-18: a unit with MIBSI refused with
# English-only messages).  Nothing was changed at this point.
foreign_mod_hint() {
    fm=
    { [ -e /mnt/app/root/mibsi ] || [ -e /mnt/app/root/MIBSI ] || [ -e /mnt/app/MIBSI ] \
        || [ -e /mnt/app/eso/lib/libmhi2qcarplaycluster.so ]; } && fm="$fm MIBSI"
    { [ -e /mnt/app/root/Cosmin ] || [ -e /mnt/app/root/cosmin ]; } && fm="$fm Cosmin"
    echo ""
    echo "NIC NIE ZOSTALO ZMIENIONE - MMI jest w takim stanie jak przed instalacja."
    if [ -n "$fm" ]; then
        echo "Na MMI jest inna modyfikacja CarPlay na zegarach:$fm."
        echo "Odinstaluj ja jej wlasnym deinstalatorem, zrob restart MMI i zainstaluj MIBFlow ponownie."
    else
        echo "Na MMI jest inna modyfikacja CarPlay/Android Auto (pliki zmienione bez kopii fabrycznej)."
        echo "Odinstaluj ja jej wlasnym deinstalatorem i zainstaluj MIBFlow ponownie."
    fi
    echo "Wyslij autorowi MIBFlow log z karty (MIBFlow_logs) albo zdjecie tego ekranu."
}
preflight_rollback_safety() {
    [ -f "$CFG" ] || { echo "FAILED: required SI config missing at $CFG"; return 1; }
    [ -f "$DIO" ] || { echo "FAILED: required DIO config missing at $DIO"; return 1; }

    # If MIBFlow signatures are already active, a trusted pre-MIBFlow baseline
    # must already exist. Never create a fake "stock" backup from patched state.
    if (grep -q 'carplay_startup.sh' "$CFG" || grep -q 'aa_startup.sh' "$CFG") \
            && [ ! -e "$CFG.carplay-stock" ]; then
        echo "FAILED: SI is already MIBFlow-patched but $CFG.carplay-stock is missing"
        echo "Refusing update because a safe uninstall baseline cannot be reconstructed automatically."
        foreign_mod_hint
        return 1
    fi
    mibsi_gate || return 1
    pf_check || return 1
    if grep -q '"0x5200"' "$DIO" && grep -q '"0x5201"' "$DIO" \
            && grep -q '"0x5202"' "$DIO" && grep -q '"0x5203"' "$DIO" \
            && [ ! -e "$DIO.carplay-stock" ] && ! rebuild_dio_baseline; then
        echo "FAILED: DIO already contains the MIBFlow route-guidance signature but $DIO.carplay-stock is missing"
        echo "Refusing update because a safe uninstall baseline cannot be reconstructed automatically."
        foreign_mod_hint
        return 1
    fi
    return 0
}

# ---- CarPlay firewall: altScreen map (TCP 6031) + buffered audio (TCP 6032) ---
# The iPhone sends the Virtual Cockpit map on TCP 6031 and Apple Music's buffered
# audio on TCP 6032 (carplay0).  Factory PF opens only 6030 and then drops all, so
# without this edit the cluster stays black although everything else works.
# MIBFlow 1.0.1: the factory form " 6030," is accepted too (1.0 only knew
# " 6030:6031," left by older mods, so a clean unit kept 6031 closed - friend log
# 2026-11-18).  Same three forms as LuKa's patch_pf; own backup suffix so uninstall
# restores exactly ours.  MANDATORY: checked before any change (pf_check) and
# applied after the payload (patch_pf); the transaction rolls back on failure.
PF_DIR=${MIBFLOW_PF_DIR:-/mnt/system/etc}
PF_PROFILES="pf.conf pf.ecm0.conf pf.mlan0.conf pf.ppp0.conf"
PF_RULE='pass in quick on carplay0 proto tcp from any to any port {'
PF_OPEN=' 6030:6032,'

# 0 when the port list of rule line $1 already lets both 6031 and 6032 in (any form)
pf_rule_covers() {
    pf_list=${1#*\{}; pf_list=${pf_list%%\}*}
    pf_has31=0; pf_has32=0
    for pf_tok in $(echo "$pf_list" | tr ',' ' '); do
        case $pf_tok in
            *:*) pf_lo=${pf_tok%%:*}; pf_hi=${pf_tok#*:} ;;
            *)   pf_lo=$pf_tok; pf_hi=$pf_tok ;;
        esac
        case "$pf_lo$pf_hi" in ''|*[!0-9]*) continue ;; esac
        [ "$pf_lo" -le 6031 ] && [ "$pf_hi" -ge 6031 ] && pf_has31=1
        [ "$pf_lo" -le 6032 ] && [ "$pf_hi" -ge 6032 ] && pf_has32=1
    done
    [ "$pf_has31" = 1 ] && [ "$pf_has32" = 1 ]
}

# prints "<rules> <open>": CarPlay TCP rules in $1 (an unknown, non-open form counts 100)
# and how many of them already let 6031+6032 in
pf_rule_state() {
    pf_n=0; pf_open=0
    while IFS= read -r pf_line || [ -n "$pf_line" ]; do
        case $pf_line in "$PF_RULE"*)
            pf_n=$((pf_n+1))
            if pf_rule_covers "$pf_line"; then pf_open=$((pf_open+1)); continue; fi
            case $pf_line in
                *' 6030,'*|*' 6030:6031,'*|*' 6030:6033,'*) ;;
                *) pf_n=$((pf_n+100)) ;;      # a CarPlay rule we do not recognise
            esac ;;
        esac
    done < "$1"
    echo "$pf_n $pf_open"
}

# before any change: every profile present must be open already or widenable
pf_check() {
    pf_seen=0
    for pf_p in $PF_PROFILES; do
        pf_src=$PF_DIR/$pf_p
        [ -f "$pf_src" ] || continue
        pf_seen=$((pf_seen+1))
        set -- $(pf_rule_state "$pf_src")
        if [ "$1" != 1 ]; then
            echo "FAILED: firewall $pf_p: the CarPlay rule has an unknown form (rules=$1)."
            echo "The Virtual Cockpit map needs TCP 6031 open - nothing was changed."
            foreign_mod_hint
            return 1
        fi
    done
    [ "$pf_seen" -gt 0 ] || { echo "FAILED: no firewall profile found in $PF_DIR - nothing was changed"; return 1; }
    return 0
}

patch_pf() {
    pf_seen=0
    for pf_p in $PF_PROFILES; do
        pf_src=$PF_DIR/$pf_p
        [ -f "$pf_src" ] || continue
        pf_seen=$((pf_seen+1))
        set -- $(pf_rule_state "$pf_src")
        if [ "$1" = 1 ] && [ "$2" = 1 ]; then echo "  pf $pf_p: TCP 6031/6032 already open"; continue; fi
        pf_tmp=$pf_src.mibflow-new.$$; : > "$pf_tmp" || return 1; pf_hits=0
        while IFS= read -r pf_line || [ -n "$pf_line" ]; do
            case $pf_line in "$PF_RULE"*)
                for pf_tok in ' 6030,' ' 6030:6031,' ' 6030:6033,'; do
                    case $pf_line in *"$pf_tok"*)
                        pf_line=${pf_line%%"$pf_tok"*}$PF_OPEN${pf_line#*"$pf_tok"}; pf_hits=$((pf_hits+1)); break ;;
                    esac
                done ;;
            esac
            printf '%s\n' "$pf_line" >> "$pf_tmp"
        done < "$pf_src"
        if [ "$pf_hits" != 1 ]; then
            echo "FAILED: firewall $pf_p: CarPlay TCP rule not found (hits=$pf_hits)"; rm -f "$pf_tmp"; return 1
        fi
        if [ ! -e "$pf_src.mibflow-stock" ]; then
            backup_once "$pf_src" "$pf_src.mibflow-stock" || { rm -f "$pf_tmp"; return 1; }
            [ "$(unit_cksum "$pf_src")" = "$(unit_cksum "$pf_src.mibflow-stock")" ] \
                || { echo "FAILED: firewall backup of $pf_p is not identical"; rm -f "$pf_tmp"; return 1; }
        fi
        chmod 644 "$pf_tmp" && mv -f "$pf_tmp" "$pf_src" || { rm -f "$pf_tmp"; return 1; }
        set -- $(pf_rule_state "$pf_src")
        [ "$1" = 1 ] && [ "$2" = 1 ] || { echo "FAILED: firewall $pf_p not widened"; return 1; }
        echo "  pf $pf_p: TCP 6031 (VC map) + 6032 (buffered audio) opened"
    done
    [ "$pf_seen" -gt 0 ] || { echo "FAILED: no firewall profile found in $PF_DIR"; return 1; }
    return 0
}

patch_dio() {
    [ -f "$DIO" ] || { echo "  WARN no $DIO - route guidance will not arrive"; return 0; }
    tmp=$DIO.carplay-new.$$; : > "$tmp" || { echo "FAILED create $tmp"; return 1; }
    sent=0; recv=0; changed=0
    while IFS= read -r line || [ -n "$line" ]; do
        case $line in
            *'##'*) new=$line ;;
            *'"MessagesSentByAccessory":['*']'*)
                sent=$((sent+1)); new=$(add_ids "$(del_ids "$line" $DIO_RECV_IDS)" $DIO_SENT_IDS); sent_line=$new ;;
            *'"MessagesReceivedFromDevice":['*']'*)
                recv=$((recv+1)); new=$(add_ids "$(del_ids "$line" $DIO_SENT_IDS)" $DIO_RECV_IDS); recv_line=$new ;;
            *'"nmea":"0x'*)
                new=$(add_nmea_speed "$line") ;;
            *) new=$line ;;
        esac
        [ "$new" = "$line" ] || { line=$new; changed=1; }
        printf '%s\n' "$line" >> "$tmp"
    done < "$DIO"
    if [ "$sent" != 1 ] || [ "$recv" != 1 ]; then
        echo "  WARN dio_manager.json: lists sent=$sent recv=$recv (expected 1/1); left as-is"; rm -f "$tmp"; return 1
    fi
    # Validate the direction, not just presence somewhere in the file/comments.
    for id in $DIO_SENT_IDS; do
        case $sent_line in *"\"$id\""*) ;; *) rm -f "$tmp"; return 1 ;; esac
        case $recv_line in *"\"$id\""*) rm -f "$tmp"; return 1 ;; esac
    done
    for id in $DIO_RECV_IDS; do
        case $recv_line in *"\"$id\""*) ;; *) rm -f "$tmp"; return 1 ;; esac
        case $sent_line in *"\"$id\""*) rm -f "$tmp"; return 1 ;; esac
    done
    # If our route-guidance signature is already present, this is an update of a
    # previously patched DIO.  Without its original backup we cannot promise a stock rollback.
    dio_was_patched=0
    if grep -q '"0x5200"' "$DIO" && grep -q '"0x5201"' "$DIO" \
            && grep -q '"0x5202"' "$DIO" && grep -q '"0x5203"' "$DIO"; then
        dio_was_patched=1
    fi
    if [ "$dio_was_patched" = 1 ] && [ ! -e "$DIO.carplay-stock" ]; then
        echo "FAILED: DIO is already MIBFlow-patched but no trusted rollback baseline exists"
        rm -f "$tmp"
        return 1
    fi
    if [ ! -e "$DIO.carplay-stock" ]; then
        backup_once "$DIO" "$DIO.carplay-stock" || { rm -f "$tmp"; return 1; }
    fi
    if [ "$changed" = 0 ]; then
        echo "  dio_manager.json IDs already registered"; rm -f "$tmp"; return 0
    fi
    chmod 644 "$tmp" || { echo "FAILED chmod $tmp"; rm -f "$tmp"; return 1; }
    mv -f "$tmp" "$DIO" || { echo "FAILED activate $DIO"; rm -f "$tmp"; return 1; }
    echo "  dio_manager.json route-guidance, telephony and vehicle IDs registered (nmea +PASCD)"
}

echo "custom.sh: CarPlay $ACTION"
if [ "$ACTION" = install ]; then
    [ -r "$RES/mibflow_precheck.sh" ] || { echo 'FAILED: missing installer PRECHECK'; exit 1; }
    . "$RES/mibflow_precheck.sh"
    mibflow_precheck || exit 1
fi
echo "Remounting app and system read-write..."
mount -uw /mnt/app    2>/dev/null || true
mount -uw /mnt/system 2>/dev/null || true

# Payload as "source|destination" lines (/tmp is /dev/shmem: no directories there).
# Uninstall has exactly one canonical implementation: the reviewed GEM uninstaller.
# From the SD-card installer use the source copy; from the installed GEM action use
# the installed sibling.  Fail closed if neither exists - never fall back to blind rm.
delegate_uninstall() {
    U_INSTALLED=/mnt/app/eso/hmi/engdefs/scripts/carplay/actions/uninstall/custom.sh
    U_SIBLING=${D%install}uninstall/custom.sh
    U_SD=${D%/install}/menu/carplay_menu/scripts/carplay/actions/uninstall/custom.sh
    for U in "$U_INSTALLED" "$U_SIBLING" "$U_SD"; do
        [ -f "$U" ] || continue
        [ "$U" = "$0" ] && continue
        echo "Delegating uninstall to canonical MIBFlow uninstaller: $U"
        exec /bin/sh "$U"
    done
    echo "FAILED: canonical safe MIBFlow uninstaller not found; nothing was removed."
    return 1
}

if [ "$ACTION" = uninstall ]; then
    delegate_uninstall
    exit $?
fi

LIST=/tmp/carplay_files.$$
list_payload "$LIST" || exit 1

# ---- MIBFlow 1.0 public package: the 6-channel audio driver is made on THIS unit ----------------
# The public package ships no Harman binary.  LuKa's binpatch.py (M.I.B. micropython) patches the
# unit's own stock deva-ctrl-qc.so (7 sites, by signature) and the result must be exactly the
# file the private package ships (CRC/size below).  If that is not possible, the install goes on
# without it: "Audio LuKa" then stays unavailable (mibflow_audio_lib.sh blocks it), stock audio.
public_deva() {
    [ -f "$RES/MIBFLOW_PUBLIC.txt" ] || return 0
    [ -f "$RES/deva-ctrl-qc.so.mibflow-audio-patched" ] && return 0
    pd_out=/tmp/mibflow_deva_patched.so
    rm -f "$pd_out"
    pd_src=
    for c in /mnt/app/armle/lib/dll/deva-ctrl-qc.so /mnt/app/root/hooks/mibflow_audio_backup/deva-ctrl-qc.so.original; do
        [ -f "$c" ] || continue
        set -- $(cksum "$c" 2>/dev/null)
        [ "${1:-}" = 325683668 ] && [ "${2:-}" = 694904 ] && { pd_src=$c; break; }
    done
    [ -n "$pd_src" ] || { echo "  WARN public package: no stock deva-ctrl-qc.so on this unit - Audio LuKa unavailable"; return 0; }
    find_mfu_mp || { echo "  WARN public package: Audio LuKa needs M.I.B. micropython - unavailable"; return 0; }
    "$mp" -X heapsize=8M "$RES/binpatch.py" deva "$pd_src" "$pd_out" > /dev/null 2>&1
    set -- $(cksum "$pd_out" 2>/dev/null)
    if [ "${1:-}" = 3581103800 ] && [ "${2:-}" = 694904 ]; then
        printf '%s|%s\n' "$pd_out" "$(flat_dest deva-ctrl-qc.so.mibflow-audio-patched)" >> "$LIST" || return 1
        echo "  Audio LuKa driver made from this unit's own deva-ctrl-qc.so (verified)"
    else
        rm -f "$pd_out"
        echo "  WARN public package: patching this unit's deva-ctrl-qc.so failed - Audio LuKa unavailable"
    fi
    return 0
}
public_deva || exit 1
# 1.0: a public install marks itself; GEM's log saver then leaves factory binaries and core dumps out
# 1.0 beta4: done inside the transaction (after the snapshot), so a rollback restores it
apply_public_marker() {
    if [ -f "$RES/MIBFLOW_PUBLIC.txt" ]; then
        mkdir -p /mnt/app/root && : > /mnt/app/root/mibflow_public.on || { echo "FAILED: public marker"; return 1; }
    else
        rm -f /mnt/app/root/mibflow_public.on
    fi
}

# 1.0 beta4: payload integrity.  MIBFLOW_PAYLOAD.cksum ("crc size name", POSIX cksum like the rest of this
# installer) is made when the package is built; every listed file that is on the card must match it before
# anything is changed.  An unreadable or damaged card file stops the install here.
# app_free_kb: FK_AVAIL = free KB on /mnt/app from "df -k /mnt/app", or empty when unclear.
# 1.0.3-beta4: no case/esac inside $( ): the QNX ksh88 takes the ')' of a case pattern as the end
# of $( ) ("syntax error: ';;' unexpected", beta3 in the emulator).  df goes to a file, the loop runs
# in this shell and compares with if.
FK_AVAIL=
MF_FREE_BEFORE=
app_free_kb() {
    FK_AVAIL=
    fk_tmp=/tmp/mibflow_df.$$
    df -k /mnt/app > "$fk_tmp" 2>/dev/null || :
    if [ -r "$fk_tmp" ]; then
        while IFS= read -r fk_x; do
            set -- $fk_x
            if [ $# -ge 6 ]; then
                if [ "$6" = /mnt/app ] || [ "$6" = /mnt/app/ ]; then FK_AVAIL=$4; fi
            fi
        done < "$fk_tmp"
    fi
    rm -f "$fk_tmp"
    case $FK_AVAIL in ''|*[!0-9]*) FK_AVAIL= ;; esac
}

# 1.0.3-beta2: free space on /mnt/app before any change.  FAIL-OPEN: it refuses only when "df -k"
# answered clearly and the payload (MIBFLOW_PAYLOAD.cksum sizes + 1 MB) cannot fit at all.  No df,
# odd output or a missing table -> a note, and the install goes on exactly as before.
check_free_space() {
    sc_tab=$RES/MIBFLOW_PAYLOAD.cksum
    sc_b=0
    [ -r "$sc_tab" ] || { echo "  free space: not checked (no payload table)"; return 0; }
    while read -r sc_c sc_n sc_f; do
        case $sc_n in ''|*[!0-9]*) continue ;; esac
        sc_b=$((sc_b + sc_n))
    done < "$sc_tab"
    sc_need=$((sc_b / 1024 + 1024))
    app_free_kb
    sc_avail=$FK_AVAIL
    MF_FREE_BEFORE=$FK_AVAIL
    case $sc_avail in
        ''|*[!0-9]*) echo "  free space: not checked (df gave no clear answer)"; return 0 ;;
    esac
    if [ "$sc_avail" -lt "$sc_need" ]; then
        echo "FAILED: not enough free space on /mnt/app: ${sc_avail} KB free, at least ${sc_need} KB needed."
        echo "Nothing was changed. Free some space (e.g. remove another mod) and run the install again."
        echo "BLAD: za malo miejsca na /mnt/app: wolne ${sc_avail} KB, potrzeba co najmniej ${sc_need} KB."
        echo "Nic nie zostalo zmienione. Zwolnij miejsce (np. usun inny mod) i uruchom instalacje jeszcze raz."
        return 1
    fi
    if [ "$sc_avail" -lt $((sc_need * 2)) ]; then
        echo "  WARN: little free space on /mnt/app (${sc_avail} KB free, ~$((sc_need * 2)) KB advised) - the install goes on"
    else
        echo "  free space on /mnt/app: ${sc_avail} KB (needed ~${sc_need} KB)"
    fi
    return 0
}

verify_payload() {
    vp_tab=$RES/MIBFLOW_PAYLOAD.cksum
    [ -f "$vp_tab" ] || { echo "FAILED: MIBFLOW_PAYLOAD.cksum is missing - the carplay folder on the card is incomplete"; return 1; }
    vp_n=0
    while read -r vp_crc vp_size vp_name; do
        [ -n "$vp_name" ] || continue
        if [ ! -f "$RES/$vp_name" ]; then
            # the public package deliberately ships without the pre-patched factory audio library
            [ "$vp_name" = deva-ctrl-qc.so.mibflow-audio-patched ] && continue
            echo "FAILED: $vp_name is listed in MIBFLOW_PAYLOAD.cksum but missing on the card - copy the whole folder again"; return 1
        fi
        vp_got=$(unit_cksum "$RES/$vp_name") || { echo "FAILED: cannot read $RES/$vp_name"; return 1; }
        [ "$vp_got" = "$vp_crc $vp_size" ] || { echo "FAILED: $vp_name on the card is damaged or changed (cksum $vp_got, expected $vp_crc $vp_size) - copy the package to the card again"; return 1; }
        vp_n=$((vp_n+1))
    done < "$vp_tab"
    echo "  payload integrity OK ($vp_n files checked)"
}

# Experimental options require a conscious J2 choice; no SafeArea migration.
apply_j2_experiment_defaults_once() {
    MARK=/mnt/app/root/mibflow_j2_defaults.done
    [ -e "$MARK" ] && return 0
    rm -f /mnt/app/root/mibflow_maps30.on /mnt/app/root/mibflow_nav_boost.on \
          /mnt/app/root/mibflow_domain_rescue.on /mnt/app/root/mibflow_alt_early.on \
          /mnt/app/root/mibflow_geometry_j.on /mnt/app/root/aa_cluster.daynight \
          /mnt/app/root/mibflow_aa_theme_optin.on || return 1
    : > /mnt/app/root/mibflow_maps30.off || return 1
    : > /mnt/app/root/carplay_nav_boost.off || return 1
    : > /mnt/app/root/carplay_domain_rescue.off || return 1
    # All existing SafeArea files and roller/menu choices are untouched.
    : > "$MARK" || return 1
    echo '  J2 experiments OFF; existing calibration and roller choice retained'
}

# One-time compatibility baseline: normalize the three settings that materially affect the first
# comparison against upstream 1.2.  Do this once per installation lineage; later
# updates preserve the driver's chosen values.  Uninstall removes the marker.
apply_rc4d_test_baseline_once() {
    B=/mnt/app/root/mibflow_rc4d_test_baseline.done
    if [ -e "$B" ]; then
        echo "  Baseline settings already applied; preserving current map/FPS/physical preferences"
        return 0
    fi
    mkdir -p /mnt/app/root || { echo "FAILED: cannot create /mnt/app/root for compatibility baseline"; return 1; }
    rm -f /mnt/app/root/mibr-carplay111-nav.surface \
          /mnt/app/root/mibr-carplay111-url-map.enabled \
          /mnt/app/root/mibr-carplay111-rgi-url.disabled \
          /mnt/app/root/mibr-carplay111-nav-query.enabled \
          /tmp/mibr-alt111-url-mode
    printf '%s\n' 30 > /mnt/app/root/mibr-carplay111-fps \
        || { echo "FAILED: cannot set RC5 baseline FPS"; return 1; }
    printf '%s\n' '290 108' > /mnt/app/root/mibr-carplay111-physical \
        || { echo "FAILED: cannot set RC5 baseline physical size"; return 1; }
    : > "$B" || { echo "FAILED: cannot mark compatibility baseline"; return 1; }
    echo "  Baseline: AUTO / 30 FPS / 290x108 mm"
    return 0
}


# RC5B product-default migration. RC5/RC5A exposed engineering switches in the
# main UX and their AUTO URL policy deliberately removed CarPlay app cards while
# route guidance was active. Apply the corrected product defaults once without
# touching FPS, physical size, ViewAreas or other deliberate driver choices.
apply_rc5b_product_defaults_once() {
    B=/mnt/app/root/mibflow_rc5b_product_defaults.done
    if [ -e "$B" ]; then
        echo "  Product defaults already applied; preserving current preferences"
        return 0
    fi
    mkdir -p /mnt/app/root || { echo "FAILED: cannot create /mnt/app/root for RC5B defaults"; return 1; }

    # Product default: phone-rendered badges/cards stay available even while the
    # native VC/HUD route-guidance stream is active. 'base' is the explicit
    # presentation surface; AUTO remains available only under Experimental.
    printf '%s\n' base > /mnt/app/root/mibr-carplay111-nav.surface \
        || { echo "FAILED: cannot restore CarPlay badges"; return 1; }
    rm -f /mnt/app/root/mibr-carplay111-url-map.enabled \
          /mnt/app/root/mibr-carplay111-rgi-url.disabled \
          /mnt/app/root/mibr-carplay111-nav-query.enabled \
          /tmp/mibr-alt111-url-mode

    # Product default: standard guidance is VC + HUD. Clear experiments that
    # suppress either presentation.
    rm -f /mnt/app/root/mibflow_hud_only.on \
          /mnt/app/carplay_rgd.disabled /tmp/carplay_rgd.disabled

    # Loading page remains available as an opt-in diagnostic/UX feature, but
    # product default is OFF. Do not create its marker on a fresh install.
    rm -f /mnt/app/root/mibflow_waiting_screen.on

    : > "$B" || { echo "FAILED: cannot mark RC5B product defaults"; return 1; }
    sync
    echo "  Product defaults: CarPlay badges ON / VC+HUD standard / loading screen OFF"
    return 0
}


# RC5D one-time loader promotion. Separate marker from RC5B so users updating
# from RC5B/RC5C receive the corrected session-aware behaviour once.
apply_rc5d_loader_defaults_once() {
    B=/mnt/app/root/mibflow_rc5d_loader_defaults.done
    if [ -e "$B" ]; then
        echo "  Loading-screen default already applied; preserving current preference"
        return 0
    fi
    mkdir -p /mnt/app/root || { echo "FAILED: cannot create /mnt/app/root for RC5D loader"; return 1; }
    rm -f /mnt/app/root/mibflow_waiting_screen.on
    : > "$B" || { echo "FAILED: cannot mark RC5D loader defaults"; return 1; }
    sync
    echo "  Loading-screen default: OFF (Mapy -> toggle remains available)"
    return 0
}


# RC6 integrated-final product profile. This one-time migration intentionally
# normalizes the confusing RC5/RC5A engineering defaults. Later updates keep
# the driver's choices because the marker remains present.
apply_rc6_integrated_defaults_once() {
    B=/mnt/app/root/mibflow_rc6_integrated_defaults.done
    if [ -e "$B" ]; then
        echo "  Integrated defaults already applied; preserving current preferences"
        return 0
    fi
    mkdir -p /mnt/app/root || { echo "FAILED: cannot create /mnt/app/root for RC6 defaults"; return 1; }

    # Maps available on VC by default.
    rm -f /mnt/app/mibr-carplay111.noadvertise /mnt/app/root/aa_cluster.off

    # Product default: app badges/cards + native route guidance together.
    printf '%s\n' base > /mnt/app/root/mibr-carplay111-nav.surface \
        || { echo "FAILED: cannot set CarPlay badge surface"; return 1; }
    rm -f /mnt/app/root/mibr-carplay111-url-map.enabled \
          /mnt/app/root/mibr-carplay111-rgi-url.disabled \
          /mnt/app/root/mibr-carplay111-nav-query.enabled \
          /tmp/mibr-alt111-url-mode \
          /mnt/app/carplay_rgd.disabled /tmp/carplay_rgd.disabled \
          /mnt/app/root/mibflow_hud_only.on

    # Loading page is opt-in. Keep the normal product profile clean.
    rm -f /mnt/app/root/mibflow_waiting_screen.on

    # Safe, user-facing defaults. Advanced options remain available in GEM.
    rm -f /mnt/app/carplay_touchpad_dpad.off /mnt/app/carplay_touchpad_absolute.on \
          /mnt/app/root/mibr-carplay111-viewareas.single \
          /mnt/app/root/altscreen_render.hwdecode.off /tmp/altscreen_render.hwdecode.off \
          /mnt/app/root/altscreen_render.aa.hwdecode.off /tmp/altscreen_render.aa.hwdecode.off \
          /mnt/app/root/altscreen_render.hwdecode.delayed \
          /mnt/app/root/aa_cluster.daynight \
          /mnt/app/carplay_siri_short.on
    printf '%s\n' 30 > /mnt/app/root/mibr-carplay111-fps \
        || { echo "FAILED: cannot set recommended 30 FPS"; return 1; }
    printf '%s\n' '290 108' > /mnt/app/root/mibr-carplay111-physical \
        || { echo "FAILED: cannot set recommended physical size"; return 1; }

    : > "$B" || { echo "FAILED: cannot mark RC6 integrated defaults"; return 1; }
    sync
    echo "  Recommended defaults: CP+AA maps / badges / VC+HUD / loader OFF / touchpad / HW / 30 FPS"
    return 0
}


# RC6D8B product-default migration: the waiting page proved visually irrelevant
# on MU1329 (first video arrives too quickly), so make it opt-in. This migration
# runs once on upgrades, then preserves any later user choice.
apply_rc6d8b_loader_off_once() {
    B=/mnt/app/root/mibflow_rc6d8b_loader_off.done
    if [ -e "$B" ]; then
        echo "  Loading-screen migration already applied; preserving current preference"
        return 0
    fi
    mkdir -p /mnt/app/root || { echo "FAILED: cannot create /mnt/app/root for RC6D8B loader migration"; return 1; }
    rm -f /mnt/app/root/mibflow_waiting_screen.on
    : > "$B" || { echo "FAILED: cannot mark RC6D8B loader migration"; return 1; }
    sync
    echo "  Loading page default: OFF (manual toggle still available)"
    return 0
}


# Compatibility correction: badges/cards remain a core product feature and
# default ON. Only undo the short-lived map-only 1.02 test migration if it
# actually ran; otherwise preserve the driver's current explicit preference.
apply_102_badges_on_correction_once() {
    B=/mnt/app/root/mibflow_102_badges_on.done
    BAD=/mnt/app/root/mibflow_102_map_only_surface.done
    if [ -e "$B" ]; then
        echo "  1.02 badge correction already applied; preserving current preference"
        return 0
    fi
    mkdir -p /mnt/app/root || { echo "FAILED: cannot create /mnt/app/root for 1.02 badge correction"; return 1; }
    if [ -e "$BAD" ]; then
        printf '%s\n' base > /mnt/app/root/mibr-carplay111-nav.surface \
            || { echo "FAILED: cannot restore CarPlay badges after withdrawn map-only build"; return 1; }
        rm -f "$BAD"
        echo "  Corrected withdrawn 1.02 map-only migration: CarPlay badges/cards restored ON"
    fi
    : > "$B" || { echo "FAILED: cannot mark 1.02 badge correction"; return 1; }
    sync
    return 0
}


# RC6D ViewArea A/B: the active hook stays byte-identical to RC6C for the
# default instant transition. A one-instruction smooth variant changes only
# animationDurationMillis from 0 to 250. Preserve the selected variant across
# updates; an already-running dio_manager keeps its mapped inode until the next
# CarPlay generation / MMI reboot.
apply_rc6d_transition_selection() {
    ACTIVE="$HOOKS/libaltscreen111_mhi2q.so"
    INSTANT="$HOOKS/libaltscreen111_mhi2q.instant.so"
    SMOOTH="$HOOKS/libaltscreen111_mhi2q.smooth.so"
    SEL=/mnt/app/root/mibflow_view_transition.smooth
    [ -f "$ACTIVE" ] || return 0
    if [ -e "$SEL" ]; then
        if [ -f "$SMOOTH" ]; then
            SRC=$SMOOTH
            MODE='smooth 250 ms'
        elif [ -f "$INSTANT" ]; then
            echo "  WARN: smooth ViewArea variant missing; falling back to instant"
            SRC=$INSTANT
            MODE='instant fallback'
        else
            echo "  WARN: ViewArea variants missing; keeping current active hook"
            return 0
        fi
    else
        [ -f "$INSTANT" ] || return 0
        SRC=$INSTANT
        MODE='instant'
    fi
    tmp=$ACTIVE.rc6d-new.$$
    cp -p "$SRC" "$tmp" && chmod 755 "$tmp" && mv -f "$tmp" "$ACTIVE" \
        || { echo "FAILED: selecting ViewArea transition $MODE"; rm -f "$tmp"; return 1; }
    echo "  ViewArea transition selected: $MODE"
    return 0
}


# FIX6C one-time normalization after the FIX6A/B field tests. Earlier builds
# could preserve Quick Menu ON and Guidance OFF through their old migration markers.
# Apply the intended product baseline exactly once on entry to FIX6C; subsequent
# reinstalls preserve the driver's choices because this new marker remains present.
apply_fix6c_defaults_once() {
    B=/mnt/app/root/mibflow_fix6c_defaults.done
    if [ -e "$B" ]; then
        echo "  FIX6C defaults already applied; preserving current preferences"
        return 0
    fi
    mkdir -p /mnt/app/root || { echo "FAILED: cannot create /mnt/app/root for FIX6C defaults"; return 1; }

    # Phone map ON for both projection protocols.
    rm -f /mnt/app/mibr-carplay111.noadvertise /mnt/app/root/aa_cluster.off

    # Guidance ON: normal VC + HUD presentation, no old hard gate / HUD-only marker.
    rm -f /mnt/app/root/mibflow_guidance_visible.off /mnt/app/root/mibflow_hud_only.on /mnt/app/carplay_rgd.disabled /tmp/carplay_rgd.disabled

    # CarPlay badges/cards ON (base surface), clear old URL experiments.
    printf '%s\n' base > /mnt/app/root/mibr-carplay111-nav.surface || { echo "FAILED: cannot set FIX6C CarPlay badge surface"; return 1; }
    rm -f /mnt/app/root/mibr-carplay111-url-map.enabled /mnt/app/root/mibr-carplay111-rgi-url.disabled /mnt/app/root/mibr-carplay111-nav-query.enabled /tmp/mibr-alt111-url-mode

    # Product default: long press directly toggles Phone <-> Audi. Quick Menu is opt-in.
    rm -f /mnt/app/root/mibflow_quickmenu.on
    : > /mnt/app/root/mibflow_quickmenu.off || { echo "FAILED: cannot set FIX6C left-roller default"; return 1; }

    : > "$B" || { echo "FAILED: cannot mark FIX6C defaults"; return 1; }
    sync
    echo "  FIX6C defaults: CP+AA map ON / VC+HUD ON / CP badges ON / Phone<->Audi long press"
    return 0
}

# 1.02 migration: old stable OFF used a hard RGI gate that required reconnect.
# Preserve OFF, move it to the live presentation marker, and remove the hard gate
# so RouteGuidance stays alive in every CarPlay session.
# FIX7 one-time presentation baseline. FIX6 field-test markers may preserve a stale
# Quick Menu/guidance state; reset exactly once when entering Presentation Hub,
# then preserve every explicit user choice on subsequent FIX7 reinstalls.
apply_fix7_presentation_defaults_once() {
    B=/mnt/app/root/mibflow_fix7_presentation_defaults.done
    if [ -e "$B" ]; then
        echo "  FIX7 presentation defaults already applied; preserving current preferences"
        return 0
    fi
    mkdir -p /mnt/app/root || { echo "FAILED: cannot create /mnt/app/root for FIX7 defaults"; return 1; }

    # Phone map ON for both CP + AA.
    rm -f /mnt/app/mibr-carplay111.noadvertise /mnt/app/root/aa_cluster.off

    # Guidance ON in normal VC + HUD mode. Remove all old hard/live OFF markers.
    rm -f /mnt/app/root/mibflow_guidance_visible.off /mnt/app/root/mibflow_hud_only.on /mnt/app/carplay_rgd.disabled /tmp/carplay_rgd.disabled

    # CarPlay application cards/badges ON.
    printf '%s\n' base > /mnt/app/root/mibr-carplay111-nav.surface || { echo "FAILED: cannot set FIX7 CarPlay badge surface"; return 1; }
    rm -f /mnt/app/root/mibr-carplay111-url-map.enabled /mnt/app/root/mibr-carplay111-rgi-url.disabled /mnt/app/root/mibr-carplay111-nav-query.enabled /tmp/mibr-alt111-url-mode

    # Product default: direct Phone <-> Audi long press. Presentation Hub menu is opt-in.
    rm -f /mnt/app/root/mibflow_quickmenu.on
    : > /mnt/app/root/mibflow_quickmenu.off || { echo "FAILED: cannot set FIX7 left-roller default"; return 1; }

    : > "$B" || { echo "FAILED: cannot mark FIX7 presentation defaults"; return 1; }
    sync
    echo "  FIX7 defaults: CP+AA map ON / VC+HUD ON / CP badges ON / Quick Menu OFF"
    return 0
}

# FIX4 one-time Quick Menu visual migration requested after vehicle log 062.
# Make native 210x153 Slot Fit (1:1) the product default once, then preserve any later
# explicit choice between native and legacy-scaled menu on subsequent reinstalls.
apply_fix4_quickmenu_visual_defaults_once() {
    B=/mnt/app/root/mibflow_j2_fix4_quickmenu.done
    if [ -e "$B" ]; then
        echo "  FIX4 Quick Menu visual default already applied; preserving current menu size"
        return 0
    fi
    mkdir -p /mnt/app/root || { echo "FAILED: cannot create /mnt/app/root for FIX4 Quick Menu migration"; return 1; }
    : > /mnt/app/root/mibflow_menu_native1x.on || { echo "FAILED: cannot select native 1:1 Quick Menu"; return 1; }
    : > "$B" || { echo "FAILED: cannot mark FIX4 Quick Menu migration"; return 1; }
    sync
    echo "  Quick Menu visual default: native 210x153 1:1 (no legacy scaling)"
    return 0
}

apply_102_live_guidance_migration_once() {
    B=/mnt/app/root/mibflow_102_live_guidance.done
    G=/mnt/app/root/mibflow_guidance_visible.off
    [ -e "$B" ] && return 0
    mkdir -p /mnt/app/root || { echo "FAILED: cannot create /mnt/app/root for 1.02 live-guidance migration"; return 1; }
    if [ -e /mnt/app/carplay_rgd.disabled ] || [ -e /tmp/carplay_rgd.disabled ]; then
        : > "$G" || { echo "FAILED: cannot preserve guidance OFF preference"; return 1; }
        echo "  Migrated guidance OFF: hard reconnect gate -> live presentation OFF"
    fi
    rm -f /mnt/app/carplay_rgd.disabled /tmp/carplay_rgd.disabled
    : > "$B" || { echo "FAILED: cannot mark 1.02 live-guidance migration"; return 1; }
    return 0
}

case $ACTION in
install)
    # Recover an interrupted previous transaction before evaluating the current
    # config state. Then require a trusted rollback baseline before replacing runtime.
    recover_pending_transaction || { rm -f "$LIST"; exit 1; }
    preflight_rollback_safety || { rm -f "$LIST"; exit 1; }
    verify_payload || { rm -f "$LIST"; exit 1; }
    check_free_space || { rm -f "$LIST"; exit 1; }
    tx_begin || { echo "FAILED: cannot prepare transactional install snapshot"; rm -f "$LIST"; exit 1; }
    apply_public_marker || { rm -f "$LIST"; exit 1; }
    while IFS='|' read -r f dest; do
        dir=${dest%/*}
        mkdir -p "$dir" || { echo "FAILED mkdir $dir"; rm -f "$LIST"; exit 1; }
        tmp=$dest.carplay-new.$$
        cp -p "$f" "$tmp" || { echo "FAILED copy $tmp"; rm -f "$tmp" "$LIST"; exit 1; }
        [ "$(unit_cksum "$f")" = "$(unit_cksum "$tmp")" ] || { echo "FAILED: copy of $f is not identical (flash/card error?)"; rm -f "$tmp" "$LIST"; exit 1; }
        chmod $(mode_for "$dest") "$tmp" || { echo "FAILED chmod $tmp"; rm -f "$tmp" "$LIST"; exit 1; }
        mv -f "$tmp" "$dest" || { echo "FAILED activate $dest"; rm -f "$tmp" "$LIST"; exit 1; }
        echo "  $dest"
    done < "$LIST"
    rm -f "$LIST"
    tx_write_phase PAYLOAD_DONE || exit 1
    # PRECHECK is informational for foreign/custom state. The actual patchers below
    # validate the structures they edit and fail only if an operation cannot be done safely.
    patch_json || { echo "FAILED: smartphone_integrator.json migration"; exit 1; }
    patch_dio  || { echo "FAILED: dio_manager.json migration"; exit 1; }
    patch_pf || { echo "FAILED: firewall: TCP 6031 (Virtual Cockpit map) could not be opened"; exit 1; }
    patch_upmix_lang || { echo "FAILED: MMI CarPlay settings language integration"; exit 1; }
    # LuKa 10-29 unit patches: each keeps its own .carplay-stock backup, verifies the exact
    # signature first and leaves the stock file alone on any other firmware.
    patch_si || exit 1
    patch_airplay_decoder || exit 1
    patch_mcd || exit 1
    patch_mcd_conf || exit 1
    patch_ncm || exit 1
    remove_navactiveignore || exit 1
    remove_mibflow1_legacy || { echo "FAILED: retiring MIBFlow 1.x components"; exit 1; }
    record_unit_patches || { echo "FAILED: unit patch ownership record"; exit 1; }
    tx_write_phase CONFIG_DONE || exit 1
    apply_rc4d_test_baseline_once || { echo "FAILED: baseline settings"; exit 1; }
    apply_rc5b_product_defaults_once || { echo "FAILED: product defaults"; exit 1; }
    apply_rc5d_loader_defaults_once || { echo "FAILED: loading-screen defaults"; exit 1; }
    apply_rc6_integrated_defaults_once || { echo "FAILED: integrated defaults"; exit 1; }
    apply_rc6d8b_loader_off_once || { echo "FAILED: loading-screen migration"; exit 1; }
    apply_102_badges_on_correction_once || { echo "FAILED: 1.02 badge correction"; exit 1; }
    apply_j2_experiment_defaults_once || { echo "FAILED: J2 experiment defaults"; exit 1; }
    apply_102_live_guidance_migration_once || { echo "FAILED: 1.02 live-guidance migration"; exit 1; }
    apply_fix6c_defaults_once || { echo "FAILED: FIX6C product defaults"; exit 1; }
    apply_fix7_presentation_defaults_once || { echo "FAILED: FIX7 presentation defaults"; exit 1; }
    apply_fix4_quickmenu_visual_defaults_once || { echo "FAILED: FIX4 Quick Menu visual default"; exit 1; }
    apply_200_defaults_once || { echo "FAILED: 2.0 settings migration"; exit 1; }
    apply_aa_default || { echo "FAILED: Android Auto default"; exit 1; }
    apply_210_defaults_once || { echo "FAILED: 2.1 defaults"; exit 1; }
    apply_211_cards_once || { echo "FAILED: 2.1.1 cards migration"; exit 1; }

    # 2.0: day/night follows the Audi light sensor through LuKa's CarPlay session (no MIBFlow lib).

    # 2.2.0: the red Quick Menu is the only left-roller mode (the classic Phone <-> Audi
    # toggle and the 1.3.4 look left GEM).  Options removed in 2.2.0 are cleared so a
    # hidden old choice cannot stay active: view-refresh off, map-only variants B/C.
    QM_ON=/mnt/app/root/mibflow_quickmenu.on
    QM_OFF=/mnt/app/root/mibflow_quickmenu.off
    rm -f "$QM_OFF"
    : > "$QM_ON" || { echo "FAILED: cannot set the Quick Menu mode"; exit 1; }
    echo "  CarPlay left roller long press: red Quick Menu"
    rm -f /mnt/app/root/mibflow_view_refresh.off /mnt/app/root/mibflow_map_only_url
    # 2.2.4: the VC density test (physical size sent to the phone) had no visible effect - removed, back to 100 %
    rm -f /mnt/app/root/mibflow_phys_pct
    # 1.0.3-beta7: the separate RADIO option is gone (RADIO follows the console-keys switch)
    rm -f /mnt/app/root/mibflow_radio_key_car.on
    # 2.7.0: test options (more map, second maneuver) always start OFF after an install/update
    rm -f /mnt/app/root/mibflow_frame_pct /mnt/app/root/mibflow_second_maneuver.on \
          /mnt/app/root/mibflow_show_speedlimit.on /mnt/app/root/mibflow_show_compass.on \
          /mnt/app/root/mibflow_safe_low.on /mnt/app/root/mibflow_safe_lower.on /mnt/app/root/mibflow_safe_wide \
          /mnt/app/root/mibflow_safe_classic /mnt/app/root/mibflow_safe_sport

    # MIBFlow 2.7.1: AA cluster map light by day / dark by night (kamgurgul opt-in, theme picked only
    # at phone connect; the user chose it as the default).  GEM > Android_Auto > "zawsze ciemna"
    # writes mibflow_aa_daynight.off, which this install keeps.
    rm -f /mnt/app/root/mibflow_aa_theme_optin.on
    # MIBFlow 1.0.2 (forum report + audit 2026-11-19): the GEM "always dark" switch is gone - left
    # over from an older version it kept the AA cluster map dark although the theme was AUTO.  A dark
    # cluster = theme NIGHT (Quick Menu / GEM).  Every install: the cluster map follows the theme.
    if [ -e /mnt/app/root/mibflow_aa_daynight.off ]; then
        rm -f /mnt/app/root/mibflow_aa_daynight.off
        echo "  AA cluster map: old 'always dark' switch removed - it follows the theme (NIGHT = dark)"
    fi
    : > /mnt/app/root/aa_cluster.daynight || { echo "FAILED: AA day/night default"; exit 1; }

    # MIBFlow 1.0.2: an AA layout picked in GEM before 1.0.2 ("lower") still holds the old Sport
    # window (484..1046, under the centre dial on P5092): move only that line to 108..456.
    AAI=/mnt/app/root/aa_cluster.insets
    # Only the two lines the old GEM presets wrote; a hand-made calibration is left alone (audit).
    # (484 394 = before 1.0.2, 108 984 = 1.0.2 betas up to beta17: both are 348 x 286 or smaller.)
    if [ -f "$AAI" ] && { grep -q "^1[12][06] 1[24][48] 484 394$" "$AAI" || grep -q "^1[12][06] 1[24][48] 108 984$" "$AAI"; }; then
        : > "$AAI.new" || { echo "FAILED: AA layout migration"; exit 1; }
        while IFS= read -r aa_l || [ -n "$aa_l" ]; do
            case $aa_l in
                "126 128 484 394"|"126 128 108 984") aa_l="126 98 104 966" ;;
                "110 144 484 394"|"110 144 108 984") aa_l="110 114 104 966" ;;
            esac
            printf '%s\n' "$aa_l" >> "$AAI.new"
        done < "$AAI"
        mv -f "$AAI.new" "$AAI" || { echo "FAILED: AA layout migration"; exit 1; }
        echo "  AA map layout: Sport window set to the full 370 x 316 size"
    fi

    # MIBFlow RC3e/RC3f migration: Phone is upstream 1.2 now.  Remove the old
    # selector payload only AFTER the new launcher + dio configuration are valid,
    # so an interrupted update cannot leave a half-migrated Phone runtime.
    LEGACY_MIBFLOW_PHONE="$HOOKS/maneuver_render.classic $HOOKS/mibflow_base.jar $HOOKS/mibflow_phone.jar $HOOKS/libmibflow_phone.so $HOOKS/mibflow_on.token
/mnt/app/mibflow_phone.on /mnt/app/mibflow_phone.off /mnt/app/mibflow_vc_guidance.disabled
/mnt/app/mibflow_menu_language.en /mnt/app/eso/hmi/engdefs/scripts/carplay/.mibflow_cp_physical320"
    for f in $LEGACY_MIBFLOW_PHONE; do
        [ -e "$f" ] || continue
        rm -f "$f" && echo "  removed legacy MIBFlow artifact $f" \
            || echo "  WARN could not remove legacy MIBFlow artifact $f"
    done

    # AUDIO R2: exact pre-audio driver backup + requested mode staging.
    # Every install/upgrade resets requested audio to OFF; enable again after reboot.
    [ -r "$HOOKS/mibflow_audio_lib.sh" ] || { echo "FAILED: audio helper missing after payload copy"; exit 1; }
    . "$HOOKS/mibflow_audio_lib.sh"
    mfa_install_prepare || { echo "FAILED: audio mode/driver preparation; transaction will roll back"; exit 1; }
    echo "  Audio LuKa reset to OFF; full MMI reboot required; enable again in GEM if wanted"
    # 2.0.3: Quick Menu look. The payload installs the CURRENT look as maneuver_render; a saved
    # "red" choice is re-applied here (both variants are kept in hooks/ for the GEM switch).
    # 2.1.0: RED is the default look; only an explicit "classic" choice keeps the 1.3.4 program.
    # 2.2.0: RED is the only look offered (a saved "classic" choice is migrated to red).
    printf '%s\n' red > /mnt/app/root/mibflow_menu_style || { echo "FAILED: cannot save the Quick Menu look"; exit 1; }
    [ -f "$HOOKS/maneuver_render.red" ] || { echo "FAILED: red Quick Menu program missing"; exit 1; }
    cp -p "$HOOKS/maneuver_render.red" "$HOOKS/maneuver_render.carplay-new.$$" && chmod 755 "$HOOKS/maneuver_render.carplay-new.$$" &&
        mv -f "$HOOKS/maneuver_render.carplay-new.$$" "$HOOKS/maneuver_render" ||
        { rm -f "$HOOKS/maneuver_render.carplay-new.$$"; echo "FAILED: Quick Menu program (red)"; exit 1; }
    echo "  Quick Menu program: RED"
    # FIX10R6: ETA on the CarPlay VC map is OFF after every install (surface file is reset to base above).
    rm -f /mnt/app/root/mibflow_eta.on
    SURF=/mnt/app/root/mibr-carplay111-nav.surface
    if [ -r "$SURF" ] && [ "$(cat "$SURF" 2>/dev/null)" = eta ]; then
        printf '%s\n' base > "$SURF" || { echo "FAILED: cannot reset the VC map surface"; exit 1; }
    fi
    echo "  ETA on CarPlay VC map: OFF (install default)"

    # A rollback baseline must exist after patching. On a clean install this is stock;
    # on an update it must be the trusted baseline created by the original clean install.
    [ -e "$CFG.carplay-stock" ] || { echo "FAILED: stock SI backup missing after install"; exit 1; }
    [ -e "$DIO.carplay-stock" ] || { echo "FAILED: stock DIO backup missing after install"; exit 1; }
    echo "  rollback baseline: trusted SI + DIO backups present"
    tx_write_phase SETTINGS_DONE || exit 1

    # Vehicle-test build: do not gate installation on a hard-coded release label.
    # The payload was checked against MIBFLOW_PAYLOAD.cksum before mutation (verify_payload) and every copy is compared after writing; variant naming is informational only.
    echo "  runtime payload installed (checked against MIBFLOW_PAYLOAD.cksum before any change)"

    # 1.0.3-beta1: references for the self-test (mibflow_selftest.sh; GEM -> Serwis -> Test instalacji).
    # Read-only for the install: a failed write is only a warning, never a failed install.
    # I = files this install wrote (the SI json and maneuver_render are left out: GEM switches change them),
    # S = stock content from the backups, kept outside hooks so the check after uninstall still has it.
    mf_ref=$HOOKS/mibflow_selftest.ref
    if {
        while IFS='|' read -r mf_k mf_st mf_p; do
            case $mf_k in dio_current|runtime_*) ;; *) continue ;; esac
            case $mf_p in */maneuver_render) continue ;; esac
            if [ -e "$mf_p" ]; then echo "I $(unit_cksum "$mf_p") $mf_p"; fi
        done < "$TX_DIR/manifest"
        true
    } > "$mf_ref.new" 2>/dev/null && mv -f "$mf_ref.new" "$mf_ref"; then
        echo "  self-test record written"
    else
        rm -f "$mf_ref.new" 2>/dev/null
        echo "  WARN: self-test record not written (the install itself is fine)"
    fi
    mf_sref=/mnt/app/root/mibflow_stock.ref
    if {
        for mf_p in $CFG $DIO $SI_BIN $AIRPLAY_LIB $MCD_BIN $MCD_CONF /mnt/system/etc/scripts/startncm.sh /mnt/system/etc/usblauncher_otg.lua; do
            if [ -e "$mf_p.carplay-stock" ]; then echo "S $(unit_cksum "$mf_p.carplay-stock") $mf_p"; fi
        done
        for mf_p in /mnt/system/etc/pf.conf /mnt/system/etc/pf.ecm0.conf /mnt/system/etc/pf.mlan0.conf; do
            if [ -e "$mf_p.mibflow-stock" ]; then echo "S $(unit_cksum "$mf_p.mibflow-stock") $mf_p"; fi
        done
        true
    } > "$mf_sref.new" 2>/dev/null && mv -f "$mf_sref.new" "$mf_sref"; then
        :
    else
        rm -f "$mf_sref.new" 2>/dev/null
    fi

    tx_commit || { echo "FAILED: transaction commit"; exit 1; }
    # 1.0.3-beta5: real use of /mnt/app, measured (before = check_free_space, after = now)
    app_free_kb
    if [ -n "$MF_FREE_BEFORE" ] && [ -n "$FK_AVAIL" ]; then
        echo "  free space on /mnt/app: before ${MF_FREE_BEFORE} KB, after ${FK_AVAIL} KB, used $((MF_FREE_BEFORE - FK_AVAIL)) KB"
    else
        echo "  free space on /mnt/app: before ${MF_FREE_BEFORE:-unknown} KB, after ${FK_AVAIL:-unknown} KB"
    fi
    mibflow_save_wait
    if [ "${MIBFLOW_SAVE_WAIT:-20}" = 0 ]; then
        echo "Runtime stage complete; final setup/save still in progress..."
    else
        echo "DONE (install). $(cat "$HOOKS/mibflow_variant.txt" 2>/dev/null || echo MIBFlow) active after a full MMI restart."
    fi
    ;;
uninstall)
    # Normally unreachable because uninstall is delegated before payload listing.
    # Keep a fail-closed guard here so future control-flow edits cannot reintroduce blind deletion.
    echo "FAILED: uninstall delegation was bypassed; no files removed."
    exit 1
    ;;
*)
    rm -f "$LIST"
    echo "usage: custom.sh [install|uninstall]"; exit 2
    ;;
esac
