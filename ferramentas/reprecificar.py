"""Atualiza preços do site a partir do custo pela NF (regra do Neco: insumo MC 50% e promo 15%; máquina MC 40% e promo 12%; Pix -3%).
Custo sempre por unidade de venda do custo (milheiro ou caixa/peça), conferido na NF antes. Caixa de 5.000 do box 35: +3%.
Uso: python3 ferramentas/reprecificar.py custos.json   ->  {"SKU": {"custo": 8.2, "qtd": 20, "origem": "imp", "tipo": "insumo", "acrescimo": 0}}"""
import glob, json, os, re, shutil, subprocess, sys, tempfile
from decimal import Decimal as D, ROUND_HALF_UP
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
r2 = lambda v: v.quantize(D('0.01'), ROUND_HALF_UP)
brl = lambda v: 'R$ ' + f'{v:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')
MIX = {'imp': D('0.1529'), 'nac': D('0.1719')}
def precos(c):
    mc, promo = (D('0.5'), D('0.85')) if c['tipo'] == 'insumo' else (D('0.4'), D('0.88'))
    base = D(str(c['custo'])) / (1 - mc - D('0.0925') - MIX[c['origem']])
    q, a = D(str(c.get('qtd', 1))), 1 + D(str(c.get('acrescimo', 0)))
    preco = r2(base * promo); pix = r2(preco * D('0.97'))
    u = [r2(x * a) for x in (r2(base), preco, pix)]
    return {'de': r2(u[0] * q), 'preco': r2(u[1] * q), 'pix': r2(u[2] * q), 'mil': u[2]}
def carregar():
    with tempfile.TemporaryDirectory() as d:
        t = os.path.join(d, 'p.mjs'); shutil.copy(os.path.join(RAIZ, 'src/lib/produtos.js'), t)
        return json.loads(subprocess.check_output(['node', '--input-type=module', '-e', f"const {{produtos:p}}=await import({json.dumps(t)});console.log(JSON.stringify(p))"]))
if __name__ == '__main__':
    C = json.load(open(sys.argv[1])); P = carregar(); js = open(os.path.join(RAIZ, 'src/lib/produtos.js')).read(); troca = {}
    for sku, c in C.items():
        n, v = precos(c), P[sku]
        b = re.search(r'^"' + sku + r'": \{.*?^\}', js, re.S | re.M); novo = b[0]
        for k in ('de', 'preco', 'pix'):
            novo, x = re.subn(rf'("{k}": )[\d.]+', lambda m: m[1] + f'{n[k]:f}'.rstrip('0').rstrip('.'), novo, count=1); assert x == 1, (sku, k)
        js = js.replace(b[0], novo); q = D(str(c.get('qtd', 1))); t = {}
        for k in ('de', 'preco', 'pix'):
            t[brl(v[k])] = brl(n[k]); t[f'{v[k]:.2f}'] = f'{n[k]:.2f}'; t[f'"{v[k]}"'] = f'"{float(n[k])}"'
        if q > 1: t[brl(r2(D(str(v['pix'])) / q))] = brl(n['mil'])
        troca[sku] = t; print(sku, v['de'], v['preco'], v['pix'], '->', n['de'], n['preco'], n['pix'], f"{(float(n['pix'])/v['pix']-1)*100:+.1f}%")
    open(os.path.join(RAIZ, 'src/lib/produtos.js'), 'w').write(js)
    for f in glob.glob(os.path.join(RAIZ, 'public/p/*.html')):
        s = open(f, encoding='utf-8').read(); m = re.search(r'<body[^>]*data-sku="([^"]+)"', s)
        if not m or m[1] not in troca: continue
        t = troca[m[1]]; rx = re.compile('|'.join(r'(?<![\d.])' + re.escape(k) + r'(?![\d])' for k in sorted(t, key=len, reverse=True)))
        open(f, 'w', encoding='utf-8').write(rx.sub(lambda k: t[k[0]], s))
