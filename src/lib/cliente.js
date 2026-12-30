// Dados do comprador para a nota fiscal e a entrega. Usado no carrinho (navegador) e conferido de novo no servidor.
const num = (v) => String(v ?? '').replace(/\D/g, '');
const txt = (v, max) => String(v ?? '').replace(/\s+/g, ' ').trim().slice(0, max);

export function cpfValido(c) {
  if (!/^\d{11}$/.test(c) || /^(\d)\1+$/.test(c)) return false;
  const dv = (n) => { let s = 0; for (let i = 0; i < n; i++) s += Number(c[i]) * (n + 1 - i); return ((s * 10) % 11) % 10; };
  return dv(9) === Number(c[9]) && dv(10) === Number(c[10]);
}
export function cnpjValido(c) {
  if (!/^\d{14}$/.test(c) || /^(\d)\1+$/.test(c)) return false;
  const dv = (n) => { let s = 0, p = n - 7; for (let i = 0; i < n; i++) { s += Number(c[i]) * p; p = p === 2 ? 9 : p - 1; } const r = s % 11; return r < 2 ? 0 : 11 - r; };
  return dv(12) === Number(c[12]) && dv(13) === Number(c[13]);
}

export function mascaraDoc(v) {
  const d = num(v).slice(0, 14);
  if (d.length <= 11) return d.replace(/^(\d{3})(\d)/, '$1.$2').replace(/^(\d{3}\.\d{3})(\d)/, '$1.$2').replace(/^(\d{3}\.\d{3}\.\d{3})(\d)/, '$1-$2');
  return d.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{0,2})$/, (_, a, b, c, e, f) => `${a}.${b}.${c}/${e}${f ? '-' + f : ''}`)
    .replace(/^(\d{2})(\d{3})(\d{3})(\d{1,4})$/, '$1.$2.$3/$4');
}
export const docFormatado = mascaraDoc;
export function mascaraFone(v) {
  let d = num(v); if (d.length > 11 && d.startsWith('55')) d = d.slice(2); d = d.slice(0, 11);
  if (d.length <= 2) return d;
  if (d.length <= 6) return `(${d.slice(0, 2)}) ${d.slice(2)}`;
  const corte = d.length === 11 ? 7 : 6;
  return `(${d.slice(0, 2)}) ${d.slice(2, corte)}-${d.slice(corte)}`;
}
export const foneFormatado = mascaraFone;

export function validarCliente(e = {}) {
  const c = {
    nome: txt(e.nome, 120), documento: num(e.documento), ie: txt(e.ie, 20), telefone: num(e.telefone), cep: num(e.cep),
    rua: txt(e.rua, 120), numero: txt(e.numero, 10), complemento: txt(e.complemento, 60), bairro: txt(e.bairro, 80),
    cidade: txt(e.cidade, 80), uf: txt(e.uf, 2).toUpperCase(),
  };
  if (c.nome.length < 5 || !c.nome.includes(' ')) return { erro: 'Informe o nome completo ou a razão social.' };
  if (!cpfValido(c.documento) && !cnpjValido(c.documento)) return { erro: 'CPF ou CNPJ inválido. Confira os números.' };
  if (c.documento.length === 11) c.ie = '';
  if (!/^[1-9]\d{9,10}$/.test(c.telefone)) return { erro: 'Informe o telefone com DDD.' };
  if (c.cep.length !== 8) return { erro: 'CEP inválido.' };
  if (!c.rua) return { erro: 'Informe a rua ou avenida.' };
  if (!c.numero) return { erro: 'Informe o número do endereço (ou S/N).' };
  if (!c.bairro) return { erro: 'Informe o bairro.' };
  if (!c.cidade || !/^[A-Z]{2}$/.test(c.uf)) return { erro: 'Informe a cidade e o estado.' };
  return { cliente: c };
}

// Troca cidade e estado pelos do CEP. Se o ViaCEP não responder, fica o que o comprador informou.
export async function conferirCidade(cliente) {
  try {
    const r = await fetch(`https://viacep.com.br/ws/${cliente.cep}/json/`, { signal: AbortSignal.timeout(3000) });
    const j = r.ok ? await r.json() : null;
    if (j?.erro) return { erro: 'CEP não encontrado. Confira o número.' };
    if (j?.localidade) return { cliente: { ...cliente, cidade: j.localidade, uf: j.uf } };
  } catch {}
  return { cliente };
}
