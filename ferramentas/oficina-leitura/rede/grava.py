import json,pickle,re,glob
R='/home/claude/gge-site/public/';H=json.load(open('hot.json'));S=pickle.load(open('senco.pkl','rb'));from PIL import Image
T=A=V=N=0
for f in sorted(glob.glob(R+'p/oficina--*.html')):
    s=open(f).read();m=re.search(r'(id="ofdados"[^>]*>)(.*?)(</script>)',s,re.S);d=json.loads(m[2])
    if not d['img'] or '-2f.webp' in d['img']: continue
    pos={l['p'] for l in d['linhas']};old=d.get('hot') or {};n=d['id'];V+=len([p for p in pos if p in old]);N+=1
    if n in H: h=H[n]
    elif n in S:
        W,Hh=Image.open(R+d['img'].lstrip('/')).size;h={k:[[round(x*100/W,2),round(y*100/Hh,2)] for x,y,*_ in v] for k,v in S[n].items()}
        for k,v in old.items():
            if k not in h: h[k]=v
    else: print('sem',n);continue
    d['hot']=dict(sorted(h.items(),key=lambda t:(int(re.match(r'\d*',t[0])[0] or 0),t[0])));T+=len(pos);A+=len(h)
    j=json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    open(f,'w').write(s[:m.start(2)]+j+s[m.end(2):])
print(N,'desenhos',T,'posições; clicáveis antes',V,'agora',A)
