"""1.0.3-beta2: check_free_space() in the installer - refuses only on a clear df answer (fail-open)."""
import os, re, subprocess, sys, tempfile, shutil
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(KIT, "payload", "install_custom.sh")).read()
fn = (re.search(r'\nFK_AVAIL=\nMF_FREE_BEFORE=\napp_free_kb\(\) \{.*?\n\}\n', src, re.S).group(0)
      + re.search(r'\ncheck_free_space\(\) \{.*?\n\}\n', src, re.S).group(0))
fails = 0
def check(c, m):
    global fails
    print(("PASS " if c else "FAIL ") + m); fails += 0 if c else 1
SHELLS = [s for s in ("sh", "mksh", "ksh") if shutil.which(s)]
def run(shell, df_out, table=True, df_rc=0):
    with tempfile.TemporaryDirectory() as t:
        res = os.path.join(t, "res"); os.makedirs(res); fb = os.path.join(t, "bin"); os.makedirs(fb)
        if table:
            open(os.path.join(res, "MIBFLOW_PAYLOAD.cksum"), "w").write("1 4194304 a\n2 4194304 b\n")   # 8 MB -> need 9216 KB
        if df_out is not None:
            open(os.path.join(fb, "df"), "w").write("#!/bin/sh\ncat <<'X'\n%sX\nexit %d\n" % (df_out, df_rc)); os.chmod(os.path.join(fb, "df"), 0o755)
        else:
            open(os.path.join(fb, "df"), "w").write("#!/bin/sh\nexit 127\n"); os.chmod(os.path.join(fb, "df"), 0o755)
        script = "set -u\nRES=%s\n%s\ncheck_free_space\necho rc=$?\n" % (res, fn)
        r = subprocess.run([shell, "-c", script], env=dict(os.environ, PATH=fb + ":" + os.environ["PATH"]), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        return r.stdout
LINE = "/dev/emmc/uda0.0fc6       995312    853181    %s      86%%  /mnt/app/       \n"
for sh in SHELLS:
    o = run(sh, LINE % "142131"); check("rc=0" in o and "free space on /mnt/app: 142131 KB" in o, sh + ": plenty of space -> goes on")
    o = run(sh, LINE % "12000"); check("rc=0" in o and "WARN: little free space" in o, sh + ": little space -> warning only")
    o = run(sh, LINE % "5000"); check("rc=1" in o and "Nothing was changed" in o and "Nic nie zostalo zmienione" in o, sh + ": clearly too little -> refuse PL/EN")
    o = run(sh, None); check("rc=0" in o and "not checked" in o, sh + ": no df -> fail-open")
    o = run(sh, "garbage output\n"); check("rc=0" in o and "not checked" in o, sh + ": odd df output -> fail-open")
    o = run(sh, LINE % "abc"); check("rc=0" in o and "not checked" in o, sh + ": non-numeric free -> fail-open")
    o = run(sh, LINE % "5000", table=False); check("rc=0" in o and "no payload table" in o, sh + ": no table -> fail-open")
    o = run(sh, "/dev/x  100 1 50 1%  /mnt/system/\n" + LINE % "5000"); check("rc=1" in o, sh + ": picks the /mnt/app line among several")
print("free space test: " + ("OK" if fails == 0 else "FAIL") + " (shells: %s)" % ",".join(SHELLS)); sys.exit(1 if fails else 0)
