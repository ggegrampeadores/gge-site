import { dataEnvio, dataBR } from './encomenda';
import { docFormatado, foneFormatado } from './cliente';
// E-mail de confirmação do pedido, enviado quando o Mercado Pago confirma o pagamento.
// Remetente: comercial@ggegrampeadores.com.br (decisão do Neco, 09/12/2026). Cópia para a GGE.
// Envio pelo Resend (resend.com): precisa de RESEND_API_KEY na Vercel e do domínio
// ggegrampeadores.com.br verificado no Resend (registros DNS que o próprio Resend mostra).
// Sem a chave, só registra no log da Vercel e segue.
const REMETENTE = 'GGE Grampeadores <comercial@ggegrampeadores.com.br>';
const COPIA = 'comercial@ggegrampeadores.com.br';
const brl = (v) => 'R$ ' + Number(v).toFixed(2).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.');
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

export function montarEmailPedido(pedido, pagamento = {}) {
  const itens = (pedido.itens || []).filter((i) => i.external_code !== 'FRETE');
  const frete = pedido.frete || {};
  const linhas = itens.map((i) => `<tr><td style="padding:6px 8px;border-bottom:1px solid #eee">${esc(i.title)}</td>`
    + `<td style="padding:6px 8px;border-bottom:1px solid #eee;text-align:center">${i.quantity}</td>`
    + `<td style="padding:6px 8px;border-bottom:1px solid #eee;text-align:right">${brl(Number(i.unit_price) * i.quantity)}</td></tr>`).join('');
  const forma = pagamento.tipo === 'bank_transfer' || pedido.forma === 'pix' ? 'Pix'
    : `Cartão${pagamento.parcelas > 1 ? ` em ${pagamento.parcelas}x` : ''}`;
  const c = pedido.cliente;
  const entrega = c ? `<p style="font-size:14px"><b>Entrega e nota fiscal</b><br>${esc(c.nome)} · ${c.documento.length === 14 ? 'CNPJ' : 'CPF'} ${esc(docFormatado(c.documento))}${c.ie ? ` · IE ${esc(c.ie)}` : ''}<br>`
    + `${esc(c.rua)}, ${esc(c.numero)}${c.complemento ? ` · ${esc(c.complemento)}` : ''} · ${esc(c.bairro)}<br>${esc(c.cidade)} · ${esc(c.uf)} · CEP ${esc(c.cep.replace(/(\d{5})(\d{3})/, '$1-$2'))}<br>Telefone ${esc(foneFormatado(c.telefone))}</p>` : '';
  const html = `<div style="font-family:Arial,Helvetica,sans-serif;color:#222;max-width:600px">
<div style="background:#f3f3f3;padding:16px 20px;border-bottom:3px solid #FFE600"><b style="font-size:18px">GGE Grampeadores</b></div>
<div style="padding:20px">
<p>Recebemos o pagamento do seu pedido <b>${esc(pedido.ref)}</b>.</p>
<p>${frete.envio_dias ? `Seu pedido tem produto sob encomenda. Enviamos até ${dataBR(dataEnvio(frete.envio_dias))}: ${esc(frete.envio_dias)} dias contados de hoje, data da confirmação do pagamento. A isso se soma o prazo da transportadora.` : 'Agora separamos e despachamos o seu pedido.'}</p>
<table style="width:100%;border-collapse:collapse;font-size:14px;margin:16px 0">
<tr style="background:#f3f3f3"><th style="padding:6px 8px;text-align:left">Produto</th><th style="padding:6px 8px">Qtd.</th><th style="padding:6px 8px;text-align:right">Valor</th></tr>
${linhas}
<tr><td style="padding:6px 8px" colspan="2">Frete ${esc(frete.nome || '')}${frete.prazo ? ` · ${esc(frete.prazo)} dias úteis` : ''}</td><td style="padding:6px 8px;text-align:right">${frete.preco ? brl(frete.preco) : 'por conta da GGE'}</td></tr>
<tr><td style="padding:6px 8px" colspan="2"><b>Total pago</b> · ${esc(forma)}</td><td style="padding:6px 8px;text-align:right"><b>${brl(pagamento.valor || pedido.total)}</b></td></tr>
</table>
${entrega}
<p>Dúvidas sobre o pedido: responda este e-mail ou chame no WhatsApp (11) 96610-3175.<br>Telefone (21) 3977-5277 · seg a qui 8h–12h e 13h–17h · sex 8h–12h e 13h–16h.</p>
<p style="font-size:12px;color:#777">GGE Grampeadores e Grampos Especiais Ltda · CNPJ 72.373.046/0001-67 · Rua da Regeneração, 331 · Bonsucesso · Rio de Janeiro · RJ</p>
</div></div>`;
  return { assunto: `Pedido ${pedido.ref} confirmado · GGE Grampeadores`, html };
}

export async function enviarEmailPedido(pedido, pagamento) {
  if (!pedido?.email) return;
  const { assunto, html } = montarEmailPedido(pedido, pagamento);
  const chave = process.env.RESEND_API_KEY;
  if (!chave) { console.log('[email] sem RESEND_API_KEY; não enviado', pedido.ref); return; }
  const r = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { Authorization: `Bearer ${chave}`, 'Content-Type': 'application/json', 'Idempotency-Key': `pedido-${pedido.ref}` },
    body: JSON.stringify({ from: REMETENTE, to: [pedido.email], bcc: [COPIA], reply_to: COPIA, subject: assunto, html }),
  }).catch((e) => ({ ok: false, status: 0, text: async () => String(e) }));
  if (!r.ok) console.error('[email]', r.status, await r.text());
}
