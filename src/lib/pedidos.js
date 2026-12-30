// Registro dos pedidos do site na tabela site_pedidos (Supabase do Controle Total).
// Sem SUPABASE_URL / SUPABASE_SERVICE_KEY o pedido não é gravado e o checkout não abre o pagamento.
const URL_ = process.env.SUPABASE_URL, KEY = process.env.SUPABASE_SERVICE_KEY;
async function rest(metodo, caminho, corpo) {
  if (!URL_ || !KEY) { console.error('[pedido] sem SUPABASE_URL ou SUPABASE_SERVICE_KEY', metodo, corpo?.ref || ''); return null; }
  const r = await fetch(`${URL_}/rest/v1/${caminho}`, {
    method: metodo,
    headers: { apikey: KEY, Authorization: `Bearer ${KEY}`, 'Content-Type': 'application/json', Prefer: 'return=representation' },
    body: corpo ? JSON.stringify(corpo) : undefined,
  });
  if (!r.ok) { console.error('[pedido] supabase', r.status, await r.text()); return null; }
  return r.json();
}
export const gravarPedido = (p) => rest('POST', 'site_pedidos', p);
export const atualizarPedido = (ref, campos) => rest('PATCH', `site_pedidos?ref=eq.${encodeURIComponent(ref)}`, { ...campos, atualizado_em: new Date().toISOString() });
export async function lerPedido(ref) { const r = await rest('GET', `site_pedidos?ref=eq.${encodeURIComponent(ref)}&select=*`); return r?.[0] || null; }
