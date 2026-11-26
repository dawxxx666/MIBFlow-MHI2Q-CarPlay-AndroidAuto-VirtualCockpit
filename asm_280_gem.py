# MIBFlow 1.0 beta2: public (GitHub) installs never put factory binaries or crash dumps into the log set.
# The installer of a public package writes /mnt/app/root/mibflow_public.on (private: removes it).
# Then "save complete logs" skips libairplay.so, gal, libautoreceiver.so and the core dumps (their list
# with CRC/size stays), so a log folder from a public install can be shared without Harman/Google code.
_LOG = G + "/actions/logging/custom.sh"
edit(_LOG, 'if [ ! -f "$BASE/hwdec/libairplay.so" ]; then',
     'if [ ! -e /mnt/app/root/mibflow_public.on ] && [ ! -f "$BASE/hwdec/libairplay.so" ]; then   # 1.0: never in public installs')
edit(_LOG, 'if [ ! -f "$BASE/aa/gal" ]; then',
     'if [ ! -e /mnt/app/root/mibflow_public.on ] && [ ! -f "$BASE/aa/gal" ]; then   # 1.0: never in public installs')
edit(_LOG, '''for f in "$CORE"/*; do
    [ -f "$f" ] && [ -s "$f" ] || continue
    p=$PREV/core/${f##*/}''', '''for f in "$CORE"/*; do
    [ -e /mnt/app/root/mibflow_public.on ] && break   # 1.0: public install - list only (core_index.txt), no dumps
    [ -f "$f" ] && [ -s "$f" ] || continue
    p=$PREV/core/${f##*/}''')
_l = (W / _LOG).read_text()
assert _l.count("mibflow_public.on") == 3, "asm_280_gem: log edits did not apply"
