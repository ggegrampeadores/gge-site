# segundo leitor sobre TODOS os pontos das páginas
import json,re,glob,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from rapidocr_onnxruntime import RapidOCR
import pickle
E=RapidOCR(intra_op_num_threads=2);M=pickle.load(open('/home/claude/oc/m.pkl','rb'));K=set(json.load(open('/home/claude/oc/mao.json')))
ROT={'pinador-pneumatico-rocama-pf50':2,'pinador-pneumatico-ultra-f-50-d1':1,'pinador-pneumatico-pdr-pro-650':3}
C=[];A=[];vis=set()
for g in sorted(glob.glob('public/p/oficina--*.html')):
    d=json.loads(re.search(r'id="ofdados"[^>]*>(.*?)</script>',open(g).read(),re.S)[1]);n=d['id']
    if not d['img'] or re.search('-lu-|-lt-|-lnf-|airfix-pcn|hammer',n) : continue
    im=Image.open('public'+d['img']).convert('L');k=hash(im.tobytes())
    if k in vis: continue
    vis.add(k);W,H=im.size;r=ROT.get(n,M[n]['z']['rot'] if n in M else 0);a=min(26,max(10,M[n]['z']['alt']*(.62 if M[n]['z']['bal'] else 1))) if n in M else 20
    for p,v in d['hot'].items():
        for x,y in v:
            X,Y=x*W/100,y*H/100;s=int(a*2.6);c=im.crop((int(X-s),int(Y-s),int(X+s),int(Y+s))).rotate(90*r);q=np.array(c);m=q.shape[0]//2;lw=a*(2.7 if len(p)>4 else .5*len(p)+.8);cc=q[int(m-a*.75):int(m+a*.75),max(0,int(m-lw)):int(m+lw)]
            C.append(cv2.cvtColor(cv2.resize(cc,None,fx=44/cc.shape[0],fy=44/cc.shape[0],interpolation=cv2.INTER_CUBIC),cv2.COLOR_GRAY2BGR));A.append((n,p,x,y,c))
T=E.text_recognizer(C)[0];L=[]
for (n,p,x,y,c),(t,cf) in zip(A,T):
    u=re.sub(r'\D','',t.replace('O','0').replace('o','0').replace('I','1').replace('l','1'));q=re.sub(r'\D','',p).lstrip('0')
    if re.search(r'[ab]$',p): q=q
    if u and cf>.55 and q not in u and u.lstrip('0') not in q: L.append((n,p,x,y,c,t,cf))
print(len(A),len(L));cw=62;L=L[:440];S=Image.new('RGB',(22*(cw+1),((len(L)+21)//22)*(44+13)),'#bbb');dr=ImageDraw.Draw(S);F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',11)
for k,(n,p,x,y,c,t,cf) in enumerate(L):
    u,w=(k%22)*(cw+1),(k//22)*57;c=c.resize((cw,cw),3).crop((0,9,cw,53));S.paste(c,(u,w));dr.text((u,w+43),f'{p}',fill='red',font=F);dr.text((u+36,w+43),str(k),fill='#555',font=F)
S.save('/tmp/a.png');json.dump([list(l[:4])+[l[5]] for l in L],open('/tmp/S.json','w'));print(S.size)
