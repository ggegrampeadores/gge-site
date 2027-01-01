import glob,re,json,os
from PIL import Image
R='/home/claude/gge-site/public/'
N={'AF601':'pinador-pneumatico-makita-af601','AF635':'pinador-pneumatico-makita-af635','AN935H':'pregador-pneumatico-makita-an935h','AN635H':'pregador-pneumatico-makita-an635h','AN924':'pregador-pneumatico-makita-an924','AT638A':'grampeador-pneumatico-makita-at638a','SCN65XP':'pregador-pneumatico-senco-scn65xp','SCN60XP':'pregador-pneumatico-senco-scn60xp','SCN34XP':'pregador-pneumatico-senco-scn34xp'}
for a in('130XP','100XP','57XP','70','90'): N['PP'+a]='pregador-pneumatico-senco-palletpro-'+a.lower()
O={}
for k,n in N.items():
    d=json.loads(re.search(r'id="ofdados"[^>]*>(.*?)</script>',open(R+'p/oficina--'+n+'.html').read(),re.S)[1])
    L=[Image.open(f).convert('L') for f in sorted(glob.glob(f'x_{k}/*.png'))];L=[i for i in L if i.size[0]!=3370]
    A=Image.open(R+d['img']).convert('L');print(k,A.size,[i.size for i in L]);O[k]=dict(n=n,a=A.size)
    for j,i in enumerate(L[1:]):
        if max(i.size)>1900: s=1900/max(i.size);i=i.resize((int(i.size[0]*s),int(i.size[1]*s)),Image.LANCZOS)
        i.save(f'f2_{k}_{j}.png')
json.dump(O,open('o.json','w'))
