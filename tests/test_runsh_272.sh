#!/bin/sh
# 2.7.2: run.sh theme / AA size / AA layout / reconnect actions in a sandbox (paths redirected, pidin stubbed).
# usage: test_runsh_272.sh <WITH_MIB dir>
set -e
R=$(find "$1" -name run.sh -path "*carplay_menu*" | head -1)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/root" "$T/bin" "$T/tmp"
sed "s#/mnt/app/root#$T/root#g; s#/tmp/aa_supervisor.owner#$T/tmp/aa.owner#g; s#/tmp/carplay_supervisor.owner#$T/tmp/cp.owner#g; s#/tmp/aa_cluster_theme#$T/tmp/aa_cluster_theme#g; s#/tmp/mibflow_mmi_daynight#$T/tmp/mmi#g; s#^PATH=.*#PATH=$T/bin:\$PATH#" "$R" > "$T/run.sh"
cp -r "$(dirname "$R")/actions" "$T/" 2>/dev/null || true
# pidin stub: pids listed in $T/gal.pids / $T/dio.pids are real processes reported as gal / dio_manager
# while alive; pids in $T/mute.pids make pidin fail (no answer = identity unknown)
cat > "$T/bin/pidin" <<EOS
#!/bin/sh
P=\$2
grep -qx "\$P" "$T/mute.pids" 2>/dev/null && exit 1
kill -0 "\$P" 2>/dev/null || exit 0
grep -qx "\$P" "$T/gal.pids" 2>/dev/null && echo " \$P /mnt/app/eso/bin/apps/gal"
grep -qx "\$P" "$T/dio.pids" 2>/dev/null && echo " \$P /mnt/app/eso/bin/apps/dio_manager"
exit 0
EOS
printf '#!/bin/sh\nexit 0\n' > "$T/bin/mount"; chmod +x "$T/bin/"*
cd "$T"
f() { echo "FAIL: $1"; exit 1; }
# 1.0.2: a theme change never reconnects Android Auto (the AA cluster map follows live)
O=$(sh run.sh theme_day); echo "$O" | grep -q "no phone session" && f "theme_day must not try an AA reconnect"
echo "$O" | grep -q "applies at once (CarPlay and Android Auto" || f "theme_day message"
echo "$$" > tmp/aa.owner; echo "$$" > gal.pids
sh run.sh theme_night | grep -q -i "reconnect" && f "theme_night with a live AA session must not reconnect"
rm -f tmp/aa.owner gal.pids; sh run.sh theme_day_quiet >/dev/null
[ "$(cat root/mibflow_theme)" = day ] || f "theme file day"
sh run.sh theme_auto_quiet >/dev/null; [ ! -e root/mibflow_theme ] || f "theme auto removes the file"
sh run.sh aa_size_105_quiet | grep -q "restarting" && f "quiet variant must not restart"
[ "$(cat root/aa_cluster.dpi)" = 105 ] || f "AA dpi 105"
sh run.sh aa_main_240 >/dev/null; [ "$(cat root/aa_main_density_mm)" = 240 ] || f "AA main density 240"
sh run.sh aa_main_status | grep -q "240 mm" || f "AA main status"
sh run.sh aa_main_stock >/dev/null; [ ! -e root/aa_main_density_mm ] || f "AA main stock removes the file"
sleep 60 & G=$!; echo $G > gal.pids; echo $G > tmp/aa.owner
sh run.sh aa_zone_low | grep -q "no reconnect" || f "1.0: AA layout is applied live"
kill -0 $G 2>/dev/null || f "1.0: AA layout must not stop the AA session"
sh run.sh aa_size_105 | grep -q "Android Auto stopped (process $G)" || f "AA size stops a live AA session"
kill -0 $G 2>/dev/null && f "the gal process must really be gone"
sh run.sh aa_size_125_quiet >/dev/null
[ "$(wc -l < root/aa_cluster.insets)" -eq 3 ] || f "insets file has 3 views"
sh run.sh aa_zone_std_quiet >/dev/null; [ ! -e root/aa_cluster.insets ] || f "standard layout removes the insets"
sleep 60 & G2=$!; echo $G2 >> gal.pids; echo $G2 > tmp/aa.owner
sh run.sh aa_reconnect $G | grep -q "session changed" || f "a request for an older session must not stop the new one"
kill -0 $G2 2>/dev/null || f "the new session must survive"
# audit F01: a process that ignores SIGTERM -> FAILED and rc != 0
sh -c 'trap "" TERM; sleep 60' & S=$!; sleep 0.3; echo $S >> gal.pids; echo $S > tmp/aa.owner
if sh run.sh aa_reconnect > out.txt; then f "a process still running after the stop request must not be success"; fi
grep -q "FAILED: Android Auto process $S still running 6 s after the stop request" out.txt || f "still-running message"
kill -9 $S 2>/dev/null || true
# audit F03: pidin gives no answer -> UNKNOWN, rc 2, nothing signalled
sleep 60 & U=$!; echo $U >> gal.pids; echo $U > mute.pids; echo $U > tmp/aa.owner
RC=0; sh run.sh aa_reconnect > out.txt || RC=$?
[ "$RC" = 2 ] || f "unknown identity rc 2 (got $RC)"
grep -q "UNKNOWN: cannot identify process $U" out.txt || f "unknown identity message"
kill -0 $U 2>/dev/null || f "an unidentified process must not be signalled"
kill $U 2>/dev/null || true; rm -f mute.pids
kill $G2 2>/dev/null || true
echo $G2 > tmp/cp.owner
sh run.sh cp_reconnect | grep -q "no phone session" || f "a non-dio_manager pid in the CarPlay owner file must not be stopped"
sleep 60 & D=$!; echo $D > dio.pids; echo $D > tmp/cp.owner
sh run.sh test_zone_low | grep -q "CarPlay stopped (process $D)" || f "test D restarts CarPlay"
echo night > tmp/mmi
sh run.sh theme_day_quiet >/dev/null; grep -qx "day  " tmp/aa_cluster_theme || f "theme day record for the AA hook before a restart"
sh run.sh theme_auto_quiet >/dev/null; grep -qx "night" tmp/aa_cluster_theme || f "theme auto record = the MMI design"
echo day > tmp/mmi; sh run.sh theme_auto_quiet >/dev/null; grep -qx "day  " tmp/aa_cluster_theme || f "theme auto record = the MMI design (day)"
rm -f tmp/mmi; sh run.sh theme_day_quiet >/dev/null; sh run.sh theme_auto_quiet >/dev/null
grep -qx "night" tmp/aa_cluster_theme || f "theme auto without a known MMI design -> night (the hook's dark default), not the old forced day"
sh run.sh theme_night_quiet >/dev/null; grep -qx "night" tmp/aa_cluster_theme || f "theme night record"
[ "$(wc -c < tmp/aa_cluster_theme)" -eq 6 ] || f "theme record is the fixed 6 bytes"
# no truncation: the record is rewritten in place (inode and size stay)
I1=$(ls -i tmp/aa_cluster_theme | cut -d' ' -f1); sh run.sh theme_day_quiet >/dev/null; I2=$(ls -i tmp/aa_cluster_theme | cut -d' ' -f1)
[ "$I1" = "$I2" ] && [ "$(wc -c < tmp/aa_cluster_theme)" -eq 6 ] || f "theme record rewritten in place"
rm -f tmp/aa.owner tmp/cp.owner
sh run.sh test_reset >/dev/null; [ -e root/mibflow_safe_low.on ] || f "test reset keeps CarPlay map zones (now a normal setting)"; sh run.sh test_zone_std >/dev/null
# 1.0.2-beta5: the GEM "always dark" switch is gone (theme NIGHT does it)
[ -e "$(dirname "$R")/mibflow_aa_dark_on.sh" ] && f "always-dark GEM script still shipped"
# 1.0.2-beta9: larger AA elements (map closer)
sh run.sh aa_size_150_quiet | grep -q "larger (150 dpi) - map closer" || f "aa_size_150 message"
[ "$(cat root/aa_cluster.dpi)" = 150 ] || f "aa_size_150 saved"
sh run.sh aa_size_180_quiet >/dev/null; [ "$(cat root/aa_cluster.dpi)" = 180 ] || f "aa_size_180 saved"
sh run.sh aa_size_220_quiet | grep -q "larger (220 dpi) - map closer" || f "aa_size_220 (zoom +3)"
[ "$(cat root/aa_cluster.dpi)" = 220 ] || f "aa_size_220 saved"
sh run.sh aa_size_105_quiet | grep -q "smaller (105 dpi)" || f "smaller message kept"
sh run.sh aa_size_125_quiet >/dev/null; [ -e root/aa_cluster.dpi ] && f "standard removes the file"
# 1.0.2: AA console keys OFF by default (on marker; a beta15-17 .off leftover is removed), RADIO key home/car, assistant defaults ON
rm -f root/mibflow_aa_console_keys.on root/mibflow_radio_key_car.on root/mibflow_siri_short.off root/mibflow_aa_assist_short.off
: > root/mibflow_aa_console_keys.off
sh run.sh aa_console_keys_on | grep -q "open the Android Auto screens" || f "aa_console_keys_on"
[ -e root/mibflow_aa_console_keys.on ] || f "aa_console_keys on marker"
[ -e root/mibflow_aa_console_keys.off ] && f "aa_console_keys old off marker removed"
sh run.sh aa_console_keys_off | grep -q "work as standard (default)" || f "aa_console_keys_off"
# 1.0.3-beta6: wireless adapter compatibility mode marker
sh run.sh adapter_compat_on | grep -q "Adapter compatibility mode ON" || f "adapter_compat_on"
[ -e root/mibflow_adapter_compat.on ] || f "adapter_compat marker"
sh run.sh adapter_compat_off | grep -q "mode OFF (default)" || f "adapter_compat_off"
[ -e root/mibflow_adapter_compat.on ] && f "adapter_compat marker removed"
[ -e root/mibflow_aa_console_keys.on ] && f "aa_console_keys on marker removed"
# 1.0.3-beta7: map in the window (Classic / Sport), levels 150/175/200/240
for lv in 150 175 200 240; do
    sh run.sh window_$lv | grep -q "Map in the cluster window: $lv%" || f "window_$lv message"
    [ "$(cat root/mibflow_window_pct)" = $lv ] || f "window_$lv saved"
done
sh run.sh window_off | grep -q "OFF (default)" || f "window_off message"
[ -e root/mibflow_window_pct ] && f "window_off removes the marker"
if sh run.sh window_250 >/dev/null 2>&1 && [ -e root/mibflow_window_pct ]; then f "250 is not a level"; fi
sed -n "/^    profile_recommended)/,/^        printf/p" run.sh | grep -q mibflow_window_pct || f "recommended clears mibflow_window_pct"
# 1.0.3-beta7: no separate RADIO action any more
sh run.sh radio_key_car 2>&1 | grep -q "car's radio" && f "radio_key_car must be gone"
sh run.sh siri_short | grep -q "car voice control" || f "siri_short first press = OFF"
[ -e root/mibflow_siri_short.off ] || f "siri off marker"
sh run.sh siri_short | grep -q "(default)" || f "siri_short back ON"
sh run.sh aa_assist_short | grep -q "car voice control" || f "aa_assist_short first press = OFF"
[ -e root/mibflow_aa_assist_short.off ] || f "aa assist off marker"
sh run.sh aa_assist_short >/dev/null; [ -e root/mibflow_aa_assist_short.off ] && f "aa assist back ON"
for m in mibflow_aa_console_keys.on mibflow_aa_console_keys.off mibflow_aa_assist_short.off mibflow_siri_short.off mibflow_radio_key_car.on; do
    sed -n "/^    profile_recommended)/,/^        printf/p" run.sh | grep -q "$m" || f "recommended clears $m"
done
# 1.0.2-beta12: every MMI CarPlay setting is in GEM (settings request file)
rm -f root/mibflow_settings.req
for a in cpset_maps_off cp_rgi_off cp_cards_hide cp_upmix_intense cp_spatial_off console_keys_on; do sh run.sh $a >/dev/null || f "$a"; done
[ "$(tr '\n' ' ' < root/mibflow_settings.req)" = "altscreen=0 rgi=0 alt_url=0 upmix=2 spatial=0 console_keys=1 " ] || f "settings requests: $(cat root/mibflow_settings.req)"
rm -f root/mibflow_settings.req
# 1.0.2-beta5: recommended settings bring the AA cluster map back to 'follows the theme'
sed -n "/^    profile_recommended)/,/^        printf/p" run.sh | grep -q "mibflow_aa_daynight.off" || f "recommended clears always-dark"
sed -n "/^    profile_recommended)/,/^        printf/p" run.sh | grep -q ": > $T/root/aa_cluster.daynight" || f "recommended sets follows-the-theme"
# 1.0 beta3/5: small views (4 separate choices), more-map in the Quick Menu, physical-size test removed, layouts 48 / 32 px
sh run.sh smallview_map >/dev/null; [ -e root/mibflow_small_cards.off ] && [ ! -e root/mibflow_small_pos ] || f "smallview_map"
sh run.sh smallview_left >/dev/null; [ ! -e root/mibflow_small_cards.off ] && [ "$(cat root/mibflow_small_pos)" = left ] || f "smallview_left"
sh run.sh smallview_right >/dev/null; [ ! -e root/mibflow_small_cards.off ] && [ "$(cat root/mibflow_small_pos)" = right ] || f "smallview_right"
sh run.sh smallview_center >/dev/null; [ ! -e root/mibflow_small_cards.off ] && [ ! -e root/mibflow_small_pos ] || f "smallview_center"
if sh run.sh test_phys_125 >/dev/null 2>&1 && [ -e root/mibflow_phys_pct ]; then f "the physical-size test is gone"; fi
sh run.sh aa_zone_low_quiet >/dev/null; [ "$(head -1 root/aa_cluster.insets)" = "145 128 350 370" ] || f "AA lower layout = 48 px"
sh run.sh aa_zone_lower_quiet >/dev/null; [ "$(head -1 root/aa_cluster.insets)" = "129 144 350 370" ] && [ -e root/mibflow_aa_zone_lower.on ] || f "AA lower layout = 32 px"
sh run.sh aa_zone_std_quiet >/dev/null; [ ! -e root/mibflow_aa_zone_lower.on ] || f "std clears lower marker"
sh run.sh test_zone_lower >/dev/null; [ -e root/mibflow_safe_lower.on ] && [ ! -e root/mibflow_safe_low.on ] || f "CP 32 px marker"
sh run.sh map_133_quiet >/dev/null; [ "$(cat root/mibflow_frame_pct)" = 133 ] || f "QM more map +33 saved"
sh run.sh map_100_quiet >/dev/null; [ ! -e root/mibflow_frame_pct ] || f "QM more map standard clears the marker"
if sh run.sh test_frame_140 >/dev/null 2>&1; then f "140 is gone"; fi
if sh run.sh test_speed_on >/dev/null 2>&1; then f "speed test is gone"; fi
if sh run.sh test_second_on >/dev/null 2>&1; then f "second maneuver test is gone"; fi
if sh run.sh waiting_luka >/dev/null 2>&1; then f "loading screen is gone"; fi
sh run.sh test_frame_115 >/dev/null; [ "$(cat root/mibflow_frame_pct)" = 115 ] || f "frame 115 saved"
sh run.sh smallview_left >/dev/null; [ "$(cat root/mibflow_small_pos)" = left ] || f "smallview left"
sh run.sh smallview_map >/dev/null; [ -e root/mibflow_small_cards.off ] || f "smallview map"
sh run.sh smallview_center >/dev/null; [ ! -e root/mibflow_small_cards.off ] && [ ! -e root/mibflow_small_pos ] || f "smallview centre"
sh run.sh test_zone_std >/dev/null; sh run.sh test_frame_100 >/dev/null; [ ! -e root/mibflow_safe_lower.on ] && [ ! -e root/mibflow_frame_pct ] || f "zones std / frame 100 clear their markers"
sh run.sh sportshift_off | grep -q "Restarting the CarPlay session" || f "sport shift restarts the session itself"
sh run.sh aa_map_off >/dev/null; true
sh run.sh cluster_plain_on | grep -q "NOT told" && [ -e root/mibflow_no_shows_instruments.on ] || f "cluster plain on"
sh run.sh test_status | grep -q "cluster plain" || f "status shows cluster plain"
sh run.sh test_reset >/dev/null; [ ! -e root/mibflow_no_shows_instruments.on ] || f "reset clears cluster plain"
sed -n "/^    profile_recommended)/,/^        printf/p" run.sh | grep -q "mibflow_no_shows_instruments.on" || f "recommended clears cluster plain"
sh run.sh cluster_plain_off | grep -q "LuKa behaviour" && [ ! -e root/mibflow_no_shows_instruments.on ] || f "cluster plain off"
echo "PASS run.sh 2.7.2 sandbox: theme + AA theme record (in place, AUTO without MMI = dark), AA size/layout, quiet variants, real stop, session binding, SIGTERM ignored = error, pidin silent = unknown/no signal, test reset"
