# MIBFlow 2.7.0-2.7.2 GEM (exec'd after asm_220_gem.py).
# Testowe screen - independent TEST options (CarPlay): A more map (frame), (B physical size - removed in 1.0 beta3),
#   D map zones (beta5: second maneuver, 140 % and card extras removed); A/B/D restart the CarPlay session by themselves (2.7.2).
# 2.7.2: theme auto/day/night (shared CarPlay + AA; auto = stock MMI day/night), Android Auto element size,
#   map layout (insets), reconnect, and the "AA cluster map always dark" safety switch.
# Every action ends with the status, so one screen photo shows what is on.
WR = [("mibflow_test_status.sh", "test_status"), ("mibflow_test_reset.sh", "test_reset"),
      ("mibflow_test_frame_100.sh", "test_frame_100"), ("mibflow_test_frame_125.sh", "test_frame_125"),
      ("mibflow_test_frame_133.sh", "test_frame_133"),
      ("mibflow_test_frame_115.sh", "test_frame_115"),
      ("mibflow_test_zone_std.sh", "test_zone_std"), ("mibflow_test_zone_low.sh", "test_zone_low"), ("mibflow_test_zone_lower.sh", "test_zone_lower"),
      ("mibflow_test_zone_sd.sh", "test_zone_sd"), ("mibflow_cp_reconnect.sh", "cp_reconnect"),
      ("mibflow_theme_auto.sh", "theme_auto"), ("mibflow_theme_day.sh", "theme_day"),
      ("mibflow_theme_night.sh", "theme_night"),
      ("mibflow_aa_size_125.sh", "aa_size_125"), ("mibflow_aa_size_105.sh", "aa_size_105"),
      ("mibflow_aa_size_150.sh", "aa_size_150"),
      ("mibflow_aa_size_180.sh", "aa_size_180"), ("mibflow_aa_size_220.sh", "aa_size_220"), ("mibflow_aa_zone_std.sh", "aa_zone_std"),
      ("mibflow_aa_zone_low.sh", "aa_zone_low"), ("mibflow_aa_zone_lower.sh", "aa_zone_lower"), ("mibflow_aa_reconnect.sh", "aa_reconnect")]
for _n, _c in WR:
    (W / G / _n).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + _c + '\n')
    os.chmod(W / G / _n, 0o755)

edit(G + "/run.sh", "    sportshift_on|sportshift_off)",
     """    test_status|test_reset|test_frame_100|test_frame_125|test_frame_133|test_frame_115|test_zone_std|test_zone_low|test_zone_lower|test_zone_sd)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        R=/mnt/app/root
        case "$ACT" in
            test_reset) rm -f $R/mibflow_phys_pct $R/mibflow_frame_pct \
                    $R/mibflow_safe_low.on $R/mibflow_safe_lower.on $R/mibflow_safe_wide $R/mibflow_safe_classic $R/mibflow_safe_sport || exit 1
                echo "DONE. All TEST options OFF (normal MIBFlow)." ;;
            test_frame_100) rm -f $R/mibflow_frame_pct || exit 1; echo "DONE. TEST more map: OFF (normal 1440x542)." ;;
            test_frame_115|test_frame_125|test_frame_133)
                PCT=${ACT#test_frame_}; printf '%s\\n' "$PCT" > $R/mibflow_frame_pct || { echo "FAILED: cannot save"; exit 1; }
                echo "DONE. TEST more map: frame +$((PCT-100))% (phone draws a bigger canvas, scaled into the window)."
                ;;
            test_zone_std) rm -f $R/mibflow_safe_low.on $R/mibflow_safe_lower.on $R/mibflow_safe_wide $R/mibflow_safe_classic $R/mibflow_safe_sport || exit 1
                echo "DONE. TEST map zones: standard (LuKa)." ;;
            test_zone_low) rm -f $R/mibflow_safe_lower.on $R/mibflow_safe_wide $R/mibflow_safe_classic $R/mibflow_safe_sport || exit 1
                : > $R/mibflow_safe_low.on || { echo "FAILED: cannot save"; exit 1; }
                echo "DONE. TEST map zones: lower, 48 px (car marker a bit lower)." ;;
            test_zone_lower) rm -f $R/mibflow_safe_low.on $R/mibflow_safe_wide $R/mibflow_safe_classic $R/mibflow_safe_sport || exit 1
                : > $R/mibflow_safe_lower.on || { echo "FAILED: cannot save"; exit 1; }
                echo "DONE. TEST map zones: lower, 32 px." ;;
            test_zone_sd)
                ZN=0
                for c in $CARDS; do
                    for z in wide classic sport; do
                        if [ -r "$c/mibflow_safe_$z.txt" ]; then
                            cp "$c/mibflow_safe_$z.txt" "$R/mibflow_safe_$z" || { echo "FAILED: copy $z"; exit 1; }
                            echo "  $z: $(cat "$c/mibflow_safe_$z.txt")"; ZN=$((ZN+1))
                        fi
                    done
                    [ "$ZN" -gt 0 ] && break
                done
                if [ "$ZN" -eq 0 ]; then
                    echo "FAILED: no mibflow_safe_wide.txt / _classic.txt / _sport.txt (x y w h) in the card root"; exit 1
                fi
                echo "DONE. TEST map zones from SD: $ZN file(s). Wrong values are ignored by the hook (see log)." ;;
        esac
        sync
        TF=100; [ -r $R/mibflow_frame_pct ] && TF=$(cat $R/mibflow_frame_pct 2>/dev/null)
        TZ=standard; [ -e $R/mibflow_safe_low.on ] && TZ=lower48; [ -e $R/mibflow_safe_lower.on ] && TZ=lower32
        { [ -e $R/mibflow_safe_wide ] || [ -e $R/mibflow_safe_classic ] || [ -e $R/mibflow_safe_sport ]; } && TZ=SD-files
        echo "NOW: more map frame ${TF}% | map zones ${TZ}"
        case "$ACT" in test_frame_*|test_zone_*|test_reset)
            mf_reconnect cp || exit 1
            echo "If CarPlay does not come up: GEM > Testowe > TESTY: wylacz wszystkie, then replug the iPhone." ;;
        esac
        echo "Test ONE option at a time, then GEM > Serwis > Zapisz komplet logow na SD."
        ;;
    sportshift_on|sportshift_off)""")
edit(G + "/run.sh", "can_write() {", r"""# 2.7.2: restart the phone session of one type (cp = CarPlay dio_manager, aa = Android Auto gal).
# smartphone_integrator restarts its child and resets the USB port; the phone reconnects by itself.
# $2 (optional, from the Quick Menu): the owner pid the request was made for - a newer session is left alone.
# Return: 0 stopped / nothing to do, 1 the stop FAILED (signal refused or the process still runs after 6 s),
#         2 identity unknown (pidin gave no answer) - nothing signalled.
# Identity as carplay_processes.sh: /proc says alive/gone, pidin names it; no answer = unknown, never signalled.
mf_identity() {
    case "$1" in ''|*[!0-9]*|0|1) return 1 ;; esac
    [ -d "/proc/$1" ] || return 1
    MF_ID=`pidin -p "$1" arg 2>/dev/null` || return 2
    [ -n "$MF_ID" ] || return 2
    echo "$MF_ID" | grep -q "$2" && return 0
    return 1
}
mf_reconnect() {
    case "$1" in
        aa) OWN=/tmp/aa_supervisor.owner; PAT=gal; NAME="Android Auto" ;;
        *)  OWN=/tmp/carplay_supervisor.owner; PAT=dio_manager; NAME=CarPlay ;;
    esac
    P=$(cat "$OWN" 2>/dev/null)
    case "$P" in ''|*[!0-9]*) echo "$NAME: no phone session now - applies at the next connection."; return 0 ;; esac
    if [ -n "${2:-}" ] && [ "${2:-}" != "$P" ]; then
        echo "$NAME: the session changed since the request (${2:-} -> $P) - nothing restarted."; return 0
    fi
    mf_identity "$P" "$PAT"; MF_RC=$?
    if [ "$MF_RC" = 1 ]; then echo "$NAME: no phone session now - applies at the next connection."; return 0; fi
    if [ "$MF_RC" = 2 ]; then
        echo "UNKNOWN: cannot identify process $P (pidin gave no answer) - nothing restarted; replug the phone."; return 2
    fi
    if ! kill -TERM "$P" 2>/dev/null; then
        echo "FAILED: $NAME process $P could not be stopped - unplug the phone, wait 5 s, plug it in."; return 1
    fi
    W=0
    while [ "$W" -lt 6 ]; do
        mf_identity "$P" "$PAT"; [ $? = 1 ] && break
        sleep 1; W=$((W+1))
    done
    mf_identity "$P" "$PAT"; MF_RC=$?
    if [ "$MF_RC" = 1 ]; then
        echo "$NAME stopped (process $P) - the MMI restarts it; the phone reconnects (CarPlay in seconds, Android Auto can take up to ~40 s)."
        echo "If it is not back after 60 s: unplug the phone, wait 5 s, plug it in."
        return 0
    fi
    echo "FAILED: $NAME process $P still running 6 s after the stop request - unplug the phone, wait 5 s, plug it in."
    return 1
}

# 2.7.2: theme record for the Android Auto hook (/tmp/aa_cluster_theme, fixed 6 bytes, same as Java
# AaClusterTheme) written BEFORE a restart, so the new session reads the new theme even if Java's
# 2 s watcher has not run yet.  auto = the MMI design Java last saw (/tmp/mibflow_mmi_daynight);
# while Java has seen none yet: night = the hook's own default (dark).
mf_theme_record() {
    # rewritten in place without truncation (1<>), like Java's RandomAccessFile: a reader never sees it empty
    case "$1" in
        day) MF_T='day  ' ;;
        night) MF_T='night' ;;
        *) if [ "$(cat /tmp/mibflow_mmi_daynight 2>/dev/null)" = day ]; then MF_T='day  '; else MF_T='night'; fi ;;
    esac
    printf '%s\n' "$MF_T" 1<> /tmp/aa_cluster_theme
}

can_write() {""")

edit(G + "/run.sh", "    sportshift_on|sportshift_off)",
     r"""    theme_auto|theme_day|theme_night|aa_size_125|aa_size_105|aa_size_150|aa_size_180|aa_size_220|aa_zone_std|aa_zone_low|aa_zone_lower|aa_reconnect|cp_reconnect|aa_size_125_quiet|aa_size_105_quiet|aa_size_150_quiet|aa_size_180_quiet|aa_size_220_quiet|aa_zone_std_quiet|aa_zone_low_quiet|aa_zone_lower_quiet|theme_auto_quiet|theme_day_quiet|theme_night_quiet)
        mount -uw /mnt/app 2>/dev/null
        R=/mnt/app/root
        QUIET=0
        case "$ACT" in *_quiet) QUIET=1; ACT=${ACT%_quiet} ;; esac
        RC=none
        case "$ACT" in
            theme_auto) rm -f $R/mibflow_theme || exit 1; mf_theme_record auto; echo "DONE. Theme: AUTO (MMI day/night, as stock)."; RC=aa ;;
            theme_day) printf 'day\n' > $R/mibflow_theme || { echo "FAILED: cannot save"; exit 1; }; mf_theme_record day; echo "DONE. Theme: always DAY."; RC=aa ;;
            theme_night) printf 'night\n' > $R/mibflow_theme || { echo "FAILED: cannot save"; exit 1; }; mf_theme_record night; echo "DONE. Theme: always NIGHT."; RC=aa ;;
            aa_size_125) rm -f $R/aa_cluster.dpi || exit 1; echo "DONE. AA element size: standard (125 dpi)."; RC=aa ;;
            aa_size_105|aa_size_150|aa_size_180|aa_size_220)
                D=${ACT#aa_size_}; printf '%s\n' "$D" > $R/aa_cluster.dpi || { echo "FAILED: cannot save"; exit 1; }
                # 1.0.2-beta9: 150/180 dpi = larger = the phone draws the map closer (sharp: the phone
                # renders at the panel resolution, no picture scaling)
                if [ "$D" -gt 125 ]; then echo "DONE. AA element size: larger (${D} dpi) - map closer."
                else echo "DONE. AA element size: smaller (${D} dpi) - more map."; fi; RC=aa ;;
            aa_zone_std) rm -f $R/mibflow_aa_zone_low.on $R/mibflow_aa_zone_lower.on $R/aa_cluster.insets || exit 1; echo "DONE. AA map layout: standard."; RC=aa ;;
            aa_zone_low)
                # insets top bottom left right for full, classic, sport = the hook's preset (kamgurgul 1.5 values: bottom 176) moved 48 px down
                printf '145 128 350 370\n145 128 510 510\n126 128 484 394\n' > $R/aa_cluster.insets || { echo "FAILED: cannot save"; exit 1; }
                rm -f $R/mibflow_aa_zone_lower.on; : > $R/mibflow_aa_zone_low.on || exit 1
                echo "DONE. AA map layout: lower, 48 px."; RC=aa ;;
            aa_zone_lower)
                # preset moved 32 px down (beta5: 80 px did not work in the car)
                printf '129 144 350 370\n129 144 510 510\n110 144 484 394\n' > $R/aa_cluster.insets || { echo "FAILED: cannot save"; exit 1; }
                : > $R/mibflow_aa_zone_lower.on; : > $R/mibflow_aa_zone_low.on || exit 1
                echo "DONE. AA map layout: lower, 32 px."; RC=aa ;;
            aa_reconnect) mf_reconnect aa "${2:-}"; exit $? ;;
            cp_reconnect) mf_reconnect cp "${2:-}"; exit $? ;;
        esac
        sync
        TH=AUTO; [ -r $R/mibflow_theme ] && TH=$(cat $R/mibflow_theme 2>/dev/null)
        DK=no; [ -e $R/aa_cluster.daynight ] || DK=yes
        DP=125; [ -r $R/aa_cluster.dpi ] && DP=$(cat $R/aa_cluster.dpi 2>/dev/null)
        ZN=standard; [ -e $R/mibflow_aa_zone_low.on ] && ZN=lower48; [ -e $R/mibflow_aa_zone_lower.on ] && ZN=lower32
        echo "NOW: theme ${TH} | AA map always dark: ${DK} | AA element size ${DP} dpi | AA map layout ${ZN}"
        echo "CarPlay: the theme applies at once. Android Auto: the cluster map takes it at connect."
        if [ "$QUIET" = 0 ] && [ "$RC" = aa ]; then mf_reconnect aa || exit 1; fi
        ;;
    sportshift_on|sportshift_off)""")

edit(G + "/run.sh", "        echo 'Day/night remains automatic from Audi.'", "        echo 'Theme back to AUTO (MMI day/night).'")
edit(G + "/run.sh", "/mnt/app/root/mibflow_hold_native.on /mnt/app/root/mibflow_quickmenu.off\n        printf",
     "/mnt/app/root/mibflow_hold_native.on /mnt/app/root/mibflow_quickmenu.off \\\n              /mnt/app/root/mibflow_frame_pct \\\n              /mnt/app/root/mibflow_safe_low.on /mnt/app/root/mibflow_safe_lower.on /mnt/app/root/mibflow_safe_wide /mnt/app/root/mibflow_safe_classic /mnt/app/root/mibflow_safe_sport \\\n              /mnt/app/root/mibflow_theme /mnt/app/root/aa_cluster.dpi /mnt/app/root/aa_cluster.insets /mnt/app/root/mibflow_aa_zone_low.on /mnt/app/root/mibflow_aa_zone_lower.on /mnt/app/root/aa_cluster.turncard /mnt/app/root/aa_main_density_mm\n        printf")

# 2.7.2: these arms must really be there (edit() silently skips a missing run.sh anchor for old chains)
_run = (W / G / "run.sh").read_text()
assert "Theme back to AUTO" in _run and "test_status|test_reset|" in _run and "theme_auto|theme_day|theme_night|" in _run and "mf_reconnect() {" in _run, \
    "asm_270_gem: a run.sh edit did not apply"
assert "test_zone_lower)" in _run and "aa_zone_lower)" in _run and "test_frame_140" not in _run and "second_maneuver" not in _run, "asm_270_gem: beta3 arms missing"
