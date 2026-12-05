import re, json, glob, os, sys, difflib, unicodedata
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
sys.argv = ['x', 'seo_out/p', 'x']
exec(open('seo.py').read().split("os.makedirs(DST, exist_ok=True)")[0])  # reaproveita ler(), faq() etc.

OLD = '/home/claude/planilha/controle.xlsx'
OUT = '/mnt/user-data/outputs/Site novo GGE - controle de paginas.xlsx'
SITE = 'https://www.ggegrampeadores.com.br'

def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()

wb_old = openpyxl.load_workbook(OLD)
ws_old = wb_old.worksheets[0]
cab = [c.value for c in ws_old[1]]
old = []
for r in ws_old.iter_rows(min_row=2, values_only=True):
    if not r[2] or not r[1]: continue
    old.append(dict(zip(cab, r)))

def chave_antiga(t):
    t = t.replace('↳', '').strip()
    pats = [(r'^Micropino (\d+) \(', lambda m: f'micro-{int(m[1])}'),
            (r'^Pino F F(\d+) \((\w+)', lambda m: f'pinof-{m[1]}-{m[2].lower()}'),
            (r'^Pino T T(\d+)', lambda m: f'pinot-{m[1]}'),
            (r'^Grampo 80 80/(\d+) · caixa ([\d.]+) \((\w+)', lambda m: f'g80-{m[1]}-{m[3].lower()}-{m[2].replace(".", "")}'),
            (r'^Grampo PCN PCN (\d+)', lambda m: f'pcn-{m[1]}'),
            (r'^Grampo 90 90/(\d+)', lambda m: f'g90-{m[1]}'),
            (r'^Grampo 14 14/(\d+)', lambda m: f'g14-{m[1]}'),
            (r'^Grampo 35 \(Box\) 35/(\d+) · caixa ([\d.]+)', lambda m: f'box-{m[1]}-{m[2].replace(".", "")}'),
            (r'^Prego anelado em rolo (\d),(\d) X (\d+)', lambda m: f'prego-{m[1]}{m[2]}-{m[3]}'),
            (r'^Grampo SP3 SP3', lambda m: 'sp3'), (r'^Grampo 2115 2115 1/4', lambda m: '2115-06'),
            (r'^Grampo 2115 2115 5/16', lambda m: '2115-08'), (r'^Grampo 5019 5019 3/8', lambda m: '5019-10'),
            (r'^Micropino Airfix', lambda m: 'linha-micro'), (r'^Pino F Airfix', lambda m: 'linha-pinof-airfix'),
            (r'^Pino F GGE', lambda m: 'linha-pinof-gge'), (r'^Pino T Airfix', lambda m: 'linha-pinot'),
            (r'^Grampo 80 Airfix', lambda m: 'linha-g80-airfix'), (r'^Grampo PCN Airfix', lambda m: 'linha-pcn'),
            (r'^Grampo 90 Airfix', lambda m: 'linha-g90'), (r'^Grampo 14 Airfix', lambda m: 'linha-g14'),
            (r'^Grampo 35 \(Box\) Airfix', lambda m: 'linha-box'), (r'^Grampo SP3 Bacchi', lambda m: 'linha-alicate'),
            (r'^Prego anelado em rolo Ø 2,1', lambda m: 'linha-prego21'), (r'^Prego anelado em rolo Ø 2,5', lambda m: 'linha-prego25'),
            (r'^Prego anelado em rolo Ø 3,1', lambda m: 'linha-prego31'), (r'Airfix HB 35/19', lambda m: 'hb'),
            (r'^Mangueira PUN 8 mm', lambda m: 'pun8')]
    for p, f in pats:
        m = re.search(p, t)
        if m: return f(m)
    return None

def chave_nova(slug, d, tipo):
    pats = [(r'^micropino-0-64-(\d+)mm', lambda m: f'micro-{int(m[1])}'), (r'^pino-f(\d+)-(airfix|gge)', lambda m: f'pinof-{m[1]}-{m[2]}'),
            (r'^pino-t(\d+)', lambda m: f'pinot-{m[1]}'), (r'^grampo-80-(\d+)-(airfix|gge)-caixa-(\d+)', lambda m: f'g80-{m[1]}-{m[2]}-{m[3]}'),
            (r'^grampo-pcn-(\d+)', lambda m: f'pcn-{m[1]}'), (r'^grampo-90-(\d+)', lambda m: f'g90-{m[1]}'), (r'^grampo-14-(\d+)', lambda m: f'g14-{m[1]}'),
            (r'^grampo-box-35-(\d+)-caixa-(\d+)', lambda m: f'box-{m[1]}-{m[2]}'), (r'^prego-(\d)-(\d)x(\d+)', lambda m: f'prego-{m[1]}{m[2]}-{m[3]}'),
            (r'^grampo-de-alicate-sp3', lambda m: 'sp3'), (r'^grampo-de-alicate-2115-(\d+)', lambda m: f'2115-{m[1]}'),
            (r'^grampo-de-alicate-5019-(\d+)', lambda m: f'5019-{m[1]}'), (r'^micropinos-0-64', lambda m: 'linha-micro'),
            (r'^pinos-f-airfix', lambda m: 'linha-pinof-airfix'), (r'^pinos-f-gge', lambda m: 'linha-pinof-gge'), (r'^pinos-t-airfix', lambda m: 'linha-pinot'),
            (r'^grampos-80-airfix-caixa-com-10', lambda m: 'linha-g80-airfix'), (r'^grampos-pcn-airfix', lambda m: 'linha-pcn'),
            (r'^grampos-90-airfix', lambda m: 'linha-g90'), (r'^grampos-14-airfix', lambda m: 'linha-g14'), (r'^grampos-box-35', lambda m: 'linha-box'),
            (r'^grampos-para-alicate', lambda m: 'linha-alicate'), (r'^pregos-em-rolo-anelados-2-1', lambda m: 'linha-prego21'),
            (r'^pregos-em-rolo-anelados-2-5', lambda m: 'linha-prego25'), (r'^pregos-em-rolo-anelados-3-1', lambda m: 'linha-prego31'),
            (r'^airfix-hb-35', lambda m: 'hb'), (r'^mangueira-lisa-pun-8', lambda m: 'pun8')]
    for p, f in pats:
        m = re.search(p, slug)
        if m: return f(m)
    return None

for o in old: o['_k'] = chave_antiga(o['Página'] or '')

def menu_de(tipo, nome):
    t = (tipo + ' ' + nome).lower()
    if 'prego' in t or 'pregador' in t: return 'PREGO'
    if 'pino' in t or 'pinador' in t: return 'PINO'
    if 'prego' in t or 'pregador' in t: return 'PREGO'
    if 'grampo' in t or 'grampeador' in t: return 'GRAMPO'
    return 'ACESSÓRIOS'

linhas = []
for fp in sorted(glob.glob('seo_out/p/*.html')):
    s = open(fp, encoding='utf-8').read()
    if 'class="prod"' not in s: continue
    slug = os.path.basename(fp)[:-5]
    d = ler(s)
    url_can = re.search(r'<link rel="canonical" href="(.*?)"', s).group(1)
    linha_familia = url_can != SITE + '/' + slug
    tb = tipo_base(d['tipo'])
    menu = menu_de(d['tipo'], d['nome'])
    if d['maquina']: tipo = 'Máquina'
    elif linha_familia: tipo = 'Insumo (linha)'
    elif d['ficha'].get('Medida'): tipo = 'Medida'
    else: tipo = 'Acessório'
    pagina = d['nome'] if (tipo == 'Acessório' and ja_tem_tipo(d)) else (f"{tb} {d['nome']}" if tipo == 'Máquina' else d['nome'] + (' · ' + caixa(d['tipo'], d['ficha']) if caixa(d['tipo'], d['ficha']) else ''))
    if tipo == 'Insumo (linha)': pagina = 'Linha: ' + re.sub(r'\s+[A-Z]?\d.*$', '', d['nome']) + ' — ' + tb + (' · ' + caixa(d['tipo'], d['ficha']) if caixa(d['tipo'], d['ficha']) else '') + f" (mostra a medida {d['on'].strip('/')})"
    imgs = list(dict.fromkeys(d['imgs']))
    tec = any('tecnica' in i for i in imgs)
    outras = max(0, len(imgs) - 1)
    qs = faq(d)
    v = {}
    v['Menu'] = menu; v['Tipo'] = tipo; v['Página'] = pagina
    v['Endereço no site novo'] = SITE + '/' + slug
    v['Foto principal (fundo branco)'] = 'tem' if imgs else 'falta'
    v['Desenho/foto técnica (insumo)'] = 'n/a' if tipo in ('Máquina', 'Acessório') else ('tem' if tec else 'falta')
    v['Outras 3 fotos'] = 'tem' if outras >= 3 else ('falta' if outras == 0 else f'parcial ({outras} de 3)')
    v['Card gráfico GGE'] = 'falta'
    nt = len(d['topicos'])
    v['Descrição'] = ('tem' if nt >= 3 else ('parcial' if nt else 'falta')) + ' · resumo novo (05/12)'
    nf = len(d['ficha'])
    v['Ficha técnica'] = 'tem' if nf >= 5 else (f'parcial ({nf} itens)' if nf else 'falta')
    v['Perguntas frequentes'] = f'tem ({len(qs)}, 05/12)' if qs else 'falta (poucos dados)'
    if tipo == 'Acessório': v['Compatibilidade'] = 'n/a'
    else: v['Compatibilidade'] = 'tem' if (d['maqs'] or d['insumos']) else 'falta'
    v['Vídeo'] = 'falta'
    v['Catálogo (PDF A4)'] = 'falta'
    v['Part chart (máquina)'] = ('falta' if not d['sem_pecas'] else 'n/a (marca sem peças)') if tipo == 'Máquina' else 'n/a'
    v['Preço'] = (d['pix'] + ' no Pix') if d['pix'] else 'sob consulta'
    v['Preço do milheiro (grampo)'] = (d['pix'] if d['pix'] and 'milheiro' in d['unid'] else ('sob consulta' if menu == 'GRAMPO' and tipo != 'Máquina' and not d['pix'] else 'n/a'))
    v['SKU'] = d['sku'] or 'falta'
    v['EAN'] = d['ean'] or 'falta'
    v['Garantia'] = 'tem' if d['gar'] else ('n/a' if tipo != 'Máquina' else 'falta')
    v['Título e descrição p/ Google'] = 'tem (revisado 05/12)'
    v['Dados estruturados'] = ('Product com oferta' if d['pix'] else 'Product sem oferta (sob consulta)') + (' + FAQ' if qs else '')
    v['Avaliações'] = 'falta'
    # casa com a linha antiga (chave exata)
    k_new = chave_nova(slug, d, tipo)
    best = None
    for o in old:
        if o.get('_k') and o['_k'] == k_new: best = o; break
    if best is None and tipo in ('Máquina', 'Acessório'):
        ch = norm(d['nome'])
        for o in old:
            if o['Tipo'] in ('Máquina', 'Acessório') and ch and (ch in norm(o['Página']) or norm(o['Página']).endswith(ch)):
                best = o; break
    if best:
        best['_usada'] = True
        for k in ['Endereço antigo (redirecionar)', 'Peso', 'Dimensões da embalagem', 'Código no Merchant (Shopping)', 'Origem do cadastro']:
            v[k] = best.get(k) or 'falta'
        if v['SKU'] == 'falta' and best.get('SKU') not in (None, 'falta'): v['SKU'] = best['SKU']
        if v['EAN'] == 'falta' and best.get('EAN') not in (None, 'falta'): v['EAN'] = best['EAN']
    else:
        for k in ['Endereço antigo (redirecionar)', 'Peso', 'Dimensões da embalagem', 'Código no Merchant (Shopping)']: v[k] = 'falta'
        v['Origem do cadastro'] = 'site novo'
    if tipo == 'Insumo (linha)':
        for k in ['Código no Merchant (Shopping)', 'Peso', 'Dimensões da embalagem', 'SKU', 'EAN']:
            if v.get(k) == 'falta': v[k] = 'ver medidas'
    falt = [k for k in cab[:28] if isinstance(v.get(k), str) and (v[k].startswith('falta') or v[k].startswith('parcial') or v[k] == 'sob consulta')]
    v['Itens que faltam'] = len(falt)
    v['O que falta'] = ', '.join(f"{k} ({v[k]})" if not v[k].startswith('falta') or '(' in v[k] else k for k in falt)
    ordem = {'PINO': 0, 'GRAMPO': 1, 'PREGO': 2, 'ACESSÓRIOS': 3}[menu]
    grupo = d['on'] or ('/' + slug)
    linhas.append((ordem, 0 if tipo == 'Máquina' else 1, re.sub(r'-?(f|t)?\d.*$', '', grupo.strip('/')), 0 if tipo == 'Insumo (linha)' else 1, slug, v))

linhas.sort(key=lambda x: x[:5])
wb = openpyxl.Workbook()
ws = wb.active; ws.title = 'Páginas'
ws.append(cab)
hdr_fill = PatternFill('solid', fgColor='FFE600')
for c in ws[1]:
    c.font = Font(bold=True); c.fill = hdr_fill; c.alignment = Alignment(wrap_text=True, vertical='top')
cores = {'tem': 'D9F2D9', 'falta': 'F8D7D7', 'parcial': 'FFF2CC', 'sob consulta': 'FFF2CC', 'conferir': 'FFF2CC'}
for *_, v in linhas:
    ws.append([v.get(k, '') for k in cab])
    r = ws.max_row
    for i, k in enumerate(cab, 1):
        val = ws.cell(r, i).value
        if isinstance(val, str):
            for p, cor in cores.items():
                if val.startswith(p):
                    ws.cell(r, i).fill = PatternFill('solid', fgColor=cor); break
    if v['Tipo'] == 'Insumo (linha)':
        for i in range(1, len(cab) + 1): ws.cell(r, i).font = Font(bold=True)
# total
ws.append([])
tot = ['TOTAL "falta" por coluna', '', '']
for i, k in enumerate(cab[3:], 4):
    col = get_column_letter(i)
    tot.append(f'=COUNTIF({col}2:{col}{ws.max_row - 1},"falta*")')
ws.append(tot)
ws.cell(ws.max_row, 1).font = Font(bold=True)
larg = {'Página': 46, 'Endereço no site novo': 52, 'Endereço antigo (redirecionar)': 40, 'O que falta': 90}
for i, k in enumerate(cab, 1):
    ws.column_dimensions[get_column_letter(i)].width = larg.get(k, 15)
ws.freeze_panes = 'D2'
ws.auto_filter.ref = f"A1:{get_column_letter(len(cab))}{len(linhas) + 1}"

# linhas antigas sem página no site novo
ws2 = wb.create_sheet('Fora do site novo')
ws2.append(['Menu', 'Tipo', 'Página (planilha antiga)', 'Endereço antigo', 'Código no Merchant', 'O que decidir'])
for c in ws2[1]: c.font = Font(bold=True); c.fill = hdr_fill
for o in old:
    if o.get('_usada'): continue
    tem_merchant = o.get('Código no Merchant (Shopping)') not in (None, 'falta', 'ver medidas')
    notas = {'HB 35/18': 'Já está na página única "Airfix HB 35/18 e 35/19" (decisão de 14/11). Nada a fazer.',
             '80/16 · caixa 10.000': 'O 80/16 Airfix vem em caixa de 6.250 no site novo: redirecionar o endereço antigo para /grampo-80-16-airfix-caixa-6250.',
             '35/15 · caixa 10.000': 'O site novo tem 35/15 só em 5.000 e 20.000: redirecionar o endereço antigo para /grampo-box-35-15-caixa-20000.',
             '35/18 · caixa 10.000': 'O site novo tem 35/18 só em 5.000 e 20.000: redirecionar o endereço antigo para /grampo-box-35-18-caixa-20000.',
             'Grampo 2115 GGE': 'Linha antiga; no site novo o 2115 está na página "Grampos para alicate". Nada a fazer.',
             'Grampo 5019 GGE': 'Linha antiga; no site novo o 5019 está na página "Grampos para alicate". Nada a fazer.',
             'BATERIA ULTRA': 'Bateria reserva do Ultra: decidir se entra em Acessórios.', 'CARREGADOR ULTRA': 'Carregador do Ultra: decidir se entra em Acessórios.',
             'Pacar PF/50': 'Tem anúncio no Shopping e não está no site novo: criar a página ou redirecionar para o pinador F mais próximo.',
             'GGE P51': 'Tem anúncio no Shopping e não está no site novo: criar a página ou redirecionar para um grampeador de grampo 80.'}
    nota = next((v for k, v in notas.items() if k in (o['Página'] or '')), None)
    ws2.append([o['Menu'], o['Tipo'], (o['Página'] or '').strip(), o.get('Endereço antigo (redirecionar)'), o.get('Código no Merchant (Shopping)'),
                nota or ('Tem anúncio no Shopping: criar a página ou redirecionar o endereço antigo para a página mais próxima' if tem_merchant else 'Não está no site novo: confirmar se sai mesmo')])
for i, w in enumerate([12, 16, 60, 60, 16, 70], 1): ws2.column_dimensions[get_column_letter(i)].width = w

ws3 = wb.create_sheet('Como ler')
for t in [
    'Atualizada em 05/12/2026 a partir das páginas do site novo publicado na Vercel (gge-site-novo-1). Uma linha por página com endereço próprio.',
    'Endereço no site novo: já no domínio definitivo (www.ggegrampeadores.com.br), como fica depois da troca.',
    'Insumo (linha) = página da linha inteira; ela mostra uma das medidas e agora aponta (canonical) para a página dessa medida, para o Google não ver conteúdo duplicado.',
    'tem = pronto · falta = não existe ainda · parcial = existe só em parte · sob consulta = sem preço publicado · n/a = não se aplica.',
    'Descrição: tópicos que já existiam + resumo novo de 05/12 (texto direto no topo da descrição, feito a partir da ficha da própria página).',
    'Perguntas frequentes: criadas em 05/12 só com dados da própria página (medidas, máquinas compatíveis, embalagem, garantia, peças). Também vão no código para o Google (FAQPage).',
    'Título e descrição p/ Google: revisados em 05/12 em todas as páginas (tipo + modelo no título; medidas e diferenciais reais na descrição, até 160 caracteres).',
    'Endereço antigo, peso, dimensões e código no Merchant vêm da planilha anterior quando a página casa com uma linha dela.',
    'Aba "Fora do site novo": linhas da planilha anterior que não têm página no site novo — várias têm anúncio no Shopping e precisam de decisão.',
    'Vídeo, catálogo e part chart: nenhuma página tem ainda (a área existe, escondida, até os arquivos chegarem).',
]:
    ws3.append([t])
ws3.column_dimensions['A'].width = 150
os.makedirs(os.path.dirname(OUT), exist_ok=True)
wb.save(OUT)
from collections import Counter
print(len(linhas), 'linhas', Counter(v['Tipo'] for *_, v in linhas), 'fora:', ws2.max_row - 1)
