'use client';
import { useEffect, useState } from 'react';
import { produtos, brl } from '../../lib/produtos';
import { mascaraDoc, mascaraFone, validarCliente } from '../../lib/cliente';
import { lerCarrinho, gravarCarrinho } from '../../lib/carrinho';

const gaClientId = () => { const m = document.cookie.match(/_ga=GA\d\.\d\.(\d+\.\d+)/); return m ? m[1] : null; };

export default function Carrinho() {
  const [itens, setItens] = useState([]);
  const [cep, setCep] = useState('');
  const [email, setEmail] = useState('');
  const [cli, setCli] = useState({ nome: '', documento: '', ie: '', telefone: '', rua: '', numero: '', complemento: '', bairro: '', cidade: '', uf: '' });
  const [cidadeLivre, setCidadeLivre] = useState(false);
  const campo = (k, m) => (e) => setCli((c) => ({ ...c, [k]: m ? m(e.target.value) : e.target.value }));
  const [cot, setCot] = useState(null);
  const [frete, setFrete] = useState('');
  const [msg, setMsg] = useState('');
  const [ocupado, setOcupado] = useState(false);
  const [pagOnline, setPagOnline] = useState(null); // null enquanto consulta

  useEffect(() => {
    fetch('/api/checkout').then((r) => r.json()).then((d) => setPagOnline(d.ativo === true)).catch(() => setPagOnline(false));
    setItens(lerCarrinho().filter((i) => produtos[i.sku]));
    try { setCep(localStorage.getItem('gge-cep') || ''); } catch {}
    try {
      const g = JSON.parse(sessionStorage.getItem('gge-comprador') || 'null');
      if (g) { setEmail(g.email || ''); setCli((c) => ({ ...c, ...g.cli })); }
    } catch {}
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
    if (d.erro) setMsg(d.erro); else { setCot(d.cotacoes); setFrete(d.cotacoes[0]?.id || ''); buscarEndereco(); }
  }
  async function buscarEndereco() {
    const j = await fetch(`https://viacep.com.br/ws/${cep.replace(/\D/g, '')}/json/`).then((r) => r.json()).catch(() => null);
    const achou = j && !j.erro && j.localidade;
    setCidadeLivre(!achou);
    if (achou) setCli((c) => ({ ...c, rua: j.logradouro || c.rua, bairro: j.bairro || c.bairro, cidade: j.localidade, uf: j.uf }));
  }
  async function pagar(forma) {
    setMsg('');
    if (!/^\S+@\S+\.\S+$/.test(email)) { setMsg('Informe um e-mail válido.'); return; }
    const { erro } = validarCliente({ ...cli, cep });
    if (erro) { setMsg(erro); return; }
    try { sessionStorage.setItem('gge-comprador', JSON.stringify({ email, cli })); } catch {}
    setOcupado(true);
    if (window.gtag) window.gtag('event', 'begin_checkout', { currency: 'BRL', value: sub(forma === 'pix') + fr, items: itens.map((i) => ({ item_id: i.sku, item_name: produtos[i.sku].titulo, quantity: i.qtd })) });
    const r = await fetch('/api/checkout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ itens, cep, freteId: frete, email, forma, gaId: gaClientId(), cliente: cli }) });
    const d = await r.json(); setOcupado(false);
    if (d.url) location.href = d.url; else setMsg(d.erro || 'Erro ao abrir o pagamento.');
  }

  // Pedido pelo WhatsApp: só produtos, frete e total. Dados pessoais ficam para a conversa.
  const pedidoZap = () => 'https://wa.me/5511966103175?text=' + encodeURIComponent([
    'Olá! Quero fechar este pedido do site:',
    ...itens.map((i) => `- ${i.qtd} x ${produtos[i.sku].titulo} (${i.sku})`),
    `Produtos: ${brl(sub(true))} no Pix ou ${brl(sub(false))} no cartão`,
    ...(esc ? [`Frete: ${esc.nome}, ${fr ? brl(fr) : 'por conta da GGE'}`] : []),
  ].join('\n'));

  if (!itens.length) return (<><div className="tipo">Carrinho</div><h1 className="titulo">Seu carrinho está vazio</h1>
    <div className="faixa iguais" style={{ marginTop: 20 }}><a className="btn comprar" href="/pino">Ver pinos</a><a className="btn" href="/grampo">Ver grampos</a><a className="btn" href="/prego">Ver pregos</a></div></>);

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
      <div className="faixa"><input placeholder="Seu CEP" inputMode="numeric" maxLength={9} value={cep} onChange={(e) => { setCep(e.target.value); setCot(null); setFrete(''); }} />
        <button className="btn" onClick={cotar} disabled={ocupado}>Calcular frete</button></div>
      {cot && <ul className="fretes">{cot.map((q) => (
        <li key={q.id}><label><input type="radio" name="frete" checked={frete === q.id} onChange={() => setFrete(q.id)} /> {q.nome} · {q.prazo} dias úteis · <b>{q.preco ? brl(q.preco) : 'grátis'}</b>{q.nota ? ` (${q.nota})` : ''}</label></li>))}</ul>}

      {pagOnline && esc && <>
        <h2>Entrega e nota fiscal</h2>
        <div className="comprador">
          <label className="g4">Nome completo ou razão social<input type="text" autoComplete="name" maxLength={120} value={cli.nome} onChange={campo('nome')} /></label>
          <label className="g2">CPF ou CNPJ<input type="text" inputMode="numeric" value={cli.documento} onChange={campo('documento', mascaraDoc)} /></label>
          {cli.documento.replace(/\D/g, '').length > 11 && <label className="g6">Inscrição estadual (se a empresa tiver)<input type="text" maxLength={20} value={cli.ie} onChange={campo('ie')} /></label>}
          <label className="g3">E-mail<input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></label>
          <label className="g3">Telefone com DDD<input type="tel" autoComplete="tel-national" value={cli.telefone} onChange={campo('telefone', mascaraFone)} /></label>
          <label className="g4">Rua ou avenida<input type="text" autoComplete="address-line1" maxLength={120} value={cli.rua} onChange={campo('rua')} /></label>
          <label className="g1">Número<input type="text" maxLength={10} value={cli.numero} onChange={campo('numero')} /></label>
          <label className="g1">Complemento<input type="text" maxLength={60} value={cli.complemento} onChange={campo('complemento')} /></label>
          <label className="g3">Bairro<input type="text" maxLength={80} value={cli.bairro} onChange={campo('bairro')} /></label>
          <label className="g2">Cidade<input type="text" maxLength={80} readOnly={!cidadeLivre} value={cli.cidade} onChange={campo('cidade')} /></label>
          <label className="g1">Estado<input type="text" maxLength={2} readOnly={!cidadeLivre} value={cli.uf} onChange={campo('uf', (v) => v.toUpperCase())} /></label>
        </div>
      </>}

      <h2>{pagOnline === false ? 'Fechar o pedido' : 'Pagamento'}</h2>
      <p>Produtos: <b>{brl(sub(true))}</b> no Pix ou <b>{brl(sub(false))}</b> no cartão{esc ? <> · Frete: <b>{fr ? brl(fr) : 'grátis'}</b></> : null}</p>
      {pagOnline === false && <>
        <div className="faixa"><a className="btn comprar" href={pedidoZap()} target="_blank" rel="noopener">Fechar o pedido no WhatsApp</a></div>
        <p style={{ fontSize: 14 }}>O vendedor confirma o frete e combina o pagamento com você.</p>
      </>}
      {pagOnline && <><div className="faixa">
        <button className="btn comprar" disabled={ocupado || !esc} onClick={() => pagar('pix')}>Pagar com Pix · {brl(sub(true) + fr)}</button>
        <button className="btn" disabled={ocupado || !esc} onClick={() => pagar('cartao')}>Cartão em até 3× sem juros · {brl(sub(false) + fr)}</button>
      </div>
      <p style={{ fontSize: 14 }}>O pagamento é feito no ambiente do Mercado Pago. Empresas: boleto em até 4× com o <a href="https://wa.me/5511966103175">vendedor</a>.</p></>}
      <div className="msg" role="alert" style={{ color: "#b91c1c", fontWeight: 600, fontSize: 15 }}>{msg}</div>
    </div>
  );
}
