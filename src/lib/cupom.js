// Cupons de desconto. Ficam na variável de ambiente CUPONS da hospedagem, nunca no código (o repositório é público).
// Formato: CODIGO:porcentagem, separados por vírgula. O desconto vale só nos produtos, não no frete.
// Para desligar um cupom, tire-o da variável; sem cupom nenhum, o campo some do carrinho.
function lista() {
  return (process.env.CUPONS || '').split(',').map((c) => c.trim().split(':')).map(([cod, pct]) => ({ codigo: (cod || '').trim().toUpperCase(), pct: Number(pct) }))
    .filter((c) => c.codigo && c.pct > 0 && c.pct <= 95);
}
export const temCupom = () => lista().length > 0;
export function acharCupom(codigo) {
  const c = String(codigo || '').trim().toUpperCase();
  return c ? lista().find((x) => x.codigo === c) || null : null;
}
