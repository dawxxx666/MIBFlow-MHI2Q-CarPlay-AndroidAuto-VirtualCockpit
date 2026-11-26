# MIBFlow 2.1.7 GEM changes (exec'd after asm_215_gem.py):
#  - HUD-only guidance entries removed (the Kombi draws the VC frame; not achievable, user: remove).
#    Standard guidance stays VC + HUD (installer clears the HUD-only marker since RC5B).
#  - missed-call reset file listed with the other MIBFlow state files.
import re as _re
edit(G + "/run.sh", "/mnt/app/root/mibflow_sport_shift.off /mnt/app/root/mibflow_phys_pct\n",
     "/mnt/app/root/mibflow_sport_shift.off /mnt/app/root/mibflow_phys_pct /mnt/app/root/mibflow_missed_reset_ts\n")
