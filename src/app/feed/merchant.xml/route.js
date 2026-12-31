import { produtos } from '../../../lib/produtos';
import { diasEnvio, dataEnvio } from '../../../lib/encomenda';
import { idWordPress } from '../../../lib/merchant-ids';

// Feed do Google Merchant (RSS 2.0). Endereço: /feed/merchant.xml.
// ID = gla_<ID do WordPress> quando o produto já existe no Merchant; senão, o SKU.
// Refeito a cada 12 horas: a data de envio dos produtos sob encomenda conta do dia da leitura.
export const dynamic = 'force-static';
export const revalidate = 43200;
const SITE = process.env.SITE_URL || 'https://www.ggegrampeadores.com.br';
const MARCAS = ['Airfix', 'Pacar', 'PDR', 'Bostitch', 'Denzel', 'MTX', 'Ultra', 'GGE'];
const x = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' }[c]));
const marca = (t) => MARCAS.find((m) => new RegExp(`\\b${m}\\b`, 'i').test(t)) || 'GGE';

export function GET() {
  const lista = Object.values(produtos).filter((p) => p.preco > 0 && p.url && !/^UNGR53/.test(p.sku));
  const contagem = {};
  lista.forEach((p) => { if (p.ean) contagem[p.ean] = (contagem[p.ean] || 0) + 1; });
  const itens = lista.map((p) => {
    const id = idWordPress[p.sku] ? `gla_${idWordPress[p.sku]}` : p.sku;
    const gtin = /^\d{13}$/.test(p.ean || '') && contagem[p.ean] === 1 ? p.ean : '';
    return `<item>
<g:id>${x(id)}</g:id><g:title>${x(p.titulo)}</g:title><g:link>${x(SITE + p.url)}</g:link>
${p.foto ? `<g:image_link>${x(p.foto)}</g:image_link>` : ''}
<g:price>${p.de > p.preco ? p.de.toFixed(2) : p.preco.toFixed(2)} BRL</g:price>${p.de > p.preco ? `<g:sale_price>${p.preco.toFixed(2)} BRL</g:sale_price>` : ''}
${diasEnvio(p.sku) ? `<g:availability>backorder</g:availability><g:availability_date>${dataEnvio(diasEnvio(p.sku)).toISOString().slice(0, 16)}Z</g:availability_date>` : '<g:availability>in_stock</g:availability>'}<g:condition>new</g:condition><g:brand>${x(marca(p.titulo))}</g:brand>
<g:mpn>${x(p.sku)}</g:mpn>${gtin ? `<g:gtin>${gtin}</g:gtin>` : ''}
<g:shipping_weight>${p.peso} kg</g:shipping_weight>
</item>`;
  }).join('\n');
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0"><channel>
<title>GGE Grampeadores</title><link>${SITE}</link><description>Produtos da GGE Grampeadores</description>
${itens}
</channel></rss>`;
  return new Response(xml, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
}
