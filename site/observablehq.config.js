// Configuração do site (Observable Framework).
export default {
  title: "Projeto Congresso",
  root: "src",
  lang: "pt-BR",
  pages: [
    {name: "Câmara dos Deputados", path: "/camara"},
    {name: "Senado Federal", path: "/senado"},
    {name: "Votações da Câmara", path: "/votacoes"},
    {name: "Metodologia", path: "/metodologia"}
  ],
  footer:
    'Dados: Câmara dos Deputados e Senado Federal (dados abertos). ' +
    'Resultados são associações estatísticas, não prova de conduta individual. ' +
    '<a href="https://github.com/gustavoaguiar-cmd/projeto-congresso">Código aberto</a> · ' +
    'Contato: ceticonv@gmail.com',
  toc: false
};
