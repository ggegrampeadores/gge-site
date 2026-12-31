"""Preço da caixa em destaque (decisão do Neco, 31/12/2026) e escolha de quantidade na página do produto.
Os valores saem de src/lib/produtos.js (os mesmos do carrinho); nada é calculado aqui além da divisão em 3 parcelas.
Pode rodar de novo sem duplicar nada. Uso: python3 ferramentas/preco_caixa.py"""
import glob, json, os, re, shutil, subprocess, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def produtos():
    with tempfile.TemporaryDirectory() as d:
        t = os.path.join(d, 'p.mjs'); shutil.copy(os.path.join(RAIZ, 'src/lib/produtos.js'), t)
        return json.loads(subprocess.check_output(['node', '--input-type=module', '-e', f"const {{produtos:p}}=await import({json.dumps(t)});console.log(JSON.stringify(p))"]))
brl = lambda v: 'R$ ' + f'{v:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')
P, n, q = produtos(), 0, 0
for f in sorted(glob.glob(os.path.join(RAIZ, 'public/p/*.html'))):
    s = velho = open(f, encoding='utf-8').read()
    m = re.search(r'<body[^>]*data-sku="([^"]+)"', s)
    if m: p = P[m[1]]
    else:  # página geral da linha: usa o produto do endereço canônico
        c = re.search(r'rel="canonical" href="https://www\.ggegrampeadores\.com\.br(/[^"]+)"', s)
        p = next((x for x in P.values() if c and x['url'] == c[1]), None)
        if not p or 'preço do milheiro (' not in s: continue
    b = re.search(r'<div class="precos">.*?<span class="pix">(R\$ [\d.,]+)<.*?<span class="unid">preço do milheiro \((1\.000 \w+)\)</span></div><div class="unid"[^>]*>Caixa com ([\d.]+): (R\$ [\d.,]+) no Pix</div>', s, re.S)
    if b:
        mil, coisa, qtd, cx = b.groups()
        assert cx == brl(p['pix']), (f, cx, p['pix'])
        nome = coisa.split()[1]
        novo = (f'<div class="precos"><span class="de">de {brl(p["de"])}</span><span class="normal">por {brl(p["preco"])}</span>'
                f'<span class="pix">{brl(p["pix"])}<small><span class="etq">no Pix</span></small></span>'
                f'<span class="cartao">ou 3× de {brl(round(p["preco"] / 3 + 1e-9, 2))} no cartão, sem juros</span>'
                f'<span class="unid">preço da caixa com {qtd}</span></div>'
                f'<div class="unid milheiro" style="margin:-8px 0 16px">{mil} no Pix o milheiro ({coisa})</div>')
        s = s.replace(b[0], novo)
        antes = f'{mil} no Pix (preço do milheiro ({coisa}))'
        assert s.count(antes) == 2, (f, s.count(antes))
        s = s.replace(antes, f'{brl(p["pix"])} no Pix, preço da caixa com {qtd} {nome}. O milheiro sai a {mil}')
        n += 1
    s = re.sub(r'(<button class="btn comprar">)Comprar caixa com [\d.]+(</button>)', r'\1Adicionar ao carrinho\2', s)
    if m and 'class="quant"' not in s:
        s = re.sub(r'(<body[^>]*data-sku="[^"]+")', lambda k: f'{k[1]} data-pix="{p["pix"]}" data-preco="{p["preco"]}"', s, count=1)
        i = s.index('<div class="faixa"><input placeholder="Seu CEP"')
        s = s[:i] + ('<div class="quant"><span class="qtd"><button class="btn" type="button" aria-label="Menos">−</button>'
                     '<input id="qtd" type="text" inputmode="numeric" maxlength="3" value="1" aria-label="Quantidade">'
                     '<button class="btn" type="button" aria-label="Mais">+</button></span><span class="tot" role="status"></span></div>\n   ') + s[i:]
        q += 1
    if s != velho: open(f, 'w', encoding='utf-8').write(s)
print('preço da caixa:', n, '· quantidade:', q)
