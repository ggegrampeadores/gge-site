import { produtos } from '../../../lib/produtos';
import { cotarFrete } from '../../../lib/frete';
import { gravarPedido } from '../../../lib/pedidos';
import { acharCupom } from '../../../lib/cupom';
import { diasDoPedido } from '../../../lib/encomenda';
import { comDesconto } from '../../../lib/desconto';
import { validarCliente, conferirCidade } from '../../../lib/cliente';

// Cria a order do Checkout Pro (Mercado Pago, Orders API) e devolve o endereço de pagamento.
// Preço e frete são recalculados aqui no servidor: o navegador não decide valor.
// forma = 'pix' (preço Pix, só Pix) ou 'cartao' (preço normal, cartão em até 12x; juros das parcelas por conta do cliente, decisão do Neco em 31/12/2026).
const dinheiro = (v) => (Math.round(v * 100) / 100).toFixed(2);

// O carrinho pergunta se o pagamento está ligado. Sem a chave, o pedido vai para o WhatsApp do vendedor.
export const dynamic = 'force-dynamic';
export function GET() {
  return Response.json({ ativo: Boolean(process.env.MP_ACCESS_TOKEN) }, { headers: { 'Cache-Control': 'no-store' } });
}

export async function POST(req) {
  const token = process.env.MP_ACCESS_TOKEN;
  if (!token) return Response.json({ erro: 'Mercado Pago ainda não conectado.' }, { status: 503 });
  const { itens = [], cep, freteId, email, forma = 'cartao', gaId, cliente: dados, cupom: codigo } = await req.json();
  const pix = forma === 'pix';
  const validos = itens.filter((i) => produtos[i.sku]).map((i) => ({ sku: i.sku, qtd: Math.min(999, Math.max(1, i.qtd | 0)) }));
  if (!validos.length) return Response.json({ erro: 'Carrinho vazio' }, { status: 400 });
  if (!/^\S+@\S+\.\S+$/.test(String(email || ''))) return Response.json({ erro: 'Informe um e-mail válido.' }, { status: 400 });
  if (!cep || !freteId) return Response.json({ erro: 'Calcule o frete antes de pagar.' }, { status: 400 });
  const { erro: erroCliente, cliente: digitado } = validarCliente({ ...dados, cep });
  if (erroCliente) return Response.json({ erro: erroCliente }, { status: 400 });
  // Cidade e estado vêm do CEP, que é o que define o frete.
  const { erro: erroCidade, cliente } = await conferirCidade(digitado);
  if (erroCidade) return Response.json({ erro: erroCidade }, { status: 400 });
  const cupom = acharCupom(codigo);
  if (codigo && !cupom) return Response.json({ erro: 'Cupom inválido ou encerrado. Tire o cupom e tente de novo.' }, { status: 400 });
  const cot = await cotarFrete(cep, validos);
  const frete = cot.cotacoes?.find((q) => q.id === String(freteId));
  if (!frete) return Response.json({ erro: 'Frete não encontrado, cote de novo.' }, { status: 400 });

  const items = validos.map((i) => {
    const p = produtos[i.sku];
    return { external_code: p.sku, title: p.titulo.slice(0, 250), quantity: i.qtd, unit_price: dinheiro(comDesconto(pix ? p.pix : p.preco, cupom?.pct)) };
  });
  if (frete.preco > 0) items.push({ external_code: 'FRETE', title: `Frete ${frete.nome}`.slice(0, 250), quantity: 1, unit_price: dinheiro(frete.preco) });
  const total = items.reduce((s, i) => s + Number(i.unit_price) * i.quantity, 0);
  const ref = `GGE-${Date.now()}`;
  const origem = process.env.SITE_URL || new URL(req.url).origin;
  const body = {
    type: 'online',
    processing_mode: 'manual',
    total_amount: dinheiro(total),
    external_reference: ref,
    description: `Pedido ${ref} · GGE Grampeadores`,
    payer: { email },
    config: {
      online: {
        success_url: `${origem}/obrigado?pedido=${ref}`,
        pending_url: `${origem}/obrigado?pedido=${ref}&status=pendente`,
        failure_url: `${origem}/carrinho?status=recusado`,
      },
      payment_method: pix
        ? { not_allowed_types: ['credit_card', 'debit_card', 'ticket'] }
        : { max_installments: 12, not_allowed_types: ['bank_transfer', 'ticket'] },
    },
    items,
  };
  const r = await fetch('https://api.mercadopago.com/v1/orders', {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json', 'X-Idempotency-Key': ref },
    body: JSON.stringify(body),
  });
  const d = await r.json().catch(() => ({}));
  if (!r.ok || !d.checkout_url) {
    console.error('[checkout] mercado pago', r.status, JSON.stringify(d));
    return Response.json({ erro: 'Não foi possível abrir o pagamento. Tente de novo ou fale com o vendedor.', detalhe: process.env.SITE_NO_AR === '1' ? undefined : d }, { status: 502 });
  }
  const gravado = await gravarPedido({ ref, mp_order_id: d.id, status: 'aguardando', forma, email, cep: String(cep).replace(/\D/g, ''),
    itens: items, frete: { id: frete.id, nome: frete.nome, preco: frete.preco, prazo: frete.prazo, envio_dias: diasDoPedido(validos.map((i) => i.sku)) }, total: Number(dinheiro(total)), ga_client_id: gaId || null, cliente, cupom: cupom ? `${cupom.codigo} (${cupom.pct}%)` : null });
  // Sem o pedido gravado a GGE não saberia quem comprou: não abre o pagamento.
  if (!gravado) return Response.json({ erro: 'Não foi possível registrar o pedido. Tente de novo ou fale com o vendedor.' }, { status: 503 });
  return Response.json({ url: d.checkout_url, pedido: ref });
}
