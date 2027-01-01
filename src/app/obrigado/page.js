'use client';
import { useEffect, useState } from 'react';
import { gravarCarrinho } from '../../lib/carrinho';

// Conversão de compra do Google Ads: só com o pagamento confirmado, uma vez por pedido.
// Mesma ação de compra que o site antigo usava na conta 810-173-6957.
const CONVERSAO = 'AW-991545029/_sEICNTvqaEaEMWN59gD';
async function conversaoQuandoPago(ref) {
  if (!CONVERSAO || !ref) return;
  try { if (localStorage.getItem('gge-conv-' + ref)) return; } catch {}
  for (let i = 0; i < 6; i++) {
    const r = await fetch('/api/pedido?ref=' + encodeURIComponent(ref)).then((x) => x.json()).catch(() => ({}));
    if (r.status === 'pago') {
      window.gtag?.('event', 'purchase', { transaction_id: ref, value: r.total, currency: 'BRL' });
      window.gtag?.('event', 'conversion', { send_to: CONVERSAO, value: r.total, currency: 'BRL', transaction_id: ref });
      try { localStorage.setItem('gge-conv-' + ref, '1'); } catch {}
      return;
    }
    await new Promise((ok) => setTimeout(ok, 4000));
  }
}

export default function Obrigado() {
  const [q, setQ] = useState({});
  useEffect(() => {
    const s = new URLSearchParams(location.search);
    const pedido = s.get('pedido');
    setQ({ pedido, pendente: s.get('status') === 'pendente' });
    gravarCarrinho([]);
    conversaoQuandoPago(pedido);
  }, []);
  return (<div className="texto">
    <div className="tipo">Pedido {q.pedido || ''}</div>
    <h1 className="titulo">{q.pendente ? 'Pedido recebido, aguardando o pagamento' : 'Obrigado! Pedido recebido.'}</h1>
    <p>{q.pendente ? 'Assim que o Mercado Pago confirmar o pagamento, separamos o seu pedido.' : 'A confirmação do pedido chega no seu e-mail.'}</p>
    <p>Dúvidas sobre o pedido: WhatsApp <a href="https://wa.me/5521993768419">(21) 99376-8419</a> ou <a href="https://wa.me/5511966103175">(11) 96610-3175</a>, com o número do pedido.</p>
    <div className="faixa"><a className="btn" href="/">Voltar para o site</a></div></div>);
}
