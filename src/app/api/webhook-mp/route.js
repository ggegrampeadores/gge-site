import crypto from 'node:crypto';
import { atualizarPedido, lerPedido } from '../../../lib/pedidos';
import { enviarEmailPedido } from '../../../lib/email';

// Aviso do Mercado Pago (tema "order"). Confere a assinatura (se MP_WEBHOOK_SECRET estiver configurado)
// e sempre consulta a order direto na API: o conteúdo do aviso não é usado como verdade.
function assinaturaOk(req, dataId) {
  const segredo = process.env.MP_WEBHOOK_SECRET;
  if (!segredo) return true;
  const sig = req.headers.get('x-signature') || '', rid = req.headers.get('x-request-id') || '';
  const partes = Object.fromEntries(sig.split(',').map((p) => p.trim().split('=')));
  if (!partes.ts || !partes.v1) return false;
  const manifesto = `id:${String(dataId).toLowerCase()};request-id:${rid};ts:${partes.ts};`;
  const h = crypto.createHmac('sha256', segredo).update(manifesto).digest('hex');
  return h.length === partes.v1.length && crypto.timingSafeEqual(Buffer.from(h), Buffer.from(partes.v1));
}

// Compra registrada no GA4 pelo servidor (Measurement Protocol), com o mesmo número do pedido.
async function compraNoGA(pedido, order) {
  const sec = process.env.GA4_API_SECRET;
  if (!sec || !pedido) return;
  const itens = (pedido.itens || []).filter((i) => i.external_code !== 'FRETE');
  const frete = (pedido.itens || []).find((i) => i.external_code === 'FRETE');
  await fetch(`https://www.google-analytics.com/mp/collect?measurement_id=G-Y9JF550DZ9&api_secret=${sec}`, {
    method: 'POST',
    body: JSON.stringify({
      client_id: pedido.ga_client_id || `site.${pedido.ref}`,
      events: [{ name: 'purchase', params: {
        transaction_id: pedido.ref, currency: 'BRL', value: Number(order.total_paid_amount || pedido.total),
        shipping: frete ? Number(frete.unit_price) : 0,
        items: itens.map((i) => ({ item_id: i.external_code, item_name: i.title, price: Number(i.unit_price), quantity: i.quantity })),
      } }],
    }),
  }).catch((e) => console.error('[ga4]', e));
}

export async function POST(req) {
  const url = new URL(req.url);
  let body = {};
  try { body = await req.json(); } catch {}
  const tipo = body.type || url.searchParams.get('type') || url.searchParams.get('topic');
  const id = body.data?.id || url.searchParams.get('data.id') || url.searchParams.get('id');
  if (!id || !assinaturaOk(req, id)) { console.log('[aviso-mp] ignorado', tipo, id); return new Response('ok'); }
  const token = process.env.MP_ACCESS_TOKEN;
  if (tipo === 'order' && token) {
    const r = await fetch(`https://api.mercadopago.com/v1/orders/${encodeURIComponent(id)}`, { headers: { Authorization: `Bearer ${token}` } });
    const o = await r.json();
    const pg = o.transactions?.payments?.[0] || {};
    console.log('[order]', JSON.stringify({ id: o.id, status: o.status, detalhe: o.status_detail, pedido: o.external_reference, valor: o.total_paid_amount, metodo: pg.payment_method?.id, parcelas: pg.payment_method?.installments }));
    if (o.external_reference) {
      const antes = await lerPedido(o.external_reference);
      const pago = o.status === 'processed' && (o.status_detail === 'accredited' || pg.status_detail === 'accredited');
      await atualizarPedido(o.external_reference, { status: pago ? 'pago' : o.status, mp_status: o.status, mp_status_detail: o.status_detail,
        pagamento: { metodo: pg.payment_method?.id, tipo: pg.payment_method?.type, parcelas: pg.payment_method?.installments, valor: o.total_paid_amount } });
      if (pago && antes && antes.status !== 'pago') {
        const pagamento = { tipo: pg.payment_method?.type, parcelas: pg.payment_method?.installments, valor: o.total_paid_amount };
        await Promise.all([compraNoGA(antes, o), enviarEmailPedido(antes, pagamento)]);
      }
    }
  } else console.log('[aviso-mp]', tipo, id);
  return new Response('ok');
}
