"""Catálogos técnicos da GGE a partir das páginas do site (public/p/*.html).
Modelo aprovado pelo Neco em 04/12/2026 (piloto Bostitch 02245):
topo cinza claro com logo oficial e contatos · faixa do título com barra na cor do fabricante · título em Days One ·
foto do produto também ao fundo em P&B transparente · "Escolha este se" em caixa cinza com filete amarelo ·
blocos de dados com ícone em círculo cinza · um QR code (página do produto) · rodapé discreto com filete amarelo.
Sem preço. Uma folha A4 por máquina, por linha de insumo (todas as medidas) e por acessório; mais o catálogo completo.
Uso: python3 ferramentas/catalogo.py   (gera public/catalogos/*.pdf e saida/Catalogo GGE completo.pdf)"""
import re, os, sys, json, html, base64, glob
import segno
from playwright.sync_api import sync_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(RAIZ, 'public', 'p')
OUT = os.path.join(RAIZ, 'public', 'catalogos')
SITE = 'https://www.ggegrampeadores.com.br'
FONTES = os.environ.get('GGE_FONTES', '/home/claude/site/www/depois/css')  # days.woff2, i4..i7.woff2
os.makedirs(OUT, exist_ok=True)

def txt(s):
    s = re.sub(r'<br\s*/?>', ' ', s); s = re.sub(r'<[^>]+>', '', s)
    return html.unescape(re.sub(r'\s+', ' ', s)).strip()
e = lambda s: html.escape(s or '', quote=True)

def b64(path, mime):
    return f'data:{mime};base64,' + base64.b64encode(open(path, 'rb').read()).decode()

LOGO = b64(os.path.join(RAIZ, 'public', 'kit', 'logo-gge.png'), 'image/png')
FONT_CSS = "@font-face{font-family:'Days One';src:url(%s)}" % b64(os.path.join(FONTES, 'days.woff2'), 'font/woff2') + ''.join(
    "@font-face{font-family:Inter;font-weight:%s00;src:url(%s)}" % (w, b64(os.path.join(FONTES, f'i{w}.woff2'), 'font/woff2')) for w in '4567')

CORES = {'Ultra': '#8DC63F', 'Airfix': '#F28C00', 'Pacar': '#D7262E', 'PDR': '#1B2A6B', 'Denzel': '#D7262E', 'MTX': '#E30613',
         'Bostitch': '#111111', 'GGE': '#FFE600', 'Bacchi': '#6B6B6B'}

def pagina(slug):
    f = os.path.join(P, slug.strip('/') + '.html')
    return open(f, encoding='utf-8').read() if os.path.exists(f) else None

def ler(s):
    d = {}
    g = lambda pat: (re.search(pat, s, re.S) or [None, None])[1]
    d['tipo'] = txt(g(r'<div class="tipo">(.*?)</div>') or '')
    d['nome'] = txt(g(r'<h1 class="titulo">(.*?)</h1>') or '')
    d['ficha'] = {txt(a): txt(b) for a, b in re.findall(r'<tr><td>(.*?)</td><td>(.*?)</td></tr>', s)}
    d['imgs'] = list(dict.fromkeys(re.findall(r'<div class="foto"><img src="(https://[^"]+)"', s)))
    d['alt'] = txt(g(r'<div class="foto"><img src="https://[^"]+" alt="([^"]*)"') or '')
    m = re.search(r'<div class="topicos">(.*?)</div>\s*(?:<div class="escolha">|</div>)', s, re.S)
    d['topicos'] = [txt(x) for x in re.findall(r'<div>(.*?)</div>', m.group(1) + '</div>')] if m else []
    d['escolha'] = txt(g(r'<div class="escolha"><b>Escolha este se</b>(.*?)</div>') or '')
    d['gar'] = txt(g(r'<div class="gar">(.*?)</div></section>') or '')
    d['sem_pecas'] = 'não tem peças de reposição' in s or 'SEM peças de reposição' in s
    m = re.search(r'<h2>Insumos que servem nesta máquina</h2><div class="compat">(.*?)</div>', s, re.S)
    d['insumos'] = [txt(x) for x in re.findall(r'<(?:a|span)[^>]*>(.*?)</(?:a|span)>', m.group(1))] if m else []
    m = re.search(r'<h2>(?:Grampeadores|Pinadores|Pregadores|Micropinadores) que usam esta medida</h2><div class="compat">(.*?)</div>', s, re.S)
    d['maqs'] = [txt(x) for x in re.findall(r'<(?:a|span)[^>]*>(.*?)</(?:a|span)>', m.group(1))] if m else []
    d['chips'] = re.findall(r'<div class="chips">(.*?)</div>', s, re.S)
    d['medidas'] = re.findall(r'<a class="(?:on)?" href="(/[^"]+)">(.*?)</a>', d['chips'][0]) if d['chips'] else []
    d['maquina'] = bool(d['ficha'].get('Fixador') or d['ficha'].get('Medidas aceitas'))
    return d

def marca(nome, campo):
    for m in CORES:
        if re.search(r'\b' + m + r'\b', nome): return m
    c = campo or ''
    for pref, m in [('Airfix', 'Airfix'), ('Ultra', 'Ultra'), ('Pacar', 'Pacar'), ('PDR', 'PDR'), ('Bostitch', 'Bostitch'), ('Denzel', 'Denzel'), ('MTX', 'MTX'), ('Desde 1981', 'Airfix'), ('GGE', 'GGE'), ('Bacchi', 'Bacchi'), ('Fabricante nacional desde 1985', 'Pacar'),
                    ('Marca de fixação desde 1896', 'Bostitch'), ('Cerca de 10 anos', 'PDR')]:
        if c.startswith(pref): return m
    return None

import urllib.request, hashlib, io
from PIL import Image
CACHE = os.path.join(RAIZ, 'saida', 'img'); os.makedirs(CACHE, exist_ok=True)
def img(url, lado=700):
    # baixa, reduz e embute a foto (PDF leve, sem depender da internet na hora de imprimir)
    if not url: return None
    h = hashlib.sha1((url + str(lado)).encode()).hexdigest()[:16]
    f = os.path.join(CACHE, h + '.jpg')
    if not os.path.exists(f):
        try:
            dados = urllib.request.urlopen(url, timeout=30).read()
            im = Image.open(io.BytesIO(dados)).convert('RGB'); im.thumbnail((lado, lado))
            im.save(f, 'JPEG', quality=74, optimize=True, progressive=True)
        except Exception as ex:
            print('foto falhou', url, ex); return None
    return b64(f, 'image/jpeg')

def img_fundo(url):
    # foto ao fundo já em P&B e clareada (Chrome não precisa reprocessar = PDF leve)
    if not url: return None
    h = hashlib.sha1(('fundo' + url).encode()).hexdigest()[:16]
    f = os.path.join(CACHE, h + '.jpg')
    if not os.path.exists(f):
        try:
            dados = urllib.request.urlopen(url, timeout=30).read()
            im = Image.open(io.BytesIO(dados)).convert('L'); im.thumbnail((420, 420))
            im = Image.eval(im, lambda v: int(255 - (255 - v) * 0.08))
            im.save(f, 'JPEG', quality=70, optimize=True)
        except Exception as ex:
            print('fundo falhou', url, ex); return None
    return b64(f, 'image/jpeg')

def qr(url):
    return segno.make(url, error='m').svg_data_uri(scale=6, border=0, dark='#111')

def menus():
    grupos = []
    for menu, rot in [('pino', 'PINO'), ('grampo', 'GRAMPO'), ('prego', 'PREGO'), ('acessorios', 'ACESSÓRIOS')]:
        s = pagina(menu)
        for sec in re.findall(r'<section[^>]*><h2>(.*?)</h2>(.*?)</section>', s, re.S):
            desc = txt((re.search(r'<p[^>]*>(.*?)</p>', sec[1]) or [None, ''])[1])
            cards = re.findall(r'<a class="cat" href="(/[^"]+)">(.*?)</a>', sec[1], re.S)
            itens = []
            for href, inner in cards:
                img = re.search(r'<img src="(https://[^"]+)"', inner)
                itens.append({'href': href, 'tipo': txt((re.search(r'<span class="tipo">(.*?)</span>', inner) or [None, ''])[1]),
                              'nome': txt((re.search(r'<b>(.*?)</b>', inner) or [None, ''])[1]),
                              'sub': txt((re.findall(r'<span>(.*?)</span>', inner) or [''])[-1]), 'img': img.group(1) if img else None})
            grupos.append({'menu': rot, 'menu_slug': menu, 'titulo': txt(sec[0]), 'desc': desc, 'itens': itens})
    return grupos

# ---------------------------------------------------------------- conteúdo de cada folha
ICON_CHAVE = '<svg viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z"/></svg>'

TITULO_CAT = 'Catálogo Técnico GGE 2027'
REDES = 'Instagram @gge.grampeadores · Facebook /ggegrampeadores1 · YouTube @GGEGrampeadores'

def topo():
    return f'<div class="topo"><img class="logo" src="{LOGO}" alt="GGE"></div>'

def rodape(texto=None, num=None):
    nota = f'<div class="nota"><span class="ico">{ICON_CHAVE}</span><div>{e(texto)}</div></div>' if texto else ''
    n = f'<span class="num">{num}</span>' if num else ''
    return (f'{nota}<div class="rod"><div class="rtx"><b>WhatsApps:</b> (21) 99376-8419 · (11) 96610-3175<br><b>Telefone fixo:</b> (21) 3977-5277<br>'
            f'<b>E-mail e site:</b> comercial@ggegrampeadores.com.br · ggegrampeadores.com.br<br><b>Redes sociais:</b> {e(REDES)}</div>'
            f'<div class="rdir"><span class="tc">{TITULO_CAT}</span>{n}</div></div>')

def titulo_h1(titulo):
    m = re.match(r'(.+?)\s*\(([^()]+)\)\s*$', titulo)
    if not m: return e(titulo)
    base, resto = m.group(1), m.group(2)
    if re.fullmatch(r'caixa com [\d.]+', resto):
        un = next((u for k, u in (('pino', 'pinos'), ('grampo', 'grampos'), ('prego', 'pregos')) if k in base.lower()), '')
        resto = (resto + ' ' + un).strip()
    return f'{e(base)}<br><span class="h1b">{e(resto)}</span>'

def faixa(tipo, titulo, mk):
    cor = CORES.get(mk, '#BDBDBD')
    m = f'<span class="mk">{e(mk)}</span>' if mk else ''
    return f'<div class="faixa" style="--cor:{cor}"><div><div class="tp">{e(tipo)}</div><h1>{titulo_h1(titulo)}</h1></div>{m}</div>'

def tabela(pares):
    return '<table>' + ''.join(f'<tr><td>{e(a)}</td><td>{e(b)}</td></tr>' for a, b in pares) + '</table>'

def chips(lst):
    return '<div class="chips">' + ''.join(f'<span>{e(x)}</span>' for x in lst) + '</div>'

def bloco_qr(url, vista=True):
    # vista explodida só existe para máquina com peças de reposição; insumo e acessório não têm
    itens = 'vídeo, vista explodida das peças, compra segura' if vista else 'vídeo, compra segura'
    return f'<div class="qr"><img src="{qr(url)}" alt="QR"><div><b>Aponte a câmera do seu celular</b>Abra a página deste produto. Além deste catálogo, você tem: {itens} e todo o site da GGE Grampeadores.</div></div>'

def folha_maquina(slug, d, num=None):
    f = d['ficha']; mk = marca(d['nome'], f.get('Marca'))
    foto = img(d['imgs'][0]) if d['imgs'] else None
    dados_ferr = [(k, v) for k, v in f.items() if k not in ('Fixador', 'Medidas aceitas', 'Tamanhos que aceita', 'Pino mais curto e mais alto', 'Marca', 'Código')]
    dados_fix = [(k, f[k]) for k in ('Fixador', 'Medidas aceitas', 'Tamanhos que aceita', 'Pino mais curto e mais alto') if f.get(k)]
    por_que = [t for t in d['topicos'] if t not in d['escolha']][:6]
    if d['sem_pecas']:
        rod = 'Garantia: 6 meses com o vendedor GGE · 3 meses pelo site. Esta marca não tem peças de reposição: depois da garantia, não há conserto.'
    else:
        rod = 'Assistência técnica GGE: peças e conserto na oficina própria, no Rio de Janeiro, também depois da garantia. Garantia: 6 meses com o vendedor GGE · 3 meses pelo site.'
    esq = (f'<div class="foto"><img src="{foto}" alt=""></div>' if foto else '')
    if d['escolha']: esq += f'<div class="escolha"><b>Escolha este se</b>{e(d["escolha"])}</div>'
    if por_que: esq += '<h3>Por que escolher</h3><ul class="lst">' + ''.join(f'<li>{e(t)}</li>' for t in por_que) + '</ul>'
    dir_ = '<div class="bloco"><div class="bt"><span class="ci">' + ICON_CHAVE + '</span>Dados da ferramenta</div>' + tabela(dados_ferr) + '</div>'
    if dados_fix:
        dir_ += '<div class="bloco"><div class="bt">Fixador</div>' + tabela(dados_fix) + '</div>'
    if d['insumos']:
        dir_ += '<div class="bloco"><div class="bt">Insumos que servem (na GGE tem sempre)</div>' + chips(d['insumos'][:24]) + '</div>'
    cod = f.get('Código', '')
    if cod: dir_ += f'<div class="cod">Código {e(cod)}</div>'
    dir_ += bloco_qr(SITE + '/' + slug, vista=not d['sem_pecas'])
    return folha(d['tipo'], d['nome'], mk, esq, dir_, rod, foto, num, foto_url=(d['imgs'] or [None])[0])

# máquinas que usam a linha e não estão no site (fonte: site do fabricante)
MAQS_EXTRA = {
    'micropinos-0-64-airfix-caixa-com-10-000': ['Pacar PI MP 622 (12 a 22 mm)', 'Pacar PI MP 630 (12 a 30 mm)'],
}

def folha_linha(slug, d, medidas, num=None):
    f0 = medidas[0][1]['ficha'] if medidas else d['ficha']
    mk = marca(d['nome'], f0.get('Marca'))
    titulo = d['alt'] or re.sub(r'\s+\S*\d.*$', '', d['nome'])
    foto = img(d['imgs'][0]) if d['imgs'] else None
    tec = img(next((i for _, md in medidas for i in md['imgs'] if 'tecnica' in i), None), 400)
    comuns = [(k, v) for k, v in f0.items() if k not in ('Medida', 'Código', 'Comprimento', 'Embalagem' if len({md['ficha'].get('Embalagem') for _, md in medidas}) > 1 else '_', 'Marca')]
    tops = [set(md['topicos']) for _, md in medidas]
    todos = set.intersection(*tops) if tops else set()
    linhas = []
    maqs = []
    for rot, md in medidas:
        dif = [t for t in md['topicos'] if t not in todos]
        aplic = dif[0] if dif else ''
        dim = md['ficha'].get('Medida', '').split(' · ')[-1]
        linhas.append(f'<tr><td class="md">{e(rot)}</td><td>{e(dim)}</td><td>{e(aplic)}</td></tr>')
        for m in md['maqs']:
            if m not in maqs: maqs.append(m)
    caract = [t for t in (medidas[0][1]['topicos'] if medidas else []) if t in todos][:4]
    esq = (f'<div class="foto"><img src="{foto}" alt=""></div>' if foto else '')
    if tec: esq += f'<div class="tec"><span class="cg"><img src="{tec}" alt=""></span><div>Medidas indicadas no desenho: coroa/bitola em cinza, altura/comprimento em amarelo.</div></div>'
    if caract: esq += '<h3>Características</h3><ul class="lst">' + ''.join(f'<li>{e(t)}</li>' for t in caract) + '</ul>'
    dir_ = '<div class="bloco"><div class="bt">Dados da linha</div>' + tabela(comuns) + '</div>'
    dir_ += '<div class="bloco"><div class="bt">Medidas disponíveis e para que serve cada uma</div><table class="med"><tr><th>Medida</th><th>Dimensão</th><th>Aplicação</th></tr>' + ''.join(linhas) + '</table></div>'
    maqs += [m for m in MAQS_EXTRA.get(slug, []) if m not in maqs]
    if maqs: dir_ += '<div class="bloco"><div class="bt">Máquinas que usam esta linha</div>' + chips(maqs[:24]) + '</div>'
    dir_ += bloco_qr(SITE + '/' + slug, vista=False)
    rod = 'Insumos com 6 meses de garantia GGE. Na GGE tem sempre: insumo para a sua produção não parar.'
    return folha(d['tipo'].split(' · ')[0], titulo, mk, esq, dir_, rod, foto, num, larga=True, foto_url=(d['imgs'] or [None])[0])

def folha_acessorio(slug, d, num=None):
    f = d['ficha']; foto = img(d['imgs'][0]) if d['imgs'] else None
    esq = (f'<div class="foto"><img src="{foto}" alt=""></div>' if foto else '')
    if d['topicos']: esq += '<h3>Para que serve</h3><ul class="lst">' + ''.join(f'<li>{e(t)}</li>' for t in d['topicos'][:5]) + '</ul>'
    dir_ = '<div class="bloco"><div class="bt">Dados</div>' + tabela([(k, v) for k, v in f.items() if k != 'Código']) + '</div>'
    if f.get('Código'): dir_ += f'<div class="cod">Código {e(f["Código"])}</div>'
    dir_ += bloco_qr(SITE + '/' + slug, vista=False)
    return folha(d['tipo'], d['nome'], marca(d['nome'], f.get('Marca')), esq, dir_, 'Acessórios para ar comprimido e lubrificação das suas ferramentas. Fale com o vendedor GGE.', foto, num, foto_url=(d['imgs'] or [None])[0])

def folha(tipo, titulo, mk, esq, dir_, rod, foto, num, larga=False, foto_url=None):
    fundo = f'<img class="fundo" src="{img_fundo(foto_url)}" alt="">' if foto_url else ''
    cls = 'corpo larga' if larga else 'corpo'
    return f'<section class="pg">{fundo}{topo()}{faixa(tipo, titulo, mk)}<div class="{cls}"><div class="esq">{esq}</div><div class="dir">{dir_}</div></div>{rodape(rod, num)}</section>'

CAPA_FOTOS = [
    'pino/micropino-064/micropino-airfix-01-principal.jpg',
    'pino/pinadores/airfix-pa-064/micropinador-airfix-pa-064-01-principal.jpg',
    'grampo/grampo-80-gge-caixa-5000/80-08/grampo-80-08-gge-caixa-5000-02.jpg',
    'pino/pino-f-airfix-caixa-5000/f30/pnf30cx5-01-principal.jpg',
    'pino/pino-f-gge-caixa-3000/f30/pino-f30-gge-caixa-3000-01-principal.jpg',
    'prego/pregadores/airfix-a80-black/pregador-airfix-a80-black-01-principal.jpg',
    'prego/prego-2-5-e-2-7/2-5/prego-2-5-rolo-airfix-01-principal.jpg',
    'pino/pinadores/pdr-pro-621/gdor621-01-principal.jpg',
    'pino/pinadores/airfix-ultra-f50-90/pndorbatult-01-principal.jpg']
FOTOS_BASE = 'https://opceujqpqyvxsatzdarg.supabase.co/storage/v1/object/public/fotos-produtos/tratadas/'

def capa(grupos):
    grade = ''.join(f'<span><img src="{img(FOTOS_BASE + x, 500)}" alt=""></span>' for x in CAPA_FOTOS)
    return (f'<section class="pg capa">{topo()}<div class="cp">'
            '<h1>GGE Grampeadores<br>Catálogo 2027 - I</h1>'
            '<div class="sub">Grampos, Pinos, Pregos - Máquinas e insumos.</div>'
            '<p>A GGE Grampeadores e Grampos Especiais foi fundada em 1993 e, desde então, é especializada em fixação: fabrica, importa e revende grampos, pinos, pregos e as máquinas que os aplicam.</p>'
            '<p>Atende indústrias em todo o Brasil e, agora, também o consumidor do varejo, nas vendas digitais. Tem a matriz no Rio de Janeiro – RJ e duas filiais em São Paulo – SP, além de oficina própria, com peças e conserto depois da garantia.</p>'
            f'<div class="grade">{grade}</div></div>{rodape(None)}</section>')

SUMARIO_MENU = {'PINO': 'Pinos - Pinadores', 'GRAMPO': 'Grampos - Grampeadores', 'PREGO': 'Pregos - Pregadores', 'ACESSÓRIOS': 'Acessórios'}
CAPA_MENU = {'PINO': 'PINOS', 'GRAMPO': 'GRAMPOS', 'PREGO': 'PREGOS'}

def sumario(entradas):
    # monta itens (cabeçalho de seção = 2,5 linhas) e divide em duas colunas explícitas
    itens, atual = [], None
    for menu, nome, pg in entradas:
        if menu != atual:
            itens.append(('h', menu, None)); atual = menu
        itens.append(('l', nome, pg))
    peso = lambda it: 2.5 if it[0] == 'h' else 1
    total, acum, corte = sum(map(peso, itens)), 0, len(itens)
    for i, it in enumerate(itens):
        if acum + peso(it) > total / 2: corte = i; break
        acum += peso(it)
    def col(lst):
        out = ''
        if lst and lst[0][0] == 'l':  # coluna começa no meio de uma seção: alinha com o 1º item da coluna esquerda
            out += '<div class="sm-m" style="visibility:hidden">&nbsp;</div>'
        for t, nome, pg in lst:
            out += (f'<div class="sm-m">{e(SUMARIO_MENU.get(nome, nome))}</div>' if t == 'h'
                    else f'<div class="sm-l"><span>{e(nome)}</span><i></i><b>{pg}</b></div>')
        return f'<div>{out}</div>'
    return f'<section class="pg">{topo()}<div class="faixa" style="--cor:#FFE600"><div><div class="tp">Catálogo Técnico GGE 2027</div><h1>Sumário</h1></div></div><div class="sm">{col(itens[:corte])}{col(itens[corte:])}</div>{rodape(None, 2)}</section>'

def partes_capa(grupos_menu, max_linhas=5):
    # capa de categoria com mais de 5 linhas de cards (6 por linha) vira duas ou mais páginas, sem partir um grupo
    partes, atual, linhas = [], [], 0
    for g in grupos_menu:
        n = -(-len(g['itens']) // 6)
        if atual and linhas + n > max_linhas:
            partes.append(atual); atual, linhas = [], 0
        atual.append(g); linhas += n
    if atual: partes.append(atual)
    return partes

def capa_categoria(menu, grupos_menu, num):
    blocos = ''
    for g in grupos_menu:
        cards = ''
        for i in g['itens']:
            im = '<img src="%s" alt="">' % img(i['img'], 400) if i['img'] else ''
            cards += '<div class="cc"><span class="cf">%s</span><b>%s</b><small>%s</small></div>' % (im, e(i['nome']), e(i['tipo']))
        desc = '<p>%s</p>' % e(g['desc']) if g['desc'] else ''
        blocos += '<div class="cg-b"><h3>%s</h3>%s<div class="ccs" style="grid-template-columns:repeat(COLS,1fr)">%s</div></div>' % (e(g['titulo']), desc, cards)
    blocos = blocos.replace('COLS', '6')
    return f'<section class="pg">{topo()}<div class="faixa" style="--cor:#FFE600"><div><div class="tp">Catálogo Técnico GGE 2027</div><h1>{e(CAPA_MENU.get(menu, menu))}</h1></div></div><div class="cat-c">{blocos}</div>{rodape(None, num)}</section>'

def lista_acessorios(fs, num):
    linhas = ''
    for menu, grupo, slug, nome, tf, d, med in fs:
        f = d['ficha']
        im = img(d['imgs'][0], 300) if d['imgs'] else None
        foto = '<span class="la-f"><img src="%s" alt=""></span>' % im if im else '<span class="la-f"></span>'
        dados = ' · '.join(f"{k}: {v}" for k, v in f.items() if k not in ('Código', 'Marca', 'Origem'))
        uso = d['topicos'][0] if d['topicos'] else ''
        linhas += f'<div class="la">{foto}<div><div class="tp">{e(d["tipo"])}</div><b>{e(d["nome"])}</b><p>{e(uso)}</p><small>{e(dados)}</small></div></div>'
    return f'<section class="pg">{topo()}<div class="faixa" style="--cor:#FFE600"><div><div class="tp">Catálogo Técnico GGE 2027</div><h1>ACESSÓRIOS</h1></div></div><div class="las">{linhas}</div>{rodape("Ar comprimido e lubrificação para as suas ferramentas. Preço e disponibilidade com o vendedor GGE.", num)}</section>'

CSS = FONT_CSS + r'''
@page{size:A4;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Inter,sans-serif;color:#111;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pg{width:210mm;height:297mm;position:relative;overflow:hidden;page-break-after:always;display:flex;flex-direction:column;background:#fff}
.fundo{position:absolute;right:-30mm;bottom:10mm;width:170mm;height:170mm;object-fit:contain;mix-blend-mode:multiply;z-index:0}
.topo{background:#ECECEC;display:flex;align-items:center;padding:5.5mm 12mm;position:relative;z-index:1;border-bottom:.9mm solid #000;box-shadow:inset 0 -.9mm 0 #FFE600}
.topo .logo{height:12.5mm}
.faixa{position:relative;z-index:1;margin:6mm 12mm 0;background:#F4F4F5;border-left:3mm solid var(--cor);padding:4mm 6mm;display:flex;justify-content:space-between;align-items:center;border-radius:0 2mm 2mm 0}
.faixa .tp{font-size:8.5pt;color:#595959;font-weight:500}
.faixa h1{font-family:'Days One';font-weight:400;font-size:20pt;line-height:1.15;margin-top:1mm}
.faixa .mk{font-size:8pt;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#3a3a3a;border:.3mm solid #c9c9c9;border-radius:10mm;padding:1mm 3mm;background:#fff;white-space:nowrap}
.corpo{position:relative;z-index:1;flex:1;display:grid;grid-template-columns:76mm 1fr;gap:7mm;padding:6mm 12mm 0}
.corpo.larga{grid-template-columns:62mm 1fr}
.foto{background:#fff;border:.3mm solid #e4e4e7;border-radius:3mm;aspect-ratio:1/1;display:flex;align-items:center;justify-content:center;padding:4mm}
.foto img{max-width:100%;max-height:100%;object-fit:contain}
.escolha{margin-top:4mm;background:#F4F4F5;border-left:1.2mm solid #FFE600;padding:3mm 4mm;font-size:9pt;line-height:1.45;border-radius:0 2mm 2mm 0}
.escolha b{display:block;font-family:'Days One';font-weight:400;font-size:9.5pt;margin-bottom:1mm}
h3{font-family:'Days One';font-weight:400;font-size:10pt;margin:5mm 0 2mm}
.lst{list-style:none}
.lst li{font-size:8.6pt;line-height:1.45;padding:1.2mm 0 1.2mm 5mm;position:relative;border-bottom:.2mm solid #eee}
.lst li::before{content:"";position:absolute;left:0;top:2.4mm;width:2.4mm;height:2.4mm;border-radius:50%;background:#FFE600;border:.2mm solid #d8c400}
.bloco{margin-bottom:4mm}
.bt{font-family:'Days One';font-size:10pt;display:flex;align-items:center;gap:2mm;margin-bottom:2mm}
.ci{width:7mm;height:7mm;border-radius:50%;background:#ECECEC;display:inline-flex;align-items:center;justify-content:center;font-size:9pt}
.ci svg{width:4mm;height:4mm}
table{width:100%;border-collapse:collapse;font-size:8.4pt}
td,th{padding:1.5mm 2mm;border-bottom:.2mm solid #e4e4e7;vertical-align:top;text-align:left;line-height:1.35}
td:first-child{color:#595959;width:36%}
table.med th{font-size:7.6pt;color:#595959;font-weight:600;background:#F4F4F5}
table.med td:first-child{width:auto;color:#111}
table.med td.md{font-family:'Days One';white-space:nowrap}
table.med td:nth-child(2){white-space:nowrap;color:#595959}
.chips{display:flex;flex-wrap:wrap;gap:1.4mm}
.chips span{font-size:7.8pt;border:.25mm solid #d4d4d8;border-radius:10mm;padding:.8mm 2.4mm;background:#fff}
.cod{font-size:7.6pt;color:#595959;margin:-1mm 0 4mm}
.tec{display:flex;gap:3mm;align-items:center;margin-top:4mm;font-size:7.6pt;color:#595959;line-height:1.4}
.cg{flex:none;width:30mm;height:30mm;border-radius:3mm;background:#ECECEC;display:flex;align-items:center;justify-content:center;overflow:hidden}
.cg img{width:90%;height:90%;object-fit:contain;mix-blend-mode:multiply}
.qr{display:flex;gap:4mm;align-items:center;margin-top:3mm;padding:3mm;border:.3mm solid #e4e4e7;border-radius:3mm;background:rgba(255,255,255,.9);font-size:8pt;line-height:1.4}
.qr img{width:22mm;height:22mm}
.qr b{display:block;font-family:'Days One';font-weight:400;font-size:9pt}
.qr .url{display:block;color:#595959;font-size:7.4pt;margin-top:1mm;word-break:break-all}
.nota{position:relative;z-index:1;margin:auto 12mm 3mm;display:flex;align-items:center;gap:3mm;font-size:7.8pt;line-height:1.45;color:#3a3a3a;border-top:.3mm solid #e4e4e7;padding-top:3mm}
.nota .ico{flex:none;width:8mm;height:8mm;border-radius:50%;background:#ECECEC;display:flex;align-items:center;justify-content:center}
.nota .ico svg{width:4.5mm;height:4.5mm}
.rod{position:relative;z-index:1;margin-top:auto;background:#ECECEC;display:flex;align-items:flex-end;justify-content:space-between;gap:6mm;padding:4mm 12mm}
.nota + .rod{margin-top:0}
.rtx{font-size:7.6pt;line-height:1.6;color:#3a3a3a;white-space:nowrap}
.rtx b{color:#111;font-weight:600}
.rdir{display:flex;align-items:center;gap:3mm;white-space:nowrap}
.tc{font-family:'Days One';font-size:8pt;color:#3a3a3a}
.num{font-family:'Days One';font-size:9pt;margin-left:2mm}
.capa .cp{flex:1;display:flex;flex-direction:column;align-items:flex-start;padding:16mm 12mm 8mm}
.capa h1{font-family:'Days One';font-weight:400;font-size:24pt;line-height:1.15}
.capa .sub{font-family:'Days One';font-size:13pt;color:#3a3a3a;margin:3mm 0 7mm}
.capa p{font-size:10.5pt;line-height:1.6;color:#3a3a3a;max-width:165mm;margin-bottom:3mm}
.capa .grade{margin-top:7mm;width:120mm}
.grade{display:grid;grid-template-columns:repeat(3,1fr);gap:3mm}
.grade span{aspect-ratio:1/1;background:#fff;border:.3mm solid #e4e4e7;border-radius:3mm;display:flex;align-items:center;justify-content:center;padding:2mm}
.grade img{max-width:100%;max-height:100%;object-fit:contain}
.sm{flex:1;padding:6mm 12mm;display:grid;grid-template-columns:1fr 1fr;column-gap:10mm;align-content:start}
.sm-m{font-family:'Days One';font-size:11pt;margin:3mm 0 1.5mm;break-after:avoid;border-bottom:.6mm solid #FFE600;padding-bottom:1mm}
.sm-l{display:flex;align-items:baseline;gap:1.5mm;font-size:8.2pt;padding:.7mm 0;break-inside:avoid}
.sm-l i{flex:1;border-bottom:.25mm dotted #bbb}
.sm-l b{font-weight:600}
.cat-c{flex:1;padding:5mm 12mm 0}
.cg-b{margin-bottom:9mm}
.cg-b h3{margin:2mm 0 1mm}
.cg-b p{font-size:8pt;color:#595959;margin-bottom:2mm}
.ccs{display:grid;grid-template-columns:repeat(6,1fr);gap:2.5mm}
.cc{display:flex;flex-direction:column;gap:.6mm}
.cf{aspect-ratio:1/1;background:#fff;border:.3mm solid #e4e4e7;border-radius:2mm;display:flex;align-items:center;justify-content:center;padding:1.5mm}
.cf img{max-width:100%;max-height:100%;object-fit:contain}
.cc b{font-family:'Days One';font-weight:400;font-size:7.4pt;line-height:1.2}
.cc small{font-size:6.4pt;color:#595959;line-height:1.2}
.las{flex:1;padding:5mm 12mm 0;display:grid;grid-template-columns:1fr 1fr;gap:3mm 7mm;align-content:start}
.la{display:flex;gap:3mm;align-items:flex-start;border-bottom:.2mm solid #e4e4e7;padding-bottom:3mm}
.la-f{flex:none;width:20mm;height:20mm;border-radius:2mm;background:#F4F4F5;display:flex;align-items:center;justify-content:center;overflow:hidden}
.la-f img{max-width:100%;max-height:100%;object-fit:contain}
.la .tp{font-size:7pt;color:#595959}
.la b{font-family:'Days One';font-weight:400;font-size:9.5pt}
.la p{font-size:8pt;line-height:1.4;margin-top:.6mm}
.la small{display:block;font-size:7pt;color:#595959;margin-top:.6mm}
'''

FORA = {'pdr-pro630'}
def ajusta(h):
    h = h.replace('Airfix Ultra F50/90', 'Ultra F50/90')
    h = h.replace('<span>PDR PRO 630</span>', '')
    h = re.sub(r'<div class="cc"><span class="cf">(?:<img[^>]*>)?</span><b>PDR PRO 630</b><small>[^<]*</small></div>', '', h)
    return h

# capas de categoria: começa com 6 colunas e aumenta só até a página caber (rodapé visível)
AJUSTA_JS = r'''for (const c of document.querySelectorAll('.cat-c')) { const pg = c.closest('.pg');
  for (let n = 6; n <= 8; n++) { c.querySelectorAll('.ccs').forEach(g => g.style.gridTemplateColumns = 'repeat(' + n + ',1fr)');
    if (pg.scrollHeight <= pg.clientHeight + 1) break; } }'''

def doc(secoes, titulo):
    return f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>{e(titulo)}</title><style>{CSS}</style></head><body>{"".join(secoes)}</body></html>'

def main():
    grupos = menus()
    folhas = []  # (menu, grupo, slug, nome, tipo_folha, d, medidas)
    vistos = set()
    for g in grupos:
        for it in g['itens']:
            slug = it['href'].strip('/')
            if slug in vistos or slug in FORA: continue
            s = pagina(slug)
            if not s: continue
            vistos.add(slug)
            d = ler(s)
            if d['maquina']: tf = 'maquina'; med = []
            elif d['medidas'] and len(d['medidas']) > 1:
                tf = 'linha'; med = []
                for href, rot in d['medidas']:
                    sm = pagina(href)
                    if sm: med.append((txt(rot), ler(sm)))
            else: tf = 'acessorio'; med = []
            folhas.append((g['menu'], g['titulo'], slug, it['nome'] or d['nome'], tf, d, med))
    render = []
    # individuais
    indiv = []
    for menu, grupo, slug, nome, tf, d, med in folhas:
        sec = folha_maquina(slug, d) if tf == 'maquina' else folha_linha(slug, d, med) if tf == 'linha' else folha_acessorio(slug, d)
        indiv.append((slug, ajusta(doc([sec], f'Catálogo GGE · {nome}'))))
    # completo, com números de página
    secoes, entradas = [], []
    pgn = 3
    porm = {}
    for f in folhas: porm.setdefault(f[0], []).append(f)
    plano = []
    for menu in porm:
        if menu == 'ACESSÓRIOS':
            plano.append(('lista_acess', porm[menu], pgn)); entradas.append((menu, 'Acessórios de ar comprimido e lubrificação', pgn)); pgn += 1
            continue
        for parte in partes_capa([g for g in grupos if g['menu'] == menu]):
            plano.append(('capa_cat', menu, pgn, parte)); pgn += 1
        for f in porm[menu]:
            plano.append(('folha', f, pgn)); entradas.append((menu, f[3], pgn)); pgn += 1
    secoes.append(capa(grupos)); secoes.append(sumario(entradas))
    for item in plano:
        if item[0] == 'lista_acess':
            secoes.append(lista_acessorios(item[1], item[2])); continue
        if item[0] == 'capa_cat':
            secoes.append(capa_categoria(item[1], item[3], item[2]))
        else:
            menu, grupo, slug, nome, tf, d, med = item[1]
            secoes.append(folha_maquina(slug, d, item[2]) if tf == 'maquina' else folha_linha(slug, d, med, item[2]) if tf == 'linha' else folha_acessorio(slug, d, item[2]))
    completo = ajusta(doc(secoes, 'Catálogo Técnico GGE 2027'))
    saida = os.path.join(RAIZ, 'saida'); os.makedirs(saida, exist_ok=True)
    so = [x for x in sys.argv[1:]]
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page()
        for slug, h in indiv:
            if so and slug not in so and so != ['completo']: continue
            if so == ['completo']: break
            pg.set_content(h, wait_until='networkidle'); pg.pdf(path=os.path.join(OUT, slug + '.pdf'), format='A4', print_background=True, prefer_css_page_size=True)
        if not so or so == ['completo']:
            pg.emulate_media(media='print')
            pg.set_content(completo, wait_until='networkidle', timeout=180000)
            pg.evaluate('document.fonts.ready'); pg.evaluate(AJUSTA_JS)
            pg.pdf(path=os.path.join(saida, 'Catalogo GGE 2027.pdf'), format='A4', print_background=True, prefer_css_page_size=True)
        b.close()
    json.dump([(f[0], f[2], f[3], f[4]) for f in folhas], open(os.path.join(saida, 'catalogos.json'), 'w'), ensure_ascii=False, indent=0)
    print(len(folhas), 'folhas;', pgn - 1, 'páginas no completo')

if __name__ == '__main__':
    main()
