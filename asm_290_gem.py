# MIBFlow 1.0 beta3 GEM (exec'd after asm_270/280).
#  - Small VC views (Sport/Classic): four separate choices - map only / card centred / card left / card right
#    (smallview_*; live, the hook reads mibflow_small_pos at every URL decision).
#  - (beta5) the "card extras" test (speed limit / compass) is gone: it did nothing in the car.  The Quick Menu row 9
#    is now "more map" standard / +33 % (map_100_quiet / map_133_quiet).
#  - Every option that only applies at the next phone connection now restarts that session by itself
#    (Sport view shift, AA cluster map on/off).
WR2 = [("mibflow_smallview_map.sh", "smallview_map"), ("mibflow_smallview_center.sh", "smallview_center"),
       ("mibflow_smallview_left.sh", "smallview_left"), ("mibflow_smallview_right.sh", "smallview_right")]
for _n, _c in WR2:
    (W / G / _n).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + _c + '\n')
    os.chmod(W / G / _n, 0o755)

edit(G + "/run.sh", "    smallcards_luka|smallcards_off)",
     r"""    smallview_map|smallview_center|smallview_left|smallview_right)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        R=/mnt/app/root
        case "$ACT" in
            smallview_map) : > $R/mibflow_small_cards.off || { echo "FAILED: cannot save the choice"; exit 1; }
                rm -f $R/mibflow_small_pos
                echo "DONE. Small VC views (Sport / Classic): map only, no CarPlay card."
                echo "Note: the cluster URL changes with the View button; some apps (e.g. Yanosik) may restart their navigation on each View change." ;;
            smallview_center) rm -f $R/mibflow_small_cards.off $R/mibflow_small_pos || { echo "FAILED: cannot save the choice"; exit 1; }
                echo "DONE. Small VC views: card in the CENTRE (LuKa default; the URL does not change on View with the centred layout)." ;;
            smallview_left) rm -f $R/mibflow_small_cards.off || exit 1
                printf 'left\n' > $R/mibflow_small_pos || { echo "FAILED: cannot save the choice"; exit 1; }
                echo "DONE. Small VC views: card on the LEFT. Some apps may restart their navigation on a View change." ;;
            smallview_right) rm -f $R/mibflow_small_cards.off || exit 1
                printf 'right\n' > $R/mibflow_small_pos || { echo "FAILED: cannot save the choice"; exit 1; }
                echo "DONE. Small VC views: card on the RIGHT. Some apps may restart their navigation on a View change." ;;
        esac
        sync
        echo "Takes effect at the next View change / within a second while CarPlay runs. The card shows only while the arrows are OFF or in CarPlay-card mode."
        ;;
    map_100_quiet|map_133_quiet)
        # Quick Menu "more map": standard / +33 % (the Java side restarts CarPlay afterwards)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        R=/mnt/app/root
        case "$ACT" in
            map_100_quiet) rm -f $R/mibflow_frame_pct || exit 1; echo "DONE. More map: standard." ;;
            map_133_quiet) printf '133\n' > $R/mibflow_frame_pct || { echo "FAILED: cannot save"; exit 1; }
                echo "DONE. More map: +33 %." ;;
        esac
        sync
        ;;
    smallcards_luka|smallcards_off)""")

# options that applied only "at the NEXT phone connection": restart the session by themselves
edit(G + "/run.sh", '''        sync
        echo "Takes effect at the NEXT phone connection (unplug and plug the iPhone)."
        ;;''', '''        sync
        echo "Restarting the CarPlay session so the change applies now."
        mf_reconnect cp || exit 1
        ;;''')
edit(G + "/run.sh", "MIBFlow GEM + waiting-screen language changed.", "MIBFlow GEM language changed.")

_run = (W / G / "run.sh").read_text()
assert "smallview_map|smallview_center" in _run and "map_100_quiet|map_133_quiet" in _run and "test_speed_on" not in _run and \
    _run.count("mf_reconnect cp || exit 1") >= 2, \
    "asm_290_gem: a run.sh edit did not apply"
