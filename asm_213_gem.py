# MIBFlow 2.1.3 GEM changes (exec'd after asm_212_gem.py): Sport small view like stock
for name, cmd in [("mibflow_sportshift_on.sh", "sportshift_on"), ("mibflow_sportshift_off.sh", "sportshift_off")]:
    (W / G / name).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + cmd + '\n')
    os.chmod(W / G / name, 0o755)
edit(G + "/run.sh", "    viewfix_on|viewfix_off|maponly_top|maponly_plain|maponly_luka|hold_fast|hold_slow)",
     """    sportshift_on|sportshift_off)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        if [ "$ACT" = sportshift_off ]; then
            : > /mnt/app/root/mibflow_sport_shift.off || exit 1
            echo "DONE. Sport view: map like LuKa (fixed map; apps that ignore the window, e.g. Yanosik, may show the car behind the rev counter)."
        else
            rm -f /mnt/app/root/mibflow_sport_shift.off || exit 1
            echo "DONE. Sport view: map moved like the stock Audi map, so Yanosik and Apple/Google Maps all show the car in the small window."
        fi
        sync
        echo "Takes effect at the NEXT phone connection (unplug and plug the iPhone)."
        ;;
    viewfix_on|viewfix_off|maponly_top|maponly_plain|maponly_luka|hold_fast|hold_slow)""")
edit(G + "/run.sh", """        echo "Re-centre after View: $VFX / map without cards: variant $MOV / Quick Menu hold: $HOLD s / HUD-only version: $HUDV"
""", """        echo "Re-centre after View: $VFX / map without cards: variant $MOV / Quick Menu hold: $HOLD s / HUD-only version: $HUDV"
        SPS='like stock (default)'; [ -e /mnt/app/root/mibflow_sport_shift.off ] && SPS='like LuKa'
        echo "Sport view map: $SPS"
""")
edit(G + "/run.sh", "              /mnt/app/root/mibflow_hud_v1.on /mnt/app/root/mibflow_hud_v3.on\n",
     "              /mnt/app/root/mibflow_hud_v1.on /mnt/app/root/mibflow_hud_v3.on /mnt/app/root/mibflow_sport_shift.off\n")
