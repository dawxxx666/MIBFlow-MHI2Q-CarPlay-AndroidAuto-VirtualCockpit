# MIBFlow 2.1.1 GEM changes (exec'd by assemble_200.py after asm_203_gem.py; uses its globals)
# LuKa's MMI setting "Karty na mapie podczas prowadzenia" (alt_url) is the ONLY cards switch:
# GEM writes a request that Java applies through LuKa's setter (same as the MMI and the
# Quick Menu).  New opt-in: map only in the small Sport/Classic views.
for name, cmd in [("mibflow_smallcards_luka.sh", "smallcards_luka"), ("mibflow_smallcards_off.sh", "smallcards_off")]:
    (W / G / name).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + cmd + '\n')
    os.chmod(W / G / name, 0o755)

RUN_CP_OLD = """            cp_map)
                printf '%s\\n' map > "$SURF" || { echo "FAILED: cannot write $SURF"; exit 1; }
                rm -f /tmp/mibr-alt111-url-mode
                echo "DONE. CarPlay map information OFF: map-only surface." ;;
            cp_full)
                CPV=base; [ -e /mnt/app/root/mibflow_eta.on ] && CPV=eta
                printf '%s\\n' "$CPV" > "$SURF" || { echo "FAILED: cannot write $SURF"; exit 1; }
                rm -f /tmp/mibr-alt111-url-mode
                echo "DONE. CarPlay map information ON: CarPlay UI is allowed on the cluster map." ;;
        esac
        sync
        : > /tmp/mibr-alt111-gen2-reacquire 2>/dev/null || true
        echo "Explicit in-session VC reacquire requested; phone stays connected."
        ;;"""
RUN_CP_NEW = """            cp_map|cp_full)
                # 2.1.1: LuKa's MMI setting is the only cards switch; Java applies the request
                KV=alt_url=1; TXT='CarPlay cards on the map: SHOWN always (Widoczne)'
                [ "$ACT" = cp_map ] && { KV=alt_url=0; TXT='CarPlay cards on the map: HIDDEN while the arrows show (Ukryte)'; }
                mkdir -p /mnt/app/root || exit 1
                [ "$(cat "$SURF" 2>/dev/null)" = map ] && { printf '%s\\n' base > "$SURF" || { echo "FAILED: cannot write $SURF"; exit 1; }; }
                printf '%s\\n' "$KV" >> /mnt/app/root/mibflow_settings.req || { echo "FAILED: cannot save the request"; exit 1; }
                echo "DONE. $TXT - applied within a few seconds while CarPlay runs, otherwise at the next start."
                echo "(Same setting as MMI > CarPlay settings > Karty na mapie podczas prowadzenia, and the red Quick Menu.)" ;;
        esac
        sync
        ;;
    smallcards_luka|smallcards_off)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        if [ "$ACT" = smallcards_off ]; then
            : > /mnt/app/root/mibflow_small_cards.off || { echo "FAILED: cannot save the choice"; exit 1; }
            sync
            echo "DONE. Small VC views (Sport / Classic): map only, no CarPlay cards."
            echo "Note: the cluster URL now changes with the View button; some apps (e.g. Yanosik)"
            echo "may restart their navigation on each View change. Default = centred card (LuKa)."
        else
            rm -f /mnt/app/root/mibflow_small_cards.off || { echo "FAILED: cannot remove the choice"; exit 1; }
            sync
            echo "DONE. Small VC views: centred CarPlay card, as LuKa (default)."
            echo "With the card position CENTRE the cluster URL does not change on View (Yanosik-friendly)."
        fi
        echo "Takes effect within a second while CarPlay runs."
        ;;"""
edit(G + "/run.sh", RUN_CP_OLD, RUN_CP_NEW)
edit(G + "/run.sh", """        BADGES=AUTO
        if [ -r /mnt/app/root/mibr-carplay111-nav.surface ]; then
            read BADGEV < /mnt/app/root/mibr-carplay111-nav.surface
            case "$BADGEV" in base|eta) BADGES=ON ;; map) BADGES=OFF ;; esac
        fi
""", """        BADGES='? (no CarPlay session yet)'
        grep -q '^alt_url=0' /tmp/carplay_settings 2>/dev/null && BADGES='HIDDEN while arrows (Ukryte)'
        grep -q '^alt_url=1' /tmp/carplay_settings 2>/dev/null && BADGES='SHOWN always (Widoczne)'
        BADGEV=; [ -r /mnt/app/root/mibr-carplay111-nav.surface ] && read BADGEV < /mnt/app/root/mibr-carplay111-nav.surface
        SMALLC='centred card (LuKa)'; [ -e /mnt/app/root/mibflow_small_cards.off ] && SMALLC='map only'
""")
edit(G + "/run.sh", '        echo "CarPlay map information / badges: $BADGES (sport/classic VC view: always without cards)"\n',
     '        echo "CarPlay map cards (MMI alt_url): $BADGES"\n'
     '        echo "Small VC views (Sport/Classic): $SMALLC"\n')
edit(G + "/run.sh", "        echo 'Map information ON (ETA OFF) / touchpad ON / HUD-only OFF.'\n",
     "        echo 'ETA OFF / touchpad ON / HUD-only OFF. Cards: as set in MMI.'\n")
edit(G + "/run.sh", "              /mnt/app/root/mibflow_waiting_screen.on /mnt/app/root/mibflow_eta.on\n",
     "              /mnt/app/root/mibflow_waiting_screen.on /mnt/app/root/mibflow_eta.on /mnt/app/root/mibflow_small_cards.off\n")
ETA_ON = """#!/bin/sh
# MIBFlow 2.1.1: ETA ("U celu") in the CarPlay cards ON. Default after install: OFF.
# The surface file now only carries the ETA choice (base = no ETA, eta = ETA); whether the
# cards show at all is LuKa's MMI setting "Karty na mapie podczas prowadzenia".
mount -uw /mnt/app 2>/dev/null
SURF=/mnt/app/root/mibr-carplay111-nav.surface
: > /mnt/app/root/mibflow_eta.on || { echo "FAILED: cannot write /mnt/app/root/mibflow_eta.on"; exit 1; }
printf '%s\\n' eta > "$SURF" || { echo "FAILED: cannot write $SURF"; exit 1; }
sync
echo "DONE. ETA w kartach CarPlay: WL. (widac, gdy karty sa widoczne)."
"""
ETA_OFF = """#!/bin/sh
# MIBFlow 2.1.1: ETA ("U celu") in the CarPlay cards OFF (default).
mount -uw /mnt/app 2>/dev/null
SURF=/mnt/app/root/mibr-carplay111-nav.surface
rm -f /mnt/app/root/mibflow_eta.on
[ -e /mnt/app/root/mibflow_eta.on ] && { echo "FAILED: cannot remove /mnt/app/root/mibflow_eta.on"; exit 1; }
printf '%s\\n' base > "$SURF" || { echo "FAILED: cannot write $SURF"; exit 1; }
sync
echo "DONE. ETA w kartach CarPlay: WYL."
"""
(W / G / "mibflow_eta_on.sh").write_text(ETA_ON)
(W / G / "mibflow_eta_off.sh").write_text(ETA_OFF)
os.chmod(W / G / "mibflow_eta_on.sh", 0o755)
os.chmod(W / G / "mibflow_eta_off.sh", 0o755)
