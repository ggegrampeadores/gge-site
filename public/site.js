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
  // botões que rolam até uma seção
  document.querySelectorAll('[data-ir]').forEach(function (b) {
    b.addEventListener('click', function () { var e = document.getElementById(b.dataset.ir); if (e) e.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  });

  if (sku) {
    if (window.gtag) gtag('event', 'view_item', { currency: 'BRL', items: [{ item_id: sku }] });
    document.querySelectorAll('.faixa .comprar').forEach(function (b) {
      if (b.tagName !== 'BUTTON') return;
      b.addEventListener('click', function () {
        var c = ler(), it = c.find(function (i) { return i.sku === sku; });
        if (it) it.qtd += 1; else c.push({ sku: sku, qtd: 1 });
        gravar(c);
        if (window.gtag) gtag('event', 'add_to_cart', { currency: 'BRL', items: [{ item_id: sku, quantity: 1 }] });
        aviso('Adicionado ao carrinho. <a href="/carrinho">Ver carrinho e pagar</a>', true);
      });
    });
    document.querySelectorAll('.faixa .car').forEach(function (b) { b.addEventListener('click', function () { location.href = '/carrinho'; }); });
    var guardarFrete = function (id) { try { if (id) localStorage.setItem('gge-frete', id); } catch (e) {} };
    document.addEventListener('change', function (e) { if (e.target.name === 'frete') guardarFrete(e.target.value); });
    var inp = document.querySelector('.faixa input');
    if (inp) inp.addEventListener('keydown', function (e) { if (e.key === 'Enter' && inp.nextElementSibling) inp.nextElementSibling.click(); });
    try { if (inp && localStorage.getItem('gge-cep')) inp.value = localStorage.getItem('gge-cep'); } catch (e) {}
    document.querySelectorAll('.faixa button.btn:not(.comprar):not(.car)').forEach(function (b) {
      b.addEventListener('click', function () {
        var cep = (b.previousElementSibling && b.previousElementSibling.value || '').replace(/\D/g, '');
        if (cep.length !== 8) { aviso('Digite um CEP com 8 números.'); return; }
        try { localStorage.setItem('gge-cep', cep); } catch (e) {}
        aviso('Calculando…');
        fetch('/api/frete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cep: cep, itens: [{ sku: sku, qtd: 1 }] }) })
          .then(function (r) { return r.json(); })
          .then(function (d) {
            if (d.erro) { aviso(d.erro); return; }
            var ops = d.cotacoes.slice(0, 4), quer = null;
            try { quer = localStorage.getItem('gge-frete'); } catch (e) {}
            if (!ops.some(function (q) { return q.id === quer; })) quer = ops[0] && ops[0].id;
            guardarFrete(quer);
            aviso('<ul class="fretes">' + ops.map(function (q) {
              return '<li><label><input type="radio" name="frete" value="' + q.id + '"' + (q.id === quer ? ' checked' : '') + '> ' + q.nome + ' · ' + q.prazo + ' dias úteis · <b>' + (q.preco ? brl(q.preco) : 'grátis') + '</b>' + (q.nota ? ' (' + q.nota + ')' : '') + '</label></li>';
            }).join('') + '</ul><small>A entrega marcada vai junto para o carrinho. Valores para 1 unidade. Compras a partir de R$ 1.000 com entrega na Grande Rio ou na Grande São Paulo: frete por conta da GGE.</small>', true);
          })
          .catch(function () { aviso('Não foi possível calcular agora. Tente de novo.'); });
      });
    });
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
