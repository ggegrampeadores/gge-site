// OFICINA: desenho clicável + lista de peças + pedido de orçamento pelo WhatsApp.
// O pedido fica guardado neste navegador e junta peças de várias ferramentas.
(function () {
  // WhatsApp que recebe os pedidos de orçamento de peças (Gabriel). Trocar aqui quando mudar.
  var WHATSAPP = '5511966103175';
  var CHAVE = 'gge-oficina-pedido';
  var ler = function () { try { return JSON.parse(localStorage.getItem(CHAVE) || '[]'); } catch (e) { return []; } };
  var gravar = function (p) { try { localStorage.setItem(CHAVE, JSON.stringify(p)); } catch (e) {} };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var el = document.getElementById('ofdados');
  var D = el ? JSON.parse(el.textContent) : null;

  function chave(l) { return D.id + '|' + l.p + '|' + l.g + '|' + l.o; }
  function adicionar(l) {
    var p = ler(), k = chave(l), it = p.find(function (x) { return x.k === k; });
    if (it) it.qtd += 1; else p.push({ k: k, maquina: D.nome, url: location.pathname, p: l.p, g: l.g, o: l.o, d: l.d, qtd: 1 });
    gravar(p); pedido(); marcar(l.p);
  }
  function marcar(pos) {
    document.querySelectorAll('.of-hot,.of-lin').forEach(function (x) { x.classList.toggle('sel', x.dataset.p === pos); });
    var lin = document.querySelector('.of-lin[data-p="' + CSS.escape(pos) + '"]');
    // rola só a lista; a página (e o desenho) fica onde está
    var cx = lin && lin.parentElement; while (cx && cx !== document.body && cx.scrollHeight <= cx.clientHeight + 2) cx = cx.parentElement;
    if (lin && cx && cx !== document.body && /auto|scroll/.test(getComputedStyle(cx).overflowY)) {
      var a = lin.getBoundingClientRect(), b = cx.getBoundingClientRect();
      if (a.top < b.top || a.bottom > b.bottom) cx.scrollBy({ top: a.top - b.top - b.height / 3, behavior: 'smooth' });
    }
  }

  function lista() {
    var box = document.getElementById('oflinhas'); if (!box) return;
    var q = (document.getElementById('ofbusca').value || '').toLowerCase();
    box.innerHTML = '<div class="of-cab"><span>Pos.</span><span>Peça</span><span>Código</span><span></span></div>' + D.linhas.map(function (l, i) {
      var t = (l.p + ' ' + l.d + ' ' + l.g + ' ' + l.o).toLowerCase();
      if (q && t.indexOf(q) < 0) return '';
      return '<div class="of-lin" data-i="' + i + '" data-p="' + esc(l.p) + '"><span class="of-pos">' + esc(l.p) + '</span><span>' + esc(l.d) +
        (l.q ? ' <small>(' + esc(l.q) + ' na máquina)</small>' : '') + '</span><span class="of-cod">' + esc(l.g) + (l.o ? '<small>' + esc(l.o) + '</small>' : '') +
        '</span><button class="btn of-mais" title="Pôr no pedido">+</button></div>';
    }).join('');
  }

  var PT = [];   // [posição, x%, y%]
  function pontos() {
    var box = document.getElementById('ofimg'); if (!box) return;
    Object.keys(D.hot || {}).forEach(function (pos) { D.hot[pos].forEach(function (pt) { PT.push([pos, pt[0], pt[1]]); }); });
    function montar() {
      var r = box.getBoundingClientRect(); if (!r.height) return;
      box.querySelectorAll('.of-hot').forEach(function (b) { b.remove(); });
      PT.forEach(function (a) {
        // números muito juntos ganham um círculo menor, para um não cobrir o outro
        var d = Math.max(22, r.width * .032);
        PT.forEach(function (c) {
          if (c === a) return;
          var k = Math.hypot((c[1] - a[1]) * r.width / 100, (c[2] - a[2]) * r.height / 100);
          if (k > 2 && k < d) d = k;
        });
        var b = document.createElement('button');
        b.className = 'of-hot'; b.dataset.p = a[0]; b.title = 'Posição ' + a[0];
        b.style.left = a[1] + '%'; b.style.top = a[2] + '%'; b.style.width = Math.max(10, d) + 'px';
        box.appendChild(b);
      });
    }
    var img = box.querySelector('img'), t;
    if (img && !img.complete) img.addEventListener('load', montar);
    montar();
    window.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(montar, 150); });
  }
  // vale o número mais perto do toque, mesmo que o dedo caia ao lado
  function clicar(e, box) {
    var r = box.getBoundingClientRect(), m = 1e9, perto = [];
    PT.forEach(function (a) {
      var k = Math.hypot(a[1] * r.width / 100 - (e.clientX - r.left), a[2] * r.height / 100 - (e.clientY - r.top));
      if (k < m - .5) { m = k; perto = [a[0]]; } else if (k < m + .5) perto.push(a[0]);
    });
    if (m > 20) return;
    var ls = D.linhas.filter(function (x) { return perto.indexOf(x.p) >= 0; });
    if (ls.length === 1 || perto.length === 1) { if (ls[0]) adicionar(ls[0]); return; }
    marcar(perto[0]);   // mesmo número para duas peças (ex.: 120a e 120b): mostra as duas e a pessoa escolhe
    document.querySelectorAll('.of-lin').forEach(function (x) { if (perto.indexOf(x.dataset.p) >= 0) x.classList.add('sel'); });
  }

  function pedido() {
    var box = document.getElementById('ofpedido'); if (!box) return;
    var p = ler();
    if (!p.length) { box.hidden = !D; box.innerHTML = '<b>Meu pedido</b><p>Nenhuma peça ainda.</p>'; box.classList.remove('cheio'); return; }
    box.hidden = false;
    var n = p.reduce(function (s, x) { return s + x.qtd; }, 0);
    box.classList.add('cheio');
    box.innerHTML = '<b>Meu pedido · ' + n + (n > 1 ? ' peças' : ' peça') + '</b><div class="of-itens">' + p.map(function (x, i) {
      return '<div class="of-item"><span><a href="' + esc(x.url) + '">' + esc(x.maquina) + '</a><br>Pos. ' + esc(x.p) + ' · ' + esc(x.d) + ' · ' + esc(x.g) + '</span>' +
        '<span class="of-qt"><button class="btn" data-a="-" data-i="' + i + '">−</button><b>' + x.qtd + '</b><button class="btn" data-a="+" data-i="' + i + '">+</button></span></div>';
    }).join('') + '</div><div class="faixa"><button class="btn" id="oflimpa">Limpar</button><a class="btn comprar" id="ofzap" target="_blank" rel="noopener">Pedir orçamento</a></div>';
    var txt = 'Olá! Quero um orçamento destas peças (site GGE, Oficina):\n' + p.map(function (x) {
      return '- ' + x.qtd + 'x ' + x.maquina + ' · pos. ' + x.p + ' · ' + x.d + ' · ' + x.g + (x.o ? ' (orig. ' + x.o + ')' : '');
    }).join('\n');
    document.getElementById('ofzap').href = 'https://wa.me/' + WHATSAPP + '?text=' + encodeURIComponent(txt);
  }

  document.addEventListener('click', function (e) {
    var h = e.target.closest('#ofimg');
    if (h && D) {
      var b = e.target.closest('.of-hot');
      if (b && !e.detail) { var l = D.linhas.find(function (x) { return x.p === b.dataset.p; }); if (l) adicionar(l); }   // teclado
      else clicar(e, h);
      return;
    }
    var lin = e.target.closest('.of-lin');
    if (lin && D) { adicionar(D.linhas[+lin.dataset.i]); return; }
    var q = e.target.closest('.of-qt .btn');
    if (q) { var p = ler(), i = +q.dataset.i; p[i].qtd += q.dataset.a === '+' ? 1 : -1; if (p[i].qtd < 1) p.splice(i, 1); gravar(p); pedido(); return; }
    if (e.target.id === 'oflimpa') { gravar([]); pedido(); }
    if (e.target.matches('.of-pedido.cheio > b')) e.target.parentNode.classList.toggle('aberto');
  });
  document.addEventListener('input', function (e) { if (e.target.id === 'ofbusca') lista(); });
  if (D) { lista(); pontos(); }
  pedido();
})();
