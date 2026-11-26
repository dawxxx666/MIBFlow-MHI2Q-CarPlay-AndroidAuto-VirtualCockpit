"""MIBFlow 1.0.1: copy everything an install/update run prints to the SD card.

One shell fragment, pasted into the entry points that start an install:
  * mod/custom.sh             (M.I.B. -> Run Custom Script, first install)
  * mod/install/custom.sh     (the installer itself; also run by the GEM update)
  * run.sh install            (GEM -> Serwis -> Aktualizacja MIBFlow z SD)
  * actions/uninstall         (1.0.2: GEM -> Serwis -> Odinstaluj, kind="uninstall")
The first one that runs exports MIBFLOW_INSTALL_LOG, so the scripts it calls
write into the same file instead of opening their own.

How it works: the script runs itself once more with its output piped through a
read loop that prints every line to the GEM screen and appends it to the log.
The exit code goes back through a small file. Nothing about the install itself
changes. At the end the file is renamed ..._OK.txt or ..._FAILED.txt (a name
without either = interrupted), and a failed run gets a few extra diagnostic lines.

1.0.2 (przemoka P5152, Jarox): a card that takes no writes (locked, read-only
mount) used to give no log at all. Now the log goes to the card when it can,
otherwise to /tmp (RAM, until the next restart); at the end a copy goes to
/mnt/app/root/mibflow_logs (the flight recorder folder, which GEM -> save logs
copies to the card; the newest 5 per kind are kept) together with last_<kind>.txt,
shown by GEM -> STAN. The card is never remounted here: the script is read from it.
A new file name every run, also when the unit's clock starts at the same time
every boot. The result line is printed for OK runs too.
"""

MARK = "# MIBFlow 1.0.1: install log on the SD card"

_HEAD = r''' (also when the install fails).
if [ -z "${MIBFLOW_INSTALL_LOG:-}" ]; then
    MFL_CARD=@CARD@
    case $MFL_CARD in ''|/mnt/*|/tmp/*|/dev/*) MFL_CARD= ;; esac
    MFL_TMP=${MIBFLOW_LOG_TMP:-/tmp}
    MFL_KEEP=${MIBFLOW_LOG_KEEP:-/mnt/app/root/mibflow_logs}
    MFL_STAMP=$(date +%Y%m%d_%H%M%S 2>/dev/null) || MFL_STAMP=
    case $MFL_STAMP in ''|*[!0-9_]*) MFL_STAMP=run$$ ;; esac
    mfl_free() {
        mfl_i=1
        mfl_n=$1/$2_$MFL_STAMP
        while [ -e "$mfl_n.txt" ] || [ -e "${mfl_n}_OK.txt" ] || [ -e "${mfl_n}_FAILED.txt" ]; do
            mfl_i=$((mfl_i + 1))
            mfl_n=$1/$2_${MFL_STAMP}_$mfl_i
            [ "$mfl_i" -lt 100 ] || break
        done
        echo "$mfl_n.txt"
    }
    MIBFLOW_INSTALL_LOG=
    MFL_WHERE=
    if [ -n "$MFL_CARD" ] && [ -d "$MFL_CARD" ] && mkdir -p "$MFL_CARD/MIBFlow_logs" 2>/dev/null; then
        MFL_F=$(mfl_free "$MFL_CARD/MIBFlow_logs" @KIND@)
        if ( : >> "$MFL_F" ) 2>/dev/null; then MIBFLOW_INSTALL_LOG=$MFL_F; MFL_WHERE="SD card"; fi
    fi
    if [ -z "$MIBFLOW_INSTALL_LOG" ] && [ -d "$MFL_TMP" ]; then
        MFL_F=$(mfl_free "$MFL_TMP" mibflow_@KIND@)
        if ( : >> "$MFL_F" ) 2>/dev/null; then MIBFLOW_INSTALL_LOG=$MFL_F; MFL_WHERE=unit; fi
    fi
    if [ -n "$MIBFLOW_INSTALL_LOG" ]; then
            export MIBFLOW_INSTALL_LOG
            MFL_RC=$MFL_TMP/mibflow_install_rc.$$   # 1.0.2: not on the card (it may stop taking writes)
            rm -f "$MFL_RC"
            MFL_REL=$(cat "$MFL_CARD/carplay/VERSION" 2>/dev/null || echo unknown)
            if [ "$MFL_WHERE" = unit ]; then
                echo "Log: no SD card that takes writes - the log is kept in the unit."
            fi
            {
                echo "MIBFlow @KIND@ log"
                echo "status: STARTED (renamed _OK / _FAILED at the end; a name without them = interrupted)"
                echo "date: $(date 2>/dev/null)"
                echo "script: $0 ${1+$*}"
                echo "card: ${MFL_CARD:-none}  log on: $MFL_WHERE"
                echo "release on card: $MFL_REL"
                echo "installed before: $(cat /mnt/app/root/hooks/mibflow_variant.txt 2>/dev/null || echo none)"
                echo "----"
            } 2>/dev/null >> "$MIBFLOW_INSTALL_LOG"
            { /bin/sh "$0" @ARGS@; echo $? > "$MFL_RC"; } 2>&1 |
            while IFS= read -r mfl_line || [ -n "$mfl_line" ]; do
                echo "$mfl_line"
                echo "$mfl_line" 2>/dev/null >> "$MIBFLOW_INSTALL_LOG"
            done
            mfl_rc=$(cat "$MFL_RC" 2>/dev/null)
            rm -f "$MFL_RC"
            case $mfl_rc in ''|*[!0-9]*) mfl_rc=1 ;; esac
            {
                echo "----"
                echo "RESULT: exit $mfl_rc"
                if [ "$mfl_rc" -ne 0 ]; then
                    echo "== install journal =="
                    cat /mnt/app/root/mibflow_install.journal 2>&1
                    echo "== transaction dir =="
                    ls -l /mnt/app/root/.mibflow-install-tx 2>&1
                    echo "== hooks =="
                    ls -l /mnt/app/root/hooks 2>&1
                    echo "== free space =="
                    df /mnt/app /mnt/system 2>&1
                    echo "== card =="
                    ls -l "${MFL_CARD:-/fs/sda0}" "${MFL_CARD:-/fs/sda0}/carplay" 2>&1
                fi
            } 2>/dev/null >> "$MIBFLOW_INSTALL_LOG"
            if [ "$mfl_rc" -eq 0 ]; then mfl_end=OK; else mfl_end=FAILED; fi
            mfl_final=${MIBFLOW_INSTALL_LOG%.txt}_$mfl_end.txt
            mv -f "$MIBFLOW_INSTALL_LOG" "$mfl_final" 2>/dev/null || mfl_final=$MIBFLOW_INSTALL_LOG
            mfl_base=${mfl_final##*/}
            sync
'''

_KEEP = r'''            if mkdir -p "$MFL_KEEP" 2>/dev/null && cp -f "$mfl_final" "$MFL_KEEP/@KIND@_${mfl_base#*@KIND@_}" 2>/dev/null; then
                mfl_k=0
                for mfl_f in $(ls -t "$MFL_KEEP"/@KIND@_*.txt 2>/dev/null); do
                    mfl_k=$((mfl_k + 1))
                    [ "$mfl_k" -le 5 ] || rm -f "$mfl_f"
                done
                echo "$mfl_end  release $MFL_REL  log $mfl_base ($MFL_WHERE)  $(date 2>/dev/null)" > "$MFL_KEEP/last_@KIND@.txt" 2>/dev/null
                sync
            fi
'''

_TAIL = r'''            echo ""
            if [ "$MFL_WHERE" = unit ]; then
                echo "Result: $mfl_end. Log kept in the unit (no SD card that takes writes)."
                echo "GEM -> MIBFlow -> Serwis -> save logs copies it to a working card (do not restart first if the install failed)."
            elif [ "$mfl_rc" -ne 0 ]; then
                echo "Install log saved on the SD card: MIBFlow_logs/$mfl_base"
                echo "Send this file (and a photo of this screen) to the MIBFlow author."
            else
                echo "Result: OK. Log on the SD card: MIBFlow_logs/$mfl_base"
            fi
            exit "$mfl_rc"
    fi
fi
'''


def snippet(card_expr, args='${1+"$@"}', kind='install', keep=True):
    """card_expr: shell expression for the card root; empty/unusable -> log kept in the unit."""
    body = _HEAD + (_KEEP if keep else '') + _TAIL
    return MARK + body.replace('@CARD@', card_expr).replace('@KIND@', kind).replace('@ARGS@', args)
