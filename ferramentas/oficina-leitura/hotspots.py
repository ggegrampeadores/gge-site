# Lê o desenho (1ª página) de cada part chart convertido e acha onde estão os números de posição.
# 1) círculos (balões) achados por OpenCV, número lido dentro de cada um; 2) leitura da página inteira.
import json, os, subprocess, sys, glob, re, tempfile, shutil, unicodedata
import cv2, numpy as np
from PIL import Image
ACERVO = json.load(open('/home/claude/esteira/out2/acervo.json'))

def slugify(s):
    s = unicodedata.normalize('NFD', s.lower()); s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def desenho(pdf):
    # imagem do desenho = a maior da 1ª página que não se repete nas outras (o cabeçalho se repete)
    lst = subprocess.run(['pdfimages', '-list', pdf], capture_output=True, text=True).stdout.splitlines()[2:]
    linhas = [l.split() for l in lst if l.strip()]
    obj_por_pag = {}
    for c in linhas: obj_por_pag.setdefault(c[0], set()).add(c[10])
    outras = set().union(*[v for k, v in obj_por_pag.items() if k != '1']) if len(obj_por_pag) > 1 else set()
    cands = [c for c in linhas if c[0] == '1' and c[10] not in outras] or [c for c in linhas if c[0] == '1']
    if not cands: return None
    melhor = max(cands, key=lambda c: int(c[3]) * int(c[4]))
    t = tempfile.mkdtemp()
    subprocess.run(['pdfimages', '-f', '1', '-l', '1', '-png', pdf, t + '/i'], check=True)
    arq = f"{t}/i-{int(melhor[1]):03d}.png"
    im = Image.open(arq).convert('L') if os.path.exists(arq) else None
    shutil.rmtree(t); return im

def tess(img, psm, tsv=False):
    t = tempfile.mkdtemp(); p = t + '/a.png'; cv2.imwrite(p, img)
    r = subprocess.run(['tesseract', p, 'stdout', '--psm', psm, '-c', 'tessedit_char_whitelist=0123456789'] + (['tsv'] if tsv else []), capture_output=True, text=True)
    shutil.rmtree(t); return r.stdout

def norm(txt):
    txt = txt.strip()
    return str(int(txt)) if txt.isdigit() else None

def ocr(pil, posicoes):
    g = np.array(pil); H, W = g.shape
    achados = {}
    def add(k, x, y):
        if k and k in posicoes: achados.setdefault(k, []).append((round(x / W * 100, 2), round(y / H * 100, 2)))
    # 1) balões: contornos fechados e redondos do tamanho de um balão de posição
    _, bw = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    cont, _ = cv2.findContours(bw, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    lo, hi = W * 0.011, W * 0.045
    caixas = []
    for c in cont:
        x, y, w, h = cv2.boundingRect(c)
        if not (lo <= w <= hi and lo <= h <= hi and 0.8 <= w / h <= 1.25): continue
        a, per = cv2.contourArea(c), cv2.arcLength(c, True)
        if per == 0 or 4 * np.pi * a / per ** 2 < 0.72: continue
        if any(abs(x - X) < w * 0.3 and abs(y - Y) < h * 0.3 for X, Y, _, _ in caixas): continue
        caixas.append((x, y, w, h))
    if caixas:
        CEL = 96; cols = 12; linhas = (len(caixas) + cols - 1) // cols
        mos = np.full((linhas * CEL, cols * CEL), 255, np.uint8)
        for n, (x, y, w, h) in enumerate(caixas):
            m = int(w * 0.17)
            cr = g[y + m:y + h - m, x + m:x + w - m]
            if cr.size == 0: continue
            cr = cv2.resize(cr, (52, 52), interpolation=cv2.INTER_CUBIC)
            r, q = divmod(n, cols)
            mos[r * CEL + 22:r * CEL + 74, q * CEL + 22:q * CEL + 74] = cr
        for ln in tess(mos, '11', True).splitlines()[1:]:
            c = ln.split('\t')
            if len(c) < 12 or not c[11].strip(): continue
            x, y, w, h = map(int, c[6:10])
            n = (y + h // 2) // CEL * cols + (x + w // 2) // CEL
            if n < len(caixas):
                bx, by, bw_, bh = caixas[n]
                add(norm(c[11]), bx + bw_ / 2, by + bh / 2)
    # 2) página inteira (números soltos, sem balão)
    esc = 2.0 if W < 2400 else 1.0
    big = cv2.resize(g, None, fx=esc, fy=esc, interpolation=cv2.INTER_CUBIC)
    for ln in tess(big, '11', True).splitlines()[1:]:
        c = ln.split('\t')
        if len(c) < 12 or not c[11].strip() or float(c[10]) < 55: continue
        x, y, w, h = map(int, c[6:10])
        if h > big.shape[0] * 0.05: continue
        add(norm(c[11]), (x + w / 2) / esc, (y + h / 2) / esc)
    res = {}
    for k, pts in achados.items():
        u = []
        for x, y in pts:
            if all(abs(x - a) > 1.2 or abs(y - b) > 1.2 for a, b in u): u.append((x, y))
        res[k] = u[:4]
    return res

if __name__ == '__main__':
    pasta, saida_img, saida_json = sys.argv[1:4]
    out = json.load(open(saida_json)) if os.path.exists(saida_json) else {}
    for pdf in sorted(glob.glob(pasta + '/*.pdf')):
        nome = os.path.basename(pdf)[:-4]
        if nome in out: continue
        m = ACERVO.get(nome)
        if not m: print('fora do acervo', nome); continue
        pos = {str(int(r['pos'])) for r in m['rows'] if str(r.get('pos') or '').strip().isdigit()}
        im = desenho(pdf)
        if im is None: print('sem imagem', nome); continue
        if max(im.size) > 2400: im.thumbnail((2400, 2400))
        hs = ocr(im, pos)
        slug = slugify(nome)
        web = im.copy(); web.thumbnail((1800, 1800)); web.save(f'{saida_img}/{slug}.webp', quality=80)
        out[nome] = {'slug': slug, 'hot': hs, 'npos': len(pos)}
        print(f'{nome}: {len(hs)}/{len(pos)}')
        json.dump(out, open(saida_json, 'w'), ensure_ascii=False)
