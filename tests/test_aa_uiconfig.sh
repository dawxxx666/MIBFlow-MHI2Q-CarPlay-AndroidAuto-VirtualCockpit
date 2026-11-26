#!/bin/sh
# 1.0 beta4: kamgurgul's host test of aa_uiconfig.c (UiConfig bytes, presets, theme, turn card) against OUR tree.
# usage: test_aa_uiconfig.sh [tree]   (default: ../tree of the SOURCE package)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
if [ -n "${1:-}" ]; then TR=$1; elif [ -f "$HERE/../tree/tests/aa_uiconfig_test.c" ]; then TR=$HERE/../tree; else TR=/home/claude/lk_new; fi
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
cc -rdynamic -std=gnu99 -O1 -Wall -Wextra -Wno-unused-function "-DAA_VIEW_PATH=\"$O/aa_view\"" "-DAA_FILE_INSETS=\"$O/aa_insets\"" \
   "-DAA_FILE_DPI=\"$O/aa_dpi\"" "-DAA_FILE_FPS=\"$O/aa_fps\"" "-DAA_THEME_PATH=\"$O/aa_theme\"" -I"$TR/aa_port" -I"$TR/aa_port/aa_hook" "$TR/tests/aa_uiconfig_test.c" -ldl -o "$O/t"
# 1.0 (reaudit F05): the program's own exit status decides; no pipe can hide an assert
( cd "$O" && ./t > out.txt 2>&1 ) || { cat "$O/out.txt"; echo "FAIL aa_uiconfig"; exit 1; }
tail -1 "$O/out.txt" | cut -c1-60
echo "PASS aa_uiconfig"
