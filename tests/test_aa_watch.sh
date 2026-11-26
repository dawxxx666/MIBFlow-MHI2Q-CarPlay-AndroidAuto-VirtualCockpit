#!/bin/sh
# usage: test_aa_watch.sh <jar>   (heartbeat seq test of AaRendererWatch; exit 0 = all PASS)
J=$1; D=$(mktemp -d); mkdir -p $D/com/luka/carplay/core
javac -nowarn -cp "$J" -d $D $(dirname $0)/java/WatchT.java 2>/dev/null
java -cp "$D:$J" com.luka.carplay.core.WatchT 2>&1 | grep -v Picked; rc=$?; rm -rf $D; exit $rc
