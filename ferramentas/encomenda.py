"""Marca as páginas dos produtos sob encomenda (src/lib/encomenda.json) e desfaz a marca de quem saiu da lista.
Pode rodar quantas vezes quiser. Uso: python3 ferramentas/encomenda.py"""
import glob, json, os, re
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = json.load(open(os.path.join(RAIZ, 'src/lib/encomenda.json'), encoding='utf-8'))
TEM, ENC = 'Na GGE tem sempre', 'Na GGE, sob encomenda'
usados, mudou = set(), 0
for f in sorted(glob.glob(os.path.join(RAIZ, 'public/p/*.html'))):
    s = velho = open(f, encoding='utf-8').read()
    m = re.search(r'<body[^>]*data-sku="([^"]+)"', s)
    if not m: continue
    dias = L.get(m[1], 0)
    # volta ao normal
    s = re.sub(r'<div class="encomenda"[^>]*>.*?</div>\n   ', '', s, flags=re.S)
    s = s.replace(ENC, TEM).replace('https://schema.org/BackOrder', 'https://schema.org/InStock')
    if dias:
        usados.add(m[1])
        s = s.replace(TEM, ENC).replace('https://schema.org/InStock', 'https://schema.org/BackOrder')
        i = s.index('<div class="quant">')
        s = s[:i] + f'<div class="encomenda" data-dias="{dias}"><b>Sob encomenda.</b> Enviamos em até {dias} dias depois do pagamento confirmado<span></span>. A isso se soma o prazo da transportadora.</div>\n   ' + s[i:]
    if s != velho: open(f, 'w', encoding='utf-8').write(s); mudou += 1
print('páginas mudadas:', mudou, '· sem página:', sorted(set(L) - usados))
