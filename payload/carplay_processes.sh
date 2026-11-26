#!/bin/sh
# Small renderer-process helpers for QNX 6.5 /bin/sh.
# Sourced only by carplay_monitor.sh.

# smartphone_integrator does not guarantee a useful PATH for its child. Keep the
# inherited order and append only stock MU1316 command locations.
CP_QNX_PATH=/proc/boot:/bin:/usr/bin:/usr/sbin:/sbin:/mnt/app/armle/bin:/mnt/app/armle/sbin:/mnt/app/armle/usr/bin:/mnt/app/armle/usr/sbin
PATH=${PATH:+$PATH:}$CP_QNX_PATH
export PATH
unset CP_QNX_PATH

CP_MANEUVER_PID_FILE=${CP_MANEUVER_PID_FILE:-/tmp/carplay_maneuver_render.pid}
CP_ALTSCREEN_PID_FILE=${CP_ALTSCREEN_PID_FILE:-/tmp/carplay_altscreen_render.pid}
# MIBFlow 2.4.0: Android Auto cluster-video renderer (aa_port, separate binary).
CP_ALTSCREEN_AA_PID_FILE=${CP_ALTSCREEN_AA_PID_FILE:-/tmp/aa_altscreen_render.pid}
CP_AA_ACTIVE_FILE=${CP_AA_ACTIVE_FILE:-/tmp/aa_altscreen.active}
CP_LOG_MAX_BYTES=${CP_LOG_MAX_BYTES:-524288}

cp_renderer_pid_file()
{
    case "$1" in
        maneuver_render)  echo "$CP_MANEUVER_PID_FILE" ;;
        altscreen_render) echo "$CP_ALTSCREEN_PID_FILE" ;;
        altscreen_render_aa) echo "$CP_ALTSCREEN_AA_PID_FILE" ;;
        *) return 1 ;;
    esac
}

# MIBFlow 2.5.0: the cluster-renderer slot. Both cluster renderers are started ONLY through
# mibflow_slot, which takes 127.0.0.1:$CP_SLOT_PORT and then becomes the renderer; the kernel
# frees the port when the renderer (the last holder of that socket) is gone. Exclusivity is
# therefore not decided by files or pidin any more. CP_AA_ACTIVE_FILE (pid of the Android Auto
# gal that wants the cluster) only decides PRIORITY: a wrong answer costs a retry, never a
# second renderer.
CP_SLOT_PORT=${CP_SLOT_PORT:-19899}
CP_SLOT_BIN=${CP_SLOT_BIN:-${H:-/mnt/app/root/hooks}/mibflow_slot}
CP_SLOT_BUSY=75

# Raw owner (even if that gal is already gone) and live-owner test.
cp_aa_owner_raw()
{
    CP_AAO=
    [ -r "$CP_AA_ACTIVE_FILE" ] && read CP_AAO < "$CP_AA_ACTIVE_FILE"
    echo "$CP_AAO"
}

# 0 when an Android Auto generation currently owns the cluster renderer slot
# (its gal is alive). A stale file from a crashed gal does not count.
cp_aa_active()
{
    CP_AAA_PID=`cp_aa_owner_raw`
    cp_pid_alive "$CP_AAA_PID"
}

# An owner file whose gal is gone and whose monitor never released it: stop its renderer
# (best effort; the slot port is what really keeps CarPlay from starting next to it) and drop
# the file. A live AA monitor re-asserts its own file every tick, so removing a file that was
# replaced in between only costs that generation one tick.
cp_aa_clear_stale()
{
    CP_AAS=`cp_aa_owner_raw`
    [ -n "$CP_AAS" ] || return 0
    cp_pid_alive "$CP_AAS" && return 0
    cp_renderer_running altscreen_render_aa && cp_kill_renderer altscreen_render_aa 1
    [ "`cp_aa_owner_raw`" != "$CP_AAS" ] || rm -f "$CP_AA_ACTIVE_FILE"
    return 0
}

cp_pid_alive()
{
    case "$1" in ''|*[!0-9]*|0|1) return 1 ;; esac
    [ -d "/proc/$1" ]
}

# Return 0 for the requested executable, 1 for a dead/different PID and 2 when
# pidin could not answer. Unknown identity is never safe to signal.
cp_renderer_identity()
{
    cp_pid_alive "$2" || return 1
    CP_ID_TEXT=`pidin -p "$2" ar 2>/dev/null` || return 2
    echo "$CP_ID_TEXT" | (
        while read CP_ID_PID CP_ID_EXE CP_ID_REST; do
            [ "$CP_ID_PID" = "$2" ] || continue
            case "$CP_ID_EXE" in
                "$1"|*"/$1") exit 0 ;;
                '') exit 2 ;;
                *) exit 1 ;;
            esac
        done
        exit 2
    )
}

cp_renderer_record_pid()
{
    cp_pid_alive "$2" || return 1
    CP_REC_FILE=`cp_renderer_pid_file "$1"` || return 1
    CP_REC_STAGE=${CP_REC_FILE}.$2
    echo "$2" > "$CP_REC_STAGE" || return 1
    mv "$CP_REC_STAGE" "$CP_REC_FILE"
}

cp_forget_renderer_pid()
{
    CP_FORGET_FILE=`cp_renderer_pid_file "$1"` || return 0
    CP_FORGET_PID=
    [ -r "$CP_FORGET_FILE" ] && read CP_FORGET_PID < "$CP_FORGET_FILE"
    [ "$CP_FORGET_PID" != "$2" ] || rm -f "$CP_FORGET_FILE"
}

# A full pidin scan is allowed only while adopting a process or recovering a
# stale/missing registry entry. The recurring healthy path is one /proc lookup.
cp_find_renderer_pid()
{
    CP_FIND_NAME=$1
    pidin ar 2>/dev/null | (
        while read CP_FIND_PID CP_FIND_EXE CP_FIND_REST; do
            case "$CP_FIND_EXE" in
                "$CP_FIND_NAME"|*"/$CP_FIND_NAME")
                    echo "$CP_FIND_PID"
                    exit 0
                    ;;
            esac
        done
        exit 1
    )
}

cp_renderer_adopt()
{
    CP_ADOPT_NAME=$1
    CP_ADOPT_PID=`cp_find_renderer_pid "$CP_ADOPT_NAME"` || return 1
    cp_renderer_record_pid "$CP_ADOPT_NAME" "$CP_ADOPT_PID"
}

cp_renderer_running()
{
    CP_RUN_NAME=$1
    CP_RUN_FILE=`cp_renderer_pid_file "$CP_RUN_NAME"` || return 1
    CP_RUN_PID=
    if [ -r "$CP_RUN_FILE" ]; then
        read CP_RUN_PID < "$CP_RUN_FILE"
        if cp_pid_alive "$CP_RUN_PID"; then
            return 0
        fi
        cp_forget_renderer_pid "$CP_RUN_NAME" "$CP_RUN_PID"
    fi
    cp_renderer_adopt "$CP_RUN_NAME"
}

cp_seed_renderer_pid_files()
{
    cp_renderer_running altscreen_render >/dev/null 2>&1 || :
    cp_renderer_running maneuver_render >/dev/null 2>&1 || :
}

# altscreen_render owns :19831, so its LISTEN socket is a useful adoption
# health check. maneuver_render is a client of Java's route-scoped :19800; for
# it, exact process identity is the only non-invasive check.
cp_renderer_healthy()
{
    CP_HEALTH_NAME=$1
    CP_HEALTH_FILE=`cp_renderer_pid_file "$CP_HEALTH_NAME"` || return 1
    CP_HEALTH_PID=
    [ -r "$CP_HEALTH_FILE" ] || return 1
    read CP_HEALTH_PID < "$CP_HEALTH_FILE"

    CP_HEALTH_ID=0
    cp_renderer_identity "$CP_HEALTH_NAME" "$CP_HEALTH_PID" || CP_HEALTH_ID=$?
    if [ "$CP_HEALTH_ID" = 1 ]; then
        cp_forget_renderer_pid "$CP_HEALTH_NAME" "$CP_HEALTH_PID"
        return 1
    fi
    [ "$CP_HEALTH_ID" != 2 ] || return 0

    case "$CP_HEALTH_NAME" in
        maneuver_render|altscreen_render_aa) return 0 ;;
        altscreen_render) ;;
        *) return 1 ;;
    esac

    CP_HEALTH_NETSTAT=`netstat -an 2>/dev/null`
    [ -n "$CP_HEALTH_NETSTAT" ] || return 0
    echo "$CP_HEALTH_NETSTAT" | grep -i listen | grep -q '[.:]19831 '
}

# Used only for an adopted altscreen process that is positively known to be
# wedged. Identity is rechecked before TERM and KILL; an unavailable query
# fails open and retains the process.
cp_kill_renderer()
{
    CP_KILL_NAME=$1
    CP_KILL_GRACE=${2:-1}
    CP_KILL_FILE=`cp_renderer_pid_file "$CP_KILL_NAME"` || return 0
    CP_KILL_PID=
    [ -r "$CP_KILL_FILE" ] || return 0
    read CP_KILL_PID < "$CP_KILL_FILE"

    cp_renderer_identity "$CP_KILL_NAME" "$CP_KILL_PID" || return 0
    echo "[monitor] SIGTERM wedged $CP_KILL_NAME pid=$CP_KILL_PID" >> "${WLOG:-/dev/null}"
    kill -15 "$CP_KILL_PID" 2>/dev/null
    sleep "$CP_KILL_GRACE"

    CP_KILL_ID=0
    cp_renderer_identity "$CP_KILL_NAME" "$CP_KILL_PID" || CP_KILL_ID=$?
    if [ "$CP_KILL_ID" = 0 ]; then
        echo "[monitor] SIGKILL wedged $CP_KILL_NAME pid=$CP_KILL_PID" >> "${WLOG:-/dev/null}"
        kill -9 "$CP_KILL_PID" 2>/dev/null
    fi
    [ "$CP_KILL_ID" = 2 ] || cp_forget_renderer_pid "$CP_KILL_NAME" "$CP_KILL_PID"
}

# MIBFlow 2.4.0: stop a renderer and CONFIRM that it is gone.
# cp_renderer_state: 0 = gone (pidin answered, no such process), 1 = running, 2 = unknown
# (pidin could not answer: an unknown state is never treated as "gone").
cp_renderer_state()
{
    CP_ST_NAME=$1
    CP_ST_FILE=`cp_renderer_pid_file "$CP_ST_NAME"` || return 2
    CP_ST_PID=
    [ -r "$CP_ST_FILE" ] && read CP_ST_PID < "$CP_ST_FILE"
    if [ -n "$CP_ST_PID" ] && cp_pid_alive "$CP_ST_PID"; then
        CP_ST_ID=0
        cp_renderer_identity "$CP_ST_NAME" "$CP_ST_PID" || CP_ST_ID=$?
        [ "$CP_ST_ID" != 0 ] || return 1
        [ "$CP_ST_ID" != 2 ] || return 2
    fi
    CP_ST_TEXT=`pidin ar 2>/dev/null` || return 2
    [ -n "$CP_ST_TEXT" ] || return 2
    echo "$CP_ST_TEXT" | (
        while read CP_ST_P CP_ST_E CP_ST_R; do
            case "$CP_ST_E" in
                "$CP_ST_NAME"|*"/$CP_ST_NAME") exit 1 ;;
            esac
        done
        exit 0
    )
}

# 0 only when the renderer is confirmed gone. 1 = still running after TERM+KILL,
# 2 = could not be confirmed. Callers must not start a competing renderer or announce
# a released slot on a non-zero result.
cp_stop_renderer()
{
    CP_STOP_NAME=$1
    CP_STOP_GRACE=${2:-1}
    cp_renderer_running "$CP_STOP_NAME" >/dev/null 2>&1 || :
    cp_kill_renderer "$CP_STOP_NAME" "$CP_STOP_GRACE"
    CP_STOP_N=0
    while :; do
        CP_STOP_S=0
        cp_renderer_state "$CP_STOP_NAME" || CP_STOP_S=$?
        if [ "$CP_STOP_S" = 0 ]; then
            CP_STOP_FILE=`cp_renderer_pid_file "$CP_STOP_NAME"` && rm -f "$CP_STOP_FILE"
            return 0
        fi
        [ "$CP_STOP_N" -lt 3 ] || break
        [ "$CP_STOP_S" != 1 ] || cp_kill_renderer "$CP_STOP_NAME" 1
        sleep 1
        CP_STOP_N=`expr "$CP_STOP_N" + 1`
    done
    echo "[monitor] $CP_STOP_NAME stop NOT confirmed (state=$CP_STOP_S)" >> "${WLOG:-/dev/null}"
    return "$CP_STOP_S"
}

cp_log_size()
{
    set -- `ls -l "$1" 2>/dev/null`
    echo "${5:-0}"
}

cp_cap_log()
{
    CP_CAP_PATH=$1
    [ -f "$CP_CAP_PATH" ] || return 0
    CP_CAP_SIZE=`cp_log_size "$CP_CAP_PATH"`
    case "$CP_CAP_SIZE" in ''|*[!0-9]*) return 0 ;; esac
    [ "$CP_CAP_SIZE" -gt "$CP_LOG_MAX_BYTES" ] || return 0
    cp -f "$CP_CAP_PATH" "$CP_CAP_PATH.1" 2>/dev/null   # MIBFlow: keep the cut part
    : > "$CP_CAP_PATH"
    echo "[monitor] truncated at $CP_CAP_SIZE bytes (previous part in $CP_CAP_PATH.1)" >> "$CP_CAP_PATH"
}

cp_cap_all_logs()
{
    cp_cap_log /tmp/maneuver_render.log
    cp_cap_log /tmp/altscreen_render.log
    cp_cap_log /tmp/altscreen_render_aa.log
    cp_cap_log "${1:-/tmp/carplay_wrapper.log}"
}
