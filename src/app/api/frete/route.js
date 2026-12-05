import { cotarFrete } from '../../../lib/frete';
export async function POST(req) {
  const { cep, itens } = await req.json();
  if (!/^\d{8}$/.test(String(cep || '').replace(/\D/g, ''))) return Response.json({ erro: 'CEP inválido' }, { status: 400 });
  const r = await cotarFrete(cep, Array.isArray(itens) ? itens : []);
  return Response.json(r, { status: r.erro ? 502 : 200 });
}
