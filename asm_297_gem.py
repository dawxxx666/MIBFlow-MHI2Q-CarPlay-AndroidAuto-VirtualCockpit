# MIBFlow 1.0 beta6 GEM (exec'd after asm_296): Testowe F - CarPlay cluster display panel properties.
# LuKa (Nov 2026, #78) advertises "showsInstruments" in the cluster display panel, so the phone treats the cluster as a
# separate instrument-cluster display (complementary Maps views).  Marker mibflow_no_shows_instruments.on = the hook
# sends only "Instrument Cluster" (behaviour before that change).  CarPlay reconnects by itself.
for _n, _c in [("mibflow_cluster_plain_on.sh", "cluster_plain_on"), ("mibflow_cluster_plain_off.sh", "cluster_plain_off")]:
    (W / G / _n).write_text('#!/bin/sh\nexec /bin/sh "${0%/*}/run.sh" ' + _c + '\n')
    os.chmod(W / G / _n, 0o755)

edit(G + "/run.sh", "    sportshift_on|sportshift_off)",
     r"""    cluster_plain_on|cluster_plain_off)
        mount -uw /mnt/app 2>/dev/null
        mkdir -p /mnt/app/root || exit 1
        if [ "$ACT" = cluster_plain_on ]; then
            : > /mnt/app/root/mibflow_no_shows_instruments.on || { echo "FAILED: cannot save"; exit 1; }
            echo "DONE. TEST cluster: phone is NOT told the cluster is a separate instrument display (as before LuKa's change)."
        else
            rm -f /mnt/app/root/mibflow_no_shows_instruments.on || { echo "FAILED: cannot save"; exit 1; }
            echo "DONE. TEST cluster: LuKa behaviour (phone sees a separate instrument-cluster display)."
        fi
        sync
        mf_reconnect cp || exit 1
        ;;
    sportshift_on|sportshift_off)""")
# test_reset also clears this marker and the retired fast-guidance-off test marker
edit(G + "/run.sh", "$R/mibflow_safe_low.on $R/mibflow_safe_lower.on $R/mibflow_safe_wide $R/mibflow_safe_classic $R/mibflow_safe_sport || exit 1\n                echo \"DONE. All TEST options OFF",
     "$R/mibflow_safe_low.on $R/mibflow_safe_lower.on $R/mibflow_safe_wide $R/mibflow_safe_classic $R/mibflow_safe_sport \\\n                    $R/mibflow_no_shows_instruments.on $R/mibflow_fast_guidance_off.on /mnt/app/carplay_touchpad_absolute.on || exit 1\n                echo \"DONE. All TEST options OFF")
edit(G + "/run.sh", '        echo "NOW: more map frame ${TF}% | map zones ${TZ}"\n',
     '        TC=LuKa; [ -e $R/mibflow_no_shows_instruments.on ] && TC=plain\n'
     '        echo "NOW: more map frame ${TF}% | map zones ${TZ} | cluster ${TC}"\n')
_run = (W / G / "run.sh").read_text()
assert "cluster_plain_on|cluster_plain_off)" in _run and "mibflow_no_shows_instruments.on $R/mibflow_fast_guidance_off.on" in _run and "cluster ${TC}" in _run, \
    "asm_297_gem: a run.sh edit did not apply"
edit(G + "/actions/uninstall/custom.sh", "/mnt/app/root/mibflow_fast_guidance_off.on /mnt/app/root/mibflow_settings.req",
     "/mnt/app/root/mibflow_fast_guidance_off.on /mnt/app/root/mibflow_no_shows_instruments.on /mnt/app/root/mibflow_settings.req")
# profile_recommended also returns the cluster-panel profile to LuKa's default and drops the retired fast-OFF marker
edit(G + "/run.sh", "              /mnt/app/root/mibflow_frame_pct \\\n",
     "              /mnt/app/root/mibflow_frame_pct /mnt/app/root/mibflow_no_shows_instruments.on /mnt/app/root/mibflow_fast_guidance_off.on \\\n")
assert "mibflow_frame_pct /mnt/app/root/mibflow_no_shows_instruments.on" in (W / G / "run.sh").read_text(), "asm_297: profile_recommended edit"
# 1.0 (2026-11-17): "Wiecej mapy" and "Strefy mapy" moved to the CarPlay screen and the touchpad TOUCH experiment to
# Sterowanie, so "TESTY: wylacz wszystkie" now resets only what is still in Testowe (Altscreen) + retired markers.
# mibflow_phys_pct (old density test) stays in the reset list.  "Przywroc ustawienia zalecane" still resets everything.
import re as _re
_run = (W / G / "run.sh").read_text()
_new, _n = _re.subn(r"            test_reset\) rm -f [^\n]*\\\n[^\n]*/mnt/app/carplay_touchpad_absolute\.on \|\| exit 1\n",
                    "            test_reset) rm -f $R/mibflow_phys_pct $R/mibflow_no_shows_instruments.on $R/mibflow_fast_guidance_off.on || exit 1\n",
                    _run)
assert _n == 1, "asm_297: test_reset narrowing"
_new = _new.replace('echo "If CarPlay does not come up: GEM > Testowe > TESTY: wylacz wszystkie, then replug the iPhone." ;;',
                    'echo "If CarPlay does not come up: set it back to normal (CarPlay screen / Testowe), then replug the iPhone." ;;')
(W / G / "run.sh").write_text(_new)
# 1.0: the AA hook re-reads aa_cluster.insets during a session and sends it like a view change
# (0x8009), so the AA map layout no longer reconnects Android Auto.  Theme and size still do
# (theme: the phone drops AA on a mid-session theme change, issue #19; size: density is connect-only).
_run = (W / G / "run.sh").read_text()
for _a, _b in [('echo "DONE. AA map layout: standard."; RC=aa ;;', 'echo "DONE. AA map layout: standard - applied at once, no reconnect."; RC=none ;;'),
               ('echo "DONE. AA map layout: lower, 48 px."; RC=aa ;;', 'echo "DONE. AA map layout: lower, 48 px - applied at once, no reconnect."; RC=none ;;'),
               ('echo "DONE. AA map layout: lower, 32 px."; RC=aa ;;', 'echo "DONE. AA map layout: lower, 32 px - applied at once, no reconnect."; RC=none ;;')]:
    assert _run.count(_a) == 1, "asm_297: " + _a
    _run = _run.replace(_a, _b)
(W / G / "run.sh").write_text(_run)
# 1.0 (audit F02): the hook notices a new insets file by existence + size + mtime (seconds). Both presets
# were 48 bytes, so LOW -> LOWER within one second could be missed, and "printf >" is not atomic.
# Written via a temp file + mv (atomic), and the LOWER preset carries one extra newline (49 bytes).
_run = (W / G / "run.sh").read_text()
for _a, _b in [
    ("printf '145 128 350 370\\n145 128 510 510\\n126 128 484 394\\n' > $R/aa_cluster.insets || { echo \"FAILED: cannot save\"; exit 1; }",
     "printf '145 128 350 370\\n145 128 510 510\\n126 128 484 394\\n' > $R/aa_cluster.insets.tmp && mv -f $R/aa_cluster.insets.tmp $R/aa_cluster.insets || { echo \"FAILED: cannot save\"; exit 1; }"),
    ("printf '129 144 350 370\\n129 144 510 510\\n110 144 484 394\\n' > $R/aa_cluster.insets || { echo \"FAILED: cannot save\"; exit 1; }",
     "printf '129 144 350 370\\n129 144 510 510\\n110 144 484 394\\n\\n' > $R/aa_cluster.insets.tmp && mv -f $R/aa_cluster.insets.tmp $R/aa_cluster.insets || { echo \"FAILED: cannot save\"; exit 1; }")]:
    assert _run.count(_a) == 1, "asm_297 F02: " + _a[:40]
    _run = _run.replace(_a, _b)
(W / G / "run.sh").write_text(_run)
# 1.0 (audit F03): uninstall puts back the NavActiveIgnore jars the installer removed (backup kept by the
# installer in /mnt/app/root/mibflow_navignore_backup). A jar already present again is left alone.
edit(G + "/actions/uninstall/custom.sh", 'echo "DONE (uninstall). Pre-MIBFlow configured baseline restored',
     '''NAI_BK=/mnt/app/root/mibflow_navignore_backup
if [ -d "$NAI_BK" ]; then
    for j in NavActiveIgnore.jar navignore_audi.jar navignore_vw.jar; do
        [ -f "$NAI_BK/$j" ] || continue
        if [ -e "/mnt/app/eso/hmi/lsd/jars/$j" ]; then echo "  $j already present - backup left in $NAI_BK"; continue; fi
        if cp -p "$NAI_BK/$j" "/mnt/app/eso/hmi/lsd/jars/$j.tmp" && mv -f "/mnt/app/eso/hmi/lsd/jars/$j.tmp" "/mnt/app/eso/hmi/lsd/jars/$j"; then
            rm -f "$NAI_BK/$j"; echo "  restored $j (removed by the MIBFlow install)"
        else
            rm -f "/mnt/app/eso/hmi/lsd/jars/$j.tmp"; echo "  WARN could not restore $j - it stays in $NAI_BK"
        fi
    done
    rmdir "$NAI_BK" 2>/dev/null
fi
echo "DONE (uninstall). Pre-MIBFlow configured baseline restored''')
