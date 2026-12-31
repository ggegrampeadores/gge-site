// Preço com o desconto do cupom, arredondado por unidade. Usado no carrinho e, de novo, no servidor.
export const comDesconto = (preco, pct) => (pct ? Math.max(0.01, Math.round(preco * (100 - pct)) / 100) : preco);
