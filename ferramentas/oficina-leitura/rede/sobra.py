# folha dos candidatos ainda sem dono, para leitura a olho
import sys,json
from bal import *
F9=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',11)
M=pickle.load(open('m.pkl','rb'));J=json.load(open('mao.json')) if glob.glob('mao.json') else {}
def sobras(n,a=None,r=None,lim=-6,mx=16,largo=None):
    d=dados(f'{R}public/p/oficina--{n}.html');m=M[n];bw=bw_de(d);H,W=bw.shape;r=m['z']['rot'] if r is None else r;a=a or m['z']['alt'];B=gira(bw,r);L=[]
    for Mx in(B,semlinhas(B,a)):
        for x,y,w,h,i,k in grupos2(Mx,a,3.3,.28):
            if w<a*.25: continue
            L.append((x+w/2,y+h/2,w,h,i,'g',vizinho(B,x,y,w,h,a)))
    P=probs(L);pv=-np.array([ (P[i,:,0].sum().item()) for i in range(len(L))]) if len(L) else []
    oc=[(x,y) for V in (J.get(n) or {k:v for k,v in m['r'].items()}).values() for x,y,*_ in V]
    C=[]
    for i in np.argsort([(-min(v,8)+4*l[6]-l[2]/a) for v,l in zip(pv,L)]):
        l=L[i]
        if pv[i]<1.2: continue
        x,y=desgira(l[0],l[1],W,H,r)
        if any(abs(x-o[0])<a*1.1 and abs(y-o[1])<a*1.1 for o in oc): continue
        if any(abs(l[0]-c[2])<a*1.0 and abs(l[1]-c[3])<a*.7 for c in C): continue
        C.append((x,y,l[0],l[1],float(pv[i])))
        if len(C)>=mx: break
    C.sort(key=lambda c:(round(c[3]/(a*6)),c[2]))
    return B,a,C
def pag(ns,sai,esc={},C=16,z=(78,50),**k):
    G=pickle.load(open('sob.pkl','rb')) if glob.glob('sob.pkl') else {};T=[]
    for n in ns:
        kw=dict(k);kw.update(esc.get(n,{}));B,a,c=sobras(n,**kw);G[n]=[(q[0],q[1]) for q in c];T.append((n,B,a,c))
    pickle.dump(G,open('sob.pkl','wb'));alt=sum(34+((len(t[3])-1)//C+1)*(z[1]+4) for t in T);S=Image.new('RGB',(C*(z[0]+4),alt),(190,190,190));dr=ImageDraw.Draw(S);y=0
    for n,B,a,c in T:
        m=M[n];tem=J.get(n) or m['r'];f=[p for p in m['z']['pos'] if p not in tem]
        dr.text((2,y+1),f'{n} ({len(c)})',fill=0,font=FN);dr.text((2,y+17),'faltam: '+' '.join(f)[:150],fill=0,font=FN);y+=34;im=Image.fromarray(255-B)
        for i,q in enumerate(c):
            hh=a*.95;ww=hh*z[0]/z[1]*1.15;hh*=1.15;S.paste(im.crop((int(q[2]-ww),int(q[3]-hh),int(q[2]+ww),int(q[3]+hh))).resize(z,3),((i%C)*(z[0]+4),y+(i//C)*(z[1]+4)))
            dr.text(((i%C)*(z[0]+4),y+(i//C)*(z[1]+4)-2),str(i),fill=(230,0,0),font=F9)
        y+=((len(c)-1)//C+1)*(z[1]+4)
    S.save(sai);print(S.size)
