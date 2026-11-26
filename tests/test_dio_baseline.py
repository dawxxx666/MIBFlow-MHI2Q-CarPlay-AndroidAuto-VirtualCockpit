#!/usr/bin/env python3
"""1.0.1: rebuild of the stock dio_manager.json baseline after MIBSI (installer functions, dash).
Real patched file from the car (log 018) -> baseline = known stock; any change outside the
message lists, a lost stock ID or a damaged known file -> refused."""
import os, shutil, subprocess, sys, tempfile
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH = "/usr/bin/dash" if os.path.exists("/usr/bin/dash") else "/bin/sh"
src = open(os.path.join(K, "payload/install_custom.sh")).read()
funcs = src[src.index("DIO_KNOWN_STOCK_CKSUM="):src.index("# 1.0.1: MIBSI (another CarPlay cluster mod)")]
STOCK = os.path.join(K, "payload/ncm/stock/dio_manager.json.P5092_MU1329")
CAR = os.path.join(K, "tests/fixtures/dio_manager.patched_car018.json")
bad = []
def case(name, cur_text, expect_ok, damage_known=False):
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(os.path.join(t, "res/ncm/stock"))
        kn = os.path.join(t, "res/ncm/stock/dio_manager.json.P5092_MU1329")
        shutil.copy(STOCK, kn)
        if damage_known: open(kn, "a").write("x\n")
        cur = os.path.join(t, "cur.json"); open(cur, "w").write(cur_text)
        open(os.path.join(t, "f.sh"), "w").write(funcs + "\nrebuild_dio_baseline\n")
        r = subprocess.run([SH, os.path.join(t, "f.sh")], env=dict(os.environ, RES=t + "/res", DIO=cur),
                           capture_output=True, text=True)
        bk = cur + ".carplay-stock"
        ok = r.returncode == 0 and os.path.exists(bk) and open(bk).read() == open(STOCK).read()
        refused = r.returncode != 0 and not os.path.exists(bk)
        good = ok if expect_ok else refused
        print(("PASS " if good else "FAIL ") + name)
        if not good: bad.append(name); print(r.stdout, r.stderr)
car = open(CAR).read()
case("real patched file from the car -> stock baseline", car, True)
case("change outside the lists -> refused", car.replace('"ppsPath":"/ramdisk/pps/device"', '"ppsPath":"/x"'), False)
case("stock ID removed -> refused", car.replace('"0x4C05",', '').replace(',"0x4C05"', ''), False)
case("damaged known file -> refused", car, False, damage_known=True)
print("dio_baseline: " + ("OK" if not bad else "FAIL %d" % len(bad)))
sys.exit(1 if bad else 0)
