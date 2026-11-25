import struct, re, json, sys
D = open(sys.argv[1] if len(sys.argv) > 1 else 'scenario.chk', 'rb').read()
SEC = {}
i = 0
while i + 8 <= len(D):
    n = D[i:i + 4].decode('latin-1'); l = struct.unpack('<i', D[i + 4:i + 8])[0]
    SEC[n] = D[i + 8:i + 8 + l]; i += 8 + l

def strings():
    s = SEC['STR ']
    n = struct.unpack('<H', s[:2])[0]
    offs = struct.unpack('<%dH' % n, s[2:2 + 2 * n])
    out = {}
    for k, o in enumerate(offs, 1):
        if not o: continue
        e = s.find(b'\0', o)
        raw = s[o:e]
        if raw:
            try: out[k] = raw.decode('utf-8')
            except UnicodeDecodeError: out[k] = raw.decode('cp949', 'replace')
    return n, out
NS, STR = strings()
clean = lambda t: re.sub(r'[\x01-\x1f]', '', t)

def unix():
    u = SEC['UNIx']; o = 0
    def arr(fmt, n):
        nonlocal o
        sz = struct.calcsize('<%d%s' % (n, fmt)); v = struct.unpack('<%d%s' % (n, fmt), u[o:o + sz]); o += sz; return v
    dflt = arr('B', 228); hp = arr('I', 228); sh = arr('H', 228); ar = arr('B', 228); bt = arr('H', 228)
    mn = arr('H', 228); gs = arr('H', 228); sid = arr('H', 228); dmg = arr('H', 130); bon = arr('H', 130)
    rows = []
    for k in range(228):
        if dflt[k]: continue
        rows.append(dict(id=k, name=clean(STR.get(sid[k], '')), hp=hp[k] / 256, shield=sh[k], armor=ar[k], build=bt[k] / 15, mineral=mn[k], gas=gs[k]))
    return rows, dmg, bon

if __name__ == '__main__':
    print('strings', NS, len(STR))
    rows, dmg, bon = unix()
    for r in rows: print(r)
    print('weapon dmg', [(k, d, b) for k, (d, b) in enumerate(zip(dmg, bon))])
