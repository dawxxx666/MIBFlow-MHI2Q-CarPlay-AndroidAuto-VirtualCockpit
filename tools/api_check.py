#!/usr/bin/env python3
"""Szuka w jarze odwolan do java/javax, ktorych NIE uzywa fabryczny jar Audi (a ten dziala na J9 w aucie).
Uzycie: api_check.py <nasz.jar> <fabryczny.jar> [prefiks_klas_naszych ...]   (kod wyjscia 1 = sa nieznane odwolania)
Konkretne metody i pola (klasa.nazwa:opis), nie tylko nazwy klas - tak wpadl System.nanoTime (log 035)."""
import sys, struct, zipfile

def refs(jar, only=None):
    out = {}; z = zipfile.ZipFile(jar)
    for n in z.namelist():
        if not n.endswith('.class') or (only and not n.startswith(tuple(only))): continue
        b = z.read(n); p = 10; cnt = struct.unpack('>H', b[8:10])[0]
        cp = [None] * cnt; i = 1
        while i < cnt:
            t = b[p]
            if t == 1:
                l = struct.unpack('>H', b[p+1:p+3])[0]; cp[i] = ('u', b[p+3:p+3+l].decode('utf8', 'replace')); p += 3 + l
            elif t in (3, 4): p += 5
            elif t in (5, 6): p += 9; i += 1
            elif t == 7: cp[i] = ('c', struct.unpack('>H', b[p+1:p+3])[0]); p += 3
            elif t in (8, 16, 19, 20): p += 3
            elif t in (9, 10, 11, 12, 17, 18):
                a, c = struct.unpack('>HH', b[p+1:p+5]); cp[i] = ({9: 'f', 10: 'm', 11: 'm', 12: 'nt'}.get(t, 'x'), a, c); p += 5
            elif t == 15: p += 4
            else: raise SystemExit('bad constant pool tag %d in %s' % (t, n))
            i += 1
        def cname(k): return cp[cp[k][1]][1]
        for e in cp:
            if e and e[0] in ('f', 'm'):
                cls = cname(e[1]); nt = cp[e[2]]; name = cp[nt[1]][1]; desc = cp[nt[2]][1]
                if cls.startswith(('java/', 'javax/')): out.setdefault('%s.%s:%s' % (cls, name, desc), n)
    return out

if __name__ == '__main__':
    ours = refs(sys.argv[1], sys.argv[3:] or None); stock = refs(sys.argv[2])
    bad = {k: v for k, v in ours.items() if k not in stock}
    print('nasze odwolania java/*: %d, w fabrycznym jarze: %d, NIEZNANE: %d' % (len(ours), len(stock), len(bad)))
    for k, v in sorted(bad.items()): print('  ?', k, ' <-', v)
    sys.exit(1 if bad else 0)
