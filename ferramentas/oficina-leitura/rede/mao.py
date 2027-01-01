import json,pickle,sys
from cand import dados,R
K=pickle.load(open('bal.pkl','rb'))
def grava(txt,arq='mao.json'):
    try: J=json.load(open(arq))
    except Exception: J={}
    for l in txt.strip().split('\n'):
        n,v=l.split(':');n=n.strip();v=v.split()
        import glob
        f=glob.glob(f'{R}public/p/oficina--*{n}.html');f=[x for x in f if x.endswith('-'+n+'.html')] or f
        f=[x for x in f if x.split('oficina--')[1][:-5] in K];assert len(f)==1,(n,f)
        n=f[0].split('oficina--')[1][:-5];o=K[n];d=dados(f[0]);pos={l['p'] for l in d['linhas']};nz={(p.upper().lstrip('0') or '0'):p for p in pos}
        r={};inv=[]
        for a,q in zip(v,o):
            if a=='x': continue
            p=nz.get(a.upper().lstrip('0') or '0')
            if p is None: inv.append(a);continue
            r.setdefault(p,[]).append([q[0],q[1]])
        J[n]=r;print(n[-22:],'lidos',len(v),'de',len(o),'| posições',len(r),'/',len(pos),'| fora da lista',inv,'| faltam',sorted(pos-set(r)))
    json.dump(J,open(arq,'w'))
if __name__=='__main__': grava(sys.stdin.read())
