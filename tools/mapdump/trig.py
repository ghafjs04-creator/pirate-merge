import struct, sys, re
from collections import Counter
exec(open('chk.py', encoding='utf-8').read().split("if __name__")[0])
rows, _, _ = unix()
UN = {r['id']: r['name'] for r in rows if r['name']}
LOCN = {}
m = SEC['MRGN']
for k in range(len(m) // 20):
    l, t, r, b, sid, fl = struct.unpack('<IIIIHH', m[k * 20:k * 20 + 20])
    if sid: LOCN[k + 1] = (clean(STR.get(sid, '')), (l, t, r, b))

CN = {1: '카운트다운', 2: 'Command', 3: 'Bring', 4: 'Accumulate', 5: 'Kill', 6: 'CommandMost', 8: 'MostKills', 10: 'MostRes', 11: 'Switch', 12: 'ElapsedTime', 14: 'Opponents', 15: 'Deaths', 16: 'CommandLeast', 22: 'Always', 23: 'Never', 13: 'Briefing', 9: 'HighScore', 21: 'Score'}
AN = {1: 'Victory', 2: 'Defeat', 3: 'Preserve', 4: 'Wait', 7: 'Transmission', 8: 'PlayWav', 9: 'Text', 10: 'CenterView', 11: 'CreateProps', 12: 'Objectives', 13: 'SetSwitch', 14: 'Countdown', 15: 'AI', 16: 'AIAt', 17: 'LB', 22: 'KillUnit', 23: 'KillAt', 24: 'Remove', 25: 'RemoveAt', 26: 'SetRes', 27: 'SetScore', 28: 'Ping', 30: 'Mute', 31: 'Unmute', 38: 'MoveLoc', 39: 'MoveUnit', 41: 'SetNextScenario', 42: 'SetDoodad', 43: 'SetInvinc', 44: 'CreateUnit', 45: 'SetDeaths', 46: 'Order', 47: 'Comment', 48: 'GiveUnits', 49: 'ModHP', 50: 'ModEnergy', 51: 'ModShield', 52: 'ModResAmt', 53: 'ModHangar', 57: 'SetAlliance', 32: 'LBComputer', 33: 'LBGoalCtrl'}
CMP = {0: ">=", 1: "<=", 10: "==", 7: "=", 8: "+=", 9: "-="}
def un(i): return UN.get(i, f'u{i}')
def pl(p): return {13: '현재', 17: '모든', 14: '적', 15: '동맹', 18: 'F1', 19: 'F2', 20: 'F3', 21: 'F4', 26: '플1~8?'}.get(p, f'P{p+1}' if p < 12 else f'pl{p}')

def parse():
    t = SEC['TRIG']; out = []
    for k in range(len(t) // 2400):
        b = t[k * 2400:(k + 1) * 2400]
        conds = []
        for c in range(16):
            loc, grp, num, uid, cmp, typ, res, fl = struct.unpack('<IIIHBBBB', b[c * 20:c * 20 + 18])
            if typ == 0: continue
            if fl & 2: continue  # disabled
            conds.append((typ, loc, grp, num, uid, cmp, res))
        acts = []
        for a in range(64):
            o = 320 + a * 32
            loc, sid, wav, tm, p1, p2, uid, typ, num, fl = struct.unpack('<IIIIIIHBBB', b[o:o + 29])
            if typ == 0: continue
            if fl & 2: continue
            acts.append((typ, loc, sid, wav, tm, p1, p2, uid, num))
        exe = b[2372:2400]
        players = [i for i in range(27) if exe[i]]
        out.append((k, conds, acts, players))
    return out

def fmt_c(c):
    typ, loc, grp, num, uid, cmp, res = c
    n = CN.get(typ, f'C{typ}')
    if typ == 15: return f'Deaths({pl(grp) if grp < 27 else grp}, {un(uid) if uid < 228 else uid}) {CMP.get(cmp, cmp)} {num}'
    if typ == 11: return f'Switch{res + 1} {"set" if cmp == 2 else "clear"}'
    if typ in (2, 3): return f'{n}({pl(grp)}, {un(uid)}, {LOCN.get(loc, [loc])[0]}) {CMP.get(cmp, cmp)} {num}'
    if typ == 4: return f'Accumulate({pl(grp)}, {["광물", "가스", "둘다"][res] if res < 3 else res}) {CMP.get(cmp, cmp)} {num}'
    if typ == 12: return f'ElapsedTime {CMP.get(cmp, cmp)} {num}'
    if typ == 1: return f'Countdown {CMP.get(cmp, cmp)} {num}'
    return f'{n}(g{grp} u{uid} n{num} c{cmp} r{res})'

def fmt_a(a):
    typ, loc, sid, wav, tm, p1, p2, uid, num = a
    n = AN.get(typ, f'A{typ}')
    if typ == 9: return f'Text: {clean(STR.get(sid, "?"))[:90]}'
    if typ == 13: return f'SetSwitch{p2 + 1} {["?", "?", "?", "?", "set", "clear", "toggle", "?", "?", "?", "?", "randomize"][num] if num < 12 else num}'
    if typ == 45: return f'SetDeaths({pl(p1) if p1 < 27 else p1}, {un(uid) if uid < 228 else uid}) {CMP.get(num, num)} {p2}'
    if typ in (44, 11): return f'{n}({pl(p1)}, {un(uid)}, x{num}, {LOCN.get(loc, [loc])[0]})'
    if typ == 26: return f'SetRes({pl(p1)}, {CMP.get(num, num)} {p2}, {"광물가스"[uid*2:uid*2+2] if uid < 2 else uid})'
    if typ in (22, 23, 24, 25): return f'{n}({pl(p1)}, {un(uid)}, {LOCN.get(loc, [loc])[0]}, x{p2})'
    if typ == 4: return f'Wait {tm}ms'
    if typ == 47: return f'// {clean(STR.get(sid, ""))}'
    return n

if __name__ == '__main__':
    T = parse()
    print('triggers', len(T))
    cc = Counter(); ac = Counter()
    for k, cs, as_, p in T:
        for c in cs: cc[CN.get(c[0], c[0])] += 1
        for a in as_: ac[AN.get(a[0], a[0])] += 1
    print('conds', cc.most_common()); print('acts', ac.most_common())
    # EUD: deaths with player >= 12 or unit >= 228
    eud = sum(1 for k, cs, as_, p in T if any(c[0] == 15 and (c[2] >= 27 or c[4] >= 228) for c in cs) or any(a[0] == 45 and (a[5] >= 27 or a[7] >= 228) for a in as_))
    print('EUD-ish triggers', eud)
    with open('triggers.txt', 'w', encoding='utf-8') as f:
        for k, cs, as_, p in T:
            f.write(f'#{k} players={p}\n')
            for c in cs: f.write('  IF ' + fmt_c(c) + '\n')
            for a in as_: f.write('  DO ' + fmt_a(a) + '\n')
    with open('locations.txt', 'w', encoding='utf-8') as f:
        for k, (n, r) in LOCN.items(): f.write(f'{k}\t{n}\t{r}\n')
