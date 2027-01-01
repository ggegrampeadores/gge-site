import json,pickle,sys
import usa,usa2
from usa2 import *
P='/home/claude/pdf/';O=json.load(open(P+'o.json'));V={}
from ler import ler,eng
E=eng()
for k,o in O.items():
    d=dados(f'{R}public/p/oficina--{o["n"]}.html');im=Image.open(P+f'f2_{k}_0.png').convert('L');W,H=im.size
    pos=list(dict.fromkeys(l['p'] for l in d['linhas']));r={}
    if k[:2] in('PP','SC'):
        ps=set(pos)
        for e in(1,1.5):
            for t,c,x,y,w,h in ler(E,im,e):
                for t in re.split(r'[\s(]+',t):
                    t=re.sub(r'[^A-Z0-9]','',t.upper())
                    if len(t)<5: continue
                    f=t[:2].replace('0','O').replace('8','B')+t[2:].replace('O','0').replace('I','1').replace('S','5').replace('B','8')
                    m=f if f in ps else t if t in ps else None
                    if not m:
                        z=[p for p in ps if p in t or (len(p)==len(f) and sum(a!=b for a,b in zip(p,f))==1)];m=z[0] if len(z)==1 else None
                    if m and all(abs(x-q[0])>25 or abs(y-q[1])>12 for q in r.get(m,[])): r.setdefault(m,[]).append((x,y))
    else:
        bw=((np.array(im)<128)*255).astype(np.uint8);usa.bw_de=usa2.bw_de=lambda d,b=bw:b
        z=desenho(d);q=completa(d,z,True,-.35);r={p:[(a[0],a[1],a[2]) for a in v] for p,v in q.items()};print(z['rot'],z['alt'],z['bal'])
    V[k]=r;f=[p for p in pos if p not in r and p not in d['hot']];print(k,im.size,len(pos),'folha1',len(d['hot']),'folha2',len(r),'faltam',len(f),f[:40],flush=True)
    pickle.dump(V,open(P+'v.pkl','wb'))
