# Lê as posições no PDF original (tons de cinza, mais legível) e leva os pontos para o desenho
# convertido por registro de imagem (ORB + homografia), testando as 4 rotações do convertido.
import sys, json, os
sys.path.insert(0, '/home/claude/oficina/scripts')
import hot2, hotspots as h, numpy as np, cv2
from PIL import Image

def pagina(pdf, dpi=300):
    import subprocess, tempfile, glob, shutil
    t = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-f', '1', '-l', '1', '-r', str(dpi), '-gray', '-png', pdf, t + '/p'], check=True)
    f = glob.glob(t + '/p*.png')[0]; im = Image.open(f).convert('L'); shutil.rmtree(t); return im

def homografia(a, b):
    # a = original (cinza), b = convertido; devolve H que leva pontos de a para b
    orb = cv2.ORB_create(6000)
    def prep(x):
        x = cv2.resize(x, None, fx=1200 / max(x.shape), fy=1200 / max(x.shape), interpolation=cv2.INTER_AREA)
        return x
    A, B = prep(a), prep(b)
    sa, sb = 1200 / max(a.shape), 1200 / max(b.shape)
    ka, da = orb.detectAndCompute(A, None); kb, db = orb.detectAndCompute(B, None)
    if da is None or db is None: return None, 0
    m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, db)
    if len(m) < 12: return None, 0
    pa = np.float32([ka[x.queryIdx].pt for x in m]) / sa; pb = np.float32([kb[x.trainIdx].pt for x in m]) / sb
    Hm, inl = cv2.findHomography(pa, pb, cv2.RANSAC, 6.0)
    return Hm, int(inl.sum()) if inl is not None else 0

def melhorar(nome, pdf_orig, conv_webp):
    m = h.ACERVO[nome]
    pos = {str(int(r['pos'])) for r in m['rows'] if str(r.get('pos') or '').strip().isdigit()}
    base = h.desenho(pdf_orig) or pagina(pdf_orig)
    orig = base.resize((int(base.size[0] * 2.5), int(base.size[1] * 2.5)), Image.LANCZOS) if max(base.size) < 1600 else base
    melhor = (0, None, None)
    for rot in (0, 90, 180, 270):
        o = orig.rotate(rot, expand=True)
        hot = hot2.achar(np.array(o), pos)
        if len(hot) > melhor[0]: melhor = (len(hot), o, hot)
    n, o, hot = melhor
    if not n: return None
    conv = np.array(Image.open(conv_webp).convert('L'))
    Hm, inl = homografia(np.array(o), conv)
    if Hm is None or inl < 25: return {'falha': f'registro fraco ({inl})', 'lidas': n}
    H0, W0 = o.size[1], o.size[0]; Hc, Wc = conv.shape
    novo = {}
    for k, pts in hot.items():
        arr = np.float32([[[x / 100 * W0, y / 100 * H0]] for x, y in pts])
        t = cv2.perspectiveTransform(arr, Hm).reshape(-1, 2)
        ok = [(round(float(x) / Wc * 100, 2), round(float(y) / Hc * 100, 2)) for x, y in t if 0 <= x <= Wc and 0 <= y <= Hc]
        if ok: novo[k] = ok
    return {'hot': novo, 'inliers': inl, 'lidas': n}

if __name__ == '__main__':
    r = melhorar(sys.argv[1], sys.argv[2], sys.argv[3])
    print(json.dumps({k: (v if k != 'hot' else len(v)) for k, v in (r or {}).items()}))
