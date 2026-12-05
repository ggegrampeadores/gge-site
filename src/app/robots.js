export default function robots() {
  if (process.env.SITE_NO_AR !== '1') return { rules: [{ userAgent: '*', disallow: '/' }] };
  return { rules: [{ userAgent: '*', allow: '/', disallow: ['/api/', '/carrinho', '/obrigado'] }], sitemap: 'https://www.ggegrampeadores.com.br/sitemap.xml' };
}
