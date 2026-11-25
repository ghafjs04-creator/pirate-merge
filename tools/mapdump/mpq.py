import struct, zlib, bz2, sys

# ---- crypt table
CT = [0] * 0x500
seed = 0x00100001
for i in range(0x100):
    idx = i
    for j in range(5):
        seed = (seed * 125 + 3) % 0x2AAAAB
        t1 = (seed & 0xFFFF) << 16
        seed = (seed * 125 + 3) % 0x2AAAAB
        t2 = seed & 0xFFFF
        CT[idx] = t1 | t2
        idx += 0x100

def hs(s, t):
    s1, s2 = 0x7FED7FED, 0xEEEEEEEE
    for ch in s.upper().encode('latin-1'):
        s1 = (CT[(t << 8) + ch] ^ (s1 + s2)) & 0xFFFFFFFF
        s2 = (ch + s1 + s2 + (s2 << 5) + 3) & 0xFFFFFFFF
    return s1

def decrypt(data, key):
    n = len(data) // 4
    v = list(struct.unpack('<%dI' % n, data[:n * 4]))
    s2 = 0xEEEEEEEE
    for i in range(n):
        s2 = (s2 + CT[0x400 + (key & 0xFF)]) & 0xFFFFFFFF
        c = v[i]
        v[i] = (c ^ (key + s2)) & 0xFFFFFFFF
        key = (((~key << 0x15) + 0x11111111) | (key >> 0x0B)) & 0xFFFFFFFF
        s2 = (v[i] + s2 + (s2 << 5) + 3) & 0xFFFFFFFF
    return struct.pack('<%dI' % n, *v) + data[n * 4:]

# ---- PKWARE DCL explode (port of zlib's blast.c)
class BlastErr(Exception): pass
def _construct(rep):
    # rep: compact run-length list
    length = []
    for r in rep:
        l = (r & 15) + 2 - 0 ; n = (r >> 4) + 1  # blast: len = (rep&15), count = (rep>>4)+1
    return None

def blast(data):
    pos = [0]; bitbuf = [0]; bitcnt = [0]
    def bits(need):
        val = bitbuf[0]
        while bitcnt[0] < need:
            if pos[0] >= len(data): raise BlastErr('eof')
            val |= data[pos[0]] << bitcnt[0]; pos[0] += 1; bitcnt[0] += 8
        bitbuf[0] = val >> need; bitcnt[0] -= need
        return val & ((1 << need) - 1)
    def make(rep):
        lens = []
        for r in rep:
            ln = r & 15; cnt = (r >> 4) + 1
            lens += [ln] * cnt
        count = [0] * 14
        for l in lens: count[l] += 1
        offs = [0] * 14
        for l in range(1, 13): offs[l + 1] = offs[l] + count[l]
        sym = [0] * len(lens)
        for s, l in enumerate(lens):
            if l: sym[offs[l]] = s; offs[l] += 1
        return count, sym
    def decode(h):
        count, sym = h
        code = first = index = 0
        for l in range(1, 14):
            code |= bits(1) ^ 1
            c = count[l]
            if code < first + c: return sym[index + (code - first)]
            index += c; first += c; first <<= 1; code <<= 1
        raise BlastErr('code')
    litlen = [11, 124, 8, 7, 28, 7, 188, 13, 76, 4, 10, 8, 12, 10, 12, 10, 8, 23, 8, 9, 7, 6, 7, 8, 7, 6, 55, 8, 23, 24, 12, 11, 7, 9, 11, 12, 6, 7, 22, 5, 7, 24, 6, 11, 9, 6, 7, 22, 7, 11, 38, 7, 9, 8, 25, 11, 8, 11, 9, 12, 8, 12, 5, 38, 5, 38, 5, 11, 7, 5, 6, 21, 6, 10, 53, 8, 7, 24, 10, 27, 44, 253, 253, 253, 252, 252, 252, 13, 12, 45, 12, 45, 12, 61, 12, 45, 44, 173]
    lenlen = [2, 35, 36, 53, 38, 23]
    distlen = [2, 20, 53, 230, 247, 151, 248]
    base = [3, 2, 4, 5, 6, 7, 8, 9, 10, 12, 16, 24, 40, 72, 136, 264]
    extra = [0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8]
    litcode, lencode, distcode = make(litlen), make(lenlen), make(distlen)
    lit = bits(8)
    if lit > 1: raise BlastErr('lit')
    dictb = bits(8)
    if not 4 <= dictb <= 6: raise BlastErr('dict')
    out = bytearray()
    while True:
        if bits(1):
            sym = decode(lencode)
            ln = base[sym] + bits(extra[sym])
            if ln == 519: break
            sym = 2 if ln == 2 else dictb
            dist = decode(distcode) << sym
            dist += bits(sym); dist += 1
            if dist > len(out): raise BlastErr('dist')
            for _ in range(ln): out.append(out[-dist])
        else:
            out.append(decode(litcode) if lit else bits(8))
    return bytes(out)

def decompress(buf, outsize):
    if len(buf) >= outsize: return buf
    m = buf[0]; d = buf[1:]
    if m == 0x08: return blast(d)
    if m == 0x02: return zlib.decompress(d)
    if m == 0x10: return bz2.decompress(d)
    raise ValueError('compression %#x' % m)

class MPQ:
    def __init__(self, path):
        self.d = open(path, 'rb').read()
        h = struct.unpack('<4sIIHHIIII', self.d[:32])
        self.hsize, self.fmt, self.secsh, self.hto, self.bto, self.hn, self.bn = h[1], h[3], h[4], h[5], h[6], h[7], h[8]
        self.sec = 512 << self.secsh
        ht = decrypt(self.d[self.hto:self.hto + self.hn * 16], hs('(hash table)', 3))
        bt = decrypt(self.d[self.bto:self.bto + self.bn * 16], hs('(block table)', 3))
        self.ht = [struct.unpack('<IIHHI', ht[i * 16:i * 16 + 16]) for i in range(self.hn)]
        self.bt = [struct.unpack('<IIII', bt[i * 16:i * 16 + 16]) for i in range(self.bn)]
    def find(self, name):
        a, b, i0 = hs(name, 1), hs(name, 2), hs(name, 0) % self.hn
        for k in range(self.hn):
            e = self.ht[(i0 + k) % self.hn]
            if e[4] == 0xFFFFFFFF: return None
            if e[0] == a and e[1] == b and e[4] < self.bn: return e[4]
        return None
    def read_block(self, bi, name=None):
        off, csize, fsize, flags = self.bt[bi]
        off &= 0xFFFFFFFF
        raw = self.d[off:off + csize]
        key = None
        if flags & 0x10000:
            base = name.split('\\')[-1]
            key = hs(base, 3)
            if flags & 0x20000: key = (key + off) ^ fsize
        if flags & 0x1000000 or not (flags & 0x300):   # single unit / not compressed
            if key is not None: raw = decrypt(raw, key)
            return decompress(raw, fsize) if flags & 0x200 else raw[:fsize]
        ns = (fsize + self.sec - 1) // self.sec
        tab = raw[:(ns + 1) * 4]
        if key is not None: tab = decrypt(tab, (key - 1) & 0xFFFFFFFF)
        so = struct.unpack('<%dI' % (ns + 1), tab)
        out = bytearray()
        for s in range(ns):
            chunk = raw[so[s]:so[s + 1]]
            if key is not None: chunk = decrypt(chunk, (key + s) & 0xFFFFFFFF)
            want = min(self.sec, fsize - s * self.sec)
            if flags & 0x200: out += decompress(chunk, want)
            elif flags & 0x100: out += blast(chunk) if len(chunk) < want else chunk
            else: out += chunk
        return bytes(out)
    def read(self, name):
        bi = self.find(name)
        if bi is None: raise KeyError(name)
        return self.read_block(bi, name)

if __name__ == '__main__':
    m = MPQ(sys.argv[1])
    print('sector', m.sec, 'hash', m.hn, 'blocks', m.bn)
    for i, b in enumerate(m.bt): print(i, [hex(x) for x in b])
    for n in ['staredit\\scenario.chk', '(listfile)']:
        print(n, m.find(n))
    chk = m.read('staredit\\scenario.chk')
    open(sys.argv[2], 'wb').write(chk)
    print('chk', len(chk))
