// Regra de frete decidida pelo Neco em 19/12/2026 (texto em /frete), no lugar das de 15/11:
// - compra a partir de R$ 1.000 (preço dos produtos, sem mexer nele) com entrega na Grande Rio
//   ou na Grande São Paulo: a GGE paga o frete;
// - nenhum outro subsídio (saíram o grátis de R$ 500 nas capitais e o desconto de R$ 30 no Sul e Sudeste).
// A GGE paga a opção mais barata. Quem escolher outra transportadora paga só a diferença.
// Regiões = listas oficiais de municípios: RJ, LC estadual 184/2018 (22); SP, LC estadual 1.139/2011 (39).

export const MINIMO_FRETE_GGE = 1000;

const tira = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[-']/g, ' ').replace(/\s+/g, ' ').trim().toLowerCase();

const GRANDE_RIO = [
  'Rio de Janeiro', 'Belford Roxo', 'Cachoeiras de Macacu', 'Duque de Caxias', 'Guapimirim', 'Itaboraí',
  'Itaguaí', 'Japeri', 'Magé', 'Maricá', 'Mesquita', 'Nilópolis', 'Niterói', 'Nova Iguaçu', 'Paracambi',
  'Petrópolis', 'Queimados', 'Rio Bonito', 'São Gonçalo', 'São João de Meriti', 'Seropédica', 'Tanguá',
].map(tira);

const GRANDE_SP = [
  'Arujá', 'Barueri', 'Biritiba Mirim', 'Caieiras', 'Cajamar', 'Carapicuíba', 'Cotia', 'Diadema',
  'Embu das Artes', 'Embu Guaçu', 'Ferraz de Vasconcelos', 'Francisco Morato', 'Franco da Rocha',
  'Guararema', 'Guarulhos', 'Itapecerica da Serra', 'Itapevi', 'Itaquaquecetuba', 'Jandira', 'Juquitiba',
  'Mairiporã', 'Mauá', 'Mogi das Cruzes', 'Osasco', 'Pirapora do Bom Jesus', 'Poá', 'Ribeirão Pires',
  'Rio Grande da Serra', 'Salesópolis', 'Santa Isabel', 'Santana de Parnaíba', 'Santo André',
  'São Bernardo do Campo', 'São Caetano do Sul', 'São Lourenço da Serra', 'São Paulo', 'Suzano',
  'Taboão da Serra', 'Vargem Grande Paulista',
].map(tira);

const so8 = (cep) => String(cep).replace(/\D/g, '').slice(0, 8);

export function municipioNaRegiao(municipio, uf) {
  const m = tira(municipio), u = String(uf || '').toUpperCase();
  return (u === 'RJ' && GRANDE_RIO.includes(m)) || (u === 'SP' && GRANDE_SP.includes(m));
}

// Sem resposta do ViaCEP: só as faixas que são certamente da região
// (capital do Rio; Grande São Paulo inteira, que os Correios numeram de 01000-000 a 09999-999).
function faixaSegura(cep) {
  const c = parseInt(so8(cep).padEnd(8, '0'), 10);
  return (c >= 20000000 && c <= 23799999) || (c >= 1000000 && c <= 9999999);
}

const cache = new Map();
export async function cepNaRegiao(cep) {
  const c = so8(cep);
  if (c.length !== 8) return false;
  if (cache.has(c)) return cache.get(c);
  let dentro;
  try {
    const r = await fetch(`https://viacep.com.br/ws/${c}/json/`, { signal: AbortSignal.timeout(3000) });
    const j = r.ok ? await r.json() : null;
    dentro = j && !j.erro && j.localidade ? municipioNaRegiao(j.localidade, j.uf) : faixaSegura(c);
  } catch {
    dentro = faixaSegura(c);
  }
  cache.set(c, dentro);
  return dentro;
}

export async function aplicarRegras(cotacoes, cep, subtotal) {
  const gge = subtotal >= MINIMO_FRETE_GGE && cotacoes.length > 0 && (await cepNaRegiao(cep));
  const maisBarato = gge ? Math.min(...cotacoes.map((q) => q.preco)) : 0;
  return cotacoes.map((q) => {
    let preco = q.preco, nota = '';
    if (gge) {
      preco = Math.max(0, q.preco - maisBarato);
      nota = preco === 0 ? 'Frete por conta da GGE' : `A GGE paga R$ ${maisBarato.toFixed(2).replace('.', ',')}; você paga a diferença`;
    }
    return { ...q, precoOriginal: q.preco, preco: Math.round(preco * 100) / 100, nota };
  });
}
