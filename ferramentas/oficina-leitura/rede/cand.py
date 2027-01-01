# candidatos a número: (A) grupos de blocos com cara de algarismo; (B) miolo de balões redondos/ovais
import cv2,numpy as np,sys
sys.path.insert(0,'/home/claude/oc')
from ler import *
def comps(bw,mask=None):
    n,lab,st,cen=cv2.connectedComponentsWithStats(bw,8);return n,lab,st
def baloes(bw):
    H,W=bw.shape;out=[];inv=255-bw
    # miolo branco fechado por um contorno = componente do fundo
    n,lab,st,cen=cv2.connectedComponentsWithStats(inv,4)
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if not(12<=w<=90 and 12<=h<=90 and .45<=w/h<=2.2): continue
        m=(lab[y:y+h,x:x+w]==i).astype(np.uint8)*255
        c,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        c=max(c,key=cv2.contourArea);A=cv2.contourArea(c)
        if len(c)<8 or A<100: continue
        (cx,cy),(d1,d2),ang=cv2.fitEllipse(c);e=np.pi*d1*d2/4
        if e<=0 or not(.86<=A/e<=1.1) or min(d1,d2)/max(d1,d2)<.42: continue
        f=np.zeros((h,w),np.uint8);cv2.drawContours(f,[c],-1,255,-1)
        ink=cv2.bitwise_and(bw[y:y+h,x:x+w],f);r=ink.sum()/255/A
        if not(.035<=r<=.62): continue
        out.append((x,y,w,h,ink))
    return out
def grupos(bw):
    H,W=bw.shape;n,lab,st,cen=cv2.connectedComponentsWithStats(bw,8);cs=[]
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if not(8<=h<=46 and 2<=w<=h*1.3 and a>=12 and a/(w*h)>.14): continue
        cs.append((x,y,w,h,i))
    cs.sort();us=set();g=[]
    for i,c in enumerate(cs):
        if i in us: continue
        k=[c];us.add(i);fim=c[0]+c[2]
        for j in range(i+1,len(cs)):
            d=cs[j]
            if d[0]-fim>c[3]*.75: break
            if j in us or abs(d[1]+d[3]/2-c[1]-c[3]/2)>c[3]*.32 or abs(d[3]-c[3])>c[3]*.35 or d[0]<fim-c[3]*.25: continue
            k.append(d);us.add(j);fim=d[0]+d[2]
            if len(k)==4: break
        x0=min(a[0] for a in k);y0=min(a[1] for a in k);x1=max(a[0]+a[2] for a in k);y1=max(a[1]+a[3] for a in k)
        ink=np.isin(lab[y0:y1,x0:x1],[a[4] for a in k]).astype(np.uint8)*255
        g.append((x0,y0,x1-x0,y1-y0,ink,len(k)))
    return g
