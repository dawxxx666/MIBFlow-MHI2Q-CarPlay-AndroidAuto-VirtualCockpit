#!/bin/sh
# MIBFlow 2.2.5 (LuKa 2026-11-11 audio) – shared audio state/driver helper.
# OFF restores the exact pre-audio driver snapshot and loads only NOAUDIO hook after reboot.
# SPDX-License-Identifier: GPL-3.0-or-later

MFA_H=${MFA_H:-/mnt/app/root/hooks}
MFA_ROOT=${MFA_ROOT:-/mnt/app/root}
MFA_DRIVER=${MFA_DRIVER:-/mnt/app/armle/lib/dll/deva-ctrl-qc.so}
MFA_MODE=$MFA_ROOT/mibflow_luka_audio_mode
MFA_ACTIVE=$MFA_ROOT/mibflow_luka_audio_active
MFA_PENDING=$MFA_ROOT/mibflow_luka_audio_pending_restart
MFA_PENDING_TMP=${MFA_PENDING_TMP:-/tmp/mibflow_luka_audio_pending_restart}
MFA_BLOCKED=$MFA_ROOT/mibflow_luka_audio_blocked
MFA_UPMIX=$MFA_ROOT/mibflow_luka_upmix_level
MFA_UPMIX_TMP=${MFA_UPMIX_TMP:-/tmp/carplay_upmix_level}
MFA_BACKUP_DIR=$MFA_H/mibflow_audio_backup
MFA_BACKUP=$MFA_BACKUP_DIR/deva-ctrl-qc.so.original
MFA_BACKUP_CKSUM=$MFA_BACKUP_DIR/deva-ctrl-qc.cksum
MFA_PATCHED=$MFA_H/deva-ctrl-qc.so.mibflow-audio-patched
MFA_AMP_STATE=$MFA_ROOT/mibflow_luka_audio_amp_state
MFA_E2P_AMP_READ=${MFA_E2P_AMP_READ:-"on -f rcc /usr/apps/modifyE2P r FC 1"}

MFA_STOCK_CRC=325683668
MFA_STOCK_SIZE=694904
MFA_PATCHED_CRC=3581103800
MFA_PATCHED_SIZE=694904
# MIBFlow 1.x (LuKa a63) 6ch driver: still ours, so an ON unit can be updated/restored.
MFA_OLD_PATCHED_CRC=751699153
MFA_OLD_PATCHED_SIZE=694904
# Filled only when packaging the verified 2.2.5 native output. Zero blocks stale binaries.
MFA_AUDIO_HOOK_CRC=2204400410
MFA_AUDIO_HOOK_SIZE=1570665
MFA_NOAUDIO_HOOK_CRC=2148446590
MFA_NOAUDIO_HOOK_SIZE=407760
MFA_APAC_CRC=3417844613
MFA_APAC_SIZE=698815
MFA_SCENE_CRC=1552277748
MFA_SCENE_SIZE=32544

mfa_cksum_is() {
    mfa_f=$1; mfa_crc=$2; mfa_size=$3
    [ -f "$mfa_f" ] || return 1
    set -- $(cksum "$mfa_f" 2>/dev/null)
    [ $# -ge 2 ] && [ "$1" = "$mfa_crc" ] && [ "$2" = "$mfa_size" ]
}

mfa_e2p_bytes() {
    mfa_out=/tmp/mibflow_audio_e2p.$$
    $MFA_E2P_AMP_READ > "$mfa_out" 2>/dev/null &
    mfa_p=$!; mfa_i=0
    while kill -0 $mfa_p 2>/dev/null && [ $mfa_i -lt 10 ]; do sleep 1; mfa_i=$((mfa_i+1)); done
    kill $mfa_p 2>/dev/null || true
    wait $mfa_p 2>/dev/null || true
    while read -r mfa_addr mfa_rest; do
        case $mfa_addr in 0x*|0X*) ;; *) continue ;; esac
        for mfa_tok in $mfa_rest; do
            while [ -n "$mfa_tok" ]; do
                mfa_b=${mfa_tok%"${mfa_tok#??}"}; mfa_tok=${mfa_tok#??}
                case $mfa_b in [0-9a-fA-F][0-9a-fA-F]) echo "$mfa_b" ;; *) break ;; esac
            done
        done
    done < "$mfa_out"
    rm -f "$mfa_out"
}

mfa_read_amp() {
    MFA_AMP=unknown
    set -- $(mfa_e2p_bytes)
    case ${1:-} in 02) MFA_AMP=external ;; 01) MFA_AMP=internal ;; *) MFA_AMP=unknown ;; esac
    if [ "$MFA_AMP" = unknown ]; then
        # 1.3.2: a failed/slow RCC read is not a coding change. Keep the last good value.
        mfa_cached=; [ -r "$MFA_AMP_STATE" ] && { IFS= read -r mfa_cached < "$MFA_AMP_STATE" || true; }
        case "$mfa_cached" in external|internal) MFA_AMP=$mfa_cached; return 0 ;; esac
    fi
    mfa_atomic_word "$MFA_AMP_STATE" "$MFA_AMP" 2>/dev/null || true
}

# 1.3.2: boot path uses the stored coding first (no up-to-10 s RCC read in CarPlay startup).
mfa_amp_supported_boot() {
    mfa_cached=; [ -r "$MFA_AMP_STATE" ] && { IFS= read -r mfa_cached < "$MFA_AMP_STATE" || true; }
    [ "$mfa_cached" = external ] && { MFA_AMP=external; return 0; }
    mfa_amp_supported
}

mfa_amp_supported() {
    mfa_read_amp
    case "$MFA_AMP" in
        external) return 0 ;;
        internal) echo 'BLOCKED: internal amplifier (RCC Sound_System=01) has no supported 6-channel LuKa route.' ;;
        *) echo 'BLOCKED: amplifier coding unreadable/unknown; LuKa audio activation is refused.' ;;
    esac
    return 1
}

mfa_atomic_word() {
    mfa_dest=$1; mfa_value=$2; mfa_tmp=$mfa_dest.new.$$
    printf '%s\n' "$mfa_value" > "$mfa_tmp" || { rm -f "$mfa_tmp"; return 1; }
    mv -f "$mfa_tmp" "$mfa_dest" || { rm -f "$mfa_tmp"; return 1; }
}

mfa_read_mode() {
    MFA_REQUESTED=off
    if [ -r "$MFA_MODE" ]; then IFS= read -r MFA_REQUESTED < "$MFA_MODE" || true; fi
    case "$MFA_REQUESTED" in on|off) ;; *) MFA_REQUESTED=off ;; esac
}

mfa_read_active() {
    MFA_ACTIVE_MODE=unknown
    if [ -r "$MFA_ACTIVE" ]; then IFS= read -r MFA_ACTIVE_MODE < "$MFA_ACTIVE" || true; fi
    case "$MFA_ACTIVE_MODE" in on|off|blocked) ;; *) MFA_ACTIVE_MODE=unknown ;; esac
}

mfa_upmix_name() {
    case "$1" in
        0) echo 'OFF' ;;
        1) echo 'MODERATE' ;;
        2) echo 'NORMAL' ;;
        3) echo 'FULL' ;;
        4) echo 'AGGRESSIVE' ;;
        *) echo 'NORMAL' ;;
    esac
}

mfa_read_upmix() {
    MFA_UPMIX_LEVEL=2
    if [ -r "$MFA_UPMIX" ]; then IFS= read -r MFA_UPMIX_LEVEL < "$MFA_UPMIX" || true; fi
    case "$MFA_UPMIX_LEVEL" in 0|1|2|3|4) ;; *) MFA_UPMIX_LEVEL=2 ;; esac
}

mfa_backup_record_valid() {
    [ -f "$MFA_BACKUP" ] || return 1
    [ -f "$MFA_BACKUP_CKSUM" ] || return 1
    set -- $(cksum "$MFA_BACKUP" 2>/dev/null)
    [ $# -ge 2 ] || return 1
    mfa_backup_now="$1 $2"
    IFS= read -r mfa_backup_saved < "$MFA_BACKUP_CKSUM" || return 1
    [ "$mfa_backup_now" = "$mfa_backup_saved" ]
}

mfa_driver_matches_backup() {
    mfa_backup_record_valid || return 1
    [ -f "$MFA_DRIVER" ] || return 1
    set -- $(cksum "$MFA_DRIVER" 2>/dev/null)
    [ $# -ge 2 ] && [ "$1 $2" = "$mfa_backup_saved" ]
}

mfa_transition_driver_owned() {
    # Once the pre-audio baseline exists, MIBFlow may only transition between
    # that exact baseline and its own known LuKa 6ch patch.  Any third state is
    # foreign ownership and must never be overwritten.
    if mfa_driver_matches_backup; then return 0; fi
    if mfa_cksum_is "$MFA_DRIVER" "$MFA_PATCHED_CRC" "$MFA_PATCHED_SIZE"; then return 0; fi
    if mfa_cksum_is "$MFA_DRIVER" "$MFA_OLD_PATCHED_CRC" "$MFA_OLD_PATCHED_SIZE"; then return 0; fi
    if [ ! -f "$MFA_DRIVER" ]; then
        echo 'BLOCKED: audio driver missing; ownership transition refused.'
    else
        echo 'BLOCKED: foreign audio driver detected; MIBFlow will not overwrite another modification.'
    fi
    return 1
}

mfa_driver_state() {
    if mfa_cksum_is "$MFA_DRIVER" "$MFA_STOCK_CRC" "$MFA_STOCK_SIZE"; then echo stock
    elif mfa_cksum_is "$MFA_DRIVER" "$MFA_PATCHED_CRC" "$MFA_PATCHED_SIZE"; then echo luka6ch
    elif mfa_cksum_is "$MFA_DRIVER" "$MFA_OLD_PATCHED_CRC" "$MFA_OLD_PATCHED_SIZE"; then echo luka6ch-old
    elif mfa_driver_matches_backup; then echo pre-audio-baseline
    elif [ -f "$MFA_DRIVER" ]; then echo foreign
    else echo missing; fi
}

mfa_validate_audio_payload() {
    mfa_cksum_is "$MFA_H/libcarplay_hook_audio.so" "$MFA_AUDIO_HOOK_CRC" "$MFA_AUDIO_HOOK_SIZE" || { echo 'BLOCKED: AUDIO hook missing/corrupt'; return 1; }
    mfa_cksum_is "$MFA_H/libcarplay_hook_noaudio.so" "$MFA_NOAUDIO_HOOK_CRC" "$MFA_NOAUDIO_HOOK_SIZE" || { echo 'BLOCKED: NOAUDIO hook missing/corrupt'; return 1; }
    mfa_cksum_is "$MFA_H/libcarplay_apac.so" "$MFA_APAC_CRC" "$MFA_APAC_SIZE" || { echo 'BLOCKED: APAC decoder missing/corrupt'; return 1; }
    mfa_cksum_is "$MFA_H/scene_masknet_c.bin" "$MFA_SCENE_CRC" "$MFA_SCENE_SIZE" || { echo 'BLOCKED: SCENE model missing/corrupt'; return 1; }
    mfa_cksum_is "$MFA_PATCHED" "$MFA_PATCHED_CRC" "$MFA_PATCHED_SIZE" || { echo 'BLOCKED: 6ch audio driver payload missing/corrupt'; return 1; }
    return 0
}

mfa_backup_driver_once() {
    [ -f "$MFA_DRIVER" ] || { echo "BLOCKED: stock audio driver missing: $MFA_DRIVER"; return 1; }
    if [ -f "$MFA_BACKUP" ]; then
        mfa_backup_record_valid || { echo 'BLOCKED: audio baseline backup checksum missing/mismatch'; return 1; }
        return 0
    fi
    # Never bless a LuKa-patched driver as the stock baseline.
    mfa_src=$MFA_DRIVER
    if mfa_cksum_is "$MFA_DRIVER" "$MFA_PATCHED_CRC" "$MFA_PATCHED_SIZE" ||
       mfa_cksum_is "$MFA_DRIVER" "$MFA_OLD_PATCHED_CRC" "$MFA_OLD_PATCHED_SIZE"; then
        # 1.0.1: MIBFlow over a plain LuKa install.  LuKa keeps the original driver as
        # <driver>.carplay-stock; it is the trusted baseline only when it is exactly the known
        # stock P5092 driver (checked by cksum).
        if mfa_cksum_is "$MFA_DRIVER.carplay-stock" "$MFA_STOCK_CRC" "$MFA_STOCK_SIZE"; then
            mfa_src=$MFA_DRIVER.carplay-stock
            echo '  audio: LuKa 6ch driver found; using LuKa'"'"'s verified stock backup as the baseline'
        else
            echo 'BLOCKED: LuKa 6ch driver is already present but no trusted pre-audio backup exists.'
            echo 'Restore the original driver with the previous audio package first.'
            return 1
        fi
    fi
    mkdir -p "$MFA_BACKUP_DIR" || return 1
    cp -p "$mfa_src" "$MFA_BACKUP.new.$$" || { rm -f "$MFA_BACKUP.new.$$"; return 1; }
    mv -f "$MFA_BACKUP.new.$$" "$MFA_BACKUP" || { rm -f "$MFA_BACKUP.new.$$"; return 1; }
    set -- $(cksum "$MFA_BACKUP" 2>/dev/null)
    printf '%s %s\n' "$1" "$2" > "$MFA_BACKUP_CKSUM.new.$$" || return 1
    mv -f "$MFA_BACKUP_CKSUM.new.$$" "$MFA_BACKUP_CKSUM" || return 1
    sync
    return 0
}

mfa_baseline_supported_for_audio() {
    # LuKa a63 6ch driver is a patch of this exact P5092-compatible stock binary.
    mfa_cksum_is "$MFA_BACKUP" "$MFA_STOCK_CRC" "$MFA_STOCK_SIZE" || {
        echo 'BLOCKED: saved pre-audio driver is not the LuKa-supported stock baseline.'
        echo 'AUDIO stays OFF; the exact saved baseline remains available for stock restore.'
        return 1
    }
}

mfa_stage_file() {
    mfa_src=$1; mfa_dst=$2; mfa_tmp=$mfa_dst.mibflow-audio.$$
    cp -p "$mfa_src" "$mfa_tmp" || { rm -f "$mfa_tmp"; return 1; }
    mv -f "$mfa_tmp" "$mfa_dst" || { rm -f "$mfa_tmp"; return 1; }
}

mfa_stage_audio_driver() {
    mfa_validate_audio_payload || return 1
    mfa_backup_driver_once || return 1
    mfa_baseline_supported_for_audio || return 1
    mfa_transition_driver_owned || return 1
    if ! mfa_cksum_is "$MFA_DRIVER" "$MFA_PATCHED_CRC" "$MFA_PATCHED_SIZE"; then
        mfa_stage_file "$MFA_PATCHED" "$MFA_DRIVER" || return 1
    fi
    chmod 755 "$MFA_DRIVER" || { echo 'BLOCKED: cannot set 6ch driver executable mode'; return 1; }
    mfa_cksum_is "$MFA_DRIVER" "$MFA_PATCHED_CRC" "$MFA_PATCHED_SIZE" || { echo 'BLOCKED: staged 6ch driver verification failed'; return 1; }
    sync
}

mfa_restore_stock_driver() {
    if [ -f "$MFA_BACKUP" ]; then
        mfa_backup_record_valid || { echo 'BLOCKED: baseline backup corrupt/missing checksum; stock restore refused'; return 1; }
        # Ownership guard: never overwrite a third-party driver installed after
        # our baseline snapshot.  No-op when the exact baseline is already live.
        if mfa_driver_matches_backup; then return 0; fi
        if ! mfa_cksum_is "$MFA_DRIVER" "$MFA_PATCHED_CRC" "$MFA_PATCHED_SIZE" &&
           ! mfa_cksum_is "$MFA_DRIVER" "$MFA_OLD_PATCHED_CRC" "$MFA_OLD_PATCHED_SIZE"; then
            if [ -f "$MFA_DRIVER" ]; then
                echo 'BLOCKED: foreign audio driver detected; exact pre-audio baseline NOT restored.'
            else
                echo 'BLOCKED: audio driver missing; exact pre-audio baseline NOT restored.'
            fi
            return 1
        fi
        mfa_stage_file "$MFA_BACKUP" "$MFA_DRIVER" || return 1
        set -- $(cksum "$MFA_DRIVER" 2>/dev/null)
        [ "$1 $2" = "$mfa_backup_saved" ] || { echo 'BLOCKED: stock driver read-back mismatch'; return 1; }
        sync; return 0
    fi
    # Without a trusted backup, only the exact known stock P5092 driver can be
    # accepted as already-safe.  A foreign file has unknown ownership and must
    # never be treated as a successful restore.
    if mfa_cksum_is "$MFA_DRIVER" "$MFA_STOCK_CRC" "$MFA_STOCK_SIZE"; then return 0; fi
    if mfa_cksum_is "$MFA_DRIVER" "$MFA_PATCHED_CRC" "$MFA_PATCHED_SIZE" ||
       mfa_cksum_is "$MFA_DRIVER" "$MFA_OLD_PATCHED_CRC" "$MFA_OLD_PATCHED_SIZE"; then
        echo 'BLOCKED: cannot restore stock audio – patched driver present with no trusted backup.'
        return 1
    fi
    if [ -f "$MFA_DRIVER" ]; then
        echo 'BLOCKED: foreign audio driver present with no trusted pre-audio backup; ownership unknown.'
    else
        echo 'BLOCKED: audio driver missing'
    fi
    return 1
}

# Write a state word and read it back; the pending-restart marker may only be cleared
# after this succeeds (a lost active= write must not look like a finished switch).
mfa_word_verified() {
    mfa_atomic_word "$1" "$2" || return 1
    mfa_check=; IFS= read -r mfa_check < "$1" 2>/dev/null || return 1
    [ "$mfa_check" = "$2" ]
}

mfa_mark_pending() {
    : > "$MFA_PENDING" || return 1
    : > "$MFA_PENDING_TMP" 2>/dev/null || true
    sync
}

mfa_install_prepare() {
    mkdir -p "$MFA_ROOT" "$MFA_H" || return 1
    mfa_backup_driver_once || return 1
    mfa_read_mode
    [ -r "$MFA_UPMIX" ] || mfa_atomic_word "$MFA_UPMIX" 2 || return 1
    # FIX10R5A: every install/update starts with Audio LuKa OFF (stock driver, NOAUDIO hook).
    # ON is a separate GEM action afterwards and is then kept across MMI restarts until the
    # next install. The UpMix level the user chose is kept.
    mfa_restore_stock_driver || return 1
    mfa_atomic_word "$MFA_MODE" off || return 1
    if [ "$MFA_REQUESTED" = on ]; then
        echo '  Audio LuKa: was ON before this install -> reset to OFF (enable again in GEM after reboot)'
    else
        echo '  Audio LuKa: OFF (default after install)'
    fi
    # Every install/update already requires reboot. Do not change the active mode
    # until a real boot clears /tmp.
    mfa_mark_pending || return 1
    return 0
}

mfa_request_on() {
    mount -uw /mnt/app 2>/dev/null || true
    mkdir -p "$MFA_ROOT" "$MFA_H" || return 1
    mfa_amp_supported || { mfa_atomic_word "$MFA_BLOCKED" "unsupported amplifier" 2>/dev/null || true; return 1; }
    mfa_stage_audio_driver || { mfa_atomic_word "$MFA_BLOCKED" "audio payload/driver preflight failed" 2>/dev/null || true; return 1; }
    mfa_atomic_word "$MFA_MODE" on || return 1
    rm -f "$MFA_BLOCKED"
    mfa_mark_pending || return 1
    echo 'Audio LuKa: requested ON.'
    echo 'Current audio path was NOT hot-switched. Full MMI restart is required.'
}

mfa_request_off() {
    mount -uw /mnt/app 2>/dev/null || true
    mkdir -p "$MFA_ROOT" || return 1
    mfa_restore_stock_driver || return 1
    mfa_atomic_word "$MFA_MODE" off || return 1
    rm -f "$MFA_BLOCKED"
    mfa_read_active
    if [ "$MFA_ACTIVE_MODE" = off ]; then
        rm -f "$MFA_PENDING" "$MFA_PENDING_TMP"
        echo 'Audio LuKa: already active OFF; stock driver is staged.'
    else
        mfa_mark_pending || return 1
        echo 'Audio LuKa: requested OFF; exact pre-audio driver restored on disk.'
        echo 'Current mapped audio generation remains active until full MMI restart.'
    fi
}

mfa_set_upmix() {
    mfa_level=$1
    case "$mfa_level" in 0|1|2|3|4) ;; *) return 2 ;; esac
    mount -uw /mnt/app 2>/dev/null || true
    mkdir -p "$MFA_ROOT" || return 1
    mfa_atomic_word "$MFA_UPMIX" "$mfa_level" || return 1
    mfa_read_active
    if [ "$MFA_ACTIVE_MODE" = on ]; then
        printf '%s\n' "$mfa_level" > "$MFA_UPMIX_TMP" 2>/dev/null || true
        echo "CarPlay UpMix: $(mfa_upmix_name "$mfa_level")."
        echo 'Saved. Native hook reloads it at next CarPlay audio stream/reconnect.'
    else
        echo "CarPlay UpMix: $(mfa_upmix_name "$mfa_level") saved; inactive while Audio LuKa is OFF."
    fi
}

mfa_status() {
    mfa_read_mode; mfa_read_active; mfa_read_upmix
    case "$MFA_ACTIVE_MODE" in
        on) mfa_boot_label='AUDIO LuKa' ;;
        off) mfa_boot_label='NOAUDIO / stock request' ;;
        blocked) mfa_boot_label='BLOKADA / NOAUDIO fail-close' ;;
        *) mfa_boot_label='NIEZNANY – brak potwierdzonego pelnego bootu' ;;
    esac
    case "$MFA_REQUESTED" in on) mfa_requested_label='WL.' ;; *) mfa_requested_label='WYL.' ;; esac
    # 2.1.1: what is REALLY loaded in dio_manager = its LD_PRELOAD (pidin env, full path).
    # 2.0.3-2.1.0 matched the full name in "pidin mem", which QNX cuts to the last 18
    # characters ("ay_hook_noaudio.so"), so the summary always said "brak hooka".
    mfa_loaded=nieznany
    mfa_env=$(pidin -p dio_manager env 2>/dev/null)
    case "$mfa_env" in
        *LD_PRELOAD=*)
            mfa_pre=${mfa_env#*LD_PRELOAD=}
            set -- $mfa_pre; mfa_pre=${1:-}
            case "$mfa_pre" in
                */libcarplay_hook_noaudio.so|libcarplay_hook_noaudio.so) mfa_loaded='NOAUDIO (libcarplay_hook_noaudio.so)' ;;
                */libcarplay_hook_audio.so|libcarplay_hook_audio.so) mfa_loaded='AUDIO LuKa (libcarplay_hook_audio.so)' ;;
                *libcarplay_hook*) mfa_loaded="inny hook CarPlay ($mfa_pre)" ;;
                '') mfa_loaded='brak hooka CarPlay w dio_manager (puste LD_PRELOAD)' ;;
                *) mfa_loaded="brak hooka CarPlay w dio_manager (LD_PRELOAD=$mfa_pre)" ;;
            esac ;;
        *dio_manager*) mfa_loaded='brak hooka CarPlay w dio_manager (brak LD_PRELOAD)' ;;
        *)  # no env answer: fall back to the mapped libraries, matching the 18-char tail
            mfa_maps=$(pidin -p dio_manager mem 2>/dev/null)
            case "$mfa_maps" in
                *hook_noaudio.so*) mfa_loaded='NOAUDIO (libcarplay_hook_noaudio.so, z pidin mem)' ;;
                *_hook_audio.so*) mfa_loaded='AUDIO LuKa (libcarplay_hook_audio.so, z pidin mem)' ;;
                *carplay_hook*|*play_hook*) mfa_loaded='inny hook CarPlay (z pidin mem)' ;;
                '') ;;
                *) mfa_loaded='brak hooka CarPlay w dio_manager (pidin mem)' ;;
            esac ;;
    esac
    mfa_up=?; mfa_sp=?
    if [ -r /tmp/carplay_settings ]; then
        while IFS='=' read -r mfa_k mfa_v; do
            case "$mfa_k" in
                upmix) case "$mfa_v" in 0) mfa_up='WYL.' ;; 1) mfa_up='Normalny' ;; 2) mfa_up='Intensywny' ;; *) mfa_up="$mfa_v" ;; esac ;;
                spatial) case "$mfa_v" in 1) mfa_sp='WL.' ;; 0) mfa_sp='WYL.' ;; *) mfa_sp="$mfa_v" ;; esac ;;
            esac
        done < /tmp/carplay_settings
    fi
    mfa_why=brak; [ -r "$MFA_BLOCKED" ] && mfa_why=$(cat "$MFA_BLOCKED")
    echo '=== AUDIO - PODSUMOWANIE ==='
    echo "1. Ustawienie (GEM):           $mfa_requested_label"
    echo "2. Zaladowany hook (dio):      $mfa_loaded"
    echo "3. Sterownik deva na dysku:    $(mfa_driver_state)"
    case "$mfa_loaded" in
        AUDIO*) echo "4. UpMix / Spatial (MMI):      $mfa_up / $mfa_sp" ;;
        *) echo "4. UpMix / Spatial (MMI):      $mfa_up / $mfa_sp (zapisane w MMI; dzialaja tylko z hookiem AUDIO LuKa)" ;;
    esac
    echo "5. Blokada:                    $mfa_why"
    case "$MFA_REQUESTED:$mfa_loaded" in
        on:AUDIO*) echo 'WERDYKT: Audio LuKa DZIALA (hook audio zaladowany).' ;;
        on:NOAUDIO*) if [ "$mfa_why" != brak ]; then echo 'WERDYKT: Audio LuKa ZABLOKOWANE - patrz punkt 5.';
                     else echo 'WERDYKT: Audio LuKa wlaczone, ale jeszcze nie aktywne - zrob pelny restart MMI.'; fi ;;
        off:NOAUDIO*) echo 'WERDYKT: tor fabryczny (Audio LuKa WYL.) - zgodnie z ustawieniem.' ;;
        off:AUDIO*) echo 'WERDYKT: wylaczone w GEM, ale nadal dziala Audio LuKa - zrob pelny restart MMI.' ;;
        *) echo 'WERDYKT: nie da sie potwierdzic, co jest zaladowane (pidin) - patrz szczegoly.' ;;
    esac
    echo '=== SZCZEGOLY ==='
    echo "Tryb zadany po restarcie: $mfa_requested_label"
    echo "Ostatni wybor przy starcie: $mfa_boot_label"
    mfa_read_amp
    echo "Wzmacniacz (RCC 0xFC): $MFA_AMP"
    if [ -e "$MFA_PENDING" ] || [ "$MFA_ACTIVE_MODE" != "$MFA_REQUESTED" ]; then echo 'Wymagany restart MMI: TAK'; else echo 'Wymagany restart MMI: NIE'; fi
    mfa_ds=$(mfa_driver_state)
    echo "Driver na dysku: $mfa_ds"
    if [ -f "$MFA_BACKUP" ]; then
        if mfa_backup_record_valid; then echo 'Backup pre-audio driver: TAK / OK'; else echo 'Backup pre-audio driver: TAK / USZKODZONY'; fi
    else
        echo 'Backup pre-audio driver: NIE'
    fi
    if [ -r /tmp/carplay_settings ]; then
        echo "MMI CarPlay settings (/tmp/carplay_settings):"; cat /tmp/carplay_settings
    fi
    echo 'UpMix / Spatial Audio: MMI > Menedzer polaczen > Ustawienia CarPlay.'
    if [ "$MFA_ACTIVE_MODE" = blocked ]; then
        echo 'Stan audio: BLOKADA – nie deklarujemy 100% stock do czasu naprawy i pelnego restartu.'
    elif [ "$MFA_ACTIVE_MODE" = on ]; then
        echo 'Wybrany profil: LuKa 11-11 (APAC/Spatial + SCENE stereo->5.1, UpMix z MMI).'
        echo 'Stereo UpMix is derived 5.1, not native multichannel source audio.'
    elif [ "$MFA_ACTIVE_MODE" = off ]; then
        echo 'Wybrany profil: NOAUDIO. Runtime pozostaje NIEPOTWIERDZONY przez ten status.'
    else
        echo 'Stan audio: NIEPOTWIERDZONY – wykonaj pelny restart MMI przed ocena toru.'
    fi
    [ -r "$MFA_BLOCKED" ] && { printf 'Ostatnia blokada: '; cat "$MFA_BLOCKED"; }
}

mfa_unset_audio_env() {
    unset AUDIO_EXTERNAL_AMP AUDIO_DEVA_PATCHED
    unset AUDIO_SPATIAL AUDIO_SPATIAL_ATMOS AUDIO_SPATIAL_ATMOS_MODE
    unset AUDIO_STEREO_UPMIX AUDIO_STEREO_LFE AUDIO_STEREO_LFE_GAIN
    unset AUDIO_SCENE_MASK_BLOB AUDIO_SCENE_REAR_DELAY_MS AUDIO_SCENE_INST_GAMMA
    unset AUDIO_SCENE_INST_ALPHA AUDIO_SCENE_DUCK_DEPTH AUDIO_SCENE_ALPHA
    unset AUDIO_SCENE_SIDE_LP_HZ AUDIO_SCENE_BLEED_CANCEL AUDIO_SCENE_FRONT_KEEP_DB
    unset AUDIO_SCENE_CENTRE AUDIO_REALTIME_UPMIX AUDIO_SOUNDCHECK
    unset AUDIO_SOUNDCHECK_FALLBACK AUDIO_SOUNDCHECK_LIMITER AUDIO_BUFFERED_THREAD_PRIO
    unset AUDIO_SPATIAL_CODEC_LIB SPATIAL_103_EXTRA_INDEX
}

mfa_export_audio_env() {
    # LuKa 2026-11-11: scene/LFE/SoundCheck/voice-gain defaults are baked into the
    # hook; UpMix level and Spatial on/off come from the MMI (/tmp/carplay_settings).
    mfa_unset_audio_env
    export AUDIO_EXTERNAL_AMP=1
    export AUDIO_DEVA_PATCHED=1
    export AUDIO_SPATIAL=1
    export AUDIO_SPATIAL_ATMOS=0
    export AUDIO_SPATIAL_ATMOS_MODE=downmix
    export AUDIO_SCENE_MASK_BLOB="$MFA_H/scene_masknet_c.bin"
    export AUDIO_SPATIAL_CODEC_LIB="$MFA_H/libcarplay_apac.so"
}

mfa_boot_select() {
    # 1.3.1: /mnt/app can be read-only at MMI boot; without this the active=on state and the
    # pending-restart cleanup were silently lost (logs 006/007) and the MMI UpMix row stayed hidden.
    mount -uw /mnt/app 2>/dev/null || true
    # A mode request may be made while the unit is running.  The matching /tmp
    # marker proves no full boot has happened yet.  A dio_manager-only restart
    # therefore keeps the old boot selection instead of hot-switching audio.
    mfa_read_mode; mfa_read_active

    # A blocked state must survive process-only restarts.  Only a real reboot
    # (pending persistent, /tmp marker gone) may re-evaluate the requested OFF.
    if [ "$MFA_ACTIVE_MODE" = blocked ] && [ -e "$MFA_PENDING_TMP" ]; then
        mfa_unset_audio_env
        MFA_SELECTED_HOOK="$MFA_H/libcarplay_hook_noaudio.so"
        return 1
    fi

    MFA_BOOT_TARGET=$MFA_ACTIVE_MODE
    if [ -e "$MFA_PENDING" ] && [ ! -e "$MFA_PENDING_TMP" ]; then MFA_BOOT_TARGET=$MFA_REQUESTED; fi

    if [ "$MFA_BOOT_TARGET" = on ]; then
        if mfa_amp_supported_boot >/dev/null && mfa_validate_audio_payload; then
            # A pending OFF request restores the baseline on disk immediately,
            # while io-audio from this boot may still have the 6ch driver mapped.
            # Therefore process-only CarPlay restart keeps AUDIO until full reboot.
            if { [ -e "$MFA_PENDING_TMP" ] && [ "$MFA_ACTIVE_MODE" = on ]; } || [ "$(mfa_driver_state)" = luka6ch ]; then
                mfa_export_audio_env
                MFA_SELECTED_HOOK="$MFA_H/libcarplay_hook_audio.so"
                if mfa_word_verified "$MFA_ACTIVE" on; then
                    if [ "$MFA_REQUESTED" = on ]; then rm -f "$MFA_BLOCKED" "$MFA_PENDING"; fi
                else
                    # keep pending: status keeps saying "restart required" and the next boot retries
                    echo "[startup] WARN audio state active=on not written/verified; pending restart kept" >> "${WLOG:-/dev/null}"
                fi
                return 0
            fi
        fi

        # Fail closed to NOAUDIO, but never claim stock when the baseline restore
        # failed or io-audio may still have an earlier 6ch generation mapped.
        mfa_unset_audio_env
        MFA_SELECTED_HOOK="$MFA_H/libcarplay_hook_noaudio.so"
        # 1.3.2: never rewrite the user's ON request here (logs 012/013: one bad amp read
        # silently turned LuKa audio OFF for good). Blocked state + reason are recorded below.
        echo "[startup] WARN LuKa audio blocked at boot: amp=$MFA_AMP payload/driver check; request kept ON" >> "${WLOG:-/dev/null}"
        if mfa_restore_stock_driver >/dev/null 2>&1; then
            mfa_mark_pending >/dev/null 2>&1 || true
            mfa_atomic_word "$MFA_ACTIVE" blocked || true
            echo 'audio activation blocked; NOAUDIO selected; baseline restored on disk; full reboot required before stock can be claimed' > "$MFA_BLOCKED" 2>/dev/null || true
        else
            mfa_mark_pending >/dev/null 2>&1 || true
            mfa_atomic_word "$MFA_ACTIVE" blocked || true
            echo 'audio activation blocked; NOAUDIO selected; baseline restore FAILED or foreign driver detected; stock is NOT claimed' > "$MFA_BLOCKED" 2>/dev/null || true
        fi
        return 1
    fi

    # Process-only restart while an ON request is pending: keep the current
    # NOAUDIO generation, but do NOT restore the just-staged 6ch driver on disk.
    if [ -e "$MFA_PENDING_TMP" ] && [ "$MFA_REQUESTED" = on ] && [ "$MFA_ACTIVE_MODE" != on ]; then
        mfa_unset_audio_env
        MFA_SELECTED_HOOK="$MFA_H/libcarplay_hook_noaudio.so"
        return 0
    fi

    # Strict OFF is declared only when the exact saved baseline is present (or
    # a clean no-backup unit is already untouched).  Foreign/missing driver blocks.
    if ! mfa_restore_stock_driver >/dev/null 2>&1; then
        mfa_unset_audio_env
        MFA_SELECTED_HOOK="$MFA_H/libcarplay_hook_noaudio.so"
        mfa_atomic_word "$MFA_ACTIVE" blocked || true
        mfa_mark_pending >/dev/null 2>&1 || true
        echo 'OFF blocked: exact pre-audio baseline could not be verified/restored; foreign or missing driver preserved; stock is NOT claimed' > "$MFA_BLOCKED" 2>/dev/null || true
        return 1
    fi

    mfa_unset_audio_env
    MFA_SELECTED_HOOK="$MFA_H/libcarplay_hook_noaudio.so"
    if mfa_word_verified "$MFA_ACTIVE" off; then
        if [ "$MFA_REQUESTED" = off ] && [ ! -e "$MFA_PENDING_TMP" ]; then rm -f "$MFA_PENDING" "$MFA_BLOCKED"; fi
    else
        echo "[startup] WARN audio state active=off not written/verified; pending restart kept" >> "${WLOG:-/dev/null}"
    fi
    return 0
}

mfa_uninstall_restore() {
    mount -uw /mnt/app 2>/dev/null || true
    mfa_restore_stock_driver || return 1
    sync
    return 0
}
