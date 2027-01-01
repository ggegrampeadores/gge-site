import sys,pickle
from usa2 import *
from PIL import ImageDraw,ImageFont
FN=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',13)
def anel(bw,thr=.5,tam=None):
    """acha todos os balões pela forma média dos balões já reconhecidos"""
    b=baloes(bw);b=[q for q in b if tam is None or abs(max(q[2],q[3])-tam)<=3]
    if len(b)<4: return b and [],None
    dm=np.array([(q[2],q[3]) for q in b]);m=np.median(dm,0)
    b=[q for q,t in zip(b,dm) if abs(t-m).max()<=3];p=6;w,h=int(m[0])+2*p,int(m[1])+2*p;ac=np.zeros((h,w),np.float32);n=0
    for x,y,bw_,bh,_ in b:
        cx,cy=x+bw_/2,y+bh/2;X,Y=int(round(cx-w/2)),int(round(cy-h/2))
        if X<0 or Y<0 or X+w>bw.shape[1] or Y+h>bw.shape[0]: continue
        ac+=bw[Y:Y+h,X:X+w]/255;n+=1
    ac/=max(n,1);ac=np.pad(ac,0).astype(np.float32);B=np.pad(bw,20).astype(np.float32)/255
    r=cv2.matchTemplate(B,ac,cv2.TM_CCOEFF_NORMED);out=[]
    while True:
        _,v,_,(x,y)=cv2.minMaxLoc(r)
        if v<thr: break
        out.append((x-20+w/2,y-20+h/2,w,h,v));r[max(0,y-h//2):y+h//2,max(0,x-w//2):x+w//2]=0
        if len(out)>300: break
    return out,ac
if __name__=='__main__':
    for n in sys.argv[1:]:
        d=dados(f'{R}public/p/oficina--{n}.html');bw=bw_de(d);o,ac=anel(bw);print(n,bw.shape,len({l['p'] for l in d['linhas']}),'balões',len(o),[round(q[4],2) for q in o][::8],None if ac is None else ac.shape)
