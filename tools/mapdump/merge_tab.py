import re
from collections import defaultdict
exec(open('trig.py',encoding='utf-8').read().rsplit("\nif __name__",1)[0])
T=parse()
G={'9급':1,'8급':2,'7급':3,'6급':4,'5급':5,'4급':6,'3급':7,'2급':8,'1급':9,'특급':10,'전설':11}
def grade(n):
    m=re.search(r'[\[(](\d급|특급|전설)[\])]',n); return G[m.group(1)] if m else None
pts={}
for k,cs,as_,p in T:
    if any(a[0]==45 and un(a[7])=='(D)ex2, gen 2' and a[8]==8 for a in as_) and any(c[0]==3 for c in cs):
        u=[c for c in cs if c[0]==3][0][4]; v=[a for a in as_ if a[0]==45 and un(a[7])=='(D)ex2, gen 2'][0][6]
        pts[un(u)]=(v,grade(un(u)))
print('입력 (점수, 계급순위):', sorted(set(pts.values())))
print('점수!=계급:', [n for n,(v,g) in pts.items() if v!=g])
rnd=[(k,[fmt_a(a) for a in as_ if a[0]==13]) for k,cs,as_,p in T if any(a[0]==13 and a[8]==11 for a in as_)]
print('randomize', [(k, s[:8]) for k,s in rnd][:6])
dist=defaultdict(lambda: defaultdict(float)); cnt=defaultdict(int)
for k,cs,as_,p in T:
    eq=[c for c in cs if c[0]==15 and un(c[4])=='(D)ex2, gen 2' and c[5]==10]
    cr=[a for a in as_ if a[0] in (44,11)]
    if not eq or not cr or not any(c[0]==15 and un(c[4])=='(D)leaderboard, heal, ex1' for c in cs): continue
    N=eq[0][3]; sw=[c for c in cs if c[0]==11]
    dist[N][grade(un(cr[0][7]))]+=1/2**len(sw); cnt[N]+=1
names={v:k for k,v in G.items()}
for N in sorted(dist):
    tot=sum(dist[N].values())
    print(f'합 {N:2d} (평균 {N/2:4.1f}): ' + ', '.join(f'{names.get(g,g)} {v/tot*100:.1f}%' for g,v in sorted(dist[N].items(), key=lambda x: x[0] or 0)) + f'  [트리거 {cnt[N]}, 확률합 {tot:.3f}]')

print('--- 순서 고려(먼저 맞는 트리거가 실행) ---')
import itertools
rules=defaultdict(list)
used=set()
for k,cs,as_,p in T:
    eq=[c for c in cs if c[0]==15 and un(c[4])=='(D)ex2, gen 2' and c[5]==10]
    cr=[a for a in as_ if a[0] in (44,11)]
    if not eq or not cr or not any(c[0]==15 and un(c[4])=='(D)leaderboard, heal, ex1' for c in cs): continue
    sw={c[6]:(c[5]==2) for c in cs if c[0]==11}; used|=set(sw)
    rules[eq[0][3]].append((k,sw,grade(un(cr[0][7]))))
used=sorted(used); print('switches', [s+1 for s in used])
EXP={}
for N,rs in sorted(rules.items()):
    d=defaultdict(int); miss=0
    for combo in itertools.product([False,True],repeat=len(used)):
        st=dict(zip(used,combo))
        hit=next((g for k,sw,g in rs if all(st[s]==v for s,v in sw.items())),None)
        if hit is None: miss+=1
        else: d[hit]+=1
    tot=2**len(used)
    e=sum(g*c for g,c in d.items())/max(1,tot-miss); EXP[N]=e
    print(f'합 {N:2d} (평균 {N/2:4.1f}): ' + ', '.join(f'{names.get(g,g)} {c/tot*100:.1f}%' for g,c in sorted(d.items())) + (f', 결과없음 {miss/tot*100:.1f}%' if miss else '') + f'  → 기대 순위 {e:.2f} (평균+{e-N/2:.2f})')
