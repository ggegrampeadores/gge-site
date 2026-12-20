// Páginas de produto e menu: HTML estático em public/p/<slug>.html, servido no endereço /<slug>.
// Enquanto SITE_NO_AR não for "1", tudo sai com noindex (o site não aparece no Google antes da troca do domínio).
import { redirecionamentos } from './redirecionamentos.mjs';
const noAr = process.env.SITE_NO_AR === '1';
export default {
  async rewrites() {
    return {
      beforeFiles: [{ source: '/', destination: '/p/index.html' }],
      afterFiles: [
        { source: '/blog/:slug([a-z0-9-]+)', destination: '/p/blog--:slug.html' },
        { source: '/oficina/:slug([a-z0-9-]+)', destination: '/p/oficina--:slug.html' },
        { source: '/:slug([a-z0-9-]+)', destination: '/p/:slug.html' },
      ],
    };
  },
  async redirects() { return redirecionamentos; },
  async headers() {
    const h = [{ source: '/p/:path*', headers: [{ key: 'Cache-Control', value: 'public, max-age=300, s-maxage=3600' }] }];
    if (!noAr) h.push({ source: '/:path*', headers: [{ key: 'X-Robots-Tag', value: 'noindex, nofollow' }] });
    return h;
  },
};
