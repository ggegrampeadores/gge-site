// Produtos em falta: vendidos sob encomenda, com o prazo de envio à vista, contado do pagamento confirmado (Neco, 31/12/2026).
// 10 dias em geral; 30 dias nos grampeadores Bostitch. A lista fica em encomenda.json (sku: dias).
// Depois de mudar a lista, rodar: python3 ferramentas/encomenda.py
import lista from './encomenda.json';
export const diasEnvio = (sku) => lista[sku] || 0;
// O pedido sai junto: vale o maior prazo.
export const diasDoPedido = (skus) => Math.max(0, ...skus.map(diasEnvio));
export const dataEnvio = (dias, de = new Date()) => new Date(de.getTime() + dias * 864e5);
export const dataBR = (d) => d.toLocaleDateString('pt-BR', { timeZone: 'America/Sao_Paulo' });
