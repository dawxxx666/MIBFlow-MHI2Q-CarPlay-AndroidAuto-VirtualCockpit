# MIBFlow 1.0 beta4 GEM (exec'd after asm_295): Android Auto size on the MAIN MMI screen (Display screen).
# The stock AndroidAuto2DSIManager.startService() declares the car's physical screen size to the phone; our jar hook
# (AndroidAutoDensity) reads /mnt/app/root/aa_main_density_mm at every phone connect.  Same profiles as MIBFlow FIX7.
_AAM = [("stock", "aa_main_stock"), ("202", "aa_main_202"), ("220", "aa_main_220"), ("240", "aa_main_240"),
        ("260", "aa_main_260"), ("280", "aa_main_280"), ("status", "aa_main_status")]
for _n, _c in _AAM:
    (W / G / ("mibflow_aa_main_%s.sh" % _n)).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + _c + '\n')
    os.chmod(W / G / ("mibflow_aa_main_%s.sh" % _n), 0o755)

edit(G + "/run.sh", "    sportshift_on|sportshift_off)",
     r"""    aa_main_stock|aa_main_202|aa_main_220|aa_main_240|aa_main_260|aa_main_280|aa_main_status)
        R=/mnt/app/root
        if [ "$ACT" = aa_main_status ]; then
            V=$(cat $R/aa_main_density_mm 2>/dev/null)
            case "$V" in 202|220|240|260|280) echo "Android Auto on the MMI screen: ${V} mm profile." ;;
                *) echo "Android Auto on the MMI screen: Stock (the car's own size)." ;; esac
            exit 0
        fi
        mount -uw /mnt/app 2>/dev/null
        mkdir -p $R || exit 1
        if [ "$ACT" = aa_main_stock ]; then
            rm -f $R/aa_main_density_mm || exit 1
            echo "DONE. Android Auto on the MMI screen: Stock."
        else
            echo "${ACT#aa_main_}" > $R/aa_main_density_mm || { echo "FAILED: cannot save"; exit 1; }
            echo "DONE. Android Auto on the MMI screen: ${ACT#aa_main_} mm profile (bigger number = smaller elements)."
        fi
        sync
        mf_reconnect aa || exit 1
        ;;
    sportshift_on|sportshift_off)""")
_run = (W / G / "run.sh").read_text()
assert "aa_main_stock|aa_main_202" in _run, "asm_296_gem: arm missing"
