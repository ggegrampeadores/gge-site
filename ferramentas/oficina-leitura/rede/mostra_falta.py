# junta tudo (leitor + correções + leitura à mão), por desenho; grava hot.json
from final import *
import hashlib
M,F=finais();Ix=pickle.load(open('ix.pkl','rb'));C={}
for t in open('corr.txt').read().split(): i,v=t.split('=');C[int(i)]=v
G={}
for n in F:
    d=dados(f'{R}public/p/oficina--{n}.html');G.setdefault(hashlib.md5(open(R+'public'+d['img'],'rb').read()).hexdigest(),[]).append((n,d))
por={}
for i,(n,p,x,y) in enumerate(Ix): por.setdefault(n,[]).append((C.get(i,p),x,y,i in C))
def nz(pos):
    o={(p.upper().lstrip('0') or '0'):p for p in pos}
    for p in pos:
        m=re.fullmatch(r'(\d+)-1',p)
        if m and m[1] not in o: o[m[1]]=p
    for p in pos:
        m=re.fullmatch(r'(\d+)([ab])',p)
        if m and m[1] not in pos: o.setdefault('*'+m[1],[]).append(p)
    return o
H={};T=A=0;falta={};fora={}
NAO=json.load(open('nao.json')) if glob.glob('nao.json') else {}
for h,L in G.items():
    pts=[]   # (rótulo impresso, x, y)
    for n,d in L:
        if n in por: pts+=[(p,x,y) for p,x,y,_ in por[n] if p!='x']
        for p,v in F[n].items(): pts+=[(p,q[0],q[1]) for q in v if q[2]=='mao']
    for n,d in L:
        pos=list(dict.fromkeys(l['p'] for l in d['linhas']));o=nz(pos);z=M[n]['z'];a=z['alt']*(.6 if z['bal'] else 1);r={}
        for p,x,y in pts:
            kk=o.get('*'+p.upper().lstrip('0'))
            if kk:
                for k in kk: r.setdefault(k,[]).append((x,y))
                continue
            k=o.get(p.upper().lstrip('0') or '0')
            if k is None: fora.setdefault(n,set()).add(p);continue
            if all(abs(x-u)>a*1.3 or abs(y-v)>a*.9 for u,v in r.get(k,[])): r.setdefault(k,[]).append((x,y))
        for p in pos:
            m=re.fullmatch(r'(\d+)[ab]',p)
            if m and p not in r and m[1] in r: r[p]=list(r[m[1]])
        if n.endswith('airfix-ap35'):
            W,Hh=z['W'],z['H']
            for k,(x,y) in {'9':(1728,401),'26':(1004,594),'11':(336,822)}.items(): r[k]=[q for q in r[k] if abs(q[0]-x)>14 or abs(q[1]-y)>14]
        H[n]={k:[[round(x*100/z['W'],2),round(y*100/z['H'],2)] for x,y in v] for k,v in r.items()}
        T+=len(pos);A+=len(r);falta[n]=[p for p in pos if p not in r]
json.dump(H,open('hot.json','w'));json.dump(falta,open('falta.json','w'))
if __name__=='__main__':
    print(T,A,T-A)
    for n,f in sorted(falta.items(),key=lambda t:-len(t[1])):
        if f: print(n.replace('pneumatico-','').replace('pregador-','').replace('grampeador-','').replace('pinador-',''),len(f),' '.join(f) if len(f)<60 else '', '| impressos fora:',' '.join(sorted(fora.get(n,[])))[:60])
