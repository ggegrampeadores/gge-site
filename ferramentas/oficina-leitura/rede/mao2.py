
import json,pickle,sys,glob,re
from cand import dados,R
def grava2(txt,arq='mao2.json'):
    G=pickle.load(open('sob.pkl','rb'));M=pickle.load(open('m.pkl','rb'))
    J=json.load(open(arq)) if glob.glob(arq) else {};J1=json.load(open('mao.json'))
    for l in txt.strip().split('\n'):
        n,v=l.split(':');f=[x for x in G if x.endswith('-'+n.strip())];assert len(f)==1,(n,f);n=f[0];d=dados(f'{R}public/p/oficina--{n}.html');pos={l['p'] for l in d['linhas']};nz={(p.upper().lstrip('0') or '0'):p for p in pos};r=J.get(n,{});inv=[]
        for t in v.split():
            i,a=t.split('=');p=nz.get(a.upper().lstrip('0') or '0')
            if p is None: inv.append(t);continue
            q=G[n][int(i)];
            if list(q) not in r.setdefault(p,[]): r[p].append(list(q))
        J[n]=r;t=set(r)|set(J1.get(n) or M[n]['r']);print(n[-24:],'novos',len(r),'total',len(t),'/',len(pos),'fora',inv,'faltam',sorted(pos-t))
    json.dump(J,open(arq,'w'))
if __name__=='__main__': grava2(sys.stdin.read())
