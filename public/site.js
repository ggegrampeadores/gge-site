// Comportamento das páginas do site GGE: miniaturas, carrinho, frete na página do produto, aviso de cookies.
(function () {
  var CH = 'gge-carrinho';
  function ler() { try { return JSON.parse(localStorage.getItem(CH) || '[]'); } catch (e) { return []; } }
  function gravar(c) { try { localStorage.setItem(CH, JSON.stringify(c)); } catch (e) {} conta(); }
  function conta() { var n = ler().reduce(function (s, i) { return s + (i.qtd || 0); }, 0); var e = document.getElementById('carqt'); if (e) e.textContent = n ? n : ''; }
  function aviso(t, html) { document.querySelectorAll('.msg').forEach(function (m) { if (html) m.innerHTML = t; else m.textContent = t; }); }
  var brl = function (v) { return 'R$ ' + Number(v).toFixed(2).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.'); };
  var sku = document.body.dataset.sku;

  // miniaturas trocam a foto principal
  document.querySelectorAll('.thumbs img').forEach(function (im) {
    im.addEventListener('click', function () { var p = im.closest('.prod'); var g = p && p.querySelector(':scope > div > .foto img'); if (g) g.src = im.src; });
  });
  // sob encomenda: o prazo conta do pagamento confirmado; a data é para quem paga hoje
  document.querySelectorAll('.encomenda[data-dias]').forEach(function (e) {
    var d = new Date(Date.now() + Number(e.dataset.dias) * 864e5), sp = e.querySelector('span');
    if (sp) sp.textContent = ' (pagando hoje, até ' + d.toLocaleDateString('pt-BR') + ')';
  });
  // botões que rolam até uma seção
  document.querySelectorAll('[data-ir]').forEach(function (b) {
    b.addEventListener('click', function () { var e = document.getElementById(b.dataset.ir); if (e) e.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  });

  if (sku) {
    // quantidade: vale para o total, para o frete e para o que entra no carrinho
    var cq = document.getElementById('qtd'), tot = document.querySelector('.quant .tot');
    var unid = document.querySelector('.precos .unid'), emCaixa = !!unid && /caixa/.test(unid.textContent);
    var nomeQtd = function (n) { return n + (emCaixa ? (n === 1 ? ' caixa' : ' caixas') : (n === 1 ? ' unidade' : ' unidades')); };
    var quantos = function () { var n = parseInt(cq && cq.value, 10); return n > 0 ? Math.min(999, n) : 1; };
    var cotou = false, espera = null, vez = 0;
    var mudou = function () {
      var n = quantos(), px = Number(document.body.dataset.pix), pc = Number(document.body.dataset.preco);
      if (tot) tot.innerHTML = n > 1 && px ? nomeQtd(n) + ': <b>' + brl(px * n) + '</b> no Pix ou ' + brl(pc * n) + ' no cartão' : (emCaixa ? 'caixa' : 'unidade');
      if (cotou) { clearTimeout(espera); espera = setTimeout(cotar, 500); }
    };
    if (cq) {
      cq.addEventListener('input', function () { cq.value = cq.value.replace(/\D/g, ''); mudou(); });
      cq.addEventListener('blur', function () { cq.value = quantos(); mudou(); });
      document.querySelectorAll('.quant .btn').forEach(function (b, i) { b.addEventListener('click', function () { cq.value = Math.min(999, Math.max(1, quantos() + (i ? 1 : -1))); mudou(); }); });
      mudou();
    }
    if (window.gtag) gtag('event', 'view_item', { currency: 'BRL', items: [{ item_id: sku }] });
    document.querySelectorAll('.faixa .comprar:not([data-consent])').forEach(function (b) {
      if (b.tagName !== 'BUTTON') return;
      b.addEventListener('click', function () {
        var c = ler(), it = c.find(function (i) { return i.sku === sku; });
        var n = quantos();
        if (it) it.qtd = Math.min(999, it.qtd + n); else { it = { sku: sku, qtd: n }; c.push(it); }
        gravar(c);
        if (window.gtag) gtag('event', 'add_to_cart', { currency: 'BRL', items: [{ item_id: sku, quantity: n }] });
        aviso('Adicionado. No carrinho: ' + nomeQtd(it.qtd) + '. <a href="/carrinho">Ver carrinho e pagar</a>', true);
      });
    });
    document.querySelectorAll('.faixa .car').forEach(function (b) { b.addEventListener('click', function () { location.href = '/carrinho'; }); });
    var guardarFrete = function (id) { try { if (id) localStorage.setItem('gge-frete', id); } catch (e) {} };
    document.addEventListener('change', function (e) { if (e.target.name === 'frete') guardarFrete(e.target.value); });
    var inp = document.querySelector('.faixa input');
    if (inp) inp.addEventListener('keydown', function (e) { if (e.key === 'Enter' && inp.nextElementSibling) inp.nextElementSibling.click(); });
    try { if (inp && localStorage.getItem('gge-cep')) inp.value = localStorage.getItem('gge-cep'); } catch (e) {}
    function cotar() {
      var cep = (inp && inp.value || '').replace(/\D/g, ''), n = quantos(), v = ++vez;
      if (cep.length !== 8) { aviso('Digite um CEP com 8 números.'); return; }
      try { localStorage.setItem('gge-cep', cep); } catch (e) {}
      cotou = true;
      aviso('Calculando…');
      fetch('/api/frete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cep: cep, itens: [{ sku: sku, qtd: n }] }) })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (v !== vez) return;
          if (d.erro) { aviso(d.erro); return; }
          var ops = d.cotacoes.slice(0, 4), quer = null;
          try { quer = localStorage.getItem('gge-frete'); } catch (e) {}
          if (!ops.some(function (q) { return q.id === quer; })) quer = ops[0] && ops[0].id;
          guardarFrete(quer);
          aviso('<ul class="fretes">' + ops.map(function (q) {
            return '<li><label><input type="radio" name="frete" value="' + q.id + '"' + (q.id === quer ? ' checked' : '') + '> ' + q.nome + ' · ' + q.prazo + ' dias úteis · <b>' + (q.preco ? brl(q.preco) : 'grátis') + '</b>' + (q.nota ? ' (' + q.nota + ')' : '') + '</label></li>';
          }).join('') + '</ul><small>Frete para ' + nomeQtd(n) + '. A entrega marcada vai junto para o carrinho. Compras a partir de R$ 1.000 com entrega na Grande Rio ou na Grande São Paulo: frete por conta da GGE.</small>', true);
        })
        .catch(function () { if (v === vez) aviso('Não foi possível calcular agora. Tente de novo.'); });
    }
    document.querySelectorAll('.faixa button.btn:not(.comprar):not(.car):not([data-consent])').forEach(function (b) { b.addEventListener('click', cotar); });
  }

  // aviso de cookies (Modo de Consentimento v2)
  var ck = document.getElementById('cookies'), v = null;
  try { v = localStorage.getItem('gge-consent'); } catch (e) {}
  if (ck && !v) ck.hidden = false;
  document.querySelectorAll('[data-consent]').forEach(function (b) {
    b.addEventListener('click', function () {
      var g = b.dataset.consent === 'sim' ? 'granted' : 'denied';
      try { localStorage.setItem('gge-consent', b.dataset.consent); } catch (e) {}
      if (window.gtag) gtag('consent', 'update', { ad_storage: g, analytics_storage: g, ad_user_data: g, ad_personalization: g });
      ck.hidden = true;
    });
  });
  conta();
})();
