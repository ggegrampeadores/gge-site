import torch,torch.nn as nn,random,sys,time
from cand import *
from PIL import ImageFont,ImageDraw
import subprocess
torch.set_num_threads(2)
CS='0123456789ABCDEFGH-';IX={c:i+1 for i,c in enumerate(CS)}
HH,WW=32,96
def caixa(ink):
    ys,xs=np.nonzero(ink>127)
    if len(xs)<4: return None
    a=ink[ys.min():ys.max()+1,xs.min():xs.max()+1];h,w=a.shape;s=min(28/h,92/w);a=cv2.resize(a,(max(2,int(w*s)),max(2,int(h*s))),interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR)
    o=np.zeros((HH,WW),np.uint8);h,w=a.shape;y=(HH-h)//2;x=(WW-w)//2;o[y:y+h,x:x+w]=a;return o
class Net(nn.Module):
    def __init__(s):
        super().__init__()
        def b(i,o,p): return [nn.Conv2d(i,o,3,padding=1,bias=False),nn.BatchNorm2d(o),nn.ReLU(),nn.Conv2d(o,o,3,padding=1,bias=False),nn.BatchNorm2d(o),nn.ReLU(),nn.MaxPool2d(p)]
        s.c=nn.Sequential(*b(1,24,2),*b(24,48,2),*b(48,96,(2,1)),*b(96,128,(4,1)));s.g=nn.GRU(128,96,bidirectional=True,batch_first=True);s.f=nn.Linear(192,len(CS)+1)
    def forward(s,x):
        z=s.c(x)[:,:,0].transpose(1,2);z,_=s.g(z);return s.f(z).log_softmax(2)
def fontes():
    o=subprocess.run(['fc-list',':lang=en','file'],capture_output=True,text=True).stdout.split('\n');F=[]
    for l in o:
        p=l.strip().rstrip(':').strip()
        if p.endswith(('ttf','otf')) and not re.search(r'(?i)symbol|emoji|math|ding|icon|noto(?!sans-|serif-|sansdisplay)|script|awesome|music|barcode|braille',p): F.append(p)
    return F
def rot(t):
    r=random.random();n=random.randint(1,130) if random.random()<.85 else random.randint(1,999);s=str(n)
    if n<10 and random.random()<.35: s='0'+s
    if random.random()<.15: s=str(random.randint(1,199)).zfill(3)
    if r<.1: s+=random.choice('ABCD')
    elif r<.14: s+='-'+str(random.randint(1,9))
    return s
def sint(F,t=None):
    t=t or rot(0)
    while True:
        try: f=ImageFont.truetype(random.choice(F),60);b=f.getbbox(t);break
        except Exception: pass
    w,h=b[2]-b[0],b[3]-b[1]
    if w<5 or h<5 or w>400: return sint(F,t)
    im=Image.new('L',(w+80,h+80),0);ImageDraw.Draw(im).text((40-b[0],40-b[1]),t,font=f,fill=255);a=np.array(im)
    if random.random()<.5:
        k=random.randint(2,7);a=cv2.dilate(a,np.ones((k,k),np.uint8)) if random.random()<.7 else cv2.erode(a,np.ones((min(k,3),)*2,np.uint8))
    return dist(a,60),t
def dist(a,alt):
    H,W=a.shape;big=random.random()<.35
    an=np.deg2rad(random.uniform(-38,38) if big else random.uniform(-7,7));sh=random.uniform(-.6,.6) if big else random.uniform(-.25,.25);sx=random.uniform(.65,1.25)
    M=np.array([[np.cos(an),-np.sin(an)],[np.sin(an),np.cos(an)]])@np.array([[sx,sh],[0,1]]);e=random.uniform(11,30)/alt;M=M*e
    c=np.array([[0,0],[W,0],[0,H],[W,H]])@M.T;mn=c.min(0)-3;sz=(c.max(0)+3-mn).astype(int)
    o=cv2.warpAffine(a,np.hstack([M,(-mn)[:,None]]),tuple(int(v) for v in sz),flags=cv2.INTER_AREA)
    o=((o>random.randint(70,170))*255).astype(np.uint8)
    h,w=o.shape
    if random.random()<.2: cv2.line(o,(random.randint(0,w),random.randint(0,h)),(random.choice([0,w]),random.randint(0,h)),255,1)
    if random.random()<.25: o[np.random.rand(h,w)<random.uniform(.005,.04)]^=255
    return o
def lixo(pool): return random.choice(pool)
def bw_de(d):
    im=np.array(Image.open(R+'public'+d['img']).convert('L'));return ((im<128)*255).astype(np.uint8)
def reais():
    L=[];J=[];vis=set()
    for f in sorted(glob.glob(R+'public/p/oficina--*.html')):
        d=dados(f)
        if not d['img'] or 'senco' in f: continue
        bw=bw_de(d);h=bw.tobytes().__hash__()
        if h in vis: continue
        vis.add(h);H,W=bw.shape;np_=len({l['p'] for l in d['linhas']})
        C=[(x+w/2,y+h_/2,i) for x,y,w,h_,i in baloes(bw)]+[(x+w/2,y+h_/2,i) for x,y,w,h_,i,_ in grupos(bw)]
        P=[(x*W/100,y*H/100,norm(k)) for k,p in d['hot'].items() for x,y in p]
        bom=len(d['hot'])/np_>.5
        for cx,cy,i in C:
            q=min(P,key=lambda p:(p[0]-cx)**2+(p[1]-cy)**2,default=None);ds=np.hypot(q[0]-cx,q[1]-cy) if q else 99
            if ds<7 and bom and set(q[2])<=set(CS): L.append((i,q[2]))
            elif np_==len(d['hot']) and ds>40: J.append(i)
    return L,J
if __name__=='__main__':
    F=fontes();ok=[]
    for p in F:
        try:
            f=ImageFont.truetype(p,40);a=Image.new('L',(300,60));ImageDraw.Draw(a).text((5,5),'0123456',font=f,fill=255)
            if np.array(a).sum()>3e5 and np.array(a).sum()<2.2e6: ok.append(p)
        except Exception: pass
    F=ok;RL,J=reais();print('fontes',len(F),'reais',len(RL),'lixo',len(J),flush=True)
    random.shuffle(RL);val=RL[:500];tr=RL[500:]
    net=Net();opt=torch.optim.AdamW(net.parameters(),2e-3);ctc=nn.CTCLoss(zero_infinity=True);N=3600;t0=time.time();sched=torch.optim.lr_scheduler.OneCycleLR(opt,3e-3,total_steps=N)
    from concurrent.futures import ThreadPoolExecutor
    def am():
        r=random.random()
        if r<.4:
            i,t=random.choice(tr);a=i
            if random.random()<.6: a=dist(cv2.copyMakeBorder(cv2.resize(i,None,fx=3,fy=3),20,20,20,20,cv2.BORDER_CONSTANT),i.shape[0]*3)
        elif r<.48 and J: a,t=random.choice(J),''
        else: a,t=sint(F)
        c=caixa(a);return (c,t) if c is not None else am()
    for st in range(N):
        B=[am() for _ in range(64)];x=torch.tensor(np.stack([b[0] for b in B])).float()[:,None]/255
        # o texto real pode ter zero à esquerda que o rótulo não guarda: tolerado
        y=[[IX[c] for c in b[1]] for b in B];p=net(x);l=ctc(p.transpose(0,1),torch.tensor([v for z in y for v in z]),torch.full((64,),p.shape[1]),torch.tensor([len(z) for z in y]))
        opt.zero_grad();l.backward();nn.utils.clip_grad_norm_(net.parameters(),5);opt.step();sched.step()
        if st%300==299 or st==50:
            net.eval();ok=0
            with torch.no_grad():
                x=torch.tensor(np.stack([caixa(i) if caixa(i) is not None else np.zeros((HH,WW),np.uint8) for i,_ in val])).float()[:,None]/255;q=net(x).argmax(2)
            for r,(_,t) in zip(q.tolist(),val):
                s=''.join(CS[a-1] for a,b in zip(r,[0]+r) if a and a!=b);ok+=(s.lstrip('0')==t)
            print(st,round(l.item(),3),'acerto real',ok/len(val),int(time.time()-t0),'s',flush=True);net.train();torch.save(net.state_dict(),'net.pt')
