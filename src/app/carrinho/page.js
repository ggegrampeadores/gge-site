'use client';
import { useEffect, useState } from 'react';
import { produtos, brl } from '../../lib/produtos';
import { lerCarrinho, gravarCarrinho } from '../../lib/carrinho';

const gaClientId = () => { const m = document.cookie.match(/_ga=GA\d\.\d\.(\d+\.\d+)/); return m ? m[1] : null; };

export default function Carrinho() {
  const [itens, setItens] = useState([]);
  const [cep, setCep] = useState('');
  const [email, setEmail] = useState('');
  const [cot, setCot] = useState(null);
  const [frete, setFrete] = useState('');
  const [msg, setMsg] = useState('');
  const [ocupado, setOcupado] = useState(false);

  useEffect(() => {
    setItens(lerCarrinho().filter((i) => produtos[i.sku]));
    try { setCep(localStorage.getItem('gge-cep') || ''); } catch {}
    if (new URLSearchParams(location.search).get('status') === 'recusado') setMsg('O pagamento não foi aprovado. Tente outra forma de pagamento.');
  }, []);

  const sub = (pix) => itens.reduce((s, i) => s + (pix ? produtos[i.sku].pix : produtos[i.sku].preco) * i.qtd, 0);
  const esc = cot?.find((q) => q.id === frete);
  const fr = esc ? esc.preco : 0;

  function mudar(sku, qtd) {
    const c = itens.map((i) => (i.sku === sku ? { ...i, qtd: Math.max(0, qtd) } : i)).filter((i) => i.qtd > 0);
    setItens(c); gravarCarrinho(c); setCot(null); setFrete('');
  }
  async function cotar() {
    setMsg(''); setCot(null); setFrete(''); setOcupado(true);
    try { localStorage.setItem('gge-cep', cep); } catch {}
    const r = await fetch('/api/frete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cep, itens }) });
    const d = await r.json(); setOcupado(false);
    if (d.erro) setMsg(d.erro); else { setCot(d.cotacoes); setFrete(d.cotacoes[0]?.id || ''); }
  }
  async function pagar(forma) {
    setMsg(''); setOcupado(true);
    if (window.gtag) window.gtag('event', 'begin_checkout', { currency: 'BRL', value: sub(forma === 'pix') + fr, items: itens.map((i) => ({ item_id: i.sku, item_name: produtos[i.sku].titulo, quantity: i.qtd })) });
    const r = await fetch('/api/checkout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ itens, cep, freteId: frete, email, forma, gaId: gaClientId() }) });
    const d = await r.json(); setOcupado(false);
    if (d.url) location.href = d.url; else setMsg(d.erro || 'Erro ao abrir o pagamento.');
  }

  if (!itens.length) return (<><div className="tipo">Carrinho</div><h1 className="titulo">Seu carrinho está vazio</h1>
    <div className="faixa" style={{ marginTop: 20 }}><a className="btn comprar" href="/pino">Ver pinos</a><a className="btn" href="/grampo">Ver grampos</a><a className="btn" href="/prego">Ver pregos</a></div></>);

  return (
    <div className="texto" style={{ maxWidth: 900 }}>
      <div className="tipo">Carrinho</div><h1 className="titulo">Seu pedido</h1>
      <table style={{ width: '100%' }}><tbody>
        {itens.map((i) => { const p = produtos[i.sku]; return (
          <tr key={i.sku}>
            <td style={{ width: 70 }}>{p.foto ? <img src={p.foto} alt="" style={{ width: 60, height: 60, objectFit: 'contain' }} /> : null}</td>
            <td><a href={p.url}>{p.titulo}</a><br /><small>{brl(p.pix)} no Pix · {brl(p.preco)} no cartão</small></td>
            <td style={{ whiteSpace: 'nowrap' }}><span className="faixa qtd">
              <button className="btn" onClick={() => mudar(i.sku, i.qtd - 1)} aria-label="Menos">−</button>
              <b style={{ display: 'inline-block', minWidth: 32, textAlign: 'center' }}>{i.qtd}</b>
              <button className="btn" onClick={() => mudar(i.sku, i.qtd + 1)} aria-label="Mais">+</button></span></td>
          </tr>); })}
      </tbody></table>

      <h2>Frete</h2>
      <div className="faixa"><input placeholder="Seu CEP" inputMode="numeric" maxLength={9} value={cep} onChange={(e) => setCep(e.target.value)} />
        <button className="btn" onClick={cotar} disabled={ocupado}>Calcular frete</button></div>
      {cot && <ul className="fretes">{cot.map((q) => (
        <li key={q.id}><label><input type="radio" name="frete" checked={frete === q.id} onChange={() => setFrete(q.id)} /> {q.nome} · {q.prazo} dias úteis · <b>{q.preco ? brl(q.preco) : 'grátis'}</b>{q.nota ? ` (${q.nota})` : ''}</label></li>))}</ul>}

      <h2>Pagamento</h2>
      <div className="faixa"><input type="email" placeholder="Seu e-mail" value={email} onChange={(e) => setEmail(e.target.value)} style={{ minWidth: 260 }} /></div>
      <p>Produtos: <b>{brl(sub(true))}</b> no Pix ou <b>{brl(sub(false))}</b> no cartão{esc ? <> · Frete: <b>{fr ? brl(fr) : 'grátis'}</b></> : null}</p>
      <div className="faixa">
        <button className="btn comprar" disabled={ocupado || !esc} onClick={() => pagar('pix')}>Pagar com Pix · {brl(sub(true) + fr)}</button>
        <button className="btn" disabled={ocupado || !esc} onClick={() => pagar('cartao')}>Cartão em até 3× sem juros · {brl(sub(false) + fr)}</button>
      </div>
      <p style={{ fontSize: 14 }}>O pagamento é feito no ambiente do Mercado Pago. Empresas: boleto em até 4× com o <a href="https://wa.me/5511966103175">vendedor</a>.</p>
      <div className="msg">{msg}</div>
    </div>
  );
}
