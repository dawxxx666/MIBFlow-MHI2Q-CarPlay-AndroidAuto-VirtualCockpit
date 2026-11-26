#!/bin/sh
# 1.0: release gate for the host C tests of the SOURCE package (AA UiConfig + AA tee telemetry).
# Exit status 0 only when every test passed. usage: sh tests/test_host_c.sh [tree]
HERE=$(cd "$(dirname "$0")" && pwd)
rc=0
for t in test_aa_uiconfig.sh test_aa_tee_stats.sh; do
    echo "=== $t"
    sh "$HERE/$t" "$@" || { echo "FAIL $t"; rc=1; }
done
[ "$rc" = 0 ] && echo "PASS host C tests" || echo "FAIL host C tests"
exit $rc
