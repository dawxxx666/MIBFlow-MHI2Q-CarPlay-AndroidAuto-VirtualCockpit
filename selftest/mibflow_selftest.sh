#!/bin/sh
# MIBFlow self-test (1.0.3-beta1).  READ ONLY: it changes nothing on the unit.
#   mibflow_selftest.sh installed     after an install / update (GEM -> MIBFlow -> Serwis -> Test instalacji)
#   mibflow_selftest.sh uninstalled   after "Odinstaluj MIBFlow" (the uninstaller runs it itself at the end;
#                                     by hand: sh <card>/mod/selftest.sh uninstalled)
# Prints PASS / FAIL / INFO lines and "SELFTEST <mode>: PASS n FAIL m"; exit 0 only without FAIL.
# References written by the installer (install_custom.sh, before the commit):
#   /mnt/app/root/hooks/mibflow_selftest.ref   I <crc> <size> <path>   every file the install wrote
#   /mnt/app/root/mibflow_stock.ref            S <crc> <size> <path>   stock content from the backups
# The uninstaller moves the stock reference to /tmp (RAM) so this check still has it after uninstall.
# MIBFLOW_ROOT (tests only) prefixes every unit path.
R=${MIBFLOW_ROOT:-}
MODE=${1:-installed}
P=0
F=0
ok() { P=$((P+1)); echo "PASS $*"; }
bad() { F=$((F+1)); echo "FAIL $*"; }
info() { echo "INFO $*"; }
sum() { set -- $(cksum "$1" 2>/dev/null); echo "${1:-none} ${2:-none}"; }
# 1.0.3-beta5 (emulator): no helper error may turn into a PASS.  has <fixed text> <file>:
# 0 = found, 1 = not found, 2 = file unreadable or grep failed (callers report FAIL for 2).
# Only plain grep -q (QNX grep has no -m/-o/-P, no \| in basic patterns).
has() {
    [ -r "$2" ] || return 2
    grep -q "$1" "$2"
    case $? in 0) return 0 ;; 1) return 1 ;; *) return 2 ;; esac
}
# first_line <file>: the first line, read by the shell itself (no head/sed)
first_line() { fl_l=; [ -r "$1" ] && IFS= read -r fl_l < "$1"; echo "$fl_l"; }

HOOKS=$R/mnt/app/root/hooks
SI=$R/mnt/system/etc/eso/production/smartphone_integrator.json
DIO=$R/mnt/system/etc/eso/production/dio_manager.json
JR=$R/mnt/app/root/mibflow_install.journal
TXD=$R/mnt/app/root/.mibflow-install-tx
ESD=$R/mnt/app/eso/hmi/engdefs/mib2q-carplay.esd
GEMD=$R/mnt/app/eso/hmi/engdefs/scripts/carplay
IREF=$HOOKS/mibflow_selftest.ref
SREF=$R/mnt/app/root/mibflow_stock.ref
[ -r "$SREF" ] || SREF=$R/tmp/mibflow_stock.ref
# files MIBFlow patches in place; the stock copy sits next to them
PATCHED="$SI $DIO $R/mnt/app/eso/bin/apps/smartphone_integrator $R/mnt/app/eso/lib/libairplay.so $R/mnt/app/armle/usr/sbin/mcd $R/mnt/system/etc/mcd.conf $R/mnt/system/etc/scripts/startncm.sh $R/mnt/system/etc/usblauncher_otg.lua"

case $MODE in
installed)
    echo "MIBFlow self-test (installed): $(cat "$HOOKS/mibflow_variant.txt" 2>/dev/null || echo 'no variant file')"
    if [ -e "$JR" ]; then bad "install journal still open: $(first_line "$JR") (an install was interrupted)"
    else ok "install journal closed (COMMITTED)"; fi
    if [ -d "$TXD" ]; then bad "transaction snapshot left in $TXD"; else ok "no transaction snapshot left"; fi
    L=$R/mnt/app/root/mibflow_logs/last_install.txt
    if [ -e "$L" ]; then
        li=$(first_line "$L")
        case $li in
            OK*) ok "last install/update: $li" ;;
            '') bad "last install record unreadable or empty: ${L#$R}" ;;
            *) bad "last install/update: $li" ;;
        esac
    else info "no last install record (installed before 1.0.3-beta1)"; fi
    if [ -r "$IREF" ]; then
        n=0; nb=0
        while read -r t c s p; do
            [ "$t" = I ] || continue
            n=$((n+1))
            if [ "$(sum "$R$p")" != "$c $s" ]; then nb=$((nb+1)); bad "changed or missing since the install: $p"; fi
        done < "$IREF"
        [ "$nb" = 0 ] && ok "all $n files written by the install are unchanged"
    else
        bad "no install record $IREF (installed before 1.0.3-beta1? update from SD writes it)"
    fi
    has carplay_startup.sh "$SI"
    case $? in
        0) ok "smartphone_integrator.json starts MIBFlow (carplay child)" ;;
        1) bad "smartphone_integrator.json does not start MIBFlow" ;;
        *) bad "cannot read ${SI#$R}" ;;
    esac
    for f in $PATCHED; do
        if [ -e "$f.carplay-stock" ]; then
            if [ "$(sum "$f")" = "none none" ] || [ "$(sum "$f.carplay-stock")" = "none none" ]; then bad "cannot read (cksum failed): ${f#$R} or its backup"
            elif [ "$(sum "$f")" != "$(sum "$f.carplay-stock")" ]; then ok "patched, stock backup kept: ${f#$R}"
            else bad "same as its stock backup (patch missing): ${f#$R}"; fi
        else
            info "not patched on this unit (no backup; the installer skips what it does not recognise): ${f#$R}"
        fi
    done
    for f in $R/mnt/system/etc/pf.conf $R/mnt/system/etc/pf.ecm0.conf $R/mnt/system/etc/pf.mlan0.conf; do
        [ -e "$f.mibflow-stock" ] || continue
        if [ "$(sum "$f")" != "$(sum "$f.mibflow-stock")" ]; then ok "firewall file opened for the map/audio ports: ${f#$R}"
        else info "firewall file already allowed the ports: ${f#$R}"; fi
    done
    # 1.0.3-beta5: the label is read by the shell (QNX grep has no -m); an empty label is a FAIL
    gl=
    if [ -r "$ESD" ]; then
        while IFS= read -r gl_x; do
            case $gl_x in *'label "MIBFlow '*) gl=${gl_x#*label \"}; gl=${gl%\"}; break ;; esac
        done < "$ESD"
    fi
    if [ -z "$gl" ]; then bad "GEM page missing, unreadable or without a MIBFlow label: ${ESD#$R}"
    elif [ ! -f "$GEMD/run.sh" ]; then bad "GEM page scripts missing: ${GEMD#$R}/run.sh"
    else ok "GEM page: $gl"; fi
    ;;
uninstalled)
    echo "MIBFlow self-test (after uninstall)"
    nr=0
    for f in libcarplay_hook_noaudio.so libcarplay_hook_audio.so libcarplay_apac.so altscreen_render carplay_startup.sh aa_startup.sh libaa_cluster_hook.so altscreen_render_aa carplay_monitor.sh; do
        [ -e "$HOOKS/$f" ] && { nr=$((nr+1)); bad "runtime file still installed: ${HOOKS#$R}/$f"; }
    done
    [ "$nr" = 0 ] && ok "MIBFlow runtime (hooks, renderers, startup scripts) removed"
    if [ -d "$HOOKS" ]; then
        lf=
        for f in "$HOOKS"/* ; do [ -e "$f" ] && lf="$lf ${f##*/}"; done
        [ -n "$lf" ] && info "left in ${HOOKS#$R} (not MIBFlow's or kept on purpose):$lf"
    fi
    if [ -e "$JR" ] || [ -d "$TXD" ]; then bad "install journal / snapshot left behind"; else ok "no install journal left"; fi
    has carplay_startup.sh "$SI"; u1=$?
    has aa_startup.sh "$SI"; u2=$?
    if [ "$u1" = 2 ] || [ "$u2" = 2 ]; then bad "cannot read ${SI#$R}"
    elif [ "$u1" = 0 ] || [ "$u2" = 0 ]; then bad "smartphone_integrator.json still starts MIBFlow"
    else ok "smartphone_integrator.json no longer starts MIBFlow"; fi
    if [ -r "$SREF" ]; then
        n=0; nb=0
        while read -r t c s p; do
            [ "$t" = S ] || continue
            n=$((n+1))
            if [ "$(sum "$R$p")" != "$c $s" ]; then nb=$((nb+1)); bad "not back to stock: $p"; fi
        done < "$SREF"
        [ "$nb" = 0 ] && ok "all $n patched files are back to stock"
    else
        info "no stock record (installed before 1.0.3-beta1): only leftovers are checked"
    fi
    for f in $PATCHED; do
        [ -e "$f.carplay-stock" ] && bad "stock backup left behind: ${f#$R}.carplay-stock"
    done
    [ -f "$ESD" ] && info "GEM page still present (removed separately: Serwis -> Usun tylko menu MIBFlow)"
    ;;
*)
    echo "usage: mibflow_selftest.sh installed|uninstalled"; exit 2 ;;
esac
echo "SELFTEST $MODE: PASS $P FAIL $F"
[ "$F" = 0 ]
