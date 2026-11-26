#!/usr/bin/env python3
"""MIBFlow shell lint for the QNX 6.5 shell (pdksh / ksh88 family).

Run before every release (finalize.py does it on the built WITH_MIB tree):
    python3 tools/lint_qnx_sh.py <dir> [<dir> ...]

Rule class from 1.0.2-beta10..17: a script with `set -u` that expands $*, "$@", $1..$9
at top level when it was started without arguments stops at once ("parameter not set").
M.I.B. -> Run Custom Script starts mod/custom.sh with no arguments.

Rules (each line can opt out with a trailing comment `# lint-ok: <reason>`):
  U1  set -u script, top level (outside a function body): $*, $@, "$@", $1..$9 or ${1}..${9}
      without a guard.  Guards: ${1+...}, ${1-...}, ${1:-...}, ${1:+...}, ${1:=...}, ${#...}
      $# is always defined and is allowed.
  K1  bash-only constructs the QNX shell does not have:
      here-string <<<, process substitution <( / >(, arrays name=( ... ) / ${name[..]},
      ${var:offset:len}, ${var//a/b} / ${var/a/b}, `declare`, `local` (use plain names),
      `source` (use .), `[[ ... =~ ... ]]`, `function name()` (mixed form),
      `&>` redirection, `mapfile`/`readarray`, `$'...'` strings.
Function bodies are found with a simple brace counter on lines like `name() {`.
"""
import os
import re
import sys

POS = r'(?:\$\{?[1-9]\}?|\$\*|\$@|"\$@")'
GUARDED = re.compile(r'\$\{[1-9*@][-+:=][^}]*\}|\$\{[1-9*@]\+|\$\{#')
U_RAW = re.compile(r'(?<![\\$])\$(?:[1-9*@]|\{[1-9*@]\})')
K_RULES = [
    (re.compile(r'<<<'), 'here-string <<<'),
    (re.compile(r'(?<![<>])[<>]\('), 'process substitution <( / >('),
    (re.compile(r'^\s*[A-Za-z_][A-Za-z0-9_]*=\((?!\()'), 'array assignment name=( )'),
    (re.compile(r'\$\{[A-Za-z_][A-Za-z0-9_]*\['), 'array expansion ${name[..]}'),
    (re.compile(r'\$\{[A-Za-z_][A-Za-z0-9_]*:[0-9]+(?::[0-9]+)?\}'), 'substring ${var:off:len}'),
    (re.compile(r'\$\{[A-Za-z_][A-Za-z0-9_]*//?[^}]*/[^}]*\}'), 'substitution ${var/a/b}'),
    (re.compile(r'^\s*(declare|local|mapfile|readarray)\b'), 'bash builtin'),
    (re.compile(r'^\s*source\s'), 'source (use .)'),
    (re.compile(r'\[\[[^]]*=~'), '[[ =~ ]]'),
    (re.compile(r'^\s*function\s+\w+\s*\(\)'), 'function name() mixed form'),
    (re.compile(r'&>'), '&> redirection'),
    (re.compile(r"\$'"), "$'...' string"),
]
FUNC_START = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(\)\s*\{?\s*(#.*)?$|^\s*function\s+\w+\s*\{')


def strip_comment(line):
    out, q, i = [], None, 0
    while i < len(line):
        c = line[i]
        if q:
            if c == '\\' and q == '"' and i + 1 < len(line):
                out.append(line[i:i + 2]); i += 2; continue
            if c == q:
                q = None
        elif c in '"\'':
            q = c
        elif c == '#' and (i == 0 or line[i - 1] in ' \t;') :
            break
        out.append(c); i += 1
    return ''.join(out)


def single_quoted_removed(line):
    return re.sub(r"'[^']*'", "''", line)


def is_shell(path):
    if path.endswith('.sh') or os.path.basename(path) in ('custom.sh', 'run.sh'):
        return True
    try:
        with open(path, 'rb') as f:
            head = f.read(64)
        return head.startswith(b'#!') and (b'sh' in head.split(b'\n')[0])
    except OSError:
        return False


def lint_file(path):
    try:
        text = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return []
    lines = text.split('\n')
    set_u = any(re.match(r'^\s*set\s+-[a-z]*u', strip_comment(l)) for l in lines)
    findings = []
    depth = 0          # brace depth inside function bodies
    in_func = False
    after_set = 0
    heredoc = None
    for n, raw in enumerate(lines, 1):
        if heredoc:
            if raw.strip() == heredoc:
                heredoc = None
            continue
        m = re.search(r"<<-?\s*['\"]?([A-Za-z_]+)['\"]?", raw)
        if m and '<<<' not in raw:
            heredoc = m.group(1)
        if '# lint-ok' in raw:
            continue
        code = strip_comment(raw)
        nq = single_quoted_removed(code)
        one_line_func = re.match(r'^\s*[A-Za-z_][A-Za-z0-9_]*\s*\(\)\s*\{.*\}\s*;?\s*$', nq) is not None
        if 'set --' in nq:
            after_set = 6            # positional parameters were just set: the next lines may read them
        if not in_func and not one_line_func and FUNC_START.match(code):
            in_func = True
            depth = 0
        if in_func:
            depth += nq.count('{') - nq.count('}')
        for rx, what in K_RULES:
            if rx.search(nq):
                findings.append((path, n, 'K1', what, raw.strip()))
        if set_u and not in_func and not one_line_func and after_set <= 0:
            cleaned = GUARDED.sub('', nq)
            if U_RAW.search(cleaned):
                findings.append((path, n, 'U1', 'positional parameter at top level under set -u', raw.strip()))
        if in_func and depth <= 0 and '}' in nq:
            in_func = False
        after_set -= 1
    return findings


def main(argv):
    roots = argv[1:] or ['.']
    # MIBFlow's own scripts only: M.I.B. (apps/, mod/custom.MIB_ORIGINAL.sh) and dev tests run elsewhere
    skip = ('/apps/', '/tests/', 'custom.MIB_ORIGINAL.sh', '/tools/', '/Launcher/')
    allf = []
    for r in roots:
        for dp, dn, fn in os.walk(r):
            for f in fn:
                p = os.path.join(dp, f)
                if any(k in p for k in skip):
                    continue
                if is_shell(p):
                    allf.extend(lint_file(p))
    for p, n, rule, what, src in allf:
        print('%s:%d: %s %s: %s' % (p, n, rule, what, src[:140]))
    print('lint_qnx_sh: %d finding(s)' % len(allf))
    return 1 if allf else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
