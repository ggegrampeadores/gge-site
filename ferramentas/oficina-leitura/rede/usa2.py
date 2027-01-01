from usa import *
import usa
def semlinhas(bw,a):
    o=bw.copy()
    for k in ((int(a*1.5),1),(1,int(a*1.7))):
        l=cv2.morphologyEx(bw,cv2.MORPH_OPEN,np.ones((k[1],k[0]),np.uint8))
        g=cv2.morphologyEx(l,cv2.MORPH_OPEN,np.ones((6,1) if k[1]==1 else (1,6),np.uint8))   # traço grosso não é linha de chamada
        l=cv2.subtract(l,g);o=cv2.subtract(o,l)
    return o
def grupos2(bw,a,lim=3.1,tol=.22):
    """blocos com a altura conhecida do número nesta página, colados ou não"""
    n,lab,st,_=cv2.connectedComponentsWithStats(bw,8);cs=[]
    for i in range(1,n):
        x,y,w,h,ar=st[i]
        if a*(1-tol)<=h<=a*(1+tol)+1 and 2<=w<=a*3.2 and ar/(w*h)>.12: cs.append((x,y,w,h,i))
        elif w<=a*.9 and h<=a*.9 and ar>=5: cs.append((x,y,w,h,-i))  # pedaço (número falhado)
    cs.sort();out=[]
    for i,c in enumerate(cs):
        k=[c];fim=c[0]+c[2]
        def solta(k):
            x0=min(q[0] for q in k);y0=min(q[1] for q in k);x1=max(q[0]+q[2] for q in k);y1=max(q[1]+q[3] for q in k)
            if a*(1-tol)<=y1-y0<=a*(1+tol)+1 and x1-x0<=a*lim:
                out.append((x0,y0,x1-x0,y1-y0,np.isin(lab[y0:y1,x0:x1],[abs(q[4]) for q in k]).astype(np.uint8)*255,len(k)))
        solta(k)
        for j in range(i+1,len(cs)):
            d=cs[j]
            if d[0]-fim>a*.7: break
            y0=min(q[1] for q in k+[d]);y1=max(q[1]+q[3] for q in k+[d])
            if y1-y0>a*(1+tol)+1: continue
            k.append(d);fim=max(fim,d[0]+d[2]);solta(k)
            if len(k)==6: break
    return out
def gira(bw,r): return np.ascontiguousarray(np.rot90(bw,r))
def desgira(X,Y,W,H,r): return {0:(X,Y),1:(W-Y,X),2:(W-X,H-Y),3:(Y,H-X)}[r]
def janelas(B,a,ml,passo=3):
    """varredura: janelas com a altura do número, limpas em cima e embaixo"""
    H,W=B.shape;I=cv2.integral((B>0).astype(np.uint8));A=int(round(a));out=[]
    s=lambda x0,y0,x1,y1:I[y1,x1]-I[y0,x1]-I[y1,x0]+I[y0,x0]
    for nl in range(1,ml+1):
        w=int(round(a*(.78*nl+.12)));xs=np.arange(2,W-w-3,passo);ys=np.arange(4,H-A-5)
        X,Y=np.meshgrid(xs,ys);X=X.ravel();Y=Y.ravel()
        ink=s(X,Y,X+w,Y+A)/(w*A);top=s(X,Y-2,X+w,Y-1);bot=s(X,Y+A+1,X+w,Y+A+2);t1=s(X,Y,X+w,Y+2);b1=s(X,Y+A-2,X+w,Y+A)
        ok=(ink>.13)&(ink<.72)&(top<=1+w*.06)&(bot<=1+w*.06)&(t1>=2)&(b1>=2)
        out+=[(int(x),int(y),w,A,B[y:y+A,x:x+w],nl) for x,y in zip(X[ok],Y[ok])]
    return out
def completa(d,z,dens=True,corte=-.35):
    """segunda passada: usa a altura, a rotação e o tipo aprendidos na primeira"""
    bw=bw_de(d);H,W=bw.shape;r=z['rot'];B=gira(bw,r);a=z['alt'];pos=z['pos'];labs=[nrm(p) for p in pos]
    h_,w_=B.shape;L=[]
    if not z['bal']:
        for M in (B,semlinhas(B,a)):
            for x,y,w,h,i,n in grupos2(M,a): L.append((x+w/2,y+h/2,w,h,i,'g',vizinho(B,x,y,w,h,a)))
    else:
        for x,y,w,h,i in baloes(B): L.append((x+w/2,y+h/2,w,h,i,'b',0))
        t=pont(probs(L),labs).max(1) if L else np.zeros(0);hs=[np.ptp(np.nonzero(L[i][4])[0])+1 for i in range(len(L)) if t[i]>-.2]
        a=float(np.median(hs)) if len(hs)>3 else a*.55
        for M in (B,semlinhas(B,a)):
            for x,y,w,h,i,n in grupos2(M,a): L.append((x+w/2,y+h/2,w,h,i,'g',0))
    P=probs(L);s=pont(P,labs)
    res=escolhe(L,s,labs,corte,a)
    if dens:
        falt=[j for j in range(len(pos)) if j not in res]
        if falt:
            ml=max(len(labs[j]) for j in falt);J=janelas(B,a,min(ml+ (1 if any(len(labs[j])==1 for j in falt) else 0),4))
            J=[(x+w/2,y+h/2,w,h,i,'j',0) for x,y,w,h,i,n in J]
            if len(J)>60000: J=J[::len(J)//60000+1]
            P2=probs(J);s2=pont(P2,[labs[j] for j in falt])
            for i in np.nonzero(s2.max(1)>corte)[0]:
                l=J[i];s2[i]-=1.5*vizinho(B,int(l[0]-l[2]/2),int(l[1]-l[3]/2),l[2],l[3],a)
            r2=escolhe(J,s2,[labs[j] for j in falt],corte,a)
            for k,v in r2.items():
                j=falt[k]
                # não pisar em número já achado
                v=[q for q in v if not any(abs(q[0]-o[0])<a*.9 and abs(q[1]-o[1])<a*.7 for o in sum(res.values(),[]))]
                if v: res[j]=[max(v,key=lambda q:q[2])]
    out={}
    for j,v in res.items():
        out[pos[j]]=[]
        for X,Y,sc,w,h in v:
            x,y=desgira(X,Y,W,H,r);out[pos[j]].append((x,y,sc,w,h))
    return out
def corrida(t):
    m=0
    for l in t:
        k=0
        for v in l:
            k=k+1 if v else 0
            if k>m: m=k
    return m
def vizinho(B,x,y,w,h,a):
    """tinta com cara de algarismo colada ao lado = número cortado"""
    g=int(a*.6);p=0
    for t in(B[max(0,y):y+h,max(0,x-g):max(0,x)],B[max(0,y):y+h,x+w:x+w+g]):
        if t.size and t.any():
            ys=np.nonzero(t.any(1))[0]
            if ys.max()-ys.min()>h*.7 and (corrida(t>0)>=max(4,a*.3) or corrida((t>0).T)>=h*.75): p+=1
    return p
def escolhe(L,s,labs,corte,a):
    if not len(L): return {}
    s=s.copy()
    for i,l in enumerate(L): s[i]-=1.5*l[6]
    b=s.argmax(1);v=s[np.arange(len(L)),b];o=np.argsort(-v);us=[];res={}
    for i in o:
        if v[i]<corte: break
        x,y,w,h=L[i][:4]
        if any(abs(x-u[0])<(w+u[2])*.45 and abs(y-u[1])<(h+u[3])*.45 for u in us): continue
        us.append((x,y,w,h));res.setdefault(int(b[i]),[]).append((x,y,float(v[i]),w,h))
    return res
def cob(d,res):
    W,H=Image.open(R+'public'+d['img']).size;ab=cf=0
    for k,p in d['hot'].items():
        if k in res: ab+=1;cf+=min(np.hypot(a[0]-x*W/100,a[1]-y*H/100) for a in res[k] for x,y in p)<16
    return f'{cf}/{ab}'
