import json,pickle,glob,re,numpy as np
from cand import dados,R
def le(f): return json.load(open('/home/claude/oc/'+f)) if glob.glob('/home/claude/oc/'+f) else {}
def finais():
    M=pickle.load(open('/home/claude/oc/m.pkl','rb'));J,J2,J3,X=le('mao.json'),le('mao2.json'),le('mao3.json'),le('tira.json');F={}
    for n,m in M.items():
        z=m['z'];a=z['alt']*(.6 if z['bal'] else 1);r={};orig={}
        if n in J and len(J[n])>20: base={k:[tuple(q) for q in v] for k,v in J[n].items()};src='mao'
        elif n in J3 and len(J3[n])>40: base={};src='mao'
        else: base={k:[(q[0],q[1],q[2],q[3]) for q in v] for k,v in m['r'].items()};src='auto'
        man=[(q[0],q[1]) for A in(J2.get(n,{}),J3.get(n,{})) for v in A.values() for q in v]
        for k,v in base.items():
            for q in v:
                if src=='auto' and any(abs(q[0]-p[0])<a*.9 and abs(q[1]-p[1])<a*.9 for p in man): continue
                if any(abs(q[0]-p[0])<4 and abs(q[1]-p[1])<4 for p in X.get(n,[])): continue
                r.setdefault(k,[]).append((q[0],q[1],src,q[2] if len(q)>2 else 0))
        for A in(J2.get(n,{}),J3.get(n,{})):
            for k,v in A.items():
                for q in v:
                    if any(abs(q[0]-p[0])<4 and abs(q[1]-p[1])<4 for p in X.get(n,[])): continue
                    if all(abs(q[0]-p[0])>a*.8 or abs(q[1]-p[1])>a*.8 for p in r.get(k,[])): r.setdefault(k,[]).append((q[0],q[1],'mao',0))
        F[n]=r
    return M,F
