#!/bin/sh
# GEM MIBFlow -> Serwis -> "Test instalacji": read-only self-test; the report also goes to the card.
S=/mnt/app/eso/hmi/engdefs/scripts/carplay/mibflow_selftest.sh
OUT=/tmp/mibflow_selftest.txt
/bin/sh "$S" installed > "$OUT" 2>&1
rc=$?
cat "$OUT"
st=$(date +%Y%m%d_%H%M%S 2>/dev/null) || st=x
for c in /fs/sda0 /fs/sdb0 /fs/usb0_0; do
    if [ -d "$c" ] && mkdir -p "$c/MIBFlow_logs" 2>/dev/null && cp "$OUT" "$c/MIBFlow_logs/selftest_$st.txt" 2>/dev/null; then
        echo "Report on the card: MIBFlow_logs/selftest_$st.txt"
        break
    fi
done
exit $rc
