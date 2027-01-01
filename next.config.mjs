// Páginas de produto e menu: HTML estático em public/p/<slug>.html, servido no endereço /<slug>.
// Enquanto SITE_NO_AR não for "1", tudo sai com noindex (o site não aparece no Google antes da troca do domínio).
import { redirecionamentos } from './redirecionamentos.mjs';
const noAr = process.env.SITE_NO_AR === '1';
// Fotos do WordPress antigo: o Bling (e quem lê o Bling) usa estes endereços. Cópia no Storage do Supabase.
const FOTOS_ANTIGAS = 'https://opceujqpqyvxsatzdarg.supabase.co/storage/v1/object/public/site-novo/wp-content/uploads';
// Sem www vai para www, menos as fotos antigas, que respondem direto (sem redirecionar) nos dois domínios.
const semWww = { source: '/:caminho((?!wp-content/).*)', has: [{ type: 'host', value: 'ggegrampeadores.com.br' }], destination: 'https://www.ggegrampeadores.com.br/:caminho', permanent: true };
export default {
  async rewrites() {
    return {
      beforeFiles: [{ source: '/', destination: '/p/index.html' }],
      afterFiles: [
        { source: '/wp-content/uploads/:path*', destination: `${FOTOS_ANTIGAS}/:path*` },
        { source: '/blog/:slug([a-z0-9-]+)', destination: '/p/blog--:slug.html' },
        { source: '/oficina/:slug([a-z0-9-]+)', destination: '/p/oficina--:slug.html' },
        { source: '/:slug([a-z0-9-]+)', destination: '/p/:slug.html' },
      ],
    };
  },
  async redirects() { return [semWww, { source: '/blog--:slug([a-z0-9-]+)', destination: '/blog/:slug', permanent: true }, ...redirecionamentos]; },
  async headers() {
    const h = [{ source: '/p/:path*', headers: [{ key: 'Cache-Control', value: 'public, max-age=300, s-maxage=3600' }] }];
    // Ambiente de Assistência Técnica (/at): fora do lançamento, sem link no site e fora do Google.
    h.push({ source: '/at', headers: [{ key: 'X-Robots-Tag', value: 'noindex, nofollow' }] }, { source: '/at-:resto([a-z0-9-]+)', headers: [{ key: 'X-Robots-Tag', value: 'noindex, nofollow' }] });
    if (!noAr) h.push({ source: '/:path*', headers: [{ key: 'X-Robots-Tag', value: 'noindex, nofollow' }] });
    return h;
  },
};
