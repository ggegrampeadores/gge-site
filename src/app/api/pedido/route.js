import { lerPedido } from '../../../lib/pedidos';
// Situação de um pedido para a página de obrigado (só o necessário para a conversão; nada pessoal).
export async function GET(req) {
  const ref = new URL(req.url).searchParams.get('ref') || '';
  if (!/^GGE-\d+$/.test(ref)) return Response.json({ erro: 'pedido inválido' }, { status: 400 });
  const p = await lerPedido(ref);
  if (!p) return Response.json({ status: 'desconhecido' });
  return Response.json({ status: p.status, total: Number(p.pagamento?.valor || p.total) });
}
