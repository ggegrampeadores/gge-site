# OCR esparso (tesseract psm 11) para desenhos com números soltos, sem balão; depois registro no convertido.
import sys, json, subprocess, tempfile, glob, shutil, re
sys.path.insert(0, '/home/claude/oficina/scripts')
import registro, hotspots as h, numpy as np, cv2, pytesseract
from PIL import Image
def imagem(pdf):
    t = tempfile.mkdtemp(); subprocess.run(['pdfimages', '-f', '1', '-l', '1', '-png', pdf, t + '/d'], capture_output=True)
    fs = sorted(glob.glob(t + '/d-*.png'), key=lambda f: -Image.open(f).size[0] * Image.open(f).size[1])
    im = Image.open(fs[0]).convert('L') if fs else None; shutil.rmtree(t); return im
def ler(im, pos, alfa=False):
    W, H = im.size; T = 900; out = {}
    for y0 in range(0, H, T - 150):
        for x0 in range(0, W, T - 150):
            tile = im.crop((x0, y0, min(W, x0 + T), min(H, y0 + T)))
            tile = tile.resize((tile.size[0] * 2, tile.size[1] * 2), Image.LANCZOS)
            for k, pts in ler1(tile, pos, alfa).items():
                for x, y in pts:
                    X = x0 + x / 100 * tile.size[0] / 2; Y = y0 + y / 100 * tile.size[1] / 2
                    lst = out.setdefault(k, [])
                    if all(abs(X - a) > 15 or abs(Y - b) > 15 for a, b in lst): lst.append((X, Y))
    return {k: [(x / W * 100, y / H * 100) for x, y in v] for k, v in out.items()}
def ler1(im, pos, alfa=False):
    wl = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-' if alfa else '0123456789'
    out = {}
    for rot in (0,):
        d = pytesseract.image_to_data(im, config=f'--psm 11 -c tessedit_char_whitelist={wl}', output_type=pytesseract.Output.DICT)
        from collections import Counter
        nl = Counter((d['block_num'][i], d['par_num'][i], d['line_num'][i]) for i, t in enumerate(d['text']) if t.strip())
        for i, t in enumerate(d['text']):
            t = t.strip()
            if not t or float(d['conf'][i]) < 40: continue
            if nl[(d['block_num'][i], d['par_num'][i], d['line_num'][i])] > 1: continue
            if not alfa and '-' in t: continue
            t = t.strip('-')
            k = t.lstrip('0') or '0'
            if k in pos:
                x = d['left'][i] + d['width'][i] / 2; y = d['top'][i] + d['height'][i] / 2
                out.setdefault(pos[k], []).append((x / im.size[0] * 100, y / im.size[1] * 100))
    return out
def melhorar(nome, pdf, conv_webp, im=None):
    m = h.ACERVO[nome]; pos = {}
    for r in m['rows']:
        p = str(r.get('pos') or '').strip()
        if p: pos[p.lstrip('0') or '0'] = str(int(p)) if p.isdigit() else p
    im = im or imagem(pdf)
    if im is None: return {'falha': 'sem imagem'}
    alfa = sum(1 for p in pos if not p.isdigit()) > len(pos) / 2
    conv = np.array(Image.open(conv_webp).convert('L')); Hc, Wc = conv.shape
    novo = {}; inls = []; lidas = 0
    for rot in (0, 90, 270):
        o = im.rotate(rot, expand=True); hot = ler(o, pos, alfa)
        if not hot: continue
        Hm, inl = registro.homografia(np.array(o), conv)
        if Hm is None or inl < 25: continue
        inls.append(inl); lidas += len(hot); W0, H0 = o.size
        for k, pts in hot.items():
            arr = np.float32([[[x / 100 * W0, y / 100 * H0]] for x, y in pts]); t = cv2.perspectiveTransform(arr, Hm).reshape(-1, 2)
            for x, y in t:
                if 0 <= x <= Wc and 0 <= y <= Hc:
                    p = (round(float(x) / Wc * 100, 2), round(float(y) / Hc * 100, 2)); l = novo.setdefault(k, [])
                    if all(abs(p[0] - a) > 0.8 or abs(p[1] - b) > 0.8 for a, b in l): l.append(p)
    if not novo: return {'falha': 'nada lido/registrado'}
    n = lidas; inl = min(inls)
    return {'hot': novo, 'inliers': inl, 'lidas': n}
