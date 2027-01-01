"""Gera public/llms.txt: o resumo do site para as IAs lerem (um arquivo só, na raiz, vale para o site todo).
Uso: python3 ferramentas/llms.py   (rodar depois de incluir, tirar ou renomear página). Sem preços: eles mudam e ficam nas páginas."""
import re, os, html
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
S = 'https://www.ggegrampeadores.com.br'
urls = [u[len(S):] or '/' for u in re.findall(r'<loc>([^<]+)', open('public/sitemap.xml').read())]
def pag(u):
    n = 'index' if u == '/' else u.strip('/').replace('/', '--'); f = f'public/p/{n}.html'
    return open(f).read() if os.path.exists(f) else None
def linha(u):
    s = pag(u)
    if not s: return None
    t = html.unescape(re.search(r'<title>([^<]*)', s).group(1)).split(' | GGE')[0].strip()
    d = html.unescape(re.search(r'name="description" content="([^"]*)', s).group(1)).strip()
    return f'- [{t}]({S}{u}): {d}'
g = {k: [] for k in ['Máquinas', 'Pinos', 'Grampos', 'Pregos', 'Acessórios', 'Menus', 'Blog', 'Políticas e empresa', 'Oficina']}
emp = ['/gge', '/loja', '/assistencia-tecnica', '/garantia', '/trocas-e-devolucoes', '/frete', '/pagamento', '/termos', '/privacidade']
ofi = 0
for u in urls:
    if u == '/': continue
    if u.startswith('/oficina/'): ofi += 1; continue
    k = ('Políticas e empresa' if u in emp else 'Blog' if u.startswith('/blog') else 'Oficina' if u == '/oficina' else
         'Menus' if u in ('/pino', '/grampo', '/prego', '/acessorios') else
         'Pinos' if re.match(r'/(pinos?|micropinos?)-', u) else 'Grampos' if re.match(r'/grampos?-', u) else 'Pregos' if re.match(r'/pregos?-', u) else
         'Acessórios' if re.match(r'/(con|engate|mangueira|oleo|vaselina)', u) else 'Máquinas')
    l = linha(u)
    if l: g[k].append(l)
o = f"""# GGE Grampeadores

> Loja e distribuidora brasileira de fixação, desde 1993: grampos, pinos e pregos, e os grampeadores, pinadores e pregadores que os usam. Vende para empresas e pessoas físicas em todo o Brasil e tem oficina própria no Rio de Janeiro.

- Razão social: GGE Grampeadores e Grampos Especiais Ltda, CNPJ 72.373.046/0001-67
- Endereço: Rua da Regeneração, 331, Bonsucesso, Rio de Janeiro, RJ, CEP 21040-170
- Atendimento: WhatsApp (11) 96610-3175 e (21) 99376-8419, telefone (21) 3977-5277, comercial@ggegrampeadores.com.br
- Horário: segunda a quinta, 8h–12h e 13h–17h; sexta, 8h–12h e 13h–16h
- Marcas: Airfix, Pacar, PDR, Bostitch, Ultra, Denzel, MTX e GGE
- Compra: pelo site (Pix com 3% de desconto, cartão em até 12 vezes) ou com o vendedor (boleto para empresas, preço por volume)
- Garantia: máquinas, 3 meses pelo site e 6 meses com o vendedor; insumos, 6 meses
- Devolução: 7 dias, com frete de volta pago pela GGE
- Preço e disponibilidade atuais estão na página de cada produto e no feed {S}/feed/merchant.xml
"""
for k in ['Menus', 'Máquinas', 'Pinos', 'Grampos', 'Pregos', 'Acessórios', 'Oficina', 'Blog', 'Políticas e empresa']:
    if g[k]:
        o += f'\n## {k}\n\n' + '\n'.join(g[k]) + '\n'
        if k == 'Oficina': o += f'- Mais {ofi} páginas em {S}/oficina/<modelo>: desenho explodido e lista de peças de cada ferramenta\n'
open('public/llms.txt', 'w').write(o)
print({k: len(v) for k, v in g.items()}, 'oficina', ofi, len(o) // 1024, 'KB')
