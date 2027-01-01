"""Fotos leves (WebP, 480 px) para os cards da home e dos menus. As fotos originais continuam nas páginas de produto e no feed do Google.
Uso: python3 ferramentas/fotos_cards.py   (rodar depois de trocar ou incluir card)"""
import re, glob, os, io, subprocess, html
from PIL import Image
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
DEST = 'public/img/cards'
def leve(url, lado=480, suf=''):
    nome = url.split('/')[-1].rsplit('.', 1)[0] + suf + '.webp'; cam = f'{DEST}/{nome}'
    if not os.path.exists(cam):
        b = subprocess.run(['curl', '-sf', '--retry', '3', url], capture_output=True, check=True).stdout
        im = Image.open(io.BytesIO(b)).convert('RGB'); im.thumbnail((lado, lado), Image.LANCZOS); im.save(cam, 'WEBP', quality=80, method=6)
    w, h = Image.open(cam).size
    return f'/img/cards/{nome}', w, h
if __name__ == '__main__':
    n = 0
    for f in sorted(glob.glob('public/p/*.html')):
        s = open(f).read()
        def card(m):
            def img(k):
                global n
                src, w, h = leve(html.unescape(k.group(1))); n += 1
                return f'<img src="{src}" width="{w}" height="{h}"'
            return re.sub(r'<img src="(https://[^"]+)"', img, m.group(0))
        t = re.sub(r'<a class="cat"[^>]*>.*?</a>', card, s, flags=re.S)
        if f.endswith('/index.html'):
            def hero(k):
                src, w, h = leve(html.unescape(k.group(1)), 900, '-g')
                return f'<img src="{src}" width="{w}" height="{h}" fetchpriority="high"'
            t = re.sub(r'<img src="(https://[^"]+)"', hero, t, count=1)
        if t != s: open(f, 'w').write(t)
    print(n, 'fotos de card trocadas')
