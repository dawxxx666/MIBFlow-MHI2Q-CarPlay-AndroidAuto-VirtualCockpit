# MIBFlow 2.1.2 GEM changes (exec'd by assemble_200.py after asm_211_gem.py; uses its globals)
WRAP = {"mibflow_viewfix_on.sh": "viewfix_on", "mibflow_viewfix_off.sh": "viewfix_off",
        "mibflow_maponly_top.sh": "maponly_top", "mibflow_maponly_plain.sh": "maponly_plain",
        "mibflow_maponly_luka.sh": "maponly_luka", "mibflow_hold_fast.sh": "hold_fast",
        "mibflow_hold_slow.sh": "hold_slow", "mibflow_hud_only_v1.sh": "hud_only_v1", "mibflow_hud_only_v3.sh": "hud_only_v3"}
for name, cmd in WRAP.items():
    (W / G / name).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + cmd + '\n')
    os.chmod(W / G / name, 0o755)

RUN_HUD_OLD = """    hud_normal|hud_only)
        H=/mnt/app/root/mibflow_hud_only.on
        mount -uw /mnt/app 2>/dev/null
        if [ "$ACT" = hud_only ]; then"""
RUN_HUD_NEW = """    hud_normal|hud_only|hud_only_v1|hud_only_v3)
        H=/mnt/app/root/mibflow_hud_only.on
        mount -uw /mnt/app 2>/dev/null
        # 2.1.2: version 2 (default) keeps the normal hand-off to the cluster (HUD fed as with
        # VC+HUD) and only clears the VC; version 1 = the old experiment (VC refuses guidance).
        # version 3 = version 2 + the head unit reports "no KDK panel" to the VC (hard block).
        rm -f /mnt/app/root/mibflow_hud_v1.on /mnt/app/root/mibflow_hud_v3.on
        if [ "$ACT" = hud_only_v1 ]; then
            : > /mnt/app/root/mibflow_hud_v1.on || { echo "FAILED: cannot save the version"; exit 1; }
            ACT=hud_only
        elif [ "$ACT" = hud_only_v3 ]; then
            : > /mnt/app/root/mibflow_hud_v3.on || { echo "FAILED: cannot save the version"; exit 1; }
            ACT=hud_only
        fi
        if [ "$ACT" = hud_only ]; then"""
edit(G + "/run.sh", RUN_HUD_OLD, RUN_HUD_NEW)
edit(G + "/run.sh", """            rm -f "$H" /mnt/app/root/mibflow_guidance_visible.off
            echo "DONE. Standard CarPlay VC + HUD presentation selected.\"""",
     """            rm -f "$H" /mnt/app/root/mibflow_guidance_visible.off /mnt/app/root/mibflow_hud_v1.on /mnt/app/root/mibflow_hud_v3.on
            echo "DONE. Standard CarPlay VC + HUD presentation selected.\"""")
RUN_NEW = """    viewfix_on|viewfix_off|maponly_top|maponly_plain|maponly_luka|hold_fast|hold_slow)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        case "$ACT" in
            viewfix_on) rm -f /mnt/app/root/mibflow_view_refresh.off || exit 1
                echo "DONE. After View the CarPlay map is shown again so the car is centred in the new view." ;;
            viewfix_off) : > /mnt/app/root/mibflow_view_refresh.off || exit 1
                echo "DONE. No refresh after View (use it if a navigation app restarts on View)." ;;
            maponly_top) rm -f /mnt/app/root/mibflow_map_only_url || exit 1
                echo "DONE. Map without cards: variant A (centred, default)." ;;
            maponly_plain) printf '%s\\n' plain > /mnt/app/root/mibflow_map_only_url || exit 1
                echo "DONE. Map without cards: variant B (plain)." ;;
            maponly_luka) printf '%s\\n' luka > /mnt/app/root/mibflow_map_only_url || exit 1
                echo "DONE. Map without cards: variant C (LuKa, as 2.1.1)." ;;
            hold_fast) rm -f /mnt/app/root/mibflow_menu_hold_slow.on || exit 1
                echo "DONE. Quick Menu opens after holding the roller 0.35 s." ;;
            hold_slow) : > /mnt/app/root/mibflow_menu_hold_slow.on || exit 1
                echo "DONE. Quick Menu opens after holding the roller 0.5 s." ;;
        esac
        sync
        echo "Takes effect at once while CarPlay runs (map variants within a second)."
        ;;
    smallcards_luka|smallcards_off)"""
edit(G + "/run.sh", "    smallcards_luka|smallcards_off)", RUN_NEW)
edit(G + "/run.sh", """        echo "Small VC views (Sport/Classic): $SMALLC"
""", """        echo "Small VC views (Sport/Classic): $SMALLC"
        VFX=ON; [ -e /mnt/app/root/mibflow_view_refresh.off ] && VFX=OFF
        MOV=A; MOW=$(cat /mnt/app/root/mibflow_map_only_url 2>/dev/null)
        [ "$MOW" = plain ] && MOV=B; [ "$MOW" = luka ] && MOV=C
        HOLD=0.35; [ -e /mnt/app/root/mibflow_menu_hold_slow.on ] && HOLD=0.5
        HUDV=2; [ -e /mnt/app/root/mibflow_hud_v3.on ] && HUDV=3; [ -e /mnt/app/root/mibflow_hud_v1.on ] && HUDV=1
        echo "Re-centre after View: $VFX / map without cards: variant $MOV / Quick Menu hold: $HOLD s / HUD-only version: $HUDV"
""")
edit(G + "/run.sh", "              /mnt/app/root/mibflow_waiting_screen.on /mnt/app/root/mibflow_eta.on /mnt/app/root/mibflow_small_cards.off\n",
     "              /mnt/app/root/mibflow_waiting_screen.on /mnt/app/root/mibflow_eta.on /mnt/app/root/mibflow_small_cards.off \\\n"
     "              /mnt/app/root/mibflow_view_refresh.off /mnt/app/root/mibflow_map_only_url /mnt/app/root/mibflow_menu_hold_slow.on \\\n"
     "              /mnt/app/root/mibflow_hud_v1.on /mnt/app/root/mibflow_hud_v3.on\n")
