# MIBFlow 2.2.0 etap 4 (exec'd after asm_219_gem.py): run.sh after the menu clean-up.
# The menu itself lives in gem/gem_menu_table.py.  Here only the actions behind it change:
#  - roller hold: 0.35 s / 0.5 s now also leave the STOCK ~0.8 s mode (before: no way back)
#  - recommended profile: red Quick Menu on the left roller (the classic Phone<->Audi mode and
#    the 1.3.4 look were removed from GEM on the owner's request), stock-hold cleared
edit(G + "/run.sh", """            hold_fast) rm -f /mnt/app/root/mibflow_menu_hold_slow.on || exit 1
""", """            hold_fast) rm -f /mnt/app/root/mibflow_menu_hold_slow.on /mnt/app/root/mibflow_hold_native.on || exit 1
""")
edit(G + "/run.sh", """            hold_slow) : > /mnt/app/root/mibflow_menu_hold_slow.on || exit 1
""", """            hold_slow) rm -f /mnt/app/root/mibflow_hold_native.on || exit 1
                : > /mnt/app/root/mibflow_menu_hold_slow.on || exit 1
""")
edit(G + "/run.sh", """/mnt/app/root/mibflow_phys_pct /mnt/app/root/mibflow_missed_reset_ts
        printf '%s
' base > /mnt/app/root/mibr-carplay111-nav.surface || exit 1
        : > /mnt/app/root/mibflow_quickmenu.off || exit 1
""", """/mnt/app/root/mibflow_phys_pct /mnt/app/root/mibflow_missed_reset_ts \\
              /mnt/app/root/mibflow_hold_native.on /mnt/app/root/mibflow_quickmenu.off
        printf '%s
' base > /mnt/app/root/mibr-carplay111-nav.surface || exit 1
        : > /mnt/app/root/mibflow_quickmenu.on || exit 1
        /bin/sh "$0" menu_style_red >/dev/null || { echo 'FAILED: red Quick Menu'; exit 1; }
""")
edit(G + "/run.sh", """        echo 'Classic Phone<->Audi roller / 210x153 Quick Menu slot.'
""", """        echo 'Left roller hold 0.35 s opens the red Quick Menu (needs a full MMI restart if it was off).'
""")
