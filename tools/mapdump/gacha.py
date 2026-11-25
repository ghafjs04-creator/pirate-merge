import re, itertools
from collections import defaultdict
exec(open('merge_tab.py',encoding='utf-8').read().split("print('입력")[0])
groups=defaultdict(list)
for k,cs,as_,p in T:
    br=[c for c in cs if c[0]==3 and un(c[4])=='대해적 광대 버기 [7급]']
    sw=[c for c in cs if c[0]==11]
    cr=[a for a in as_ if a[0]==44]
    if br and sw and cr and any(a[0]==23 for a in as_):
        groups[br[0][1]].append(({c[6]:c[5]==2 for c in sw}, un(cr[0][7])))
for L,rs in groups.items():
    used=sorted({s for sw,_ in rs for s in sw}); d=defaultdict(int); tot=2**len(used)
    for combo in itertools.product([False,True],repeat=len(used)):
        st=dict(zip(used,combo)); hit=next((n for sw,n in rs if all(st[s]==v for s,v in sw.items())),None); d[hit]+=1
    print('로케이션',L, LOCN.get(L,['?'])[0], {k:f'{v/tot*100:.1f}%' for k,v in d.items()})
