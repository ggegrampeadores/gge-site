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
    var inp = document.querySelector('.faixa input');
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
            aviso('<ul class="fretes">' + d.cotacoes.slice(0, 4).map(function (q) {
              return '<li>' + q.nome + ' · ' + q.prazo + ' dias úteis · <b>' + (q.preco ? brl(q.preco) : 'grátis') + '</b>' + (q.nota ? ' (' + q.nota + ')' : '') + '</li>';
            }).join('') + '</ul><small>Para 1 unidade. Compras a partir de R$ 1.000 com entrega na Grande Rio ou na Grande São Paulo: frete por conta da GGE.</small>', true);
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

// Botão flutuante: leva do site ao ambiente de Assistência Técnica e traz de volta.
(function () {
  if (document.querySelector('.flut')) return;
  var at = document.body.classList.contains('amb-at');
  var a = document.createElement('a');
  a.className = at ? 'flut volta' : 'flut';
  a.href = at ? '/' : '/at';
  var texto = at ? 'VOLTAR PARA O SITE' : 'IR PARA ASSISTÊNCIA TÉCNICA';
  a.setAttribute('aria-label', texto);
  var desenho = at
    // monitor
    ? '<rect x="2.5" y="3.5" width="19" height="13" rx="2"/><path d="M12 16.5v4M7.5 20.5h9"/>'
    // chave de fenda cruzada com chave inglesa
    : '<path d="M3 3l3.5 1 1 2.5 6 6-1 1-6-6L4 6.500z"/><path d="M14 13l6.300 6.300a1.800 1.800 0 0 1-2.500 2.500L11.500 15.500"/>' +
      '<path d="M20.800 6.200a4.500 4.500 0 0 1-6 5.300l-8.600 9.600a2.100 2.100 0 0 1-3-3l9.600-8.600a4.500 4.500 0 0 1 5.300-6l-2.800 2.800.5 2.700 2.700.5z"/>';
  a.innerHTML = '<span>' + texto + '</span><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="#000" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' + desenho + '</svg>';
  document.body.appendChild(a);
})();
