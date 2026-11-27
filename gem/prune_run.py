"""MIBFlow 2.2.1: trims run.sh (the GEM dispatcher) to the actions that something really calls.

Callers of an action: a GEM wrapper script (exec .../run.sh <action>), the Java side
(MenuActions.runAction), or run.sh itself (profile_recommended -> menu_style_red).
Everything else (Android Auto, HUD-only, old density/FPS/geometry experiments, the 'moved to the MMI'
and 'legacy GEN2' message tables) was reachable by name only and is removed here.
"""
import re

# called from Java / from inside run.sh (not from a wrapper script)
INTERNAL = {"status", "settings_req_done", "menu_style_red",
            # 2.7.2: called by the Java Quick Menu (MenuActions / DisplayPrefs), not by a GEM wrapper
            "theme_auto_quiet", "theme_day_quiet", "theme_night_quiet", "aa_size_125_quiet", "aa_size_105_quiet",
            "aa_size_150_quiet", "aa_size_180_quiet", "aa_size_220_quiet", "aa_zone_std_quiet", "aa_zone_low_quiet", "aa_zone_lower_quiet", "aa_reconnect", "cp_reconnect",
            # 1.0 beta3: Quick Menu small view (live) and more map standard/+33 % (CarPlay restarts after the menu)
            "smallview_map", "smallview_center", "smallview_left", "smallview_right",
            "map_100_quiet", "map_133_quiet"}

# arms whose body switches on $ACT internally: replaced by hand-written bodies
HOLD_ARM = '''    hold_fast|hold_slow)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        case "$ACT" in
            hold_fast) rm -f /mnt/app/root/mibflow_menu_hold_slow.on /mnt/app/root/mibflow_hold_native.on || exit 1
                echo "DONE. Quick Menu opens after holding the roller 0.35 s." ;;
            hold_slow) rm -f /mnt/app/root/mibflow_hold_native.on || exit 1
                : > /mnt/app/root/mibflow_menu_hold_slow.on || exit 1
                echo "DONE. Quick Menu opens after holding the roller 0.5 s." ;;
        esac
        sync
        echo "Takes effect at once while CarPlay runs."
        ;;
'''
STYLE_ARM = '''    menu_style_red)
        HK=/mnt/app/root/hooks
        mount -uw /mnt/app 2>/dev/null
        [ -f "$HK/maneuver_render.red" ] || { echo "FAILED: $HK/maneuver_render.red missing - install MIBFlow again"; exit 1; }
        cp -p "$HK/maneuver_render.red" "$HK/maneuver_render.mf-new.$$" && chmod 755 "$HK/maneuver_render.mf-new.$$" &&
            mv -f "$HK/maneuver_render.mf-new.$$" "$HK/maneuver_render" ||
            { rm -f "$HK/maneuver_render.mf-new.$$"; echo "FAILED: cannot switch the Quick Menu program"; exit 1; }
        printf '%s\\n' red > /mnt/app/root/mibflow_menu_style || { echo "FAILED: cannot save the choice"; exit 1; }
        sync
        echo "DONE. Quick Menu / arrows program: RED. Active after a full MMI restart."
        ;;
'''
ACTION_ARM = '''    uninstall|touchpad_dpad_on|touchpad_dpad_off|touchpad_absolute)
        run_action "$ACT"
        ;;
'''
STATUS_ARM = r'''    status)
        echo "Wersja / version: @VERSION@ (@LUKA@)"
        if [ -r /mnt/app/root/hooks/mibflow_variant.txt ]; then
            echo "Installed variant: $(cat /mnt/app/root/hooks/mibflow_variant.txt)"
        else
            echo "Installed variant: UNKNOWN (marker missing)"
        fi
        LANG=PL; [ -e /mnt/app/root/mibflow_lang.en ] && LANG=EN
        BADGES='? (no CarPlay session yet)'
        grep -q '^alt_url=0' /tmp/carplay_settings 2>/dev/null && BADGES='HIDDEN while arrows (Ukryte)'
        grep -q '^alt_url=1' /tmp/carplay_settings 2>/dev/null && BADGES='SHOWN always (Widoczne)'
        BADGEV=; [ -r /mnt/app/root/mibr-carplay111-nav.surface ] && read BADGEV < /mnt/app/root/mibr-carplay111-nav.surface
        SMALLC='centred card (LuKa)'; [ -e /mnt/app/root/mibflow_small_cards.off ] && SMALLC='map only'
        ETA=OFF; [ "${BADGEV:-}" = eta ] && ETA=ON
        TOUCH=ON; if [ -e /mnt/app/carplay_touchpad_absolute.on ]; then TOUCH='TOUCH EXPERIMENT'; elif [ -e /mnt/app/carplay_touchpad_dpad.off ]; then TOUCH=OFF; fi
        SIRI=ON; [ -e /mnt/app/root/mibflow_siri_short.off ] && SIRI=OFF
        AAAS=ON; [ -e /mnt/app/root/mibflow_aa_assist_short.off ] && AAAS=OFF
        AACK=OFF; [ -e /mnt/app/root/mibflow_aa_console_keys.on ] && AACK=ON
        ADPT=OFF; [ -e /mnt/app/root/mibflow_adapter_compat.on ] && ADPT=ON
        WIN=OFF; [ -r /mnt/app/root/mibflow_window_pct ] && WIN="$(cat /mnt/app/root/mibflow_window_pct 2>/dev/null)%"
        DENSITY='Stock / factory'
        for v in 202 210 220 230 240 250 260 280; do [ -e "/mnt/app/root/carplay_density_${v}.on" ] && DENSITY="$v profile"; done
        VERBOSE=OFF; { [ -e /tmp/carplay_verbose ] || [ -e /mnt/app/carplay_verbose ]; } && VERBOSE=ON
        if [ -e /mnt/app/root/mibflow_hold_native.on ]; then HOLD='stock (long press = Phone <-> Audi map)'
        elif [ -e /mnt/app/root/mibflow_menu_hold_slow.on ]; then HOLD='red Quick Menu after 0.5 s'
        else HOLD='red Quick Menu after 0.35 s'; fi
        SPS='like stock (default)'; [ -e /mnt/app/root/mibflow_sport_shift.off ] && SPS='like LuKa'
        echo "Language: $LANG"
        echo "Map on VC / guidance VC+HUD / UpMix / Spatial: MMI > CarPlay settings"
        [ -r /tmp/carplay_settings ] && sed 's/^/  MMI: /' /tmp/carplay_settings
        echo "Roller long press: $HOLD"
        echo "CarPlay map cards (MMI alt_url): $BADGES"
        echo "Small VC views (Sport/Classic): $SMALLC"
        echo "Sport view map: $SPS"
        echo "ETA on CarPlay VC map: $ETA (default OFF)"
        echo "Touchpad gestures: $TOUCH / Short Voice -> Siri: $SIRI / Short Voice -> Google Assistant (AA): $AAAS / AA console keys (NAV/MEDIA/TEL): $AACK"
        echo "Wireless adapter compatibility mode (no vehicle data / Maps profile in Identify): $ADPT"
        echo "Map in the cluster window (Classic / Sport): $WIN"
        echo "Main MMI CarPlay density: $DENSITY"
        if [ -e /mnt/app/carplay_aa.disabled ]; then echo "Android Auto MIBFlow: OFF (stock AA)"; else echo "Android Auto MIBFlow: ON"; fi
        TH=AUTO; [ -r /mnt/app/root/mibflow_theme ] && TH=$(cat /mnt/app/root/mibflow_theme 2>/dev/null)
        echo "Theme (CarPlay + Android Auto): $TH (AUTO = MMI day/night; manual: GEM or Quick Menu)"
        if [ -e /mnt/app/root/mibflow_map_audi.on ]; then echo "Cluster map (Quick Menu MAPA VC, remembered): AUDI"; else echo "Cluster map (Quick Menu MAPA VC, remembered): PHONE"; fi
        /bin/sh /mnt/app/eso/hmi/engdefs/scripts/carplay/mibflow_pf_status.sh 2>/dev/null || echo "Firewall TCP 6031: status helper missing"
        if [ -e /mnt/app/root/aa_cluster.daynight ]; then echo "AA cluster map: follows the theme"; else echo "AA cluster map: always dark (safety switch)"; fi
        if [ -x /mnt/app/root/hooks/mibflow_audio_control.sh ]; then
            /bin/sh /mnt/app/root/hooks/mibflow_audio_control.sh status
        else
            echo "LuKa audio: helper unavailable (package incomplete)"
        fi
        echo "Verbose diagnostics: $VERBOSE"
        # 1.0.2: the last install / update result (install_log.py), also when the GEM screen showed no DONE
        if [ -r /mnt/app/root/mibflow_logs/last_install.txt ]; then
            echo "Last install/update: $(cat /mnt/app/root/mibflow_logs/last_install.txt 2>/dev/null)"
        else
            echo "Last install/update: no record (before 1.0.2)"
        fi
        ;;
'''
LOGS_ARM = '''    logs)
        C=$(writable_card) || {
            # 1.0.2 (Jarox): say what was found instead of one line for every case
            echo "FAILED: no SD card or USB stick that takes writes."
            MF_SEEN=
            for c in $CARDS; do
                [ -d "$c" ] || continue
                MF_SEEN=1
                echo "  $c: found, but a test file cannot be written (also after remount)"
                df "$c" 2>&1
            done
            [ -n "$MF_SEEN" ] || echo "  No card found (SD1 = /fs/sda0) - is it pushed in fully?"
            echo "Check: card in SD1, FAT32 (not exFAT/NTFS), the LOCK switch on its side not on LOCK, card not full."
            echo "Or use another card / USB stick. The logs stay in the unit until a restart:"
            echo "do not restart, change the card and run this again."
            exit 1
        }
        CP_CARD=$C
        export CP_CARD
        run_action logging
        ;;
'''
POST = [
    ("# Only these actions need the SD card, and they find it themselves:\n#   install      - the release (libcarplay_hook_noaudio.so ...) in <card>/mod/carplay/\n#                  or <card>/carplay/, i.e. a staged install_MoreIncredibleBash\n#   logs, lsd    - any writable card/USB stick for the output folder\n#   safearea     - <card>/carplay_safearea.conf (wide VC map) and/or\n#                  <card>/carplay_safearea_small.conf (classic small map), x=/y=/w=/h=\n#                  like the altscreen_safearea mod's safearea.conf\n",
     "# Only these actions need the SD card, and they find it themselves:\n#   install      - the release (libcarplay_hook_noaudio.so ...) in <card>/mod/carplay/\n#                  or <card>/carplay/, i.e. a staged install_MoreIncredibleBash\n#   logs         - any writable card/USB stick for the output folder\n#\n# 2.2.1: only actions that a GEM wrapper or the Java side calls are kept (gem/prune_run.py).\n"),
    ("ETA OFF / touchpad ON / HUD-only OFF.", "ETA OFF / touchpad ON."),
]

AA_ARM = '''    aa_on|aa_off|aa_status|aa_map_on|aa_map_off|aa_menu_on|aa_menu_off)
        case "$ACT" in
            aa_on)
                mount -uw /mnt/app 2>/dev/null
                mkdir -p /mnt/app/root || exit 1
                rm -f /mnt/app/root/mibflow_aa.off /mnt/app/root/mibflow_aa.on || exit 1
                rm -f /mnt/app/carplay_aa.disabled || exit 1
                sync
                echo "DONE. Android Auto MIBFlow: ON. Full MMI restart needed, then reconnect the phone." ;;
            aa_off)
                mount -uw /mnt/app 2>/dev/null
                mkdir -p /mnt/app/root || exit 1
                rm -f /mnt/app/root/mibflow_aa.on || exit 1
                : > /mnt/app/root/mibflow_aa.off || exit 1
                : > /mnt/app/carplay_aa.disabled || exit 1
                sync
                echo "DONE. Android Auto MIBFlow: OFF (stock Android Auto). Full MMI restart needed." ;;
            aa_map_on|aa_map_off)
                mount -uw /mnt/app 2>/dev/null
                mkdir -p /mnt/app/root || exit 1
                case "$ACT" in
                    aa_map_on)    rm -f /mnt/app/root/aa_map.off || exit 1; M="AA cluster map: ON" ;;
                    aa_map_off)   : > /mnt/app/root/aa_map.off || exit 1; M="AA cluster map: OFF (arrows and cover art keep working)" ;;
                esac
                sync
                echo "DONE. $M."
                mf_reconnect aa || exit 1 ;;
            aa_menu_on|aa_menu_off)
                mount -uw /mnt/app 2>/dev/null
                mkdir -p /mnt/app/root || exit 1
                case "$ACT" in
                    aa_menu_on)  rm -f /mnt/app/root/mibflow_aa_quickmenu.off || exit 1; M="Android Auto Quick Menu: ON (long press of the left roller)" ;;
                    aa_menu_off) : > /mnt/app/root/mibflow_aa_quickmenu.off || exit 1; M="Android Auto Quick Menu: OFF" ;;
                esac
                sync
                echo "DONE. $M. Applies at the next menu opening." ;;
            aa_status)
                if [ -e /mnt/app/root/mibflow_aa_quickmenu.off ]; then echo "AA Quick Menu: OFF"; else echo "AA Quick Menu: ON (untested in car)"; fi
                if [ -e /mnt/app/carplay_aa.disabled ]; then echo "Android Auto MIBFlow: OFF (stock AA)"; else echo "Android Auto MIBFlow: ON"; fi
                if [ -e /mnt/app/root/aa_cluster.off ]; then echo "Cluster map: OFF"; else echo "Cluster map: ON"; fi
                [ -x /mnt/app/root/hooks/libaa_cluster_hook.so ] && echo "AA hook: installed" || echo "AA hook: missing"
                if grep -q aa_startup.sh /mnt/system/etc/eso/production/smartphone_integrator.json 2>/dev/null; then echo "SI gal child: MIBFlow wrapper (ends in stock gal)"; else echo "SI gal child: stock"; fi
                if [ -r /tmp/mibflow_safe ]; then echo "SAFE MODE: AA cluster map stopped for this phone session (`cat /tmp/mibflow_safe`)"; else echo "Safe mode: not active"; fi
                if [ -r /tmp/carplay_settings ] && grep '^altscreen=0' /tmp/carplay_settings >/dev/null 2>&1; then echo "MMI setting: phone map on the cluster OFF"; else echo "MMI setting: phone map on the cluster ON"; fi
                # 2.5.0: live check of the cluster-screen slot (a harmless program asks for the port)
                SLOT=/mnt/app/root/hooks/mibflow_slot
                if [ -x "$SLOT" ]; then
                    SLOT_RC=0
                    "$SLOT" 19899 /bin/true >/dev/null 2>&1 || SLOT_RC=$?
                    SLOT_R=no
                    for SLOT_F in /tmp/carplay_altscreen_render.pid /tmp/aa_altscreen_render.pid; do
                        SLOT_P=
                        [ -r "$SLOT_F" ] && read SLOT_P < "$SLOT_F"
                        [ -n "$SLOT_P" ] && [ -d "/proc/$SLOT_P" ] && SLOT_R=yes
                    done
                    case "$SLOT_RC:$SLOT_R" in
                        75:yes) echo "Screen slot: port BUSY and a cluster renderer runs (owner not confirmed)" ;;
                        0:no)   echo "Screen slot: port FREE, no cluster renderer running" ;;
                        0:yes)  echo "Screen slot: port FREE although a cluster renderer runs - PROBLEM, please report" ;;
                        75:no)  echo "Screen slot: port BUSY, but no registered renderer (leftover process?)" ;;
                        *)      echo "Screen slot: test could not run (rc=$SLOT_RC)" ;;
                    esac
                else
                    echo "Screen slot: mibflow_slot missing - no phone map on the cluster"
                fi
                [ -r /tmp/carplay_java.log ] && grep ' AA' /tmp/carplay_java.log | tail -8
                : ;;
        esac
        ;;
'''

USAGE = '''    *)
        echo "usage: run.sh <action> (actions are called by the GEM menu; see mibflow-menu-pl.txt)"
        exit 2
        ;;
'''


def wrapper_actions(menu_dir):
    """Actions called by the generated GEM wrappers (exec ... run.sh <action>)."""
    out = set()
    for p in menu_dir.glob("*.sh"):
        if p.name == "run.sh":
            continue
        for m in re.finditer(r'run\.sh"?\s+([A-Za-z0-9_]+)', p.read_text()):
            out.add(m.group(1))
    return out


def prune(text, keep, version, luka):
    """Return (new run.sh text, list of removed action names)."""
    keep = set(keep) | INTERNAL
    head, sep, rest = text.partition('case $ACT in\n    status)')
    assert sep, "second case not found"
    # head ends with the legacy first case + the echo line; cut the first case away
    h = head.index('case "$ACT" in\n')
    h_end = head.index('esac\n', h) + len('esac\n')
    legacy = head[h:h_end]
    assert 'legacy GEN2' in legacy
    head = head[:h] + head[h_end:]
    body = '    status)' + rest
    end = body.rindex('\nesac')
    tail = body[end + 1:]
    body = body[:end + 1]
    lines = body.split('\n')
    arms, cur, hdr = [], None, re.compile(r'^    ([A-Za-z0-9_|*-]+)\)\s*$')
    for ln in lines:
        m = hdr.match(ln)
        if m:
            cur = [m.group(1), [ln]]
            arms.append(cur)
        elif cur is not None:
            cur[1].append(ln)
    names = set()
    out_arms, removed = [], []
    for pat, bl in arms:
        pats = pat.split('|')
        names.update(pats)
        text_arm = '\n'.join(bl).rstrip('\n') + '\n'
        if pat == 'status':
            out_arms.append(STATUS_ARM.replace('@VERSION@', version).replace('@LUKA@', luka))
        elif pat == '*':
            out_arms.append(AA_ARM)
            out_arms.append(USAGE)
        elif pat == 'menu_style_red|menu_style_classic':
            out_arms.append(STYLE_ARM)
        elif pat.startswith('viewfix_on|'):
            out_arms.append(HOLD_ARM)
        elif pat == 'logs|lsd':
            out_arms.append(LOGS_ARM)
        elif pat.startswith('uninstall|altscreen_on'):
            out_arms.append(ACTION_ARM)
        elif any(p in keep for p in pats):
            kept = [p for p in pats if p in keep]
            assert kept == pats, ("partly used arm needs a hand-written replacement", pat, kept)
            out_arms.append(text_arm)
        else:
            removed.extend(pats)
    new = head + 'case $ACT in\n' + ''.join(out_arms) + tail
    for old, rep in POST:
        assert new.count(old) == 1, ("run.sh text to adjust not found", old[:60])
        new = new.replace(old, rep)
    # helper functions that nothing calls any more (repeat: removing one can orphan another)
    changed = True
    while changed:
        changed = False
        for fn in re.findall(r'^([a-z_]+)\(\) \{', new, re.M):
            if len(re.findall(r'\b%s\b' % fn, new)) == 1:
                m = re.search(r'^%s\(\) \{.*?^\}\n\n?' % fn, new, re.M | re.S)
                if re.match(r'^%s\(\) \{.*\}$' % fn, new[new.index(fn + '() {'):].split('\n')[0]):
                    m = re.search(r'^%s\(\) \{.*\}\n\n?' % fn, new, re.M)
                new = new[:m.start()] + new[m.end():]
                changed = True
                break
    return new, sorted(removed)
