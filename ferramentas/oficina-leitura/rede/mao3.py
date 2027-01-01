# leitura direta no desenho: rótulo@x,y (na imagem girada r voltas), encostado no bloco mais próximo
import sys,json,glob,pickle
from usa2 import *
def grava3(txt,arq='mao3.json'):
    M=pickle.load(open('m.pkl','rb'));J=json.load(open(arq)) if glob.glob(arq) else {};J1=json.load(open('mao.json'));J2=json.load(open('mao2.json'))
    for l in txt.strip().split('\n'):
        n,v=l.split(':');n,r=n.split('/') if '/' in n else (n,'0');r=int(r);f=[x for x in M if x.endswith('-'+n.strip())];assert len(f)==1,(n,f);n=f[0]
        d=dados(f'{R}public/p/oficina--{n}.html');bw=bw_de(d);H,W=bw.shape;B=gira(bw,r);pos={q['p'] for q in d['linhas']};nz={(p.upper().lstrip('0') or '0'):p for p in pos};G=[(x+w/2,y+h/2) for a in (11,15,20) for x,y,w,h,i,k in grupos2(B,a) if w>h*.7]+[(x+w/2,y+h/2) for x,y,w,h,i in baloes(B)];o=J.get(n,{});inv=[];longe=0
        for t in v.split():
            p,c=t.split('@');p=nz.get(p.upper().lstrip('0') or '0')
            if not p: inv.append(t);continue
            for c in c.split(';'):
                x,y=map(float,c.split(','));g=min(G,key=lambda g:np.hypot(g[0]-x,g[1]-y),default=(1e9,1e9))
                if np.hypot(g[0]-x,g[1]-y)<12: x,y=g
                else: longe+=1
                x,y=desgira(x,y,W,H,r);o.setdefault(p,[]).append([float(x),float(y)])
        J[n]=o;t=set(o)|set(J2.get(n,{}))|set(J1.get(n) or M[n]['r']);print(n[-24:],'total',len(t),'/',len(pos),'sem encosto',longe,'fora',inv,'faltam',sorted(pos-t))
    json.dump(J,open(arq,'w'))
if __name__=='__main__': grava3(sys.stdin.read())
