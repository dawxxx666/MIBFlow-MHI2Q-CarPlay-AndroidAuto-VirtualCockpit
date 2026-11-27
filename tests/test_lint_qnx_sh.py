"""1.0.3-beta1: the shell lint itself catches the beta10..17 bug class and stays quiet on safe code."""
import os, subprocess, sys, tempfile
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINT = os.path.join(KIT, "tools", "lint_qnx_sh.py")
fails = 0
def check(c, m):
    global fails
    print(("PASS " if c else "FAIL ") + m); fails += 0 if c else 1
CASES = [
    ("bad_star", "#!/bin/sh\nset -u\necho \"script: $0 $*\"\n", 1),
    ("bad_at", "#!/bin/sh\nset -u\nexec on -f mmx /bin/sh x.sh \"$@\"\n", 1),
    ("bad_one", "#!/bin/sh\nset -u\ncase $1 in a) ;; esac\n", 1),
    ("ok_guard", "#!/bin/sh\nset -u\necho \"script: $0 ${1+$*}\"\nexec /bin/sh x.sh ${1+\"$@\"}\nA=${1:-x}\n[ $# -gt 0 ]\n", 0),
    ("ok_func", "#!/bin/sh\nset -u\nf() {\n    echo \"$1\"\n}\ng() { echo \"$2\"; }\n", 0),
    ("ok_setdash", "#!/bin/sh\nset -u\nset -- $(cksum x)\necho \"$1\"\n", 0),
    ("ok_no_set_u", "#!/bin/sh\necho \"$1 $*\"\n", 0),
    ("bad_bash", "#!/bin/sh\nx=$(cat <<< hi)\nA=(1 2)\nlocal q=1\n[[ $a =~ b ]]\n", 4),
    ("bad_k2_beta3", "#!/bin/sh\nfor a in $(echo x | while read -r b; do\n    case $b in x) echo y ;; esac\ndone); do :; done\n", 1),
    ("bad_k2_oneline", "#!/bin/sh\nA=$(case $x in a) echo 1 ;; esac)\n", 1),
    ("bad_k2_heredoc", "#!/bin/sh\nA=$(cat <<EOF\nhi\nEOF\n)\n", 1),
    ("ok_k2_paren", "#!/bin/sh\nA=$( (echo case) )\nB=$(echo 'case x in a) ;;')\nC=$((1+2))\ncase $A in a) echo $(date) ;; esac\n", 0),
    ("bad_k3_grep_m", "#!/bin/sh\nx=$(grep -m 1 a f | sed 's/a/b/')\n", 1),
    ("bad_k3_grep_alt", "#!/bin/sh\nif grep -q 'a\\|b' f; then :; fi\n", 1),
    ("bad_k3_tools", "#!/bin/sh\nsed -i 's/a/b/' f\nfind . -maxdepth 1\nls | xargs -r rm\nsort -V f\nT=$(mktemp)\n", 5),
    ("ok_k3", "#!/bin/sh\ngrep -q a f\ngrep -v '\\[INF\\]' f | tail -n 5\nsed 's/a/b/' f > g\nfind /x -name '*.so'\necho \"posix.stat(x)\"\ngrep -E 'a|b' f\n", 0),
    ("ok_default", "#!/bin/sh\nA=${B:-524288}\ngrep -q '^P=11,10$' f\n", 0),
]
with tempfile.TemporaryDirectory() as t:
    for name, body, want in CASES:
        d = os.path.join(t, name); os.makedirs(d)
        with open(os.path.join(d, "s.sh"), "w") as f: f.write(body)
        out = subprocess.run([sys.executable, LINT, d], stdout=subprocess.PIPE, text=True).stdout
        got = int(out.strip().split("\n")[-1].split()[1])
        check(got == want, "%s: %d finding(s), want %d" % (name, got, want))
print("lint_qnx_sh test: " + ("OK" if fails == 0 else "FAIL")); sys.exit(1 if fails else 0)
