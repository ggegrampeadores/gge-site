# Gera a OFICINA do site: índice por marca e tipo de ferramenta e uma página por part chart,
# com o desenho (vista explodida) clicável e a lista de peças. As peças escolhidas se acumulam
# num pedido (no navegador) e vão para o WhatsApp do vendedor em "Pedir orçamento".
#
# Entradas (fora do repositório, refeitas pela esteira de part charts):
#   ACERVO  = acervo.json da esteira (modelos e linhas: pos, código GGE, código original, descrição, qtd)
#   HOT     = hot.json do leitor de posições (ferramentas fora do repo: hot2.py), posição -> pontos % no desenho
#   IMG_DIR = desenhos em .webp (um por modelo), copiados para public/oficina-img/
# Uso: python3 ferramentas/oficina.py ACERVO HOT IMG_DIR
import json, os, re, sys, shutil, html, unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(RAIZ, 'public', 'p')
esc = lambda s: html.escape(str(s or ''), quote=True)

def slugify(s):
    s = unicodedata.normalize('NFD', s.lower()); s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def grupo(tipo):
    t = tipo.lower()
    if t.startswith('pinador'): return 'Pinadores'
    if t.startswith('pregador'): return 'Pregadores'
    if t.startswith('grampeador'): return 'Grampeadores'
    return 'Outros'
ORDEM = ['Pinadores', 'Pregadores', 'Grampeadores', 'Outros']

def casca():
    s = open(os.path.join(P, 'frete.html'), encoding='utf-8').read()
    i = s.index('<main'); j = s.index('</main>') + len('</main>')
    return s[:i], s[j:]

def cabeca(topo, titulo, desc, url, extra_css=''):
    t = re.sub(r'<title>.*?</title>', f'<title>{esc(titulo)} | GGE Grampeadores</title>', topo, flags=re.S)
    t = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(desc)}">', t)
    t = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="https://www.ggegrampeadores.com.br{url}">', t)
    t = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{esc(titulo)}">', t)
    t = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="https://www.ggegrampeadores.com.br{url}">', t)
    t = t.replace('<link rel="stylesheet" href="/css/site.css">', '<link rel="stylesheet" href="/css/site.css"><link rel="stylesheet" href="/css/oficina.css">' + extra_css)
    t = t.replace('<a href="/oficina">OFICINA</a>', '<a href="/oficina" class=on>OFICINA</a>')
    return t

def main(acervo_p, hot_p, img_dir):
    A = json.load(open(acervo_p, encoding='utf-8'))
    H = json.load(open(hot_p, encoding='utf-8')) if os.path.exists(hot_p) else {}
    topo, rodape = casca()
    os.makedirs(os.path.join(RAIZ, 'public', 'oficina-img'), exist_ok=True)
    marcas = {}
    for nome, m in A.items():
        slug = slugify(nome)
        h = H.get(nome, {})
        tem_img = os.path.exists(os.path.join(img_dir, slug + '.webp'))
        if tem_img: shutil.copy(os.path.join(img_dir, slug + '.webp'), os.path.join(RAIZ, 'public', 'oficina-img', slug + '.webp'))
        linhas = [{'p': str(r['pos']).strip() if r.get('pos') not in (None, '') else '', 'g': r.get('codigo_gge') or '',
                   'o': r.get('codigo_orig') or '', 'd': r.get('descricao') or '', 'q': r.get('qtd')} for r in m['rows']]
        dados = {'id': slug, 'nome': f"{m['tipo']} {m['marca']} {m['modelo']}", 'img': f'/oficina-img/{slug}.webp' if tem_img else '',
                 'hot': h.get('hot', {}), 'linhas': linhas, 'notas': m.get('notas') or []}
        titulo = f"Peças {m['marca']} {m['modelo']} · {m['tipo']}"
        desc = f"Vista explodida e lista de peças do {m['tipo'].lower()} {m['marca']} {m['modelo']}: {len(linhas)} peças com posição e código. Peça orçamento à GGE."
        corpo = f'''<main id="main" class="of-pag"><div class="tipo"><a href="/oficina">Oficina</a> · {esc(m['marca'])} · {esc(grupo(m['tipo']))}</div>
<h1 class="titulo">{esc(m['tipo'])} {esc(m['marca'])} {esc(m['modelo'])}</h1>
<p class="of-ajuda">Clique no número da peça no desenho, ou na linha da lista, para pôr a peça no pedido.<br>Ao terminar, peça o orçamento: ele vai para o WhatsApp do vendedor.</p>
<div class="of-grade">
 <div class="of-desenho">{f'<div class="of-img" id="ofimg"><img src="{dados["img"]}" alt="Vista explodida {esc(m["marca"])} {esc(m["modelo"])}"></div>' if tem_img else '<p class="of-sem">Desenho em preparação. Escolha as peças pela lista.</p>'}
  {''.join(f'<p class="of-nota">{esc(n)}</p>' for n in dados['notas'])}</div>
 <div class="of-lista"><input id="ofbusca" class="of-busca" type="search" placeholder="Buscar peça, posição ou código">
  <div class="of-tab" id="oflinhas"></div>
  <aside class="of-pedido" id="ofpedido"></aside></div>
</div>
<script id="ofdados" type="application/json">{json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")}</script>
<script src="/oficina.js" defer></script></main>'''
        open(os.path.join(P, f'oficina--{slug}.html'), 'w', encoding='utf-8').write(
            cabeca(topo, titulo, desc, f'/oficina/{slug}') + corpo + rodape)
        marcas.setdefault(m['marca'], {}).setdefault(grupo(m['tipo']), []).append((m['modelo'], m['tipo'], slug, len(linhas)))
    # índice
    blocos = []
    for marca in sorted(marcas, key=lambda x: x.lower()):
        partes = []
        for g in ORDEM:
            if g not in marcas[marca]: continue
            curto = lambda t: re.sub(r'^(Grampeador|Pinador|Pregador)\s*', '', t).strip() or t
            itens = ''.join(f'<a href="/oficina/{s}" target="_blank" rel="noopener"><b>{esc(mod)}</b><span>{esc(curto(t))} · {n} peças</span></a>'
                            for mod, t, s, n in sorted(marcas[marca][g], key=lambda z: z[0].lower()))
            partes.append(f'<div class="of-tipo"><h3>{g}</h3><div class="of-mods">{itens}</div></div>')
        blocos.append(f'<section class="of-marca" id="{slugify(marca)}"><h2>{esc(marca)}</h2>{"".join(partes)}</section>')
    total = len(A); pecas = sum(len(m['rows']) for m in A.values())
    atalhos = ''.join(f'<a href="#{slugify(x)}">{esc(x)}</a>' for x in sorted(marcas, key=lambda x: x.lower()))
    pecas_txt = f'{pecas:,}'.replace(',', '.')
    corpo = f'''<main id="main" class="of-ind"><div class="tipo">GGE Grampeadores</div><h1 class="titulo">Oficina · vistas explodidas e peças</h1>
<p class="of-ajuda">{total} ferramentas de {len(marcas)} marcas, com {pecas_txt} peças identificadas por posição e código.<br>Escolha a marca e a ferramenta: a vista explodida abre numa nova aba.<br>Lá você marca as peças, e o pedido de orçamento vai para o WhatsApp do vendedor.</p>
<nav class="of-atalhos">{atalhos}</nav>{''.join(blocos)}
<aside class="of-pedido" id="ofpedido"></aside><script src="/oficina.js" defer></script></main>'''
    open(os.path.join(P, 'oficina.html'), 'w', encoding='utf-8').write(
        cabeca(topo, 'Oficina · vistas explodidas e peças', f'Vistas explodidas e listas de peças de {total} grampeadores, pinadores e pregadores de {len(marcas)} marcas. Peça orçamento de peças à GGE.', '/oficina') + corpo + rodape)
    print(total, 'modelos;', len(marcas), 'marcas;', pecas, 'peças')

if __name__ == '__main__':
    main(*sys.argv[1:4])
