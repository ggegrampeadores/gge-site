# para cada número que falta, os 5 lugares mais parecidos do desenho
from usa2 import *
from final import *
from PIL import ImageDraw,ImageFont
import hashlib,pickle,glob,sys,time
M=pickle.load(open('m.pkl','rb')) if 'pickle' in globals() else None
falta=json.load(open('falta.json'));H_=json.load(open('hot.json'));FN=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',11);vis=set();R_=[];t0=time.time()
SO=sys.argv[1:] 
for n,f in falta.items():
    d=dados(f'{R}public/p/oficina--{n}.html');h=hashlib.md5(open(R+'public'+d['img'],'rb').read()).hexdigest()
    if not f or h in vis or re.search('an635h|an935h|af601|af635|at638a|an924',n): continue
    vis.add(h);z=M[n]['z'];ro={'pinador-pneumatico-rocama-pf50':2,'pinador-pneumatico-ultra-f-50-d1':1,'pinador-pneumatico-pdr-pro-650':3}.get(n,z['rot']);bw=bw_de(d);H,W=bw.shape;B=gira(bw,ro);a=z['alt']*(.62 if z['bal'] else 1);a=min(max(a,9),26)
    inv={0:lambda x,y:(x,y),1:lambda x,y:(y,W-x),2:lambda x,y:(W-x,H-y),3:lambda x,y:(H-y,x)}[ro]
    oc=np.array([inv(x*W/100,y*H/100) for v in H_[n].values() for x,y in v]);L=[]
    for k in (1,.86,1.16):
        for MM in (B,semlinhas(B,a*k)):
            L+=[(x+w/2,y+h_/2,w,h_,i) for x,y,w,h_,i,_ in grupos2(MM,a*k,3.3,.15)]
    L+=[(x+w/2,y+h_/2,w,h_,i) for x,y,w,h_,i,_ in janelas(B,a,3,3)]
    L=[l for l in L if not len(oc) or (np.maximum(np.abs(oc[:,0]-l[0])/1.3,np.abs(oc[:,1]-l[1]))>a*.8).all()]
    if len(L)>40000: L=L[::len(L)//40000+1]
    labs=[nrm(p) for p in f];S=pont(probs(L),labs)
    for j,p in enumerate(f):
        if not re.search(r'\d',p): continue
        o=np.argsort(-S[:,j])[:400];c=[]
        for i in o:
            if all(abs(L[i][0]-q[0])>a or abs(L[i][1]-q[1])>a*.7 for q in c): c.append((L[i][0],L[i][1],float(S[i,j])))
            if len(c)==5: break
        for q in c: R_.append((n,p,q,ro,a,desgira(q[0],q[1],W,H,ro)))
    print(n[-20:],len(L),int(time.time()-t0),flush=True);pickle.dump(R_,open('alvo.pkl','wb'))
