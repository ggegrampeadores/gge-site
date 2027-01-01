import torch
from treino import *
from scipy.optimize import linear_sum_assignment
net=Net();net.load_state_dict(torch.load('/home/claude/oc/net3.pt'));net.eval()
MIR=True
def cands(bw):
    """por rotação: lista (cx,cy,w,h,ink,tipo)"""
    H,W=bw.shape;o={}
    bb=baloes(bw);io=[(x+w/2,y+h/2,w,h) for x,y,w,h,_ in bb]
    for r in (0,1,2,3):   # r = quantas voltas de 90° anti-horárias para pôr o texto em pé
        L=[(x+w/2,y+h/2,w,h,np.rot90(i,r),'b') for x,y,w,h,i in bb]
        B=np.ascontiguousarray(np.rot90(bw,r));h_,w_=B.shape
        for x,y,w,h,i,n in grupos(B):
            X,Y=x+w/2,y+h/2
            X,Y={0:(X,Y),1:(W-Y,X),2:(W-X,H-Y),3:(Y,H-X)}[r]
            if r in(1,3): w,h=h,w
            if any(abs(X-a)<c*.6 and abs(Y-b)<d*.6 for a,b,c,d in io): continue
            L.append((X,Y,w,h,i,'g'))
        o[r]=L
    return o
@torch.no_grad()
def probs(L):
    if not L: return np.zeros((0,24,len(CS)+1))
    x=torch.tensor(np.stack([caixa(l[4]) if caixa(l[4]) is not None else np.zeros((HH,WW),np.uint8) for l in L])).float()[:,None]/255
    return torch.cat([net(x[i:i+256]) for i in range(0,len(x),256)])
@torch.no_grad()
def pont(P,labs):
    """log P(label|imagem) CTC; melhor entre com/sem zero à esquerda"""
    out=np.full((len(P),len(labs)),-99.)
    if not len(P): return out
    for j,t in enumerate(labs):
        for v in {t,'0'+t,'00'+t}:
            if v[0]=='0' and len(re.match(r'\d*',v)[0])>3: continue
            y=[IX[c] for c in v if c in IX]
            if len(y)!=len(v): continue
            l=nn.functional.ctc_loss(P.transpose(0,1),torch.tensor(y*len(P)),torch.full((len(P),),P.shape[1]),torch.full((len(P),),len(y)),reduction='none')
            out[:,j]=np.maximum(out[:,j],-l.numpy())
    return out
def nrm(p): return p.strip().upper().replace(' ','').lstrip('0') or '0'
def desenho(d,min1=-.25,min2=-1.6):
    bw=bw_de(d);H,W=bw.shape;pos=list(dict.fromkeys(l['p'] for l in d['linhas']));labs=[nrm(p) for p in pos]
    C=cands(bw);S={r:pont(probs(C[r]),labs) for r in C}
    forca={r:(S[r].max(0)>-.3).sum() if len(S[r]) else 0 for r in S};r=max(forca,key=forca.get)
    L=C[r];s=S[r].copy();ach={}
    # se a página usa balões, número solto vale menos
    nb=sum(1 for i,l in enumerate(L) if l[5]=='b' and s[i].max()>-.3);ng=sum(1 for i,l in enumerate(L) if l[5]=='g' and s[i].max()>-.3)
    bal=nb>max(6,len(pos)*.35)
    hs=sorted(min(l[2],l[3]) if l[5]=='g' else 0 for i,l in enumerate(L) if s[i].max()>-.1 and l[5]==('b' if bal else 'g'))
    for i,l in enumerate(L):
        if bal and l[5]=='g': s[i]-=1.2
    alt=np.median([ (l[3] if r in(0,2) else l[2]) for i,l in enumerate(L) if s[i].max()>-.1 and l[5]==('b' if bal else 'g')] or [14])
    for i,l in enumerate(L):
        a=l[3] if r in(0,2) else l[2]
        if l[5]==('b' if bal else 'g'): s[i]-=3*max(0,abs(np.log(a/alt))-.18)
    melhor=s.argmax(1) if len(L) else []
    for i,j in enumerate(melhor):
        if s[i,j]>min1: ach.setdefault(pos[j],[]).append((L[i][0],L[i][1],float(s[i,j]),L[i][2],L[i][3]))
    usados={i for i,j in enumerate(melhor) if s[i,j]>min1};falt=[j for j in range(len(pos)) if pos[j] not in ach];liv=[i for i in range(len(L)) if i not in usados];duv={}
    if falt and liv:
        m=s[np.ix_(liv,falt)];a,b=linear_sum_assignment(-np.maximum(m,-20))
        for x,y in zip(a,b):
            if m[x,y]>min2: l=L[liv[x]];duv[pos[falt[y]]]=[(l[0],l[1],float(m[x,y]),l[2],l[3])]
    return dict(W=W,H=H,rot=r,bal=bal,alt=float(alt),pos=pos,ach=ach,duv=duv,forca=forca)
