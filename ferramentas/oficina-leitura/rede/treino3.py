import pickle,time
from usa2 import *
usa.net.load_state_dict(torch.load('net.pt'));Z=pickle.load(open('z.pkl','rb'));POS=[];NEG=[];vis=set()
Q={};[Q.update(pickle.load(open(f,'rb'))) for f in ('q00.pkl','q10.pkl')]
INV={0:lambda x,y,W,H:(x,y),1:lambda x,y,W,H:(y,W-x),2:lambda x,y,W,H:(W-x,H-y),3:lambda x,y,W,H:(H-y,x)}
for n,(z,q) in Q.items():
    d=dados(f'{R}public/p/oficina--{n}.html');bw=bw_de(d);k=hash(bw.tobytes())
    if k in vis or re.search('-lu-|-lt-|-lnf-|airfix-pcn|hammer',n): continue
    vis.add(k);H,W=bw.shape;r=z['rot'];B=gira(bw,r);a=z['alt']
    P=[(*INV[r](v[0],v[1],W,H),nrm(p),v[2]) for p,V in q.items() for v in V];P=[p for p in P if p[3]>-.2]
    O=[(*INV[r](x*W/100,y*H/100,W,H),nrm(p)) for p,V in d['hot'].items() for x,y in V]
    conf=len(d['hot'])>len(z['pos'])*.28
    todos=[(x,y) for x,y,*_ in P]+[(x,y) for x,y,_ in O];rot=[]
    for x,y,t,_ in P: rot.append((x,y,t))
    if conf:
        for x,y,t in O:
            pr=[p for p in P if abs(p[0]-x)<a*1.2 and abs(p[1]-y)<a*.8]
            if not pr: rot.append((x,y,t))
    if z['bal']: G=[(x+w/2,y+h/2,w,h,i) for x,y,w,h,i in baloes(B)]
    else: G=[(x+w/2,y+h/2,w,h,i) for M in (B,semlinhas(B,a)) for x,y,w,h,i,_ in grupos2(M,a,3.1,.3) if not vizinho(B,x,y,w,h,a)]
    for x,y,t in rot:
        if not set(t)<=set(CS): continue
        dg=len(re.match(r'\d*',t)[0])
        for X,Y,w,h,i in G:
            if abs(X-x)>a*.45 or abs(Y-y)>a*.4: continue
            tt=t
            if not z['bal']:
                if w>a*1.02*3+4: continue
                nc=int(round((w+a*.1)/(a*.8)))
                if t[0]!='1' and dg<nc<=3 and dg==len(t): tt=t.zfill(nc)
                elif w<a*.48*len(t)-a*.3 and '1' not in t: continue
            for _ in range(2 if len(rot)>40 else 4): POS.append((i,tt))
            if not z['bal']:
                e=[random.randint(-1,2) for _ in range(4)];c=B[max(0,int(Y-h/2)-max(0,e[0])):int(Y+h/2)+max(0,e[1])+1,max(0,int(X-w/2)-max(0,e[2])):int(X+w/2)+max(0,e[3])+1]
                POS.append((c.copy(),tt))
    # lixo: só de desenho quase todo lido, longe de qualquer número
    if len(q)>=.9*len(z['pos']) or re.search('635h|935h|af601|af635|an924',n):
        N_=[(x+w/2,y+h/2,i) for x,y,w,h,i,_ in grupos2(B,a)]+[(x+w/2,y+h/2,i) for x,y,w,h,i,_ in janelas(B,a,3,5)]+[(x+w/2,y+h/2,i) for x,y,w,h,i in baloes(B)]
        random.shuffle(N_);m=0
        for x,y,i in N_:
            if all(abs(x-o[0])>a*2.8 or abs(y-o[1])>a*1.5 for o in todos): NEG.append(i.copy());m+=1
            if m>500: break
NEG=[i for i in NEG if caixa(i) is not None]
print('pos',len(POS),'neg',len(NEG),flush=True);random.shuffle(POS);val=POS[:600];tr=POS[600:];vn=NEG[:0]
F=pickle.load(open('fontes.pkl','rb')) if glob.glob('fontes.pkl') else None
if F is None:
    F=[]
    for p in fontes():
        try:
            f=ImageFont.truetype(p,40);im=Image.new('L',(300,60));ImageDraw.Draw(im).text((5,5),'0123456',font=f,fill=255)
            if 3e5<np.array(im).sum()<2.2e6: F.append(p)
        except Exception: pass
    pickle.dump(F,open('fontes.pkl','wb'))
random.shuffle(NEG);vn=NEG[:1500];NEG=NEG[1500:]
net=usa.net;net.train();N=3600;opt=torch.optim.AdamW(net.parameters(),2e-3);sched=torch.optim.lr_scheduler.OneCycleLR(opt,2.5e-3,total_steps=N);ctc=nn.CTCLoss(zero_infinity=True);t0=time.time()
def am():
    while True:
        r=random.random()
        if r<.38:
            i,t=random.choice(tr);a=i
            if random.random()<.45: a=dist(cv2.copyMakeBorder(cv2.resize(i,None,fx=3,fy=3),20,20,20,20,cv2.BORDER_CONSTANT),i.shape[0]*3)
        elif r<.62: a,t=random.choice(NEG),''
        else: a,t=sint(F)
        c=caixa(a)
        if c is not None: return c,t
def lote(L): return torch.tensor(np.stack([caixa(i) for i in L])).float()[:,None]/255
val=[v for v in val if caixa(v[0]) is not None]
for st in range(N):
    B=[am() for _ in range(64)];x=torch.tensor(np.stack([b[0] for b in B])).float()[:,None]/255;p=net(x);y=[[IX[c] for c in b[1]] for b in B]
    l=ctc(p.transpose(0,1),torch.tensor([v for z in y for v in z]),torch.full((64,),p.shape[1]),torch.tensor([len(z) for z in y]));opt.zero_grad();l.backward();nn.utils.clip_grad_norm_(net.parameters(),5);opt.step();sched.step()
    if st%400==399:
        net.eval()
        with torch.no_grad(): q=net(lote([v[0] for v in val])).argmax(2).tolist();m=net(lote(vn)).argmax(2).tolist()
        dec=lambda r:''.join(CS[a-1] for a,b in zip(r,[0]+r) if a and a!=b)
        print(st,round(l.item(),3),'real',round(np.mean([dec(r)==t for r,(_,t) in zip(q,val)]),3),'lixo vazio',round(np.mean([dec(r)=='' for r in m]),3),int(time.time()-t0),flush=True);net.train();torch.save(net.state_dict(),'net3.pt')
