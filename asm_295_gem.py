# MIBFlow 1.0 beta4 GEM (exec'd after asm_290): Android Auto - hide the phone's turn card on the cluster map.
# Needs the beta4 libaa_cluster_hook.so (UiConfig field 5); read at phone connect, so the action restarts AA.
for _n, _c in [("mibflow_aa_turncard_on.sh", "aa_turncard_on"), ("mibflow_aa_turncard_off.sh", "aa_turncard_off")]:
    (W / G / _n).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + _c + '\n')
    os.chmod(W / G / _n, 0o755)

edit(G + "/run.sh", "    sportshift_on|sportshift_off)",
     r"""    aa_turncard_on|aa_turncard_off)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        R=/mnt/app/root
        if [ "$ACT" = aa_turncard_on ]; then
            : > $R/aa_cluster.turncard || { echo "FAILED: cannot save"; exit 1; }
            echo "DONE. Android Auto: the phone's turn card is hidden on the cluster map (the car draws its own arrows)."
            echo "Works only with route guidance ON (GEM > Prowadzenie). Needs the beta4 AA hook."
        else
            rm -f $R/aa_cluster.turncard || exit 1
            echo "DONE. Android Auto: the phone's own turn card is shown on the cluster map (default)."
        fi
        sync
        mf_reconnect aa || exit 1
        ;;
    sportshift_on|sportshift_off)""")
_run = (W / G / "run.sh").read_text()
assert "aa_turncard_on|aa_turncard_off)" in _run, "asm_295_gem: arm missing"
