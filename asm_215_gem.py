# MIBFlow 2.1.5 GEM changes (exec'd after asm_213_gem.py): VC density test profile
for name, cmd in [("mibflow_phys_100.sh", "phys_100"), ("mibflow_phys_120.sh", "phys_120"), ("mibflow_phys_125.sh", "phys_125")]:
    (W / G / name).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + cmd + '\n')
    os.chmod(W / G / name, 0o755)
edit(G + "/run.sh", "    sportshift_on|sportshift_off)",
     """    phys_100|phys_120|phys_125)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        PCT=${ACT#phys_}
        if [ "$PCT" = 100 ]; then
            rm -f /mnt/app/root/mibflow_phys_pct || exit 1
            echo "DONE. VC density sent to the phone: 100% (292x110 mm, ~125 ppi) - the current setting."
        else
            printf '%s\\n' "$PCT" > /mnt/app/root/mibflow_phys_pct || { echo "FAILED: cannot save the profile"; exit 1; }
            echo "DONE. VC density TEST profile: physical size +$((PCT-100))% (apps should draw smaller elements)."
        fi
        sync
        echo "Takes effect with a NEW CarPlay session: unplug the iPhone, wait 5 s, plug it in again."
        echo "Back to the current setting: GEM > VC density 100%."
        ;;
    sportshift_on|sportshift_off)""")
edit(G + "/run.sh", """        echo "Sport view map: $SPS"
""", """        echo "Sport view map: $SPS"
        PHP=100; [ -r /mnt/app/root/mibflow_phys_pct ] && PHP=$(cat /mnt/app/root/mibflow_phys_pct 2>/dev/null)
        echo "VC density profile (physical size sent to phone): ${PHP}% of 292x110 mm"
""")
edit(G + "/run.sh", "/mnt/app/root/mibflow_hud_v3.on /mnt/app/root/mibflow_sport_shift.off\n",
     "/mnt/app/root/mibflow_hud_v3.on /mnt/app/root/mibflow_sport_shift.off /mnt/app/root/mibflow_phys_pct\n")
