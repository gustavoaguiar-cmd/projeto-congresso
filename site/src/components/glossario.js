// Explicações em linguagem simples, usadas em todas as páginas.

// O que foi votado em cada votação nominal.
export const tipoVotacao = {
  "mérito": "Texto principal do projeto",
  "urgência": "Pedido de urgência (acelera a votação do projeto)",
  "emenda": "Mudança proposta ao texto",
  "destaque": "Trecho votado à parte",
  "requerimento": "Pedido sobre o andamento (adiar, retirar de pauta etc.)"
};

// Que tipo de proposta é.
export const tipoProjeto = {
  PL: "Projeto de lei",
  PLP: "Projeto de lei complementar",
  PEC: "Mudança na Constituição",
  MPV: "Medida provisória",
  PLV: "Medida provisória alterada pelo Congresso",
  PDL: "Projeto de decreto legislativo",
  PRC: "Mudança no regimento da Câmara",
  REQ: "Requerimento",
  PLN: "Projeto de lei do orçamento"
};

// Como o voto do parlamentar se relaciona com a orientação do governo.
export const alinhamento = {
  "seguiu": "Votou como o governo orientou",
  "contrariou": "Votou contra a orientação do governo",
  "governo liberou": "Governo liberou o voto",
  "governo não orientou": "Governo não orientou",
  "absteve-se": "Absteve-se",
  "presidiu a sessão": "Presidia a sessão",
  "líder do governo (referência)": "Era o líder do governo (referência)",
  "sem registro": "Sem registro",
  "voto secreto": "Votação secreta",
  "ausente ou licenciado": "Ausente ou licenciado",
  "presente sem votar": "Presente, sem votar"
};

export const explicar = (mapa, chave) => mapa[chave] ?? chave ?? "—";

// Rótulo do período de governo: "2023–2026 · governo Lula".
export function rotuloGoverno(g) {
  const ano = Number(String(g.inicio).slice(0, 4));
  return `${ano}–${ano + 3} · governo ${g.nome_curto}`;
}

// Números e porcentagens no formato brasileiro.
export const fmt = (x) => (x == null ? "—" : Number(x).toLocaleString("pt-BR"));
