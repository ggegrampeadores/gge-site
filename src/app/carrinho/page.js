'use client';
import { useEffect, useRef, useState } from 'react';
import { produtos, brl } from '../../lib/produtos';
import { mascaraDoc, mascaraFone, validarCliente } from '../../lib/cliente';
import { comDesconto } from '../../lib/desconto';
import { diasEnvio, diasDoPedido, dataEnvio, dataBR } from '../../lib/encomenda';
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
  const [cotando, setCotando] = useState(false);
  const vez = useRef(0); // descarta resposta de frete antiga se o CEP ou a quantidade mudou
  const campoCep = useRef(null);

  const [temCupom, setTemCupom] = useState(false);
  const [codigo, setCodigo] = useState('');
  const [cupom, setCupom] = useState(null);
  const [msgCupom, setMsgCupom] = useState('');

  useEffect(() => {
    fetch('/api/cupom').then((r) => r.json()).then((d) => setTemCupom(d.ativo === true)).catch(() => {});
    fetch('/api/checkout').then((r) => r.json()).then((d) => setPagOnline(d.ativo === true)).catch(() => setPagOnline(false));
    setItens(lerCarrinho().filter((i) => produtos[i.sku]));
    try { setCep(localStorage.getItem('gge-cep') || ''); } catch {}
    try {
      const g = JSON.parse(sessionStorage.getItem('gge-comprador') || 'null');
      if (g) { setEmail(g.email || ''); setCli((c) => ({ ...c, ...g.cli })); }
    } catch {}
    if (new URLSearchParams(location.search).get('status') === 'recusado') setMsg('O pagamento não foi aprovado. Tente outra forma de pagamento.');
  }, []);

  const sub = (pix) => itens.reduce((s, i) => s + comDesconto(pix ? produtos[i.sku].pix : produtos[i.sku].preco, cupom?.pct) * i.qtd, 0);
  const esc = cot?.find((q) => q.id === frete);
  const fr = esc ? esc.preco : 0;
  const diasPed = diasDoPedido(itens.map((i) => i.sku));

  function mudar(sku, qtd) {
    const c = itens.map((i) => (i.sku === sku ? { ...i, qtd: Math.max(0, qtd) } : i)).filter((i) => i.qtd > 0);
    setItens(c); gravarCarrinho(c); setCot(null); setFrete('');
  }
  async function cotar() {
    const n = ++vez.current;
    setMsg(''); setCot(null); setFrete(''); setCotando(true);
    try { localStorage.setItem('gge-cep', cep); } catch {}
    const d = await fetch('/api/frete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cep, itens }) })
      .then((r) => r.json()).catch(() => ({ erro: 'Não foi possível calcular o frete. Tente de novo.' }));
    if (n !== vez.current) return;
    setCotando(false);
    if (d.erro || !d.cotacoes?.length) { setMsg(d.erro || 'Nenhuma entrega encontrada para este CEP. Fale com o vendedor.'); return; }
    setCot(d.cotacoes); buscarEndereco();
    let quer = null; try { quer = localStorage.getItem('gge-frete'); } catch {}
    setFrete(d.cotacoes.some((q) => q.id === quer) ? quer : d.cotacoes[0].id);
  }
  // Com o CEP completo o frete sai sozinho, inclusive com o CEP guardado de outra visita.
  useEffect(() => {
    vez.current++; setCotando(false);
    if (!itens.length || cep.replace(/\D/g, '').length !== 8) return;
    const t = setTimeout(cotar, 400);
    return () => clearTimeout(t);
  }, [cep, itens]);
  async function aplicarCupom() {
    setMsgCupom('');
    const r = await fetch('/api/cupom', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ codigo }) });
    const d = await r.json().catch(() => ({ erro: 'Não foi possível conferir o cupom.' }));
    if (d.erro) { setCupom(null); setMsgCupom(d.erro); } else { setCupom(d); setCodigo(d.codigo); }
  }
  async function buscarEndereco() {
    const j = await fetch(`https://viacep.com.br/ws/${cep.replace(/\D/g, '')}/json/`).then((r) => r.json()).catch(() => null);
    const achou = j && !j.erro && j.localidade;
    setCidadeLivre(!achou);
    if (achou) setCli((c) => ({ ...c, rua: j.logradouro || c.rua, bairro: j.bairro || c.bairro, cidade: j.localidade, uf: j.uf }));
  }
  async function pagar(forma) {
    setMsg('');
    if (!esc) { setMsg(cotando ? 'Aguarde, o frete está sendo calculado.' : 'Informe o CEP e calcule o frete antes de pagar.'); campoCep.current?.focus(); return; }
    if (!/^\S+@\S+\.\S+$/.test(email)) { setMsg('Informe um e-mail válido.'); return; }
    const { erro } = validarCliente({ ...cli, cep });
    if (erro) { setMsg(erro); return; }
    try { sessionStorage.setItem('gge-comprador', JSON.stringify({ email, cli })); } catch {}
    setOcupado(true);
    if (window.gtag) window.gtag('event', 'begin_checkout', { currency: 'BRL', value: sub(forma === 'pix') + fr, items: itens.map((i) => ({ item_id: i.sku, item_name: produtos[i.sku].titulo, quantity: i.qtd })) });
    const d = await fetch('/api/checkout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ itens, cep, freteId: frete, email, forma, gaId: gaClientId(), cliente: cli, cupom: cupom?.codigo }) })
      .then((r) => r.json()).catch(() => ({}));
    setOcupado(false);
    if (d.url) location.href = d.url; else setMsg(d.erro || 'Erro ao abrir o pagamento.');
  }

  // Pedido pelo WhatsApp: só produtos, frete e total. Dados pessoais ficam para a conversa.
  const pedidoZap = () => 'https://wa.me/5511966103175?text=' + encodeURIComponent([
    'Olá! Quero fechar este pedido do site:',
    ...itens.map((i) => `- ${i.qtd} x ${produtos[i.sku].titulo} (${i.sku})`),
    `Produtos: ${brl(sub(true))} no Pix ou ${brl(sub(false))} no cartão`,
    ...(cupom ? [`Cupom: ${cupom.codigo} (${cupom.pct}%)`] : []),
    ...(esc ? [`Frete: ${esc.nome}, ${fr ? brl(fr) : 'por conta da GGE'}`] : []),
    ...(diasPed ? [`Tem produto sob encomenda: envio em até ${diasPed} dias depois do pagamento`] : []),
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
            <td><a href={p.url}>{p.titulo}</a><br /><small>{brl(p.pix)} no Pix · {brl(p.preco)} no cartão</small>{diasEnvio(i.sku) ? <><br /><small><b>Sob encomenda:</b> enviamos em até {diasEnvio(i.sku)} dias depois do pagamento</small></> : null}</td>
            <td style={{ whiteSpace: 'nowrap' }}><span className="faixa qtd">
              <button className="btn" onClick={() => mudar(i.sku, i.qtd - 1)} aria-label="Menos">−</button>
              <b style={{ display: 'inline-block', minWidth: 32, textAlign: 'center' }}>{i.qtd}</b>
              <button className="btn" onClick={() => mudar(i.sku, i.qtd + 1)} aria-label="Mais">+</button></span></td>
          </tr>); })}
      </tbody></table>

      {diasPed > 0 && <div className="encomenda"><b>Pedido com produto sob encomenda.</b> Tudo sai junto, em até {diasPed} dias depois do pagamento confirmado (pagando hoje, até {dataBR(dataEnvio(diasPed))}). A isso se soma o prazo da transportadora.</div>}

      <h2>Frete</h2>
      <div className="faixa"><input ref={campoCep} placeholder="Seu CEP" aria-label="CEP" inputMode="numeric" maxLength={9} value={cep} onChange={(e) => { setCep(e.target.value); setCot(null); setFrete(''); }} />
        <button className="btn" onClick={cotar} disabled={cotando}>{cotando ? 'Calculando...' : 'Calcular frete'}</button></div>
      {cot && <ul className="fretes">{cot.map((q) => (
        <li key={q.id}><label><input type="radio" name="frete" checked={frete === q.id} onChange={() => { setFrete(q.id); try { localStorage.setItem('gge-frete', q.id); } catch {} }} /> {q.nome} · {q.prazo} dias úteis · <b>{q.preco ? brl(q.preco) : 'grátis'}</b>{q.nota ? ` (${q.nota})` : ''}</label></li>))}</ul>}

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
      {temCupom && <div className="faixa" style={{ marginBottom: 10 }}>
        <input placeholder="Cupom de desconto" aria-label="Cupom de desconto" maxLength={30} value={codigo} onChange={(e) => { setCodigo(e.target.value.toUpperCase()); setCupom(null); setMsgCupom(''); }} />
        {cupom ? <button className="btn" onClick={() => { setCupom(null); setCodigo(''); }}>Tirar cupom</button> : <button className="btn" onClick={aplicarCupom} disabled={!codigo.trim()}>Aplicar cupom</button>}
        <span role="status" style={{ fontSize: 14, fontWeight: 600, color: cupom ? '#166534' : '#b91c1c' }}>{cupom ? `${cupom.pct}% de desconto nos produtos` : msgCupom}</span></div>}
      <p>Produtos: <b>{brl(sub(true))}</b> no Pix ou <b>{brl(sub(false))}</b> no cartão{esc ? <> · Frete: <b>{fr ? brl(fr) : 'grátis'}</b></> : null}</p>
      {pagOnline === false && <>
        <div className="faixa"><a className="btn comprar" href={pedidoZap()} target="_blank" rel="noopener">Fechar o pedido no WhatsApp</a></div>
        <p style={{ fontSize: 14 }}>O vendedor confirma o frete e combina o pagamento com você.</p>
      </>}
      {pagOnline && <><div className="faixa">
        <button className="btn comprar" disabled={ocupado} onClick={() => pagar('pix')}>Pagar com Pix · {brl(sub(true) + fr)}</button>
        <button className="btn" disabled={ocupado} onClick={() => pagar('cartao')}>Cartão em até 12× · {brl(sub(false) + fr)}</button>
      </div>
      <p style={{ fontSize: 14 }}>O pagamento é feito no ambiente do Mercado Pago. No cartão, o preço vale para 1×; a partir de 2× há juros, e o valor de cada parcela aparece antes de você confirmar. Empresas: boleto em até 4× com o <a href="https://wa.me/5511966103175">vendedor</a>.</p></>}
      <div className="msg" role="alert" style={{ color: "#b91c1c", fontWeight: 600, fontSize: 15 }}>{msg}</div>
    </div>
  );
}
