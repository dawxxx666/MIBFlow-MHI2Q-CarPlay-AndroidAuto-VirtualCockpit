# MIBFlow 2.1.9 GEM changes (exec'd after asm_217_gem.py): strong VC density tests +50% / +100%
for name, cmd in [("mibflow_phys_150.sh", "phys_150"), ("mibflow_phys_200.sh", "phys_200")]:
    (W / G / name).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + cmd + '\n')
    os.chmod(W / G / name, 0o755)
edit(G + "/run.sh", "    phys_100|phys_120|phys_125)\n", "    phys_100|phys_120|phys_125|phys_150|phys_200)\n")
