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
    if (lin) lin.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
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

  function pontos() {
    var box = document.getElementById('ofimg'); if (!box) return;
    Object.keys(D.hot || {}).forEach(function (pos) {
      D.hot[pos].forEach(function (pt) {
        var b = document.createElement('button');
        b.className = 'of-hot'; b.dataset.p = pos; b.title = 'Posição ' + pos;
        b.style.left = pt[0] + '%'; b.style.top = pt[1] + '%';
        box.appendChild(b);
      });
    });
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
    var h = e.target.closest('.of-hot');
    if (h && D) { var l = D.linhas.find(function (x) { return x.p === h.dataset.p; }); if (l) adicionar(l); return; }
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
