#!/bin/sh
# MIBFlow 2.1.0 - "Diagnostyka obrazu VC": ONE summary of the Virtual Cockpit image path.
#   phone -> hook (frames, keyframe wait) -> altscreen_render (what plane 99 shows)
#   + Java (which cluster context is wanted / applied) + processes + arrow/menu program
#   + the last "Guidance OFF" measurement.
# Sources: tiny status files the components rewrite in /tmp WHILE they work (Java every 2 s,
# hook and renderer every ~2 s while frames flow).
# EVERY run takes two samples 4 s apart (also "save"):
#   - growth of the counters, never a counter merely being > 0;
#   - freshness = the file's own "written" stamp CHANGED between the samples. No clock is
#     compared across processes, so a time-zone difference or a clock step cannot fake it;
#   - "OK" only with real growth of both counters, the same hook stream (gen), all three
#     sources alive, the VC context showing the CarPlay map (80/81) and the renderer showing
#     phone video; unknown / reset / stale / switching = "NIE MOZNA OCENIC", never OK.
#   mibflow_vc_status.sh             print
#   mibflow_vc_status.sh save        write $OUTDIR/vc_status.txt (black box, monitor)
#   mibflow_vc_status.sh show_save   print and write (GEM "Diagnostyka obrazu VC")
# QNX 6.5 /bin/sh (ksh) portable subset.
T=${MIBFLOW_VC_TMP:-/tmp}            # overridable only for the host behaviour test
HS=$T/mibflow_vc_hook.status
RS=$T/mibflow_vc_render.status
JS=$T/mibflow_vc_java.status
AS=$T/mibflow_menu_action.status
FS=$T/mibflow_vc_refresh.status
MV=$T/mibflow_maneuver_variant
OUTDIR=${MIBFLOW_VC_OUT:-/mnt/app/root/mibflow_logs}
H=${MIBFLOW_VC_HOOKS:-/mnt/app/root/hooks}
GAP=4

val() {   # val <file> <key> -> value or "-" (no file / no key)
    v=-
    [ -r "$1" ] || { echo "$v"; return; }
    while IFS='=' read -r k x; do
        [ "$k" = "$2" ] && { v=$x; break; }
    done < "$1"
    echo "$v"
}
running() {   # running <process name> -> 1/0/?
    out=$(pidin -p "$1" 2>/dev/null) || { echo '?'; return; }
    n=$(echo "$out" | wc -l)
    if [ "$n" -gt 1 ]; then echo 1; else echo 0; fi
}
same_file() { [ -f "$1" ] && [ -f "$2" ] && [ "$(cksum < "$1")" = "$(cksum < "$2")" ]; }
isnum() { case "$1" in ''|*[!0-9]*) return 1 ;; *) return 0 ;; esac; }
installed_variant() {
    if same_file "$H/maneuver_render" "$H/maneuver_render.red"; then echo 'CZERWONY (LuKa + nowe menu)'
    elif [ -f "$H/maneuver_render" ]; then echo 'NIEZNANY plik maneuver_render'
    else echo 'BRAK maneuver_render'; fi
}
mr_pid() {   # pid of the running maneuver_render, "" = none, "?" = pidin unavailable
    out=$(pidin -p maneuver_render 2>/dev/null) || { echo '?'; return; }
    echo "$out" | while read -r a rest; do isnum "$a" && { echo "$a"; break; }; done
}
running_variant() {   # what the RUNNING process is; only the red 2.0.5+ program reports itself
    pid=$(mr_pid)
    if [ "$pid" = '?' ]; then echo 'nie wiadomo (brak pidin)'; return; fi
    if [ -z "$pid" ]; then echo 'NIE DZIALA'; return; fi
    if [ -r $MV ] && [ "$(val $MV pid)" = "$pid" ]; then echo "CZERWONY ($(val $MV build), pid $pid)"
    else echo "NIEPOTWIERDZONY (pid $pid nie zglosil sie: OBECNY z 1.3.4, starszy czerwony albo nieudany zapis)"; fi
}
sample() {   # -> "frames presented hookwritten renderwritten hookgen javawritten"
    echo "$(val $HS frames_from_phone) $(val $RS video_frames_presented) $(val $HS written) $(val $RS written) $(val $HS gen) $(val $JS written)"
}
growth() {   # growth <before> <after> -> number / 0 / reset / ?
    if isnum "$1" && isnum "$2"; then
        if [ "$2" -gt "$1" ]; then echo $(($2 - $1)); elif [ "$2" = "$1" ]; then echo 0; else echo reset; fi
    else echo '?'; fi
}
moved() {    # moved <before> <after> -> 0 when the "written" stamp changed (source alive)
    [ "$1" != - ] && [ "$2" != - ] && [ "$1" != "$2" ]
}
alive() { if moved "$1" "$2"; then echo tak; elif [ "$2" = - ]; then echo 'brak danych'; else echo NIE; fi; }

summary() {   # $1 = first sample (taken GAP s earlier)
    now=$(date +%H:%M:%S 2>/dev/null)
    set -- "$1" $(sample)
    first=$1; f1=$2; p1=$3; hw=$4; rw=$5; g1=$6; jw=$7
    set -- $first
    f0=${1:--}; p0=${2:--}; hw0=${3:--}; rw0=${4:--}; g0=${5:--}; jw0=${6:--}
    sess=$(val $JS phone_session); wanted=$(val $JS vc_wanted); applied=$(val $JS vc_applied)
    waitidr=$(val $HS waiting_for_idr); link=$(val $HS renderer_link)
    idrs=$(val $HS idr_requests); idrwhy=$(val $HS last_idr_reason); idrrx=$(val $HS idr_received)
    if [ -r $FS ]; then refresh="$(val $FS result) (prosby $(val $FS requests), $(val $FS written))"
    else refresh="$(val $HS last_refresh)"; fi
    show=$(val $RS showing)
    ar=$(running altscreen_render)
    grow_f=$(growth "$f0" "$f1"); grow_p=$(growth "$p0" "$p1")
    inst=$(installed_variant); runv=$(running_variant)
    echo "=== OBRAZ NA VC - PODSUMOWANIE ($now, dwa odczyty w odstepie $GAP s) ==="
    echo "1. Sesja telefonu (Java):         $sess  (raport Javy zyje: $(alive "$jw0" "$jw"), zapis $jw)"
    echo "2. VC chciany / ustawiony:         $wanted / $applied"
    echo "3. Klatki z telefonu:              razem $f1, przyrost $grow_f  (hook zyje: $(alive "$hw0" "$hw"), zapis $hw, strumien gen $g0 -> $g1)"
    echo "4. Pelna klatka (IDR):             czeka=$waitidr, odebrane=$idrrx, prosby=$idrs (ostatnia: $idrwhy)"
    echo "   Ostatnie 'Odswiez mape':        $refresh"
    echo "5. Polaczenie hook->renderer:      $link"
    echo "6. Renderer pokazuje:              $show, pokazanych razem $p1, przyrost $grow_p  (renderer zyje: $(alive "$rw0" "$rw"), zapis $rw)"
    echo "7. Procesy:                        altscreen_render=$ar"
    echo "8. Program strzalek/Quick Menu:    zainstalowany: $inst"
    echo "                                   dziala teraz:  $runv"
    case "$inst/$runv" in
        CZERWONY*/NIEPOTWIERDZONY*) echo '   UWAGA: zainstalowany CZERWONY, ale dzialajacy program sie nie potwierdzil - zrestartuj MMI i sprawdz ponownie' ;;
    esac
    echo "   Nawigacja wg CarPlay (AppState): $(val $JS nav_owner)  (tylko obserwacja, 2.1.1)"
    if [ -r /tmp/carplay_settings ]; then
        cu=$(val /tmp/carplay_settings alt_url); cl=$(val /tmp/carplay_settings alt_layout)
        case "$cu" in 0) cu='UKRYTE przy strzalkach' ;; 1) cu='WIDOCZNE zawsze' ;; esac
        case "$cl" in 0) cl='lewo' ;; 1) cl='srodek' ;; 2) cl='prawo' ;; esac
        sc='karta na srodku (LuKa)'; [ -e /mnt/app/root/mibflow_small_cards.off ] && sc='tylko mapa'
        echo "   Karty CarPlay (MMI):             $cu, polozenie $cl; male widoki: $sc"
    fi
    [ -r $AS ] && echo "9. Ostatnia akcja Quick Menu:      $(val $AS action) = $(val $AS result) ($(val $AS detail), $(val $AS written))"
    # verdict - first problem in pipeline order; liveness BEFORE any cause; unknown never OK
    if [ ! -r $JS ]; then v='BRAK DANYCH z Javy (raport nie dziala albo MMI dopiero startuje) - nie oceniam'
    elif ! moved "$jw0" "$jw"; then v="NIE MOZNA OCENIC: raport Javy nie zmienil sie w $GAP s (Java nie dziala albo raport stoi; zapis $jw)"
    elif [ "$sess" != 1 ]; then v='brak sesji CarPlay (telefon niepodlaczony)'
    elif [ "$ar" = 0 ] && [ "$(running altscreen_render_aa)" = 1 ]; then v='sesja ANDROID AUTO - ta strona dotyczy CarPlay (stan AA: GEM -> Android_Auto MIBFlow -> STAN Android Auto)'
    elif [ "$ar" = 0 ]; then v='altscreen_render NIE dziala (monitor powinien go uruchomic ponownie)'
    elif [ "$wanted" != "$applied" ]; then v="NIE MOZNA OCENIC: VC wlasnie przelacza widok (chciany: $wanted, ustawiony: $applied) - uruchom ponownie"
    else case "$applied" in
        80*|81*)
           if [ ! -r $HS ]; then v='BRAK DANYCH z hooka (telefon nie wyslal ani jednej klatki na VC albo raport nie dziala)'
           elif ! moved "$hw0" "$hw"; then
               # the hook writes only while frames arrive: not moving = no frames OR reporter dead
               v="NIE MOZNA OCENIC przyczyny: hook nie zapisal stanu w $GAP s - albo nie dostaje klatek z telefonu, albo raport nie dziala (ostatni znany stan: czeka na IDR=$waitidr, polaczenie z rendererem=$link)"
           elif [ "$grow_f" = '?' ]; then v='NIE MOZNA OCENIC: brak licznika klatek w jednym z odczytow (uruchom ponownie)'
           elif [ "$grow_f" = reset ]; then v='NIE MOZNA OCENIC: licznik klatek wyzerowany - nowy strumien w trakcie odczytu, uruchom ponownie'
           elif ! isnum "$g0" || ! isnum "$g1"; then v='NIE MOZNA OCENIC: brak numeru strumienia hooka w jednym z odczytow (uruchom ponownie)'
           elif [ "$g0" != "$g1" ]; then v="NIE MOZNA OCENIC: strumien hooka zmienil sie w trakcie pomiaru (gen $g0 -> $g1), uruchom ponownie"
           elif [ "$grow_f" = 0 ]; then
               if [ "$waitidr" = 1 ]; then v='OBRAZ STOI: hook czeka na pelna klatke (IDR), telefon jej nie przysyla'
               else v='brak NOWYCH klatek z telefonu w czasie pomiaru (obraz stoi albo mapa sie nie zmienia - porusz mapa i sprawdz ponownie)'; fi
           elif [ "$link" = 0 ]; then v='klatki przychodza, ale hook nie moze oddac ich rendererowi (polaczenie zerwane)'
           elif [ ! -r $RS ]; then v='klatki przychodza, ale BRAK DANYCH z renderera'
           elif ! moved "$rw0" "$rw"; then v="NIE MOZNA OCENIC: klatki przychodza, ale renderer nie zapisal stanu w $GAP s (nie pokazuje albo raport nie dziala)"
           elif [ "$grow_p" = '?' ]; then v='NIE MOZNA OCENIC: brak licznika pokazanych klatek w rendererze'
           elif [ "$grow_p" = reset ]; then v='NIE MOZNA OCENIC: renderer zrestartowal sie w trakcie pomiaru, uruchom ponownie'
           elif [ "$grow_p" = 0 ]; then v="klatki przychodza ($grow_f), ale renderer NIE pokazuje nowych (pokazuje: $show)"
           elif [ "$show" != phone-video ]; then v="klatki przychodza, ale renderer pokazuje: $show (nie obraz z telefonu)"
           else v="OK - w $GAP s $grow_f nowych klatek z telefonu, $grow_p pokazanych, ten sam strumien hooka (gen $g1), Java/hook/renderer zyja, VC: $applied"
           fi ;;
        82*) v='VC pokazuje MAPE AUDI ze strzalkami CarPlay (rolka na Audi) - obraz z telefonu nie jest wyswietlany, nie oceniam' ;;
        74*) v='VC pokazuje mape Audi (rolka na Audi albo "Maps on Cluster" WYL. w MMI)' ;;
        -1*|-) v='VC jeszcze nie przelaczony na CarPlay (kontekst nie potwierdzony)' ;;
        *) v="NIE MOZNA OCENIC: nieznany widok VC ($applied)" ;;
    esac
    fi
    echo "WERDYKT: $v"
    echo '=== SUROWE DANE ==='
    for f in $JS $HS $FS $RS $AS $MV; do echo "--- $f"; cat "$f" 2>/dev/null || echo '(brak)'; done
}

mode=${1:-show}
first=$(sample)
sleep $GAP
if [ "$mode" = save ] || [ "$mode" = show_save ]; then
    mkdir -p "$OUTDIR" 2>/dev/null
    tmpf="$OUTDIR/vc_status.txt.new.$$"
    if summary "$first" > "$tmpf" 2>&1; then
        [ "$mode" = show_save ] && cat "$tmpf"
        mv -f "$tmpf" "$OUTDIR/vc_status.txt" 2>/dev/null || rm -f "$tmpf"
    else
        rm -f "$tmpf"
        [ "$mode" = show_save ] && summary "$first"
    fi
    exit 0
fi
summary "$first"
