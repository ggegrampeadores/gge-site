import { TOPO, RODAPE } from '../lib/casca';
// Layout só das páginas React (carrinho e obrigado). As páginas de produto são HTML estático com a mesma casca.
export const metadata = { title: 'GGE Grampeadores', robots: { index: false, follow: false } };
export default function RootLayout({ children }) {
  return (
    <html lang="pt-BR">
      <head>
        <link rel="icon" href="/kit/logo-gge.png" />
        <link rel="stylesheet" href="/css/gge-shadcn.css?v=5" />
        <script dangerouslySetInnerHTML={{ __html: "window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)};var _c=null;try{_c=localStorage.getItem('gge-consent')}catch(e){};var g=_c==='sim'?'granted':'denied';gtag('consent','default',{ad_storage:g,analytics_storage:g,ad_user_data:g,ad_personalization:g});gtag('js',new Date());gtag('config','G-Y9JF550DZ9');gtag('config','AW-991545029');" }} />
        <script async src="https://www.googletagmanager.com/gtag/js?id=G-Y9JF550DZ9" />
      </head>
      <body className="sem-acrescimos">
        <div dangerouslySetInnerHTML={{ __html: TOPO }} />
        <main id="main">{children}</main>
        <div dangerouslySetInnerHTML={{ __html: RODAPE }} />
        <script src="/site.js?v=3" defer />
      </body>
    </html>
  );
}
