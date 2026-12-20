# Posições lidas do texto do PDF (pdftotext -bbox-layout) e levadas ao desenho convertido por homografia.
import sys, json, re, subprocess, tempfile, glob, shutil
sys.path.insert(0, '/home/claude/oficina/scripts')
import registro, hotspots as h, numpy as np, cv2
from PIL import Image
import xml.etree.ElementTree as ET
DPI = 150
def palavras(pdf):
    x = subprocess.run(['pdftotext', '-f', '1', '-l', '1', '-bbox-layout', pdf, '-'], capture_output=True, text=True).stdout
    x = re.sub(r'xmlns="[^"]+"', '', x)
    r = ET.fromstring(x); out = []
    for line in r.iter('line'):
        ws = [w for w in line.iter('word')]
        txt = [w.text or '' for w in ws]
        for w, t in zip(ws, txt):
            out.append((t.strip(), float(w.get('xMin')), float(w.get('yMin')), float(w.get('xMax')), float(w.get('yMax')), len(ws)))
    return out
def melhorar(nome, pdf, conv_webp):
    m = h.ACERVO[nome]
    pos = {}
    for r in m['rows']:
        p = str(r.get('pos') or '').strip()
        if p: pos[p.lstrip('0') or '0'] = p if not p.isdigit() else str(int(p))
    ws = [w for w in palavras(pdf) if w[5] <= 3]
    t = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-f', '1', '-l', '1', '-r', str(DPI), '-gray', '-png', pdf, t + '/p'], check=True)
    pg = np.array(Image.open(glob.glob(t + '/p*.png')[0]).convert('L')); shutil.rmtree(t)
    s = DPI / 72
    hot = {}
    for txt, x0, y0, x1, y1, n in ws:
        k = txt.strip('()-.,').upper()
        kk = k.lstrip('0') or '0'
        if kk in pos:
            hot.setdefault(pos[kk], []).append(((x0 + x1) / 2 * s, (y0 + y1) / 2 * s))
    if not hot: return {'falha': 'sem texto de posição'}
    conv = np.array(Image.open(conv_webp).convert('L'))
    best = (0, None, None)
    for rot in (0, 90, 180, 270):
        c = np.ascontiguousarray(np.rot90(conv, k=rot // 90))
        Hm, inl = registro.homografia(pg, c)
        if inl > best[0]: best = (inl, Hm, rot)
    inl, Hm, rot = best
    if Hm is None or inl < 25: return {'falha': f'registro fraco ({inl})', 'lidas': len(hot)}
    Hc, Wc = conv.shape
    novo = {}
    for k, pts in hot.items():
        arr = np.float32([[p] for p in pts]); tt = cv2.perspectiveTransform(arr, Hm).reshape(-1, 2)
        ok = []
        for x, y in tt:
            # desfaz a rotação usada no registro (np.rot90 gira anti-horário)
            hr, wr = (Hc, Wc) if rot in (0, 180) else (Wc, Hc)
            if not (0 <= x < wr and 0 <= y < hr): continue
            if rot == 0: X, Y = x, y
            elif rot == 90: X, Y = Wc - 1 - y, x
            elif rot == 180: X, Y = Wc - 1 - x, Hc - 1 - y
            else: X, Y = y, Hc - 1 - x
            ok.append((round(float(X) / Wc * 100, 2), round(float(Y) / Hc * 100, 2)))
        if ok: novo[k] = ok
    return {'hot': novo, 'inliers': inl, 'lidas': len(hot), 'rot': rot}
if __name__ == '__main__':
    r = melhorar(sys.argv[1], sys.argv[2], sys.argv[3]); print({k: (v if k != 'hot' else len(v)) for k, v in r.items()})
