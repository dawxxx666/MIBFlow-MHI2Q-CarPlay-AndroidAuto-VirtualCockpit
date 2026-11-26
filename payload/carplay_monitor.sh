#!/bin/sh
# MIBFlow 2.x (LuKa MHI2Q-2026-11-04): persistent-renderer monitor for one smartphone_integrator/dio generation.
# MIBFlow adds a small flight recorder on /mnt/app (survives an MMI freeze/reboot).
# It never controls USB, OTG, dio_manager or the SI retry state machine.

H=${H:-/mnt/app/root/hooks}
WLOG=${WLOG:-/tmp/carplay_wrapper.log}
OWNER_FILE=${OWNER_FILE:-/tmp/carplay_supervisor.owner}
DIO_PID=${1:-}

case "$DIO_PID" in
    ''|*[!0-9]*|0|1)
        echo "[monitor] invalid dio pid: $DIO_PID" >> "$WLOG"
        exit 2
        ;;
esac

if [ ! -r "$H/carplay_processes.sh" ]; then
    echo "[monitor] missing $H/carplay_processes.sh" >> "$WLOG"
    exit 127
fi
. "$H/carplay_processes.sh"

monitor_owns_generation()
{
    MON_OWNER=
    [ -r "$OWNER_FILE" ] && read MON_OWNER < "$OWNER_FILE"
    [ "$MON_OWNER" = "$DIO_PID" ]
}

monitor_dio_alive()
{
    [ -d "/proc/$DIO_PID" ]
}

monitor_current()
{
    monitor_owns_generation && monitor_dio_alive
}

monitor_renderer_log()
{
    case "$1" in
        maneuver_render) echo /tmp/maneuver_render.log ;;
        altscreen_render) echo /tmp/altscreen_render.log ;;
        altscreen_render_aa) echo /tmp/altscreen_render_aa.log ;;
        *) return 1 ;;
    esac
}

start_renderer()
{
    MON_NAME=$1
    MON_REASON=$2
    monitor_current || return 0

    # MIBFlow 2.4.0: while an Android Auto session owns the cluster, the CarPlay
    # monitor leaves the CarPlay renderer stopped (both draw into the same window).
    # The slot is released when that gal exits; the next 2 s tick restarts it.
    if [ "$MON_NAME" = altscreen_render ] && [ -z "${MON_AA:-}" ] && cp_aa_active; then
        return 0
    fi

    if cp_renderer_running "$MON_NAME"; then
        if [ "$MON_REASON" = initial ] && ! cp_renderer_healthy "$MON_NAME"; then
            echo "[monitor] $MON_NAME not ready; confirming in 2s" >> "$WLOG"
            sleep 2
            monitor_current || return 0
            if cp_renderer_running "$MON_NAME" && cp_renderer_healthy "$MON_NAME"; then
                echo "[monitor] $MON_NAME became ready" >> "$WLOG"
                return 0
            fi
            echo "[monitor] $MON_NAME still not ready; replacing" >> "$WLOG"
            cp_kill_renderer "$MON_NAME" 1
        else
            [ "$MON_REASON" = initial ] &&
                echo "[monitor] adopted $MON_NAME" >> "$WLOG"
            return 0
        fi
    fi

    if [ "$MON_REASON" = restart ]; then
        sleep 5
        monitor_current || return 0
    fi

    [ -x "$H/$MON_NAME" ] || {
        echo "[monitor] missing executable $H/$MON_NAME" >> "$WLOG"
        return 0
    }

    case "$MON_NAME" in
        altscreen_render)
            # priority is re-read after the health probe / backoff above
            cp_aa_clear_stale
            cp_aa_active && return 0
            ;;
        altscreen_render_aa)
            # only the Android Auto generation that currently owns the slot file
            [ -n "${MON_AA:-}" ] && [ "`cp_aa_owner_raw`" = "$DIO_PID" ] || return 0
            ;;
    esac
    monitor_spawn "$MON_NAME" "$MON_REASON"
    return 0
}

# The slot port was taken by somebody else. Exclusivity held; now make sure the side that
# SHOULD have the cluster gets it: stop a renderer that has no right to it any more.
MON_BUSY_TICK=-100
monitor_slot_busy()
{
    if [ `expr "${MON_TICKS:-0}" - "$MON_BUSY_TICK"` -ge 15 ]; then
        MON_BUSY_TICK=${MON_TICKS:-0}
        echo "[monitor] cluster slot busy; $1 not started (retrying)" >> "$WLOG"
    fi
    if [ "$1" = altscreen_render_aa ]; then
        cp_renderer_running altscreen_render && cp_kill_renderer altscreen_render 1
    else
        cp_aa_active && return 0
        cp_renderer_running altscreen_render_aa && cp_kill_renderer altscreen_render_aa 1
    fi
    return 0
}

monitor_spawn()
{
    MON_NAME=$1
    MON_REASON=$2
    # Ownership may change during health probing or backoff. Re-scan before
    # spawning so a live renderer hidden by a stale PID file is adopted.
    monitor_current || return 0
    cp_renderer_running "$MON_NAME" && return 0
    MON_LOG=`monitor_renderer_log "$MON_NAME"` || return 1
    case "$MON_NAME" in
        altscreen_render|altscreen_render_aa)
            # fail closed: no slot program, no cluster renderer
            [ -x "$CP_SLOT_BIN" ] || {
                echo "[monitor] missing $CP_SLOT_BIN; $MON_NAME not started" >> "$WLOG"
                return 0
            }
            ;;
    esac
    echo "[monitor] starting $MON_NAME reason=$MON_REASON" >> "$WLOG"

    (
        cd "$H" || exit 1
        monitor_current || exit 0
        [ -z "${CP_SPAWN_DELAY:-}" ] || sleep "$CP_SPAWN_DELAY"   # test hook: widen fork->exec
        case "$MON_NAME" in
            altscreen_render|altscreen_render_aa)
                # the ONLY way a cluster renderer is started: through the slot port
                LD_PRELOAD= GRAPHICS_ROOT=/proc/boot exec "$CP_SLOT_BIN" "$CP_SLOT_PORT" "$H/$MON_NAME" \
                    </dev/null >>"$MON_LOG" 2>&1
                exit 76      # exec failed: never fall through to a start without the slot
                ;;
        esac
        LD_PRELOAD= GRAPHICS_ROOT=/proc/boot exec "$H/$MON_NAME" \
            </dev/null >>"$MON_LOG" 2>&1
    ) &
    MON_NEW_PID=$!

    # A replacement generation can take ownership between fork and publish.
    # The child performs the same check before exec; never overwrite the new
    # generation's registry after ownership has changed.
    if monitor_current; then
        cp_renderer_record_pid "$MON_NAME" "$MON_NEW_PID" || :
    fi

    [ "$MON_NAME" != altscreen_render_aa ] || MON_AA_SPAWN_TICK=${MON_TICKS:-0}
    # The child is a shell, then mibflow_slot, then the renderer. Wait (bounded) until it IS the
    # renderer or is gone, so the next tick does not take the still-changing child for a missing
    # renderer. Nothing is held meanwhile: exclusivity is the slot port, not this wait.
    case "$MON_NAME" in
        altscreen_render|altscreen_render_aa)
            MON_EX_N=0
            while :; do
                MON_EX_ID=0
                cp_renderer_identity "$MON_NAME" "$MON_NEW_PID" || MON_EX_ID=$?
                [ "$MON_EX_ID" != 0 ] || break                       # it IS the renderer
                if ! cp_pid_alive "$MON_NEW_PID"; then               # ended before becoming one
                    MON_EX_RC=0
                    wait "$MON_NEW_PID" 2>/dev/null || MON_EX_RC=$?
                    cp_forget_renderer_pid "$MON_NAME" "$MON_NEW_PID"
                    if [ "$MON_EX_RC" = "$CP_SLOT_BUSY" ]; then
                        [ "$MON_NAME" != altscreen_render_aa ] || MON_AA_SPAWN_TICK=   # busy is not a failure
                        monitor_slot_busy "$MON_NAME"
                    else
                        echo "[monitor] $MON_NAME start failed rc=$MON_EX_RC" >> "$WLOG"
                    fi
                    break
                fi
                [ "$MON_EX_N" -lt 8 ] || break                       # unknown for 8 s: leave it be
                sleep 1
                MON_EX_N=`expr "$MON_EX_N" + 1`
            done
            ;;
    esac
}

# MIBFlow flight recorder: persistent copies on /mnt/app (wrapper log + hook WRN/ERR lines),
# refreshed every 60 s; the previous MMI boot is kept as *_prev_boot.log.
FLIGHT_DIR=${FLIGHT_DIR:-/mnt/app/root/mibflow_logs}
monitor_flight_sync()
{
    [ -d "$FLIGHT_DIR" ] || mkdir -p "$FLIGHT_DIR" 2>/dev/null || return 0
    if ( set -C; : > /tmp/mibflow_flight.boot ) 2>/dev/null; then
        for FL_F in wrapper hook renderer; do
            [ -f "$FLIGHT_DIR/$FL_F.log" ] && mv -f "$FLIGHT_DIR/$FL_F.log" "$FLIGHT_DIR/${FL_F}_prev_boot.log" 2>/dev/null
        done
    fi
    cp -f "$WLOG" "$FLIGHT_DIR/wrapper.log.new" 2>/dev/null && mv -f "$FLIGHT_DIR/wrapper.log.new" "$FLIGHT_DIR/wrapper.log" 2>/dev/null
    if [ -f /tmp/carplay_hook.log ]; then
        grep -v '\[INF\]' /tmp/carplay_hook.log 2>/dev/null | tail -n 4000 > "$FLIGHT_DIR/hook.log.new" 2>/dev/null \
            && mv -f "$FLIGHT_DIR/hook.log.new" "$FLIGHT_DIR/hook.log" 2>/dev/null
    fi
    if [ -f /tmp/altscreen_render.log ]; then
        tail -n 400 /tmp/altscreen_render.log > "$FLIGHT_DIR/renderer.log.new" 2>/dev/null \
            && mv -f "$FLIGHT_DIR/renderer.log.new" "$FLIGHT_DIR/renderer.log" 2>/dev/null
    fi
    # 2.0.3: one-page VC image summary (phone frames / IDR wait / renderer / VC owner)
    # 2.0.8: the summary takes two samples 4 s apart itself -> run in the background, and
    # only every 5th sync (~5 min) to spare the flash.
    VC_SAVE_N=$(( ${VC_SAVE_N:-0} + 1 ))
    if [ "$VC_SAVE_N" -ge 5 ]; then
        VC_SAVE_N=0
        [ -r "$H/mibflow_vc_status.sh" ] && ( /bin/sh "$H/mibflow_vc_status.sh" save >/dev/null 2>&1 & )
    fi
    return 0
}

# MIBFlow 2.4.0 (MON_AA=1, started by aa_startup.sh): take the cluster-video slot for
# this Android Auto generation only when the cluster map is wanted and installed.
MON_AA_CLAIMED=
# MIBFlow 2.5.1: is the Android Auto map wanted on the cluster right now? Read every tick, so
# the switch works at once, without reconnecting the phone:
#   - service marker aa_cluster.off (GEM) always wins; the retired aa_map.off (beta6) is ignored;
#   - otherwise the ordinary MMI setting "phone map on the cluster" (LuKa's settings screen
#     writes altscreen=0|1 to /tmp/carplay_settings); no file = wanted.
aa_map_wanted()
{
    [ ! -e "${CP_AA_ROOT:-/mnt/app/root}/aa_cluster.off" ] || return 1
    MON_SET=${CP_SETTINGS_FILE:-/tmp/carplay_settings}
    if [ -r "$MON_SET" ] && grep '^altscreen=0' "$MON_SET" >/dev/null 2>&1; then return 1; fi
    return 0
}

# Safe mode (Android Auto only): a renderer that ends within a few ticks of its start three
# times in a row is not started again for this phone session; the cluster goes back to the
# Audi view (the Java watcher sees that no AA renderer is alive). "Slot busy" is not a failure.
MON_AA_SAFE=
MON_AA_FAILS=0
MON_AA_SPAWN_TICK=
aa_quick_death_check()
{
    [ -n "$MON_AA_SPAWN_TICK" ] || return 0
    cp_renderer_running altscreen_render_aa && return 0
    if [ `expr "${MON_TICKS:-0}" - "$MON_AA_SPAWN_TICK"` -le 5 ]; then
        MON_AA_FAILS=`expr "$MON_AA_FAILS" + 1`
    else
        MON_AA_FAILS=0
    fi
    MON_AA_SPAWN_TICK=
    [ "$MON_AA_FAILS" -ge 3 ] || return 0
    MON_AA_SAFE=1
    echo "[monitor] SAFE MODE: the AA cluster renderer ended right after start 3 times; not started again for this phone session" >> "$WLOG"
    echo "aa_renderer_failed_3x generation=$DIO_PID" > "${CP_SAFE_FILE:-/tmp/mibflow_safe}" 2>/dev/null
    aa_release_cluster
    MON_AA_CLAIMED=
    return 0
}

aa_tick()
{
    [ -z "$MON_AA_SAFE" ] || return 0
    if aa_map_wanted; then
        if [ -z "$MON_AA_CLAIMED" ]; then
            aa_claim_cluster
        else
            aa_assert_owner || :        # heals an owner file dropped by a stale-cleanup race
            aa_quick_death_check
            [ -n "$MON_AA_SAFE" ] || start_renderer altscreen_render_aa restart
        fi
    elif [ -n "$MON_AA_CLAIMED" ]; then
        echo "[monitor] AA cluster map switched off; giving the cluster back" >> "$WLOG"
        aa_release_cluster
        MON_AA_CLAIMED=
        MON_AA_SPAWN_TICK=
    fi
    return 0
}

aa_claim_cluster()
{
    [ -x "$H/altscreen_render_aa" ] || return 0
    [ -r "$H/libaa_cluster_hook.so" ] || return 0
    aa_map_wanted || return 0
    aa_assert_owner || return 0
    MON_AA_CLAIMED=1
    echo "[monitor] AA wants the cluster renderer slot" >> "$WLOG"
    # the CarPlay renderer holds the slot port; AA starts as soon as the kernel frees it
    cp_renderer_running altscreen_render && cp_kill_renderer altscreen_render 1
    start_renderer altscreen_render_aa initial
    return 0
}

# Publish this generation as the one that wants the cluster. Never takes the file from
# another LIVE Android Auto generation (a quick reconnect: the newer gal wins).
aa_assert_owner()
{
    MON_AAO=`cp_aa_owner_raw`
    [ "$MON_AAO" != "$DIO_PID" ] || return 0
    if [ -n "$MON_AAO" ] && cp_pid_alive "$MON_AAO" && [ -n "$MON_AA_CLAIMED" ]; then
        return 1
    fi
    echo "$DIO_PID" > "$CP_AA_ACTIVE_FILE.$DIO_PID" && mv "$CP_AA_ACTIVE_FILE.$DIO_PID" "$CP_AA_ACTIVE_FILE"
}

# Only the generation that still owns the slot may stop the AA renderer (a quick reconnect
# may already have handed it to the next gal).
aa_release_cluster()
{
    [ -n "$MON_AA_CLAIMED" ] || return 0
    MON_AA_CLAIMED=
    if [ "`cp_aa_owner_raw`" = "$DIO_PID" ]; then
        cp_renderer_running altscreen_render_aa && cp_kill_renderer altscreen_render_aa 1
        [ "`cp_aa_owner_raw`" != "$DIO_PID" ] || rm -f "$CP_AA_ACTIVE_FILE"
        echo "[monitor] AA released the cluster renderer slot" >> "$WLOG"
    else
        echo "[monitor] AA generation $DIO_PID no longer owns the slot; renderer left to its owner" >> "$WLOG"
    fi
}

monitor_main()
{
    trap 'exit 0' 1 2 15

    # No settle sleeps: the renderers are separate processes and never gate dio.
    # SI's 10 s budget ends at the phone's control SETUP, which waits on USB/NCM/
    # mDNS, not CPU; the renderers must instead be ready before Java selects the
    # cluster context, so they start at once (GL programs load from the
    # persistent binary cache after the first boot).
    monitor_current || exit 0
    echo "[monitor] generation=$DIO_PID active" >> "$WLOG"

    cp_seed_renderer_pid_files
    if [ -n "${MON_AA:-}" ]; then
        rm -f "${CP_SAFE_FILE:-/tmp/mibflow_safe}" 2>/dev/null     # a new phone session tries again
        aa_claim_cluster
        trap 'aa_release_cluster; exit 0' 1 2 15
    else
        start_renderer altscreen_render initial
    fi
    start_renderer maneuver_render initial

    MON_TICKS=0
    while monitor_current; do
        if [ ! -r /tmp/ncm_session_generation ] && [ -r /tmp/ncm_generation_carplay0 ]; then
            cp /tmp/ncm_generation_carplay0 /tmp/ncm_session_generation 2>/dev/null || :
        fi
        if [ -n "${MON_AA:-}" ]; then
            aa_tick
        else
            start_renderer altscreen_render restart
        fi
        start_renderer maneuver_render restart
        sleep 2
        MON_TICKS=`expr "$MON_TICKS" + 1`
        if [ `expr "$MON_TICKS" % 150` -eq 0 ]; then
            cp_cap_all_logs "$WLOG"
        fi
        if [ `expr "$MON_TICKS" % 30` -eq 1 ]; then
            monitor_flight_sync
        fi
    done

    [ -z "${MON_AA:-}" ] || aa_release_cluster
    if monitor_owns_generation; then
        echo "[monitor] dio_manager pid=$DIO_PID exited; renderers remain persistent" >> "$WLOG"
    else
        echo "[monitor] generation=$DIO_PID superseded" >> "$WLOG"
    fi
}

monitor_main
