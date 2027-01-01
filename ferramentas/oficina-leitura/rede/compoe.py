# duas folhas do desenho numa imagem só (a 2ª embaixo), com os pontos das duas
import json,pickle,re
from PIL import Image
R='/home/claude/gge-site/public/';O=json.load(open('o.json'));V=pickle.load(open('v.pkl','rb'))
MIN={'AF601':46,'AF635':51,'AN935H':66,'AN635H':66,'AN924':62,'AT638A':46}
T={'AF601':'117@738,1671 111@521,1882','AF635':'51@238,140 111@164,1506 115@133,1739 117@845,1454',
'AN935H':'111@342,1293 117@362,1525 171@831,1620 126-1@1169,1100 127-1@1251,960 128-1@1251,1056 131-1@1251,1368 133-1@1243,1501 136-1@1302,1613 170-1@1096,1143',
'AN635H':'71@99,654 132@1110,978 140@1177,843 141@1177,935 142@1177,1027 143@1177,1107 115@470,1450 171@1188,1712','AN924':'82@283,1501','AT638A':'51@798,458',
'PP57XP':'AC0446@357,141 FC0564@224,683 FC0698@222,710','PP90':'AC0447@628,130'}
for k,o in O.items():
    f=R+'p/oficina--'+o['n']+'.html';s=open(f).read();m=re.search(r'(id="ofdados"[^>]*>)(.*?)(</script>)',s,re.S);d=json.loads(m[2]);pos={l['p'] for l in d['linhas']}
    A=Image.open(R+d['img']).convert('L');B=Image.open(f'f2_{k}_0.png').convert('L')
    assert A.size==tuple(o['a']),'já composta'
    w=max(A.size[0],1400);e1=w/A.size[0];e2=w/B.size[0];a=A.resize((w,round(A.size[1]*e1)),3) if e1!=1 else A;b=B.resize((w,round(B.size[1]*e2)),3);g=40;H=a.size[1]+g+b.size[1]
    S=Image.new('L',(w,H),255);S.paste(a,(0,0));S.paste(b,(0,a.size[1]+g));S.paste(170,(w//20,a.size[1]+g//2,w-w//20,a.size[1]+g//2+2))
    h={p:[[x,round(y*a.size[1]/H,2)] for x,y in v] for p,v in d['hot'].items()};r={}
    for p,v in V[k].items():
        n=re.match(r'\d+',p)
        if k in MIN and not(int(n[0])>=MIN[k] or (k=='AN924' and p in('30','39'))): continue
        r[p]=[q[:2] for q in v]
    for t in T.get(k,'').split(): p,c=t.split('@');assert p in pos,(k,p);r[p]=[tuple(map(float,c.split(',')))]
    for p,v in r.items():
        for x,y in v: h.setdefault(p,[]).append([round(x*e2*100/w,2),round((y*e2+a.size[1]+g)*100/H,2)])
    d['hot']=h;img=d['img'].replace('.webp','-2f.webp');S.save(R+img,quality=82,method=6);s2=s[:m.start(2)]+json.dumps(dict(d,img=img),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+s[m.end(2):]
    i=re.search(r'id="ofimg"[^>]*>(<img[^>]*>)',s2)[1];print(k,i[:230]) if k=='AF601' else 0
    s2=s2.replace(d['img'],img);j=re.sub(r'width="\d+"',f'width="{w}"',re.sub(r'height="\d+"',f'height="{H}"',i.replace(d['img'],img)));s2=s2.replace(i.replace(d['img'],img),j)
    open(f,'w').write(s2);print(k,(w,H),len(pos),'faltam',sorted(pos-set(h)))
