#!/bin/bash
# MIBFlow 2.4.0: build the Android Auto native parts (aa_port/, from kamgurgul/mib2q-carplay,
# GPL-3.0-or-later) in the qnx65-armv7-toolchain Docker image:
#   build/libaa_cluster_hook.so   LD_PRELOADed into gal (aa_startup.sh)
#   build/altscreen_render_aa     Android Auto cluster video renderer (FFmpeg H.264 + OMX)
# A minimal static FFmpeg 6.1.5 (H.264 decoder + parser only) is downloaded inside the container
# (sha256-checked) and built under a container-local path.
#   QNX_TOOLCHAIN_VARIANT=8.5 ./scripts/build_aa_native.sh
set -e
IMG="qnx65-armv7-toolchain:${QNX_TOOLCHAIN_VARIANT:-latest}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
FFMPEG_VERSION="${FFMPEG_VERSION:-6.1.5}"
FFMPEG_SHA256="${FFMPEG_SHA256:-b8c8e926b948c14df1264cd0beac1c773df9170ac9cac97bdf1275cd3d385902}"
mkdir -p "$PROJECT_DIR/build"
docker image inspect "$IMG" >/dev/null 2>&1 || { echo "ERROR: docker image '$IMG' not found."; exit 1; }
echo "=== Android Auto native build (Docker $IMG) ==="

docker run --rm --platform=linux/amd64 \
  -e FFMPEG_VERSION="$FFMPEG_VERSION" -e FFMPEG_SHA256="$FFMPEG_SHA256" \
  -v "$PROJECT_DIR":/src "$IMG" bash -c '
  set -e
  export PATH=/opt/qnx650/host/linux/x86/usr/bin:$PATH
  export QNX_HOST=/opt/qnx650/host/linux/x86 QNX_TARGET=/opt/qnx650/target/qnx6
  CC=arm-unknown-nto-qnx6.5.0eabi-gcc
  AR=arm-unknown-nto-qnx6.5.0eabi-ar
  NM=arm-unknown-nto-qnx6.5.0eabi-nm
  CFLAGS_TARGET="-D_QNX_SOURCE -march=armv7-a -mfloat-abi=softfp -mfpu=vfpv3-d16 -O2"

  # ---------------- hook ----------------
  SONAME=libaa_cluster_hook.so
  cd /src/aa_port/aa_hook
  $CC -shared -fPIC -O2 -g -std=gnu99 -Wall -fvisibility=hidden \
      aa_hook.c aa_tee.c aa_navxlate.c aa_trip.c aa_uiconfig.c aa_yield.c \
      -Wl,-soname,$SONAME -Wl,--version-script=/src/aa_port/aa_hook/aa_hook.exports.map \
      -lsocket -o /tmp/$SONAME
  awk "/global:/{g=1;next} /local:/{g=0} g{gsub(/[;[:space:]]/,\"\"); if(length) print}" \
      /src/aa_port/aa_hook/aa_hook.exports.map | sort > /tmp/exports_expected
  $NM -D --defined-only /tmp/$SONAME | awk "NF >= 3 { print \$3 }" | sort > /tmp/exports_actual
  diff -u /tmp/exports_expected /tmp/exports_actual || { echo "REJECTED: dynamic exports differ from the allowlist"; exit 1; }
  n=$($NM /tmp/$SONAME 2>/dev/null | grep -ci emutls || true)
  [ "$n" = "0" ] || { echo "REJECTED: $n emutls symbols present"; exit 1; }
  cp /tmp/$SONAME /src/build/$SONAME
  echo "hook OK"

  # ---------------- minimal static FFmpeg ----------------
  FF=/opt/ffmpeg-qnx
  mkdir -p "$FF"
  TAR="$FF/ffmpeg-$FFMPEG_VERSION.tar.gz"
  DIR="$FF/ffmpeg-$FFMPEG_VERSION"
  CACHE="/src/build/ffmpeg-$FFMPEG_VERSION.tar.gz"
  if [ ! -f "$TAR" ] && [ -f "$CACHE" ] && echo "$FFMPEG_SHA256  $CACHE" | sha256sum -c - >/dev/null 2>&1; then cp "$CACHE" "$TAR"; fi
  if [ ! -f "$TAR" ]; then curl -fL --retry 3 "https://ffmpeg.org/releases/ffmpeg-$FFMPEG_VERSION.tar.gz" -o "$TAR"; fi
  echo "$FFMPEG_SHA256  $TAR" | sha256sum -c -
  [ -f "$CACHE" ] || cp "$TAR" "$CACHE"
  if [ ! -f "$DIR/configure" ]; then rm -rf "$DIR"; mkdir -p "$DIR"; tar xf "$TAR" -C "$DIR" --strip-components=1; fi
  if [ ! -f "$DIR/libavcodec/libavcodec.a" ]; then
    ( cd "$DIR" && ./configure \
        --cc="$CC" --ar="$AR" --ld="$CC" --arch=arm --target-os=qnx \
        --enable-cross-compile --disable-asm --disable-debug --disable-doc \
        --disable-programs --disable-avdevice --disable-avformat --disable-swresample \
        --disable-swscale --disable-postproc --disable-avfilter --disable-network \
        --disable-everything \
        --enable-decoder=h264 --enable-parser=h264 \
        --extra-cflags="-include stddef.h $CFLAGS_TARGET" \
      && make -j"$(nproc)" )
  fi

  # ---------------- AA renderer ----------------
  cd /src/aa_port/altscreen_render
  ABI_INCLUDE=/src/toolchain/qnx65-abi/include
  SRCS="main.c decode.c view.c video_gles.c omx_probe.c hw_decode.c ../common/cluster_surface.c"
  gen_stub(){ local so="$1" rx="$2"; shift 2
    grep -rhoE "$rx" "$@" 2>/dev/null | sort -u | sed "s/.*/int &(){return 0;}/" > /tmp/st_$so.c
    $CC -shared -fPIC -Wl,-soname,"$so" /tmp/st_$so.c -o /tmp/"$so"
  }
  gen_stub libscreen.so.1 "\bscreen_[a-z_]+"       $SRCS
  gen_stub libEGL.so.1    "\begl[A-Z][A-Za-z0-9]+"  $SRCS
  gen_stub libGLESv2.so.1 "\bgl[A-Z][A-Za-z0-9]+"   $SRCS
  $CC $CFLAGS_TARGET -std=gnu99 -Wall -D__QNX__ -DPLATFORM_QNX \
      -fdata-sections -ffunction-sections \
      -I. -I../common -I"$ABI_INCLUDE" -I"$DIR" \
      $SRCS \
      "$DIR/libavcodec/libavcodec.a" "$DIR/libavutil/libavutil.a" \
      -o /tmp/altscreen_render_aa \
      -Wl,--gc-sections -Wl,--allow-shlib-undefined \
      -L/tmp -l:libscreen.so.1 -l:libEGL.so.1 -l:libGLESv2.so.1 -lsocket -lm
  m=$(arm-unknown-nto-qnx6.5.0eabi-readelf -h /tmp/altscreen_render_aa | awk -F: "/Machine/{print \$2}" | tr -d " ")
  echo "altscreen_render_aa: machine=$m"
  [ "$m" = ARM ] || exit 1
  cp /tmp/altscreen_render_aa /src/build/altscreen_render_aa

  # MIBFlow 2.5.0: the cluster-screen slot program (no dependencies besides libsocket)
  $CC $CFLAGS_TARGET -std=gnu99 -Wall -Wextra -Werror -O2 \
      /src/mibflow_native/mibflow_slot.c -o /tmp/mibflow_slot -lsocket
  m=$(arm-unknown-nto-qnx6.5.0eabi-readelf -h /tmp/mibflow_slot | awk -F: "/Machine/{print \$2}" | tr -d " ")
  echo "mibflow_slot: machine=$m"
  [ "$m" = ARM ] || exit 1
  cp /tmp/mibflow_slot /src/build/mibflow_slot
'
test -s "$PROJECT_DIR/build/libaa_cluster_hook.so" && test -s "$PROJECT_DIR/build/altscreen_render_aa" && test -s "$PROJECT_DIR/build/mibflow_slot"
echo "built: build/libaa_cluster_hook.so build/altscreen_render_aa build/mibflow_slot"
