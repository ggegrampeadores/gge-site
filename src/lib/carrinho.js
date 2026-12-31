// Carrinho guardado no navegador do visitante (mesma chave usada pelas páginas estáticas em /site.js).
const CHAVE = 'gge-carrinho';
export function lerCarrinho() { try { return JSON.parse(localStorage.getItem(CHAVE) || '[]'); } catch { return []; } }
export function gravarCarrinho(c) {
  try { localStorage.setItem(CHAVE, JSON.stringify(c)); } catch {}
  // número ao lado do carrinho no topo (o topo é HTML pronto, fora do React)
  const e = document.getElementById('carqt'), n = c.reduce((s, i) => s + (i.qtd || 0), 0);
  if (e) e.textContent = n || '';
}
