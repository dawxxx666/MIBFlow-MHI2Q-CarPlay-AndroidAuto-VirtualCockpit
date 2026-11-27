# MIBFlow 1.0.1 GEM (exec'd after asm_297): the remembered Quick Menu map choice (MapPreference.java,
# marker mibflow_map_audi.on = AUDI) goes back to the phone map with "Przywroc ustawienia zalecane".
# Uninstall and the install transaction list it in assemble_200.py / payload/install_custom.sh.
edit(G + "/run.sh", "/mnt/app/root/aa_cluster.turncard /mnt/app/root/aa_main_density_mm\n        printf",
     "/mnt/app/root/aa_cluster.turncard /mnt/app/root/aa_main_density_mm \\\n"
     "              /mnt/app/root/mibflow_map_audi.on\n        printf")
assert "/mnt/app/root/mibflow_map_audi.on\n        printf" in (W / G / "run.sh").read_text(), \
    "asm_298_gem: profile_recommended edit did not apply"
# The GEM status page lines (remembered map, firewall 6031) live in gem/prune_run.py (STATUS arm),
# which is generated after these patches - an edit here was silently skipped in beta4.
# 1.0.1 (Dawid 2026-11-18): logs saved from GEM go to the same card folder as the install
# logs, MIBFlow_logs/ (001, 002, ... next to install_*.txt), instead of carplay_logs/.
edit(G + "/actions/logging/custom.sh", "carplay_logs", "MIBFlow_logs", cnt=4)


# 1.0.2-beta1 (idea: tomasz-twardzicki/MHI2-Carplay-Maps 1.5.2-e notes, 2026-11-19): two preset
# "map zones" that change the safe area the iPhone gets (hook: mibflow_safe_<zone> files, mode 2).
# A smaller safe area -> the map app zooms out (more map, more detail); a bigger one -> closer, simpler.
# Narrow zones keep >= 294 px height (CarPlay card layout needs 0.3*h > ~87 px) and >= 300 px width.
for _n, _c in (("mibflow_test_zone_far.sh", "test_zone_far"), ("mibflow_test_zone_near.sh", "test_zone_near")):
    (W / G / _n).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + _c + '\n')
    os.chmod(W / G / _n, 0o755)
edit(G + "/run.sh", "test_zone_lower|test_zone_sd)\n", "test_zone_lower|test_zone_sd|test_zone_far|test_zone_near)\n")
edit(G + "/run.sh", "            test_zone_sd)\n", """            test_zone_far|test_zone_near)
                rm -f $R/mibflow_safe_low.on $R/mibflow_safe_lower.on || exit 1
                SX=476; [ -e $R/mibflow_sport_shift.off ] && SX=0
                if [ "$ACT" = test_zone_far ]; then
                    ZW="420 100 600 280"; ZS="$((SX + 132)) 88 300 294"; ZC="570 88 300 294"
                else
                    ZW="240 60 960 360"; ZS="$((SX + 88)) 60 400 360"; ZC="500 60 440 360"
                fi
                printf '%s\\n' "$ZW" > $R/mibflow_safe_wide && printf '%s\\n' "$ZS" > $R/mibflow_safe_sport \\
                    && printf '%s\\n' "$ZC" > $R/mibflow_safe_classic || { echo "FAILED: cannot save"; exit 1; }
                if [ "$ACT" = test_zone_far ]; then
                    echo "DONE. TEST map on VC: FARTHER (smaller safe area - the map app may zoom out and show more map)."
                else
                    echo "DONE. TEST map on VC: CLOSER (bigger safe area - closer, simpler map; edges may sit under the gauges)."
                fi
                echo "  wide: $ZW | sport: $ZS | classic: $ZC" ;;
            test_zone_sd)
""")
edit(G + "/run.sh", "] && TZ=SD-files\n", """] && TZ=SD-files
        [ "$(cat $R/mibflow_safe_wide 2>/dev/null)" = "420 100 600 280" ] && TZ=farther
        [ "$(cat $R/mibflow_safe_wide 2>/dev/null)" = "240 60 960 360" ] && TZ=closer
""")

# 1.0.2 (in-car 2026-11-19): a theme change no longer reconnects Android Auto - the AA cluster
# map gets "Automatic" and follows the night mode Java sends, at once, like the main screen.
for _t, _msg in (("auto", 'echo "DONE. Theme: AUTO (MMI day/night, as stock)."'),
                 ("day", 'echo "DONE. Theme: always DAY."'), ("night", 'echo "DONE. Theme: always NIGHT."')):
    edit(G + "/run.sh", "mf_theme_record " + _t + "; " + _msg + "; RC=aa ;;",
         "mf_theme_record " + _t + "; " + _msg + "; RC=none ;;")
edit(G + "/run.sh", 'echo "CarPlay: the theme applies at once. Android Auto: the cluster map takes it at connect."',
     'echo "The theme applies at once (CarPlay and Android Auto, also the cluster map)."')

# 1.0.2: the Android Auto Sport window sits left of the centre dial (panel x 108..456), like the
# hook's new built-in preset - the GEM "AA map layout: lower" presets carry their own Sport line.
# 1.0.2 (audit of log 003): same size as the built-in Sport preset (78 146 104 966 = 370 x 316 px),
# only moved down: top+bottom stays 224, left/right stay 104/966 (the old 108/984 was 348 x 286).
edit(G + "/run.sh", "126 128 484 394\\n", "126 98 104 966\\n")
edit(G + "/run.sh", "110 144 484 394\\n", "110 114 104 966\\n")

# 1.0.2-beta4 (Dawid 2026-11-19): short wheel voice-key press -> Google Assistant in Android Auto,
# like "Krotki Voice uruchamia Siri" for CarPlay.  Java: TerminalModeSDSHandler + AndroidAuto2DSIManager
# read /mnt/app/root/mibflow_aa_assist_short.on on every key press (default OFF, applies at once).
(W / G / "mibflow_aa_assist_short.sh").write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" aa_assist_short\n')
os.chmod(W / G / "mibflow_aa_assist_short.sh", 0o755)
edit(G + "/run.sh", "    siri_short)\n", """    aa_assist_short)
        # 1.0.2-beta15: ON by default (Dawid 2026-11-22) - with Android Auto connected a short press of
        # the steering-wheel voice key starts the Google Assistant; this toggle switches it off and on.
        M=/mnt/app/root/mibflow_aa_assist_short.off
        mount -uw /mnt/app 2>/dev/null
        if [ -e "$M" ]; then
            rm -f "$M"; sync
            echo "DONE. Android Auto, short voice-key press: Google Assistant (default, applies at once)."
        else
            : > "$M" || { echo "FAILED: cannot create $M"; exit 1; }
            sync
            echo "DONE. Android Auto, short voice-key press: car voice control. Long press: Google Assistant."
        fi
        ;;
    siri_short)
""")
edit(G + "/run.sh", "              /mnt/app/carplay_siri_short.on \\\n",
     "              /mnt/app/carplay_siri_short.on /mnt/app/root/mibflow_aa_assist_short.on \\\n")
# Uninstall removes the marker via the MIBFlow file list in assemble_200.py.

# 1.0.2-beta5 (forum report + audit 2026-11-19): one theme control.  "Przywroc ustawienia zalecane"
# also brings the AA cluster map back to "follows the theme".  The GEM "always dark" switch is gone
# (Dawid: a dark cluster = theme NIGHT in the Quick Menu); every install clears a leftover one.
edit(G + "/run.sh", "              /mnt/app/root/mibflow_map_audi.on\n        printf '%s\n' base",
     "              /mnt/app/root/mibflow_map_audi.on /mnt/app/root/mibflow_aa_daynight.off\n"
     "        : > /mnt/app/root/aa_cluster.daynight || exit 1\n        printf '%s\n' base")

# 1.0.2-beta6 (user photo 2026-11-20): a P5092/MU1329 unit that pads the EEPROM firmware-train
# field with spaces ("MHI2Q_ER_AUG22_P5092     ") failed the firmware gate, although it is the right
# unit ("expected MHI2Q_ER_AUG22_P5092, got MHI2Q_ER_AUG22_P5092").  Spaces at either end are padding;
# the comparison stays exact on what is left.
edit("carplay/mibflow_precheck.sh", '''    printf '%s\\n' "$PC_E2P_ASCII"
}''', '''    # padding: some units fill the rest of the field with spaces instead of 00/FF
    while :; do case $PC_E2P_ASCII in ' '*) PC_E2P_ASCII=${PC_E2P_ASCII# } ;; *' ') PC_E2P_ASCII=${PC_E2P_ASCII% } ;; *) break ;; esac; done
    printf '%s\\n' "$PC_E2P_ASCII"
}''')


# 1.0.2-beta11 TEST (Dawid 2026-11-21): console keys NAV/MEDIA/TEL/RADIO with Android Auto send
# Android Auto key codes (ConsoleKeyCarPlay).  Marker read at the next phone connection.
# 1.0.2-beta15 (car test 2026-11-22: works): ON by default, two GEM entries ON / OFF like CarPlay's;
# RADIO opens the CarPlay / Android Auto home screen, or stays the car's radio (GEM, both phones).
# 1.0.3-beta7 (Dawid 2026-11-27): no separate RADIO option - RADIO follows the console-keys switch
# (default OFF = factory), like NAV / MEDIA / TEL.
for _n in ("aa_console_keys_on", "aa_console_keys_off", "adapter_compat_on", "adapter_compat_off"):
    (W / G / ("mibflow_%s.sh" % _n)).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + _n + '\n')
    os.chmod(W / G / ("mibflow_%s.sh" % _n), 0o755)
edit(G + "/run.sh", "    siri_short)\n", """    adapter_compat_on|adapter_compat_off)
        # 1.0.3-beta6: wireless adapter compatibility mode (hook_framework.c reads the marker on every Identify)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        if [ "$ACT" = adapter_compat_on ]; then
            : > /mnt/app/root/mibflow_adapter_compat.on || { echo "FAILED: cannot save"; exit 1; }
            echo "DONE. Adapter compatibility mode ON: no vehicle data and no Maps profile added to the phone handshake."
            echo "For a full test also set: CarPlay map on the cluster: OFF. Turn arrows stay."
        else
            rm -f /mnt/app/root/mibflow_adapter_compat.on || exit 1
            echo "DONE. Adapter compatibility mode OFF (default)."
        fi
        sync
        echo "Applies from the next phone connection (unplug the phone or adapter and plug it in again)."
        ;;
    aa_console_keys_on|aa_console_keys_off)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        case "$ACT" in
            aa_console_keys_on) rm -f /mnt/app/root/mibflow_aa_console_keys.off
                : > /mnt/app/root/mibflow_aa_console_keys.on || { echo "FAILED: cannot save"; exit 1; }
                echo "DONE. Android Auto: NAV / MEDIA / TEL open the Android Auto screens (RADIO stays the radio)." ;;
            aa_console_keys_off) rm -f /mnt/app/root/mibflow_aa_console_keys.on /mnt/app/root/mibflow_aa_console_keys.off || exit 1
                echo "DONE. Android Auto: console keys work as standard (default)." ;;
        esac
        sync
        echo "Applies at the next key press (Android Auto: from the next connection)."
        ;;
    siri_short)
""")
# Siri on a short press: ON by default too (off marker, Java Features.siriShortPress)
edit(G + "/run.sh", """        M=/mnt/app/carplay_siri_short.on
        mount -uw /mnt/app 2>/dev/null
        if [ -e "$M" ]; then
            rm -f "$M"; sync
            echo "DONE. Short voice-key press: car voice control (default). Long press: Siri."
        else
            : > "$M" || { echo "FAILED: cannot create $M"; exit 1; }
            sync
            echo "DONE. Short voice-key press: Siri while CarPlay is connected."
        fi""", """        M=/mnt/app/root/mibflow_siri_short.off
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        if [ -e "$M" ]; then
            rm -f "$M"; sync
            echo "DONE. Short voice-key press: Siri while CarPlay is connected (default)."
        else
            : > "$M" || { echo "FAILED: cannot create $M"; exit 1; }
            sync
            echo "DONE. Short voice-key press: car voice control. Long press: Siri."
        fi""")
edit(G + "/run.sh", "/mnt/app/root/mibflow_aa_daynight.off\n        : > /mnt/app/root/aa_cluster.daynight",
     "/mnt/app/root/mibflow_aa_daynight.off /mnt/app/root/mibflow_aa_console_keys.on \\\n"
     "              /mnt/app/root/mibflow_aa_console_keys.off /mnt/app/root/mibflow_aa_assist_short.off /mnt/app/root/mibflow_siri_short.off /mnt/app/root/mibflow_radio_key_car.on /mnt/app/root/mibflow_adapter_compat.on\n"
     "        : > /mnt/app/root/aa_cluster.daynight")

# 1.0.2-beta11 (logs 2026-11-21): core_index.txt says which crash dumps are new since the previous
# save on this unit, so old dumps (other versions, weeks ago) are not taken for today's problem.
_LOG = G + "/actions/logging/custom.sh"
edit(_LOG, '''    echo "${f##*/} crc=$1 size=$2" >> "$OUT/core_index.txt"
done''', '''    l="${f##*/} crc=$1 size=$2"
    t="NEW since the last log save"
    if [ -r /mnt/app/root/mibflow_core_seen.txt ]; then
        while IFS= read -r s || [ -n "$s" ]; do [ "$s" = "$l" ] && { t="old (already in an earlier log save)"; break; }; done < /mnt/app/root/mibflow_core_seen.txt
    else
        t="unknown age (first log save on this unit)"
    fi
    echo "$l  [$t]" >> "$OUT/core_index.txt"
done
( : > /mnt/app/root/mibflow_core_seen.txt.new ) 2>/dev/null && {   # subshell: a failed redirect on ':' would end the script
    while IFS= read -r l || [ -n "$l" ]; do printf '%s\\n' "${l%%  \\[*}"; done < "$OUT/core_index.txt" > /mnt/app/root/mibflow_core_seen.txt.new
    mv -f /mnt/app/root/mibflow_core_seen.txt.new /mnt/app/root/mibflow_core_seen.txt
} 2>/dev/null''')

# 1.0.2-beta12 (Dawid 2026-11-21: everything switchable elsewhere is also in GEM): CarPlay
# "Console Keys Open CarPlay" (MMI CarPlay settings) through the settings request file.
for _n, _c in (("mibflow_console_keys_on.sh", "console_keys_on"), ("mibflow_console_keys_off.sh", "console_keys_off")):
    (W / G / _n).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + _c + '\n')
    os.chmod(W / G / _n, 0o755)
edit(G + "/run.sh", "    mappos_left|mappos_center|mappos_right|far_next|far_road)\n",
     "    mappos_left|mappos_center|mappos_right|far_next|far_road|console_keys_on|console_keys_off)\n")
edit(G + "/run.sh", "            far_road) KV=rgi_far=1; TXT='maneuver far away: ROAD' ;;\n",
     "            far_road) KV=rgi_far=1; TXT='maneuver far away: ROAD' ;;\n"
     "            console_keys_on) KV=console_keys=1; TXT='console keys NAV/MEDIA/TEL/RADIO open CarPlay: ON' ;;\n"
     "            console_keys_off) KV=console_keys=0; TXT='console keys open CarPlay: OFF (standard)' ;;\n")
_SETS = (
    ("cpset_maps_on", "altscreen=1", "CarPlay map on the cluster: ON"),
    ("cpset_maps_off", "altscreen=0", "CarPlay map on the cluster: OFF"),
    ("cp_rgi_on", "rgi=1", "route guidance arrows (VC + HUD): ON"),
    ("cp_rgi_off", "rgi=0", "route guidance arrows (VC + HUD): OFF"),
    ("cp_cards_always", "alt_url=1", "map cards during guidance: SHOWN"),
    ("cp_cards_hide", "alt_url=0", "map cards during guidance: HIDDEN"),
    ("cp_upmix_off", "upmix=0", "UpMix: OFF"),
    ("cp_upmix_normal", "upmix=1", "UpMix: NORMAL"),
    ("cp_upmix_intense", "upmix=2", "UpMix: INTENSE"),
    ("cp_spatial_on", "spatial=1", "Spatial Audio: ON"),
    ("cp_spatial_off", "spatial=0", "Spatial Audio: OFF"),
)
for _a, _kv, _t in _SETS:
    (W / G / ("mibflow_%s.sh" % _a)).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + _a + '\n')
    os.chmod(W / G / ("mibflow_%s.sh" % _a), 0o755)
edit(G + "/run.sh", "far_next|far_road|console_keys_on|console_keys_off)\n",
     "far_next|far_road|console_keys_on|console_keys_off|" + "|".join(a for a, _, _ in _SETS) + ")\n")
edit(G + "/run.sh", "            console_keys_off) KV=console_keys=0; TXT='console keys open CarPlay: OFF (standard)' ;;\n",
     "            console_keys_off) KV=console_keys=0; TXT='console keys open CarPlay: OFF (standard)' ;;\n"
     + "".join("            %s) KV=%s; TXT='%s' ;;\n" % s for s in _SETS))





# 1.0.2 (Dawid 2026-11-22): P5152 is an ER train with the same MU1329 software as P5092
# (P5152 collector: lsd.jxe, gal, SI, mcd, deva, airplay, NCM/pf scripts, dio_manager.json byte-identical).
edit("carplay/mibflow_precheck.sh", '''    [ "$PC_TRAIN" = MHI2Q_ER_AUG22_P5092 ] || {
        pc_fail FIRMWARE "expected MHI2Q_ER_AUG22_P5092, got ${PC_TRAIN:-UNREADABLE}''',
     '''    case $PC_TRAIN in MHI2Q_ER_AUG22_P5092|MHI2Q_ER_AUG22_P5152) ;; *) false ;; esac || {
        pc_fail FIRMWARE "expected MHI2Q_ER_AUG22_P5092 or P5152, got ${PC_TRAIN:-UNREADABLE}''')
edit("carplay/mibflow_precheck.sh", "    echo 'FIRMWARE_GATE=PASS MHI2Q_ER_AUG22_P5092 MU1329'",
     '    echo "FIRMWARE_GATE=PASS $PC_TRAIN MU1329"')

# 1.0.3-beta1: self-test (read only).  GEM Serwis entry + the script on the card for a manual run
# (emulator / after uninstall: sh <card>/mod/selftest.sh uninstalled).  The installer writes its
# references (payload/install_custom.sh before tx_commit); the uninstaller moves the stock one to /tmp
# and runs the check at its end (the result never changes the uninstall's own exit code).
import shutil as _shs
for _dst in (W / "mod/menu/carplay_menu/scripts/carplay/mibflow_selftest.sh", W / "mod/selftest.sh"):
    _shs.copy2(KIT / "selftest/mibflow_selftest.sh", _dst); _dst.chmod(0o755)
_shs.copy2(KIT / "selftest/mibflow_selftest_gem.sh", W / "mod/menu/carplay_menu/scripts/carplay/mibflow_selftest_gem.sh")
(W / "mod/menu/carplay_menu/scripts/carplay/mibflow_selftest_gem.sh").chmod(0o755)
edit(U, 'echo "DONE (uninstall). Pre-MIBFlow configured baseline restored where backup existed. Reboot the HU."\n',
     'echo "DONE (uninstall). Pre-MIBFlow configured baseline restored where backup existed. Reboot the HU."\n'
     '# 1.0.3-beta1: self-test after uninstall (read only; its result does not change this exit code)\n'
     'if [ -r /mnt/app/eso/hmi/engdefs/scripts/carplay/mibflow_selftest.sh ]; then\n'
     '    echo ""\n'
     '    /bin/sh /mnt/app/eso/hmi/engdefs/scripts/carplay/mibflow_selftest.sh uninstalled || echo "(the self-test found differences - send this log)"\n'
     'fi\n'
     'rm -f /mnt/app/root/mibflow_stock.ref /mnt/app/root/hooks/mibflow_selftest.ref 2>/dev/null\n'
     'exit 0\n')


# 1.0.3-beta7 (Dawid 2026-11-27): "map in the window" - the whole 1920x724 canvas goes into the visible
# Classic / Sport window (hook + altscreen_render, common/mibflow_window.h).  Levels 150/175/200/240.
for _n in ("window_off", "window_150", "window_175", "window_200", "window_240"):
    (W / G / ("mibflow_%s.sh" % _n)).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + _n + '\n')
    os.chmod(W / G / ("mibflow_%s.sh" % _n), 0o755)
edit(G + "/run.sh", "    siri_short)\n", """    window_off|window_150|window_175|window_200|window_240)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        if [ "$ACT" = window_off ]; then
            rm -f /mnt/app/root/mibflow_window_pct || exit 1
            echo "DONE. Map in the cluster window: OFF (default)."
        else
            printf '%s\\n' "${ACT#window_}" > /mnt/app/root/mibflow_window_pct || { echo "FAILED: cannot save"; exit 1; }
            echo "DONE. Map in the cluster window: ${ACT#window_}% in the Classic and Sport views (smaller text)."
            echo "The small-gauge view shows +33 % (the most the MMI video decoder allows)."
        fi
        sync
        echo "Restarting the CarPlay session so the change applies now."
        mf_reconnect cp || exit 1
        ;;
    siri_short)
""")
edit(G + "/run.sh", "/mnt/app/root/mibflow_radio_key_car.on /mnt/app/root/mibflow_adapter_compat.on\n",
     "/mnt/app/root/mibflow_radio_key_car.on /mnt/app/root/mibflow_adapter_compat.on /mnt/app/root/mibflow_window_pct\n")
_run = (W / G / "run.sh").read_text()
assert "window_off|window_150|window_175|window_200|window_240)" in _run and "mibflow_adapter_compat.on /mnt/app/root/mibflow_window_pct" in _run, \
    "asm_298: map in the window"
