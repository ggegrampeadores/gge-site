# Detector único de números de posição: tira traços finos, acha blocos com cara de algarismo,
# junta os vizinhos em números e lê tudo de uma vez num mosaico (tesseract, só dígitos).
import sys, json, os, glob, re
sys.path.insert(0, '/home/claude/oficina/scripts')
import hotspots as h, cv2, numpy as np
from PIL import Image

def candidatos(g):
    H, W = g.shape
    _, bw = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    k = max(2, round(W / 900))
    op = cv2.morphologyEx(bw, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(op, 8)
    hmin, hmax = W * 0.009, W * 0.032
    comps = []
    for i in range(1, n):
        x, y, w, hh, a = st[i]
        if not (hmin <= hh <= hmax) or w > hh * 1.15 or w < hh * 0.15: continue
        if a / (w * hh) < 0.22: continue
        comps.append([x, y, w, hh])
    comps.sort(key=lambda c: (c[0]))
    usados, grupos = set(), []
    for i, c in enumerate(comps):
        if i in usados: continue
        g_ = [c]; usados.add(i); fim = c[0] + c[2]
        for j in range(i + 1, len(comps)):
            if j in usados: continue
            d = comps[j]
            if d[0] - fim > c[3] * 0.7: break
            if abs((d[1] + d[3] / 2) - (c[1] + c[3] / 2)) < c[3] * 0.35 and abs(d[3] - c[3]) < c[3] * 0.35 and d[0] >= fim - 2:
                g_.append(d); usados.add(j); fim = d[0] + d[2]
                if len(g_) == 3: break
        x0 = min(a[0] for a in g_); y0 = min(a[1] for a in g_)
        x1 = max(a[0] + a[2] for a in g_); y1 = max(a[1] + a[3] for a in g_)
        grupos.append((x0, y0, x1 - x0, y1 - y0))
    return grupos, op

def ler(g, grupos):
    if not grupos: return {}
    ALT = 44; CELW, CELH = 190, 100; cols = 8
    lin = (len(grupos) + cols - 1) // cols
    mos = np.full((lin * CELH, cols * CELW), 255, np.uint8)
    for n, (x, y, w, hh) in enumerate(grupos):
        p = max(1, hh // 6)
        cr = g[max(0, y - p):y + hh + p, max(0, x - p):x + w + p]
        f = ALT / cr.shape[0]; nw = min(CELW - 30, max(8, int(cr.shape[1] * f)))
        cr = cv2.resize(cr, (nw, ALT), interpolation=cv2.INTER_CUBIC)
        _, cr = cv2.threshold(cr, 140, 255, cv2.THRESH_BINARY)
        r, q = divmod(n, cols)
        oy, ox = r * CELH + (CELH - ALT) // 2, q * CELW + 15
        mos[oy:oy + ALT, ox:ox + nw] = cr
    out = {}
    for ln in h.tess(mos, '11', True).splitlines()[1:]:
        c = ln.split('\t')
        if len(c) < 12 or not c[11].strip(): continue
        x, y, w, hh = map(int, c[6:10])
        n = (y + hh // 2) // CELH * cols + (x + w // 2) // CELW
        if n < len(grupos) and float(c[10]) > 30: out[n] = h.norm(c[11])
    return out

def alfa(g, pos):
    # códigos com letras escritos no desenho (ex.: Senco AC0353): leitura da página inteira
    H, W = g.shape
    esc = 2.0 if W < 2400 else 1.0
    big = cv2.resize(g, None, fx=esc, fy=esc, interpolation=cv2.INTER_CUBIC)
    t = h.tempfile.mkdtemp(); p = t + '/a.png'; cv2.imwrite(p, big)
    r = h.subprocess.run(['tesseract', p, 'stdout', '--psm', '11', '-c', 'tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-', 'tsv'], capture_output=True, text=True)
    h.shutil.rmtree(t)
    hot = {}
    for ln in r.stdout.splitlines()[1:]:
        c = ln.split('\t')
        if len(c) < 12 or not c[11].strip(): continue
        tok = c[11].strip().upper().replace('O', '0') if False else c[11].strip().upper()
        cand = [tok, tok.replace('O', '0'), tok[:2] + tok[2:].replace('O', '0')]
        k = next((x for x in cand if x in pos), None)
        if not k and len(tok) >= 5:
            perto = [q for q in pos if len(q) == len(tok) and sum(a != b for a, b in zip(q, tok)) == 1]
            k = perto[0] if len(perto) == 1 else None
        if not k: continue
        x, y, w, hh = map(int, c[6:10])
        hot.setdefault(k, []).append((round((x + w / 2) / esc / W * 100, 2), round((y + hh / 2) / esc / H * 100, 2)))
    return {k: v[:4] for k, v in hot.items()}

def processar(nome, pdf):
    m = h.ACERVO[nome]
    todos = {str(r['pos']).strip().upper() for r in m['rows'] if str(r.get('pos') or '').strip()}
    if todos and sum(not x.isdigit() for x in todos) > len(todos) / 2:
        im = h.desenho(pdf)
        if im is None: return None
        if max(im.size) > 2400: im.thumbnail((2400, 2400))
        return im, alfa(np.array(im), todos), todos
    pos = {str(int(r['pos'])) for r in m['rows'] if str(r.get('pos') or '').strip().isdigit()}
    im = h.desenho(pdf)
    if im is None: return None
    if max(im.size) > 2400: im.thumbnail((2400, 2400))
    melhor = None
    for rot in (0, 90, 180, 270):
        imr = im.rotate(rot, expand=True) if rot else im
        hot = achar(np.array(imr), pos)
        if melhor is None or len(hot) > len(melhor[1]): melhor = (imr, hot)
        if len(hot) >= 0.6 * max(1, len(pos)): break
    return melhor[0], melhor[1], pos

def achar(g, pos):
    H, W = g.shape
    grupos, _ = candidatos(g)
    import teste_ocr as bal
    cx = bal.caixas_de(g)
    fontes = [(grupos, ler(g, grupos)), (cx, bal.ler(g, cx, 0.24, 48, 0, 98, '11'))]
    hot = {}
    for caixas, lid in fontes:
      for n, v in lid.items():
        if v in pos:
            x, y, w, hh = caixas[n]
            pt = (round((x + w / 2) / W * 100, 2), round((y + hh / 2) / H * 100, 2))
            if all(abs(pt[0] - a) > 1.5 or abs(pt[1] - b) > 1.5 for a, b in hot.get(v, [])):
                hot.setdefault(v, []).append(pt)
    return hot

if __name__ == '__main__':
    pasta, saida_img, saida_json = sys.argv[1:4]
    out = json.load(open(saida_json)) if os.path.exists(saida_json) else {}
    for pdf in sorted(glob.glob(pasta + '/*.pdf')):
        nome = os.path.basename(pdf)[:-4]
        if nome in out or nome not in h.ACERVO: continue
        try: r = processar(nome, pdf)
        except Exception as e: print('ERRO', nome, e); continue
        if not r: print('sem imagem', nome); continue
        im, hot, pos = r
        slug = h.slugify(nome)
        web = im.copy(); web.thumbnail((1800, 1800)); web.save(f'{saida_img}/{slug}.webp', quality=80)
        out[nome] = {'slug': slug, 'hot': {k: v[:4] for k, v in hot.items()}, 'npos': len(pos)}
        print(f'{nome}: {len(hot)}/{len(pos)}', flush=True)
        json.dump(out, open(saida_json, 'w'), ensure_ascii=False)
