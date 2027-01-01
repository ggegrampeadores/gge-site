"""Rodada de descrições para Google e IAs, a partir dos dados de cada página (nada inventado).
Uso: python3 seo.py <pasta de entrada com p/*.html> <pasta de saída>
Para cada página de produto:
  - <title> com tipo + nome (o que a pessoa digita no Google)
  - meta description própria, 120-160 caracteres, com medidas e diferenciais reais
  - parágrafo-resumo no topo da descrição (resposta direta, que IA cita)
  - Perguntas frequentes (visível) + FAQPage em JSON-LD, só com dados da própria página
  - Product em JSON-LD nas páginas que não tinham; brand em todas
  - página de linha que repete uma medida: canonical para a medida
Menus e páginas de texto: description revisada (lista fixa abaixo)."""
import re, sys, os, json, html, glob, shutil

SRC, DST = sys.argv[1], sys.argv[2]
SITE = 'https://www.ggegrampeadores.com.br'

def txt(s):
    s = re.sub(r'<br\s*/?>', ' ', s)
    s = re.sub(r'<[^>]+>', '', s)
    return html.unescape(re.sub(r'\s+', ' ', s)).strip()

def esc(s):
    return html.escape(s, quote=True)

def cortar(s, n):
    if len(s) <= n: return s
    s = s[:n]
    s = s[:s.rfind(' ')].rstrip(' ,;:·-')
    return s + '…'

def marca_de(nome, campo):
    for m in ['Airfix', 'PDR', 'Pacar', 'Bostitch', 'Denzel', 'MTX', 'GGE', 'Bacchi']:
        if re.search(r'\b' + m + r'\b', nome): return m
    c = campo or ''
    for m in ['Ultra', 'Pacar', 'PDR', 'Bostitch', 'Denzel', 'MTX']:
        if c.startswith(m): return m
    if c.startswith('Airfix') or c.startswith('Desde 1981'): return 'Airfix'
    if c.startswith('GGE'): return 'GGE'
    if c.startswith('Bacchi'): return 'Bacchi'
    if c.startswith('Fabricante nacional desde 1985'): return 'Pacar'
    if c.startswith('Marca de fixação desde 1896'): return 'Bostitch'
    if c.startswith('Cerca de 10 anos'): return 'PDR'
    return None

def lista_pt(itens):
    itens = [i for i in itens if i]
    if len(itens) <= 1: return ''.join(itens)
    return ', '.join(itens[:-1]) + ' e ' + itens[-1]

def secao(s, titulo_re):
    m = re.search(r'<h2>(' + titulo_re + r')</h2>(.*?)(?=<h2>|</section>)', s, re.S)
    return m

def ler(s):
    d = {}
    d['tipo'] = txt(re.search(r'<div class="tipo">(.*?)</div>', s).group(1))
    d['nome'] = txt(re.search(r'<h1 class="titulo">(.*?)</h1>', s).group(1))
    d['ficha'] = {txt(a): txt(b) for a, b in re.findall(r'<tr><td>(.*?)</td><td>(.*?)</td></tr>', s)}
    p = re.search(r'<span class="pix">([^<]*)', s)
    d['pix'] = p.group(1).strip() if p else None
    u = re.search(r'<span class="unid">(.*?)</span>', s)
    d['unid'] = txt(u.group(1)) if u else ''
    d['sob'] = 'class="sob"' in s
    d['vant'] = [txt(x) for x in re.findall(r'<div class="vant">(.*?)</div>\s*<div class="faixa">', s, re.S)[0].split('</div>') if txt(x)] if '<div class="vant">' in s else []
    m = re.search(r'<h2>((?:Grampeadores|Pinadores|Pregadores|Micropinadores) que usam esta medida)</h2><div class="compat">(.*?)</div>', s, re.S)
    d['maqs'] = [txt(x) for x in re.findall(r'<(?:a|span)[^>]*>(.*?)</(?:a|span)>', m.group(2))] if m else []
    d['maqs_titulo'] = m.group(1).split(' que')[0].lower() if m else ''
    m = re.search(r'<h2>Insumos que servem nesta máquina</h2><div class="compat">(.*?)</div>', s, re.S)
    d['insumos'] = [txt(x) for x in re.findall(r'<(?:a|span)[^>]*>(.*?)</(?:a|span)>', m.group(1))] if m else []
    m = re.search(r'<h2>A mesma medida em outra embalagem</h2>(.*?)</section>', s, re.S)
    d['outra'] = [txt(x) for x in re.findall(r'<a [^>]*>(.*?)</a>', m.group(1))] if m else []
    m = re.search(r'<div class="topicos">(.*?)</div>\s*(?:<div class="escolha">|</div>)', s, re.S)
    d['topicos'] = [txt(x) for x in re.findall(r'<div>(.*?)</div>', m.group(1) + '</div>')] if m else []
    m = re.search(r'<div class="escolha"><b>Escolha este se</b>(.*?)</div>', s)
    d['escolha'] = txt(m.group(1)) if m else ''
    g = re.search(r'<div class="gar">(.*?)</div></section>', s, re.S)
    d['gar'] = txt(g.group(1)) if g else ''
    d['sem_pecas'] = 'não tem peças de reposição' in s or 'SEM peças de reposição' in s
    d['com_pecas'] = ('Peças e conserto na GGE' in s or 'peças e conserto depois da garantia' in s) and not d['sem_pecas']
    d['imgs'] = re.findall(r'<div class="foto"><img src="(https://[^"]+)"', s)
    cod = d['ficha'].get('Código', '')
    d['sku'] = cod.split('·')[0].strip() if cod else ''
    e = re.search(r'EAN (\d{13})', cod)
    d['ean'] = e.group(1) if e else ''
    d['marca'] = marca_de(d['nome'], d['ficha'].get('Marca'))
    d['maquina'] = bool(d['ficha'].get('Fixador') or d['ficha'].get('Medidas aceitas'))
    on = re.search(r'<div class="chips">.*?<a class="on" href="(/[^"]+)"', s, re.S)
    d['on'] = on.group(1) if on else None
    return d

def tipo_base(t):
    return t.split(' · ')[0]

def caixa(t, ficha):
    m = re.search(r'caixa com ([\d.]+)', t)
    if m: return 'caixa com ' + m.group(1)
    e = ficha.get('Embalagem', '')
    m = re.search(r'[Cc]aixa com ([\d.]+)', e)
    return ('caixa com ' + m.group(1)) if m else ''

def ja_tem_tipo(d):
    tb = tipo_base(d['tipo']).lower(); n = d['nome'].lower()
    return n.split()[0] in tb.split()[0] or tb.split()[0] in n

def titulo_seo(d):
    tb = tipo_base(d['tipo'])
    if not d['maquina'] and not d['ficha'].get('Medida'):
        t = d['nome'] if ja_tem_tipo(d) else f"{tb} {d['nome']}"
    elif d['maquina']:
        t = f"{tb} {d['nome']}"
    else:
        cx = caixa(d['tipo'], d['ficha'])
        extra = ''
        if tb.lower().startswith('grampo') or tb.lower().startswith('pino') or tb.lower().startswith('micropino'):
            extra = ''
        t = d['nome'] + (f" · {cx}" if cx else '')
        if d['nome'].startswith('Prego'):
            t = d['nome'].replace('Prego', 'Prego em rolo anelado') + (f" · {cx}" if cx else '')
    for suf in [' | GGE Grampeadores', ' | GGE']:
        if len(t + suf) <= 65: return t + suf
    return cortar(t, 58) + ' | GGE'

def specs_maquina(f):
    out = []
    if f.get('Medidas aceitas'): out.append(f['Medidas aceitas'])
    elif f.get('Fixador'): out.append(f['Fixador'])
    if f.get('Recarga máxima'): out.append('recarga de ' + f['Recarga máxima'])
    if f.get('Peso da máquina'): out.append(f['Peso da máquina'])
    if f.get('Pressão de trabalho (psi)'): out.append(f['Pressão de trabalho (psi)'] + ' psi')
    if f.get('Bateria'): out.append('bateria ' + f['Bateria'].split('·')[0].strip())
    return out

def specs_insumo(f):
    out = []
    if f.get('Coroa (largura)'): out.append('coroa ' + f['Coroa (largura)'])
    m = f.get('Medida', '')
    if f.get('Comprimento') and 'Diâmetro' in f: out.append(f['Diâmetro'] + ' × ' + f['Comprimento'])
    elif m: out.append(m.split(' · ')[-1])
    for k in ['Arame', 'Bitola']:
        if f.get(k): out.append(f[k].split(' (')[0])
    if f.get('Acabamento'): out.append(f['Acabamento'].split(' (')[0].lower())
    return out

def descricao_seo(d):
    f = d['ficha']; tb = tipo_base(d['tipo'])
    tem_sempre = any('Na GGE tem sempre' in v for v in d['vant'])
    if not d['maquina'] and not f.get('Medida'):
        nome = d['nome'] if ja_tem_tipo(d) else f"{tb} {d['nome']}"
        partes = [f"{k.lower()} {v.lower() if k == 'Tipo' else v}" for k, v in f.items() if k not in ('Código', 'Marca', 'Origem') and v.lower() not in nome.lower()][:3]
        base = nome + (': ' + '; '.join(partes) + '.' if partes else '.')
        if d['topicos'] and d['topicos'][0].rstrip('.').lower() not in nome.lower(): base += ' ' + d['topicos'][0].rstrip('.') + '.'
        fim = ' Na GGE tem sempre.' if tem_sempre else (' Preço com o vendedor da GGE.' if d['sob'] else '')
        s = base + fim
        return s if len(s) <= 160 else cortar(base, 158)
    if d['maquina']:
        sp = specs_maquina(f)
        if d['com_pecas']: fim = ' Peças e conserto na oficina da GGE, no Rio.'
        elif d['sem_pecas']: fim = ' Garantia de fábrica; marca sem peças de reposição.'
        else: fim = ' Garantia GGE e boleto para empresas.'
        while sp and len(f"{tb} {d['nome']}: " + '; '.join(sp) + '.' + fim) > 160: sp = sp[:-1]
        base = f"{tb} {d['nome']}: " + '; '.join(sp) + '.'
    else:
        cx = caixa(d['tipo'], f)
        nome = d['nome']
        base = f"{nome}{(' (' + tb.lower() + ')') if not tb.lower().startswith(nome.split()[0].lower()) else ''}: " + ', '.join(specs_insumo(f)) + (f"; {cx}" if cx else '') + '.'
        fim = ''
        if d['maqs']: fim += f" Serve em {len(d['maqs'])} {d['maqs_titulo'] or 'máquinas'} da loja."
        if tem_sempre: fim += ' Na GGE tem sempre.'
        elif d['sob']: fim += ' Preço com o vendedor da GGE.'
    s = base + fim
    if len(s) > 160:
        s = base if len(base) <= 160 else cortar(base, 158)
    if len(s) < 110 and not d['sob'] and 'boleto' not in s.lower():
        s += ' Boleto para empresas.'
    return s

def resumo(d):
    f = d['ficha']; tb = tipo_base(d['tipo'])
    linhas = []
    if d['maquina']:
        sp = specs_maquina(f)
        linhas.append(f"O {d['nome']} é um {tb.lower()} para {f.get('Fixador', '').lower() or 'fixação'}" + (f", {sp[0]}" if sp else '') + '.')
        det = []
        for k, rot in [('Recarga máxima', 'recarga de'), ('Peso da máquina', 'peso de'), ('Consumo de ar', 'consumo de ar de'), ('Pressão de trabalho (psi)', 'pressão de trabalho de')]:
            if f.get(k): det.append(f"{rot} {f[k]}{' psi' if 'psi' in k else ''}")
        if det: linhas.append(lista_pt(det).capitalize() + '.')
        if d['com_pecas']: linhas.append('A GGE tem peças e faz o conserto na oficina própria, no Rio de Janeiro, também depois da garantia.')
        elif d['sem_pecas']: linhas.append('Esta marca não tem peças de reposição: depois da garantia, não há conserto.')
    else:
        sp = specs_insumo(f)
        linhas.append(f"{d['nome']}: {', '.join(sp)}." if sp else d['nome'] + '.')
        if f.get('Embalagem'): linhas.append(f['Embalagem'] + '.')
        if d['maqs']:
            linhas.append(f"Serve em {lista_pt(d['maqs'][:5])}" + (f" e em outras {len(d['maqs']) - 5}" if len(d['maqs']) > 5 else '') + '.')
    return linhas

def faq(d):
    f = d['ficha']; q = []
    nome = d['nome']
    if d['maquina']:
        if f.get('Medidas aceitas'):
            a = f"Aceita {f['Medidas aceitas']}."
            if f.get('Tamanhos que aceita'): a += f" São {f['Tamanhos que aceita'].replace(':', ' de fixador:', 1)}."
            if d['insumos']: a += ' Na loja: ' + ', '.join(d['insumos'][:12]) + '.'
            q.append((f"Quais fixadores servem no {nome}?", a))
        if f.get('Pressão de trabalho (psi)') or f.get('Consumo de ar'):
            a = []
            if f.get('Pressão de trabalho (psi)'): a.append(f"Trabalha de {f['Pressão de trabalho (psi)']} psi")
            if f.get('Consumo de ar'): a.append(f"consome {f['Consumo de ar']}")
            if f.get('Entrada de ar'): a.append(f"entrada de ar com {f['Entrada de ar'].lower()}")
            q.append((f"Qual a pressão e o consumo de ar do {nome}?", lista_pt(a) + '.'))
        if f.get('Bateria'):
            q.append((f"O {nome} precisa de compressor?", f"Não. Funciona com bateria ({f['Bateria']})." + (f" {f['Recarga da bateria']}." if f.get('Recarga da bateria') else '')))
        if f.get('Trava de segurança'):
            q.append((f"O {nome} tem trava de segurança?", f"{f['Trava de segurança']}."))
        if d['com_pecas']:
            q.append(("Tem peças e conserto depois da garantia?", "Sim. A GGE tem oficina própria em Bonsucesso, no Rio de Janeiro, com peças de reposição para esta máquina."))
        elif d['sem_pecas']:
            q.append(("Tem peças e conserto depois da garantia?", "Não. Esta marca não tem peças de reposição; depois da garantia, não há conserto."))
        if '6 meses' in d['gar'] and '3 meses' in d['gar']:
            q.append((f"Qual a garantia do {nome}?", "6 meses de Garantia GGE comprando com o vendedor da GGE, ou 3 meses de garantia de fábrica comprando direto pelo site."))
    else:
        if d['maqs']:
            q.append((f"Em quais máquinas o {nome} serve?", f"Nas {d['maqs_titulo'] or 'máquinas'} da loja: {', '.join(d['maqs'])}. Também serve em outras marcas que usam a mesma medida."))
        med = []
        for k in ['Medida', 'Coroa (largura)', 'Diâmetro', 'Comprimento', 'Arame', 'Bitola', 'Acabamento']:
            if f.get(k): med.append(f"{k.lower()}: {f[k]}")
        if len(med) >= 2:
            q.append((f"Quais são as medidas do {nome}?", '; '.join(med).capitalize() + '.'))
        if f.get('Embalagem'):
            a = f['Embalagem'] + '.'
            if d['outra']: a += ' A mesma medida também existe em: ' + '; '.join(d['outra']) + '.'
            q.append(("Quantas unidades vêm na caixa?", a))
        if d['pix'] and d['unid']:
            q.append((f"Qual o preço do {nome}?", f"{d['pix']} no Pix ({d['unid']}). No cartão, em até 12×, com juros a partir de 2×. Para volume e boleto com prazo, fale com o vendedor."))
        if f.get('Origem'):
            q.append(("É nacional ou importado?", f['Origem'] + '.'))
    return q[:6]

def bloco_faq(qs):
    if not qs: return ''
    itens = ''.join(f'<details class="faq-i"><summary>{esc(a)}</summary><p>{esc(b)}</p></details>' for a, b in qs)
    return f'\n   <section class="faq"><h2>Perguntas frequentes</h2>{itens}</section>'

def ld_faq(qs):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in qs]}

def ld_produto(d, url, desc):
    p = {"@context": "https://schema.org", "@type": "Product", "name": d['nome'] if d['maquina'] else (d['nome'] + (' · ' + caixa(d['tipo'], d['ficha']) if caixa(d['tipo'], d['ficha']) else '')),
         "description": desc, "category": tipo_base(d['tipo'])}
    if d['sku']: p['sku'] = d['sku']
    if d['ean']: p['gtin13'] = d['ean']
    if d['imgs']: p['image'] = list(dict.fromkeys(d['imgs']))[:4]
    if d['marca']: p['brand'] = {"@type": "Brand", "name": d['marca']}
    if d['pix']:
        v = d['pix'].replace('R$', '').strip().replace('.', '').replace(',', '.')
        p['offers'] = {"@type": "Offer", "url": url, "priceCurrency": "BRL", "price": v, "availability": "https://schema.org/InStock",
                       "itemCondition": "https://schema.org/NewCondition", "seller": {"@type": "Organization", "name": "GGE Grampeadores"}}
    return p

TEXTOS = {
    'pino.html': 'Pinos F, pinos T e micropinos 0.64 em caixa, e os pinadores pneumáticos e à bateria que usam cada um. Preço por caixa, ficha técnica e compatibilidade.',
    'grampo.html': 'Grampos 80, 90, 92, 14, PCN, box 35, GS 16, GSW e de alicate, e os grampeadores que usam cada um. Preço do milheiro, medidas e compatibilidade.',
    'prego.html': 'Pregos em rolo anelados de Ø 2,1 a 3,1 mm e os pregadores pneumáticos para cada faixa. Medidas, quantidade por caixa e compatibilidade.',
    'acessorios.html': 'Acessórios de ar comprimido para pinadores, grampeadores e pregadores: mangueiras, engates e conexões rápidas, lubrificação e vaselina.',
    'frete.html': 'Como funciona o frete na GGE Grampeadores: cálculo pelo CEP no carrinho, várias transportadoras para escolher e frete grátis no Rio e em São Paulo.',
    'blog--grampo-80-como-escolher-a-altura.html': 'Grampo 80 de 6, 8, 10, 13 ou 16 mm: como escolher a altura certa para tecido, couro, compensado e forração, com regra prática e exemplos.',
    'blog--manutencao-de-grampeador-pneumatico.html': 'Manutenção de grampeador pneumático: ar limpo e lubrificado, óleo certo, insumo de qualidade e os cuidados que evitam travamento e conserto.',
    'blog--que-pino-f-usar-em-mdf-de-15-mm.html': 'Que pino F usar em MDF de 15 mm: a soma das espessuras, exemplos com F15 a F40 e o cuidado para o pino não vazar do outro lado da chapa.',
}

os.makedirs(DST, exist_ok=True)
relat = []
for fp in sorted(glob.glob(os.path.join(SRC, '*.html'))):
    nomef = os.path.basename(fp)
    s = open(fp, encoding='utf-8').read()
    novo = s
    url = re.search(r'<link rel="canonical" href="(.*?)"', s).group(1)
    if nomef in TEXTOS:
        desc = TEXTOS[nomef]
        novo = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(desc)}">', novo, count=1)
        novo = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{esc(desc)}">', novo)
        relat.append((nomef, 'texto', None, desc))
    elif 'class="prod"' in s:
        d = ler(s)
        t = titulo_seo(d)
        desc = descricao_seo(d)
        novo = re.sub(r'<title>.*?</title>', f'<title>{esc(t)}</title>', novo, count=1)
        novo = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(desc)}">', novo, count=1)
        novo = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{esc(t.split(" | ")[0])}">', novo)
        novo = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{esc(desc)}">', novo)
        # canonical da página de linha que repete uma medida
        if d['on'] and SITE + d['on'] != url:
            novo = novo.replace(f'<link rel="canonical" href="{url}">', f'<link rel="canonical" href="{SITE}{d["on"]}">')
            novo = novo.replace(f'<meta property="og:url" content="{url}">', f'<meta property="og:url" content="{SITE}{d["on"]}">')
        # resumo no topo da primeira seção de descrição
        r = resumo(d)
        if r:
            bloco = '<p class="resumo">' + '<br>'.join(esc(x) for x in r) + '</p>'
            novo = re.sub(r'(<section class="duas"><div><h2>[^<]*</h2>)', lambda m: m.group(1) + bloco, novo, count=1)
        # perguntas frequentes antes do fim do main
        qs = faq(d)
        if qs:
            novo = novo.replace('</main>', bloco_faq(qs) + '</main>', 1)
        # JSON-LD
        lds = re.findall(r'<script type="application/ld\+json">(.*?)</script>', novo, re.S)
        tem_prod = False
        for raw in lds:
            try: obj = json.loads(raw)
            except Exception: continue
            if isinstance(obj, dict) and obj.get('@type') == 'Product':
                tem_prod = True
                obj['description'] = desc
                if d['marca'] and 'brand' not in obj: obj['brand'] = {"@type": "Brand", "name": d['marca']}
                obj.setdefault('category', tipo_base(d['tipo']))
                novo = novo.replace(raw, json.dumps(obj, ensure_ascii=False), 1)
        extra = []
        if not tem_prod: extra.append(ld_produto(d, SITE + (d['on'] or '/' + nomef[:-5]), desc))
        if qs: extra.append(ld_faq(qs))
        if extra:
            tags = ''.join(f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in extra)
            novo = novo.replace('</head>', tags + '</head>', 1)
        relat.append((nomef, t, len(qs), desc))
    open(os.path.join(DST, nomef), 'w', encoding='utf-8').write(novo)
json.dump(relat, open(os.path.join(DST, '..', 'relatorio-seo.json'), 'w'), ensure_ascii=False, indent=0)
print(len(relat), 'páginas tratadas')
