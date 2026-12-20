import { produtos } from './produtos';
import { aplicarRegras } from './regras-frete';
const ME_BASE = process.env.MELHOR_ENVIO_SANDBOX === '1' ? 'https://sandbox.melhorenvio.com.br' : 'https://www.melhorenvio.com.br';

export function subtotalDe(itens, pix = false) {
  return itens.reduce((s, i) => { const p = produtos[i.sku]; return p ? s + (pix ? p.pix : p.preco) * Math.max(1, i.qtd | 0) : s; }, 0);
}
// Cotação no Melhor Envio com peso e medidas de cada produto (lib/produtos.js), e as regras da GGE por cima.
export async function cotarFrete(cep, itens) {
  const token = process.env.MELHOR_ENVIO_TOKEN;
  if (!token) return { erro: 'Cotação de frete ainda não conectada (falta a chave do Melhor Envio).' };
  const products = itens.filter((i) => produtos[i.sku]).map((i) => {
    const p = produtos[i.sku];
    return { id: p.sku, width: p.cm[1], height: p.cm[2], length: p.cm[0], weight: p.peso, insurance_value: p.preco, quantity: Math.max(1, i.qtd | 0) };
  });
  if (!products.length) return { erro: 'Carrinho vazio.' };
  const r = await fetch(`${ME_BASE}/api/v2/me/shipment/calculate`, {
    method: 'POST',
    headers: { Accept: 'application/json', 'Content-Type': 'application/json', Authorization: `Bearer ${token}`, 'User-Agent': 'Site GGE (comercial@ggegrampeadores.com.br)' },
    body: JSON.stringify({ from: { postal_code: process.env.ORIGEM_CEP || '21040170' }, to: { postal_code: String(cep).replace(/\D/g, '') }, products }),
  });
  if (!r.ok) return { erro: `Melhor Envio respondeu ${r.status}` };
  const lista = await r.json();
  const cotacoes = (Array.isArray(lista) ? lista : []).filter((q) => !q.error && q.price)
    .map((q) => ({ id: String(q.id), nome: `${q.company?.name || ''} ${q.name}`.trim(), preco: Number(q.custom_price || q.price), prazo: q.custom_delivery_time || q.delivery_time }))
    .sort((a, b) => a.preco - b.preco);
  if (!cotacoes.length) return { erro: 'Nenhuma transportadora atende esse CEP com esses produtos. Fale com o vendedor.' };
  return { cotacoes: await aplicarRegras(cotacoes, cep, subtotalDe(itens)) };
}
