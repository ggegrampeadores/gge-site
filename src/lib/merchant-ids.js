// SKU do site novo → ID do produto no WooCommerce atual. O Google Merchant (Google Listings & Ads)
// conhece cada produto como "gla_<ID>": manter esse ID preserva o histórico do Shopping.
// Levantado em 19/12/2026 da API pública da loja atual (68 produtos publicados), por SKU e, onde o SKU
// difere, pelo nome. Produto que não está aqui entra no feed com o próprio SKU como ID (produto novo).
export const idWordPress = {
  GR8008AFX10K: 29465, GR8010AFX10K: 29460, GR8016AFX7K: 29455,
  PNF40CX5: 29449, PNF50CX5: 29438,
  PACK2115065: 29260, GR50195K: 29250,
  GR3518CX5: 29255, GR3518CX20: 29220, GR3515CX20: 29208, GR3515CX5: 29121,
  GDORPACAR1450: 29162, PNDORBATULT: 28680, PRDORAFXBA80: 28566, PNDORAFXF50: 28538,
  PREGPDRPRO670: 30254, PREGPDRPRO657: 234, PNDOR650: 229, GDOR621: 230, GDOR609: 222,
  GDORAFX8016: 218, GDOR603: 217, GDORPACARTG: 215, GDORPACARBRAS: 214, GDOR618: 213,
  GDORBOXADB: 212, GDORBOXHB: 211, CXSP35K: 210, GDBTTP6: 93, GDBTTB8: 94, GDBTTP3: 95,
  GDORPACARPCN25: 219,
};
