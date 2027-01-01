from final import *
from usa2 import *
from PIL import ImageDraw,ImageFont
Ix=pickle.load(open('ix.pkl','rb'));M=pickle.load(open('m.pkl','rb'));C={int(t.split('=')[0]) for t in open('corr.txt').read().split()};F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',12)
n0=None;L=[]
from rapidocr_onnxruntime import RapidOCR
E=RapidOCR(intra_op_num_threads=2)
crops=[];meta=[]
for i,(n,p,x,y) in enumerate(Ix):
    if i in C or re.search('af601|af635|an635h|an935h|an924|at638a',n): continue
    z=M[n]['z']
    if n!=n0: bw=bw_de(dados(f'{R}public/p/oficina--{n}.html'));B=gira(bw,z['rot']);H,W=bw.shape;n0=n
    X0,Y0={0:(x,y),1:(y,W-x),2:(W-x,H-y),3:(H-y,x)}[z['rot']];a=z['alt']*(.62 if z['bal'] else 1);hh=a*.72;ww=a*(.5*len(nrm(p))+.75)
    c=255-B[max(0,int(Y0-hh)):int(Y0+hh),max(0,int(X0-ww)):int(X0+ww)];crops.append(cv2.cvtColor(cv2.resize(c,None,fx=40/c.shape[0],fy=40/c.shape[0],interpolation=cv2.INTER_CUBIC),cv2.COLOR_GRAY2BGR));meta.append((i,p,B,X0,Y0,a))

T=E.text_recognizer(crops) if hasattr(E,"text_recognizer") else E.text_rec(crops);T=T[0]
for (i,p,B,X,Y,a),(t,c) in zip(meta,T):
    u=re.sub(r'[^0-9]','',t.replace('O','0').replace('o','0').replace('I','1').replace('l','1'));q=re.sub(r'\D','',p).lstrip('0')
    if u and q not in u and u.lstrip('0') not in q and c>.6: L.append((i,p,t,B,X,Y,a))
print(len(crops),len(L));cw,ch=64,34;S=Image.new('RGB',(21*(cw+2),((len(L)+20)//21)*(ch+14)),'#bbb');dr=ImageDraw.Draw(S)
for k,(i,p,t,B,X,Y,a) in enumerate(L):
    hh=a*.95;ww=hh*cw/ch;u,w=(k%21)*(cw+2),(k//21)*(ch+14);S.paste(Image.fromarray(255-B).crop((int(X-ww),int(Y-hh),int(X+ww),int(Y+hh))).resize((cw,ch),3),(u,w));dr.text((u+2,w+ch-1),p,fill='red',font=F);dr.text((u+34,w+ch-1),str(i),fill='#555',font=F)
S.save('/tmp/a.png');print(S.size)
