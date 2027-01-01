from final import *
from cand import *
from treino import bw_de
from usa2 import gira
from PIL import ImageDraw,ImageFont
import hashlib
FN=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',11);FP=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',10)
M,F=finais();vis=set();Ix=[];cw,ch=50,30;C=26;H_=1480
k=lambda p:[int(x) if x.isdigit() else x for x in re.findall(r'\d+|\D+','0'+p if not p[:1].isdigit() else p)]
S=None;y=H_;pg=0;OUT=[]
def nova():
    global S,y,pg,dr
    if S is not None: S.save(f'/tmp/c{pg}.png')
    pg+=1;S=Image.new('RGB',(C*(cw+2),H_),(195,195,195));dr=ImageDraw.Draw(S);y=0
def ordk(p):
    m=re.match(r'\D*(\d+)(.*)',p);return (int(m[1]) if m else 0,p)
import pickle
for n,r in F.items():
    if not any(q[2]=='auto' for v in r.values() for q in v): continue
    d=dados(f'{R}public/p/oficina--{n}.html');h=hashlib.md5(open(R+'public'+d['img'],'rb').read()).hexdigest()
    if h in vis: continue
    vis.add(h);z=M[n]['z'];ro=z['rot'];bw=bw_de(d);H,W=bw.shape;B=gira(bw,ro);im=Image.fromarray(255-B);a=z['alt']*(.62 if z['bal'] else 1)
    L=[(ordk(p),p,q) for p,v in r.items() for q in v if q[2]=='auto'];L.sort(key=lambda t:t[0])
    inv={0:lambda x,y:(x,y),1:lambda x,y:(y,W-x),2:lambda x,y:(W-x,H-y),3:lambda x,y:(H-y,x)}[ro]
    for i in range(0,len(L),C):
        if y+ch+14+(13 if i==0 else 0)>H_: nova()
        if i==0: dr.text((2,y),n.split('pneumatico-')[-1]+f'  [{len(Ix)}]',fill=(0,0,160),font=FN);y+=13
        for j,(_,p,q) in enumerate(L[i:i+C]):
            x0,y0=inv(q[0],q[1]);hh=a*.85;ww=hh*cw/ch;S.paste(im.crop((int(x0-ww),int(y0-hh),int(x0+ww),int(y0+hh))).resize((cw,ch),3),(j*(cw+2),y));dr.text((j*(cw+2)+2,y+ch-1),p,fill=(220,0,0),font=FN);dr.text((j*(cw+2)+27,y+ch),str(len(Ix)%1000),fill=(110,110,110),font=FP);Ix.append((n,p,q[0],q[1]))
        y+=ch+13
S.save(f'/tmp/c{pg}.png');pickle.dump(Ix,open('ix.pkl','wb'));print(pg,len(Ix))
