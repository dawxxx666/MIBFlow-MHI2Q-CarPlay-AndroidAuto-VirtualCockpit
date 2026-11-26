#!/bin/bash
# MIBFlow 2.0.x: build carplay_hook.jar from SOURCE/tree (Java 1.4 bytecode, as the MMI needs).
#   JAVA8_HOME=/path/to/jdk8  LUKA_STOCK_JAR=/path/to/US_MU1316_lsd.jar  ./build_jar.sh out.jar "MIBFlow 2.0.1"
# LUKA_STOCK_JAR is Audi's stock lsd jar, NOT redistributed here: take java_stock/US_MU1316_lsd.jar
# from LuKa's repository (github.com/luka-dev/mib2q-carplay-rgi, tag MHI2Q-2026-11-04, commit 8c738816; the stock jar is unchanged since df73e061).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); R=$HERE/tree
OUT=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); BID=${2:-unknown}
J8=${JAVA8_HOME:?set JAVA8_HOME to a JDK 8}/bin
STOCK=${LUKA_STOCK_JAR:?set LUKA_STOCK_JAR (see header)}
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
mkdir -p "$W/src" "$W/cls" "$W/gen/com/luka/carplay/core"
cp -R "$R/java_patch/." "$W/src/"
find "$W/src" -name '*.java' | grep -v '/com/luka/carplay/core/CarPlayApp.java$' > "$W/list"
sed "s/@BUILD_ID@/$BID/g" "$R/java_patch/com/luka/carplay/core/CarPlayApp.java" > "$W/gen/com/luka/carplay/core/CarPlayApp.java"
echo "$W/gen/com/luka/carplay/core/CarPlayApp.java" >> "$W/list"
CP=$STOCK:$R/toolchain/java/org.osgi.framework-1.10.0.jar:$R/toolchain/java/org.osgi.util.tracker-1.5.4.jar
"$J8/javac" -nowarn -encoding UTF-8 -source 1.4 -target 1.4 -cp "$CP" -sourcepath "$W/gen:$W/src" -d "$W/cls" -Xlint:-options @"$W/list"
[ -d "$R/java_resources" ] && cp -R "$R/java_resources/." "$W/cls/"
[ -d "$R/mibflow_classes" ] && cp -R "$R/mibflow_classes/." "$W/cls/"
(cd "$W/cls" && "$J8/jar" cf "$OUT" .)
echo "built $OUT"
