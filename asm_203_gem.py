# MIBFlow 2.0.3 GEM additions (exec'd by assemble_200.py; uses its globals)
SP = '/mnt/app/eso/hmi/engdefs/scripts/carplay/'
def entry(script, label):
    return 'script\n    value sys 1 0x0100 "%s%s"\n    label "%s"\n' % (SP, script, label)
def old(script, label):
    return entry(script, label)
for name, cmd in [("mibflow_menu_style_classic.sh", "menu_style_classic"), ("mibflow_menu_style_red.sh", "menu_style_red"),
                  ("mibflow_vc_diag.sh", "vc_diag"),
                  ("mibflow_fastoff_on.sh", "fastoff_on"), ("mibflow_fastoff_off.sh", "fastoff_off")]:
    (W / G / name).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + cmd + '\n')
    os.chmod(W / G / name, 0o755)
RUN_WAIT_OLD = """    waiting_on)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        : > /mnt/app/root/mibflow_waiting_screen.on || { echo "FAILED: cannot enable MIBFlow loading screen"; exit 1; }
        sync
        echo "DONE. MIBFlow loading screen ON from the next CarPlay/Android Auto connection. LuKa PRISM runtime path is not used."
        ;;"""
RUN_WAIT_NEW = """    menu_style_red|menu_style_classic)
        MS=red; [ "$ACT" = menu_style_classic ] && MS=classic
        HK=/mnt/app/root/hooks
        mount -uw /mnt/app 2>/dev/null
        [ -f "$HK/maneuver_render.$MS" ] || { echo "FAILED: $HK/maneuver_render.$MS missing - install MIBFlow 2.0.3 again"; exit 1; }
        cp -p "$HK/maneuver_render.$MS" "$HK/maneuver_render.mf-new.$$" && chmod 755 "$HK/maneuver_render.mf-new.$$" &&
            mv -f "$HK/maneuver_render.mf-new.$$" "$HK/maneuver_render" ||
            { rm -f "$HK/maneuver_render.mf-new.$$"; echo "FAILED: cannot switch the Quick Menu look"; exit 1; }
        printf '%s\\n' "$MS" > /mnt/app/root/mibflow_menu_style || { echo "FAILED: cannot save the choice"; exit 1; }
        sync
        if [ "$MS" = red ]; then echo "DONE. Quick Menu look: RED. Active after a full MMI restart."
        else echo "DONE. Quick Menu look: CURRENT. Active after a full MMI restart."; fi
        echo "(The same program also draws the VC arrows; CURRENT = the 1.3.4 program.)"
        ;;
    vc_diag)
        exec /bin/sh /mnt/app/root/hooks/mibflow_vc_status.sh show_save
        ;;
    fastoff_on|fastoff_off)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        if [ "$ACT" = fastoff_on ]; then
            : > /mnt/app/root/mibflow_fast_guidance_off.on || { echo "FAILED: cannot enable the test option"; exit 1; }
            sync
            echo "DONE. TEST option ON: after you switch the arrows OFF (MMI or Quick Menu) the arrows"
            echo "and the black frame are removed at once, without waiting for the cluster (Fct44)."
            echo "Takes effect within a few seconds, also on a frame that is already hanging."
            echo "No restart. Natural route end (arrows ON) is unchanged."
        else
            rm -f /mnt/app/root/mibflow_fast_guidance_off.on || { echo "FAILED: cannot disable the test option"; exit 1; }
            sync
            echo "DONE. TEST option OFF: LuKa behaviour (arrows/frame wait for the cluster)"
            echo "from the next time the arrows are switched OFF."
        fi
        ;;"""
edit(G + "/run.sh", RUN_WAIT_OLD, RUN_WAIT_NEW)
edit(G + "/run.sh", '        echo "CarPlay long press: $QUICKMENU"\n',
     '        echo "CarPlay long press: $QUICKMENU"\n'
     '        MSS=$(cat /mnt/app/root/mibflow_menu_style 2>/dev/null); [ -n "$MSS" ] || MSS=red\n'
     '        echo "Quick Menu look: $MSS (red = default, 5 options; classic = 1.3.4 look, 3 options)"\n'
     '        if [ -e /mnt/app/root/mibflow_fast_guidance_off.on ]; then echo "TEST fast arrows/frame OFF: ON"; else echo "TEST fast arrows/frame OFF: OFF"; fi\n')
edit(G + "/actions/logging/custom.sh", '# ---- 1.3.3 flight recorder (persistent, includes the previous MMI boot) ----\n',
     '# ---- 1.3.3 flight recorder (persistent, includes the previous MMI boot) ----\n'
     '# 2.0.3: VC image summary + raw status files, clear audio summary\n'
     '/bin/sh /mnt/app/root/hooks/mibflow_vc_status.sh > "$OUT/vc_status_now.txt" 2>&1\n'
     'cp /mnt/app/root/mibflow_logs/vc_status.txt "$OUT/vc_status_last_saved.txt" 2>/dev/null\n'
     '/bin/sh /mnt/app/root/hooks/mibflow_audio_control.sh status > "$OUT/audio_summary.txt" 2>&1\n')

# ---- 2.1.0: map position + "when far" in GEM (applied live by Java within a few seconds) ------
for name, cmd in [("mibflow_mappos_left.sh", "mappos_left"), ("mibflow_mappos_center.sh", "mappos_center"),
                  ("mibflow_mappos_right.sh", "mappos_right"), ("mibflow_far_next.sh", "far_next"),
                  ("mibflow_far_road.sh", "far_road")]:
    (W / G / name).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + cmd + '\n')
    os.chmod(W / G / name, 0o755)
edit(G + "/run.sh", """    vc_diag)
""", """    mappos_left|mappos_center|mappos_right|far_next|far_road)
        case "$ACT" in
            mappos_left) KV=alt_layout=0; TXT='cluster layout: card LEFT, car right of it' ;;
            mappos_center) KV=alt_layout=1; TXT='cluster layout: card TOP, car centred' ;;
            mappos_right) KV=alt_layout=2; TXT='cluster layout: card RIGHT, car left of it' ;;
            far_next) KV=rgi_far=0; TXT='maneuver far away: NEXT TURN' ;;
            far_road) KV=rgi_far=1; TXT='maneuver far away: ROAD' ;;
        esac
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        printf '%s\n' "$KV" >> /mnt/app/root/mibflow_settings.req || { echo "FAILED: cannot save the request"; exit 1; }
        sync
        echo "DONE. $TXT - applied within a few seconds while CarPlay runs, otherwise at the next start."
        echo "(Same setting as MMI > CarPlay settings; also in the red Quick Menu.)"
        ;;
    settings_req_done)
        mount -uw /mnt/app 2>/dev/null
        rm -f /mnt/app/root/mibflow_settings.req
        ;;
    vc_diag)
""")
