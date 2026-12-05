'use client';
import { useEffect, useState } from 'react';
import { gravarCarrinho } from '../../lib/carrinho';
export default function Obrigado() {
  const [q, setQ] = useState({});
  useEffect(() => { const s = new URLSearchParams(location.search); setQ({ pedido: s.get('pedido'), pendente: s.get('status') === 'pendente' }); gravarCarrinho([]); }, []);
  return (<div className="texto">
    <div className="tipo">Pedido {q.pedido || ''}</div>
    <h1 className="titulo">{q.pendente ? 'Pedido recebido, aguardando o pagamento' : 'Obrigado! Pedido recebido.'}</h1>
    <p>{q.pendente ? 'Assim que o Mercado Pago confirmar o pagamento, separamos o seu pedido.' : 'O comprovante do pagamento chega no seu e-mail pelo Mercado Pago.'}</p>
    <p>Dúvidas sobre o pedido: WhatsApp <a href="https://wa.me/5521993768419">(21) 99376-8419</a> ou <a href="https://wa.me/5511966103175">(11) 96610-3175</a>, com o número do pedido.</p>
    <div className="faixa"><a className="btn" href="/">Voltar para o site</a></div></div>);
}
