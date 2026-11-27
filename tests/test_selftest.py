"""1.0.3-beta1: selftest/mibflow_selftest.sh on a fake unit tree (MIBFLOW_ROOT)."""
import os, subprocess, sys, tempfile
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(KIT, "selftest", "mibflow_selftest.sh")
fails = 0
def check(c, m):
    global fails
    print(("PASS " if c else "FAIL ") + m); fails += 0 if c else 1
def w(root, p, t):
    q = root + p; os.makedirs(os.path.dirname(q), exist_ok=True)
    open(q, "w").write(t)
def ck(root, p):
    o = subprocess.run(["cksum", root + p], stdout=subprocess.PIPE, text=True).stdout.split()
    return "%s %s" % (o[0], o[1])
def run(root, mode):
    r = subprocess.run(["/bin/sh", S, mode], env=dict(os.environ, MIBFLOW_ROOT=root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return r.returncode, r.stdout
SI = "/mnt/system/etc/eso/production/smartphone_integrator.json"
DIO = "/mnt/system/etc/eso/production/dio_manager.json"
LIB = "/mnt/app/eso/lib/libairplay.so"
with tempfile.TemporaryDirectory() as root:
    w(root, SI, '{"carplay": "/mnt/app/root/hooks/carplay_startup.sh"}'); w(root, SI + ".carplay-stock", '{"carplay": "stock"}')
    w(root, DIO, "dio patched"); w(root, DIO + ".carplay-stock", "dio stock")
    w(root, LIB, "lib patched"); w(root, LIB + ".carplay-stock", "lib stock")
    w(root, "/mnt/app/root/hooks/carplay_startup.sh", "start"); w(root, "/mnt/app/root/hooks/mibflow_variant.txt", "MIBFlow 1.0.3-beta1")
    w(root, "/mnt/app/eso/hmi/engdefs/mib2q-carplay.esd", 'label "MIBFlow 1.0.3 beta1"\n'); w(root, "/mnt/app/eso/hmi/engdefs/scripts/carplay/run.sh", "x")
    w(root, "/mnt/app/root/mibflow_logs/last_install.txt", "OK  release 1.0.3-beta1")
    ref = "".join("I %s %s\n" % (ck(root, p), p) for p in (DIO, LIB, "/mnt/app/root/hooks/carplay_startup.sh"))
    w(root, "/mnt/app/root/hooks/mibflow_selftest.ref", ref)
    w(root, "/mnt/app/root/mibflow_stock.ref", "".join("S %s %s\n" % (ck(root, p + ".carplay-stock"), p) for p in (SI, DIO, LIB)))
    rc, out = run(root, "installed")
    check(rc == 0 and "\nFAIL " not in "\n" + out and "SELFTEST installed: PASS" in out, "installed: all PASS\n" + out)
    w(root, LIB, "lib changed")
    rc, out = run(root, "installed")
    check(rc == 1 and "changed or missing since the install: " + LIB in out, "installed: a changed file FAILs")
    w(root, "/mnt/app/root/mibflow_install.journal", "PAYLOAD_DONE\n")
    rc, out = run(root, "installed")
    check(rc == 1 and "install journal still open: PAYLOAD_DONE" in out, "installed: open journal FAILs")
    # uninstall: restore stock, remove runtime, keep the stock ref in /tmp only
    for p in (SI, DIO, LIB):
        os.replace(root + p + ".carplay-stock", root + p)
    os.remove(root + "/mnt/app/root/hooks/carplay_startup.sh"); os.remove(root + "/mnt/app/root/mibflow_install.journal")
    os.makedirs(root + "/tmp"); os.replace(root + "/mnt/app/root/mibflow_stock.ref", root + "/tmp/mibflow_stock.ref")
    rc, out = run(root, "uninstalled")
    check(rc == 0 and "all 3 patched files are back to stock" in out and "\nFAIL " not in "\n" + out, "uninstalled: all PASS\n" + out)
    w(root, DIO, "dio patched")
    rc, out = run(root, "uninstalled")
    check(rc == 1 and "not back to stock: " + DIO in out, "uninstalled: a file not restored FAILs")
    # 1.0.3-beta5: helper problems are FAILs, never an empty PASS
    os.remove(root + SI)
    rc, out = run(root, "uninstalled")
    check(rc == 1 and "cannot read" in out, "uninstalled: unreadable SI json -> FAIL, not PASS")
    w(root, SI, '{}')
    esd = root + "/mnt/app/eso/hmi/engdefs/mib2q-carplay.esd"
    rc, out = run(root, "installed")
    check("PASS GEM page: MIBFlow 1.0.3 beta1" in out, "installed: GEM label read by the shell")
    open(esd, "w").write("screen x\n")
    rc, out = run(root, "installed")
    check("FAIL GEM page missing, unreadable or without a MIBFlow label" in out and "PASS GEM page" not in out, "installed: no label -> FAIL")
    rc, out = run(root, "nonsense")
    check(rc == 2, "unknown mode -> usage")
print("selftest test: " + ("OK" if fails == 0 else "FAIL")); sys.exit(1 if fails else 0)
