import sys; sys.path.insert(0,'/home/claude/oficina/scripts')
import hotspots as h, cv2, numpy as np, json
def caixas_de(g):
    W=g.shape[1]
    _, bw = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    cont,_=cv2.findContours(bw, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    lo,hi=W*0.011,W*0.045; cx=[]
    for c in cont:
        x,y,w,hh=cv2.boundingRect(c)
        if not(lo<=w<=hi and lo<=hh<=hi and 0.8<=w/hh<=1.25): continue
        a,per=cv2.contourArea(c),cv2.arcLength(c,True)
        if per==0 or 4*np.pi*a/per**2<0.72: continue
        if any(abs(x-X)<w*0.3 and abs(y-Y)<hh*0.3 for X,Y,_,_ in cx): continue
        cx.append((x,y,w,hh))
    return cx
def ler(g,cx,marg,lado,er,cel,psm):
    if not cx: return {}
    cols=10; lin=(len(cx)+cols-1)//cols
    mos=np.full((lin*cel,cols*cel),255,np.uint8); pad=(cel-lado)//2
    for n,(x,y,w,hh) in enumerate(cx):
        m=int(w*marg); cr=g[y+m:y+hh-m,x+m:x+w-m]
        if cr.size==0: continue
        cr=cv2.resize(cr,(lado,lado),interpolation=cv2.INTER_CUBIC)
        _,cr=cv2.threshold(cr,128,255,cv2.THRESH_BINARY)
        if er: cr=cv2.dilate(cr,np.ones((er,er),np.uint8))
        r,q=divmod(n,cols); mos[r*cel+pad:r*cel+pad+lado,q*cel+pad:q*cel+pad+lado]=cr
    lid={}
    for ln in h.tess(mos,psm,True).splitlines()[1:]:
        c=ln.split('\t')
        if len(c)<12 or not c[11].strip(): continue
        x,y,w,hh=map(int,c[6:10]); n=(y+hh//2)//cel*cols+(x+w//2)//cel
        if n<len(cx): lid[n]=h.norm(c[11])
    return lid
if __name__=='__main__':
    for pdf in sys.argv[1:]:
        im=h.desenho(pdf); g=np.array(im); cx=caixas_de(g)
        nome=pdf.split('/')[-1][:-4]; pos={str(int(r['pos'])) for r in h.ACERVO[nome]['rows'] if str(r.get('pos') or '').strip().isdigit()}
        for marg in (0.18,0.24):
          for lado in (48,72):
            for er in (0,3,5):
              lid=ler(g,cx,marg,lado,er,lado+50,'11')
              ok=len({v for v in lid.values() if v in pos})
              print(nome[-12:],marg,lado,er,'caixas',len(cx),'lidas',len(lid),'certas',ok)
