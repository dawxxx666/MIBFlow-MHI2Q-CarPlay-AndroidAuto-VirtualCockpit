#!/bin/sh
# 1.0: host test of the AA tee keyframe telemetry (aa_tee.c). usage: test_aa_tee_stats.sh [tree]  (default: ../tree)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
if [ -n "${1:-}" ]; then TR=$1; elif [ -f "$HERE/../tree/tests/aa_tee_stats_test.c" ]; then TR=$HERE/../tree; else TR=/home/claude/lk_new; fi
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
cc -std=c99 -D_POSIX_C_SOURCE=200809L -Wall -pthread -I"$TR/aa_port/aa_hook" -I"$TR/aa_port/common" "$TR/tests/aa_tee_stats_test.c" -o "$O/t"
"$O/t" > "$O/out.txt" 2>&1 || { cat "$O/out.txt"; echo "FAIL aa_tee_stats"; exit 1; }
tail -1 "$O/out.txt"
