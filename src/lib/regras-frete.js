// Regras de frete decididas pelo Neco em 15/11/2026 (texto em /frete).
// Faixas de CEP dos municípios: conferir antes do lançamento.
const n = (cep) => parseInt(String(cep).replace(/\D/g, '').slice(0, 8).padEnd(8, '0'), 10);
const entre = (c, a, b) => c >= a && c <= b;
export function capitalRioOuSP(cep) {
  const c = n(cep);
  return entre(c, 20000000, 23799999) || entre(c, 1000000, 5999999) || entre(c, 8000000, 8499999);
}
export function sulOuSudeste(cep) {
  const c = n(cep);
  return entre(c, 1000000, 39999999) || entre(c, 80000000, 99999999);
}
export function aplicarRegras(cotacoes, cep, subtotal) {
  const gratis = subtotal >= 500 && capitalRioOuSP(cep);
  const bonus = !gratis && subtotal > 800 && sulOuSudeste(cep) ? 30 : 0;
  return cotacoes.map((q) => {
    let preco = q.preco, nota = '';
    if (gratis) { preco = 0; nota = 'Frete grátis'; }
    else if (bonus) { preco = Math.max(0, q.preco - bonus); nota = 'Desconto de R$ 30 no frete'; }
    return { ...q, precoOriginal: q.preco, preco: Math.round(preco * 100) / 100, nota };
  });
}
