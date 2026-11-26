#!/usr/bin/env python3
"""Pelna kontrola: czy kazda metoda/pole java/* i javax/* wolane przez nasz jar ISTNIEJE w bibliotece Javy z auta.
Uzycie: api_check_jcl.py <nasz.jar> <EU_MU1329_lsd.jar> [prefiks_klas_naszych ...]   (wyjscie 1 = brakuje czegos)
Biblioteka z auta = lsd.jxe firmware P5092/MU1329 po jxe2jar (java_stock/EU_MU1329_lsd.jar w repo LuKi).
Metoda liczy sie, jesli jest zadeklarowana w klasie albo w jej nadklasach/interfejsach (lancuch dziedziczenia)."""
import sys, struct, zipfile

def parse(b):
    cnt = struct.unpack('>H', b[8:10])[0]; cp = [None]*cnt; p = 10; i = 1
    while i < cnt:
        t = b[p]
        if t == 1:
            l = struct.unpack('>H', b[p+1:p+3])[0]; cp[i] = ('u', b[p+3:p+3+l].decode('utf8', 'replace')); p += 3+l
        elif t in (3, 4): p += 5
        elif t in (5, 6): p += 9; i += 1
        elif t == 7: cp[i] = ('c', struct.unpack('>H', b[p+1:p+3])[0]); p += 3
        elif t in (8, 16, 19, 20): p += 3
        elif t in (9, 10, 11, 12, 17, 18):
            a, c = struct.unpack('>HH', b[p+1:p+5]); cp[i] = ({9: 'f', 10: 'm', 11: 'm', 12: 'nt'}.get(t, 'x'), a, c); p += 5
        elif t == 15: p += 4
        else: raise SystemExit('bad tag %d' % t)
        i += 1
    u = lambda k: cp[k][1]
    cn = lambda k: u(cp[k][1])
    acc, this, sup, ni = struct.unpack('>HHHH', b[p:p+8]); p += 8
    ifs = [cn(struct.unpack('>H', b[p+2*j:p+2*j+2])[0]) for j in range(ni)]; p += 2*ni
    def members():
        nonlocal p
        n = struct.unpack('>H', b[p:p+2])[0]; p += 2; out = []
        for _ in range(n):
            _a, nm, ds, na = struct.unpack('>HHHH', b[p:p+8]); p += 8
            out.append(u(nm) + ':' + u(ds))
            for _k in range(na):
                ln = struct.unpack('>I', b[p+2:p+6])[0]; p += 6 + ln
        return out
    fields = members(); methods = members()
    return cn(this), (cn(sup) if sup else None), ifs, set(fields), set(methods), cp

def refs_of(cp):
    cn = lambda k: cp[cp[k][1]][1]
    for e in cp:
        if e and e[0] in ('f', 'm'):
            nt = cp[e[2]]
            yield e[0], cn(e[1]), cp[nt[1]][1] + ':' + cp[nt[2]][1]

if __name__ == '__main__':
    ours, car = sys.argv[1], sys.argv[2]; only = tuple(sys.argv[3:]) or None
    zc = zipfile.ZipFile(car); cls = {}
    for n in zc.namelist():
        if n.endswith('.class') and n.startswith(('java/', 'javax/')):
            t, s, i, f, m, _ = parse(zc.read(n)); cls[t] = (s, i, f, m)
    def has(c, key, kind):
        seen = set(); st = [c]
        while st:
            x = st.pop()
            if x in seen or x not in cls: continue
            seen.add(x); s, i, f, m = cls[x]
            if key in (f if kind == 'f' else m): return True
            st += ([s] if s else []) + i
        return False
    zo = zipfile.ZipFile(ours); bad = {}; total = 0
    for n in zo.namelist():
        if not n.endswith('.class') or (only and not n.startswith(only)): continue
        for kind, c, key in refs_of(parse(zo.read(n))[5]):
            if not c.startswith(('java/', 'javax/')): continue
            total += 1
            if c not in cls: bad.setdefault('KLASA BRAK %s.%s' % (c, key), n)
            elif not has(c, key, kind): bad.setdefault('BRAK %s.%s' % (c, key), n)
    print('klas java/javax w bibliotece z auta: %d; nasze odwolania: %d; BRAKUJACE: %d' % (len(cls), total, len(bad)))
    for k, v in sorted(bad.items()): print('  ?', k, ' <-', v)
    sys.exit(1 if bad else 0)
