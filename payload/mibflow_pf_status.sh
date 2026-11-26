#!/bin/sh
# MIBFlow 1.0.1: does the firewall let the iPhone's Virtual Cockpit map in (carplay0 TCP 6031)?
# "now" = the rules the MMI is using (pfctl -sr); "after restart" = the profile files the MMI
# loads at the next start.  The installer opens 6031 in the files; it takes effect after an
# MMI restart.  Read-only.  Host tests: MIBFLOW_PF_DIR, PFCTL.
PF_DIR=${MIBFLOW_PF_DIR:-/mnt/system/etc}
if [ -z "${PFCTL:-}" ]; then PFCTL=pfctl; [ -x /armle/sbin/pfctl ] && PFCTL=/armle/sbin/pfctl; fi

in_range() {   # $1 = "6031" or "6030:6032"; 0 when it contains port 6031
    case $1 in
        *:*) lo=${1%%:*}; hi=${1#*:} ;;
        *)   lo=$1; hi=$1 ;;
    esac
    case "$lo$hi" in ''|*[!0-9]*) return 1 ;; esac
    [ "$lo" -le 6031 ] && [ "$hi" -ge 6031 ]
}

# active rules, as pfctl prints them: "... on carplay0 proto tcp ... port = 6031 ..." or "port 6030:6032"
NOW=UNKNOWN
T=/tmp/mibflow_pf_status.$$
if $PFCTL -sr > "$T" 2>/dev/null && [ -s "$T" ]; then
    NOW=BLOCKED
    while IFS= read -r l || [ -n "$l" ]; do
        case $l in *"in quick on carplay0 proto tcp"*" port "*) ;; *) continue ;; esac
        p=${l#* port }
        case $p in '= '*) p=${p#= } ;; esac
        p=${p%% *}
        in_range "$p" && { NOW=OPEN; break; }
    done < "$T"
fi
rm -f "$T"

# profile files: the CarPlay rule "port { ..., 6030:6032, ... }"
FILES=UNKNOWN; seen=0; open=0; closed=
for f in pf.conf pf.ecm0.conf pf.mlan0.conf pf.ppp0.conf; do
    [ -f "$PF_DIR/$f" ] || continue
    seen=$((seen+1)); ok=0
    while IFS= read -r l || [ -n "$l" ]; do
        case $l in 'pass in quick on carplay0 proto tcp from any to any port {'*) ;; *) continue ;; esac
        list=${l#*\{}; list=${list%%\}*}
        for tok in $(echo "$list" | tr ',' ' '); do in_range "$tok" && ok=1; done
    done < "$PF_DIR/$f"
    if [ "$ok" = 1 ]; then open=$((open+1)); else closed="$closed $f"; fi
done
if [ "$seen" -gt 0 ]; then
    if [ "$open" = "$seen" ]; then FILES=OPEN; else FILES="BLOCKED in$closed"; fi
fi

echo "Firewall TCP 6031 (CarPlay map on VC) now: $NOW / after MMI restart: $FILES"
case "$NOW/$FILES" in
    BLOCKED/OPEN)  echo "  -> restart the MMI (hold the power button) - the map port opens then." ;;
    */BLOCKED*)    echo "  -> the VC map from the iPhone stays black: install MIBFlow 1.0.1 again (GEM -> Serwis -> Aktualizacja)." ;;
esac
exit 0
