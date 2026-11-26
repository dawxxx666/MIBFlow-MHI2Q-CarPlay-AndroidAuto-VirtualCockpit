#!/bin/bash
# MIBFlow 1.0.2-beta15 native build: LuKa main 2026-11-11 (91e301df) + MIBFlow native delta.
# Builds: hook NOAUDIO + hook AUDIO (+ APAC decoder) + altscreen_render + Android Auto hook/renderer (aa_port, FFmpeg).
# Output: ~/Downloads/MIBFlow_1.0.2-beta15_NATIVE_BUILT.zip  (send this file back to Claude)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
# SOURCE layout: the tree lives in ./tree (the kit calls it ./src)
[ -e src ] || ln -s tree src
IMG=qnx65-armv7-toolchain:8.5
TOOLCHAIN_SHA=baa45224f18ae6b13c2e9c77c6663bb8181eb6a1
OUTZIP="$HOME/Downloads/MIBFlow_1.0.2-beta15_NATIVE_BUILT.zip"

echo "=== MIBFlow 1.0.2-beta15 native build ==="
command -v docker >/dev/null || { echo "BLOCKED: Docker nie jest zainstalowany / not installed"; exit 1; }
docker info >/dev/null 2>&1 || { echo "BLOCKED: uruchom Docker Desktop i sprobuj ponownie"; exit 1; }

if ! docker image inspect "$IMG" >/dev/null 2>&1; then
  echo "Brak obrazu $IMG - buduje toolchain (jednorazowo, dlugo)..."
  rm -rf .qnx-toolchain-build; mkdir -p .qnx-toolchain-build
  docker run --rm -v "$HERE/.qnx-toolchain-build":/work alpine:3.20 sh -c '
    set -e; apk add --no-cache curl tar bash >/dev/null
    mkdir -p /work/src
    curl -fL --retry 3 "https://github.com/luka-dev/qnx65-armv7-toolchain/archive/'"$TOOLCHAIN_SHA"'.tar.gz" -o /work/t.tgz
    tar xzf /work/t.tgz -C /work/src --strip-components=1'
  chmod +x .qnx-toolchain-build/src/host-scripts/qnx-run.sh
  (cd .qnx-toolchain-build/src && ./host-scripts/qnx-run.sh build 8.5)
fi
docker image inspect "$IMG" >/dev/null 2>&1 || { echo "BLOCKED: brak obrazu $IMG"; exit 1; }

rm -rf out logs src/build
mkdir -p out logs

build_hook() {
  local audio=$1 name=$2
  rm -rf src/build/unprotected
  echo "=== hook $name (HOOK_AUDIO=$audio) ==="
  (cd src && QNX_TOOLCHAIN_VARIANT=8.5 HOOK_AUDIO="$audio" HOOK_WIRELESS=0 AUDIO_STATE_TRACE=0 \
      ALTSCREEN_PACE_TRACE=0 LOG_RGD_PACKET_RAW=0 bash scripts/build_hook.sh) 2>&1 | tee "logs/hook_$name.log"
  cp src/build/unprotected/libcarplay_hook.so "out/libcarplay_hook_$name.so"
  if [ "$audio" = 1 ]; then
    [ -s src/build/unprotected/libcarplay_apac.so ] || { echo "BLOCKED: brak libcarplay_apac.so"; exit 1; }
    cp src/build/unprotected/libcarplay_apac.so out/libcarplay_apac.so
  fi
}
build_hook 0 noaudio
build_hook 1 audio

echo "=== renderers ==="
(cd src && QNX_TOOLCHAIN_VARIANT=8.5 bash scripts/build_renderers.sh) 2>&1 | tee logs/renderers.log
cp src/build/altscreen_render out/altscreen_render
cp src/build/maneuver_render out/maneuver_render.red

echo "=== Android Auto (hook + renderer, builds FFmpeg: a few minutes) ==="
(cd src && QNX_TOOLCHAIN_VARIANT=8.5 bash scripts/build_aa_native.sh) 2>&1 | tee logs/aa_native.log
cp src/build/libaa_cluster_hook.so out/libaa_cluster_hook.so
cp src/build/altscreen_render_aa out/altscreen_render_aa
cp src/build/mibflow_slot out/mibflow_slot

for f in out/*; do grep -q "MIBFlow" "$f" 2>/dev/null && echo "marker OK: $f" || true; done
# 1.0.2-beta15: refuse a stale build (old sources / wrong folder)
grep -q "MIBFlow 1.0.2-beta15 red" out/maneuver_render.red || { echo "BLOCKED: maneuver_render is not the 1.0.2-beta15 build"; exit 1; }
for h in out/libcarplay_hook_noaudio.so out/libcarplay_hook_audio.so; do
  grep -q "cluster display sent to phone" "$h" || { echo "BLOCKED: $h has no VC density profile (not the 1.0.2-beta15 build)"; exit 1; }
  grep -q "mibflow_sport_shift.off" "$h" || { echo "BLOCKED: $h is not the 1.0.2-beta15 build"; exit 1; }
  grep -q "MIBFlow diag: %s" "$h" || { echo "BLOCKED: $h has no MIBFlow diag line (not the 1.0.2-beta15 build)"; exit 1; }
done
grep -q "mibflow_sport_shift.off" out/altscreen_render || { echo "BLOCKED: altscreen_render without the MIBFlow layer"; exit 1; }
grep -q "aa_cluster.unpinned" out/libaa_cluster_hook.so || { echo "BLOCKED: AA hook looks wrong"; exit 1; }
grep -q "altscreen_render.live" out/altscreen_render_aa || { echo "BLOCKED: AA renderer looks wrong"; exit 1; }
grep -q "descriptor would not survive exec" out/mibflow_slot || { echo "BLOCKED: mibflow_slot looks wrong"; exit 1; }
echo "1.0.2-beta15 markers OK"
(cd out && shasum -a 256 * > SHA256SUMS.txt && cat SHA256SUMS.txt)
cp logs/*.log out/ 2>/dev/null || true
rm -f "$OUTZIP"
(cd out && zip -q -r "$OUTZIP" .)
echo ""
echo "GOTOWE / DONE: $OUTZIP"
echo "Wyslij ten plik do Claude."
