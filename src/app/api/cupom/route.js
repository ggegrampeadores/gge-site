import { acharCupom, temCupom } from '../../../lib/cupom';
export const dynamic = 'force-dynamic';
const semCache = { headers: { 'Cache-Control': 'no-store' } };
export function GET() { return Response.json({ ativo: temCupom() }, semCache); }
export async function POST(req) {
  const { codigo } = await req.json().catch(() => ({}));
  const c = acharCupom(codigo);
  return c ? Response.json(c, semCache) : Response.json({ erro: 'Cupom inválido ou encerrado.' }, { status: 404, ...semCache });
}
