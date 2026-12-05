# Site GGE Grampeadores

Site novo da GGE (Next.js na Vercel). Páginas de produto e menus são HTML estático em `public/p/<endereço>.html`, servidas em `/<endereço>`.

- `public/css/gge-shadcn.css`: visual do site (padrão shadcn, Days One, amarelo GGE).
- `src/app`: carrinho, página de obrigado e APIs (checkout Mercado Pago, frete Melhor Envio, webhook).
- `redirecionamentos.mjs`: endereços do site antigo apontando para os novos.
- `ferramentas/seo.py`: gera títulos, descrições, resumo, perguntas frequentes e dados estruturados a partir das páginas.

Senhas e chaves ficam só nas variáveis de ambiente da Vercel, nunca neste repositório.
