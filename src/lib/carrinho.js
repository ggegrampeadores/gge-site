// Carrinho guardado no navegador do visitante (mesma chave usada pelas páginas estáticas em /site.js).
const CHAVE = 'gge-carrinho';
export function lerCarrinho() { try { return JSON.parse(localStorage.getItem(CHAVE) || '[]'); } catch { return []; } }
export function gravarCarrinho(c) { try { localStorage.setItem(CHAVE, JSON.stringify(c)); } catch {} }
