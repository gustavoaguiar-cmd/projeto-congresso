// Configuração do site (Observable Framework).
import {existsSync, readFileSync} from "node:fs";

// Lista de deputados com página própria, gerada antes do build (publicar/ids_site.py).
const ids = existsSync("ids.json") ? JSON.parse(readFileSync("ids.json", "utf-8")) : {deputados: []};

export default {
  title: "Projeto Congresso",
  root: "src",
  lang: "pt-BR",
  style: "style.css",   // tema claro + estilos próprios (src/style.css)
  pages: [
    {name: "Câmara dos Deputados", path: "/camara"},
    {name: "Senado Federal", path: "/senado"},
    {name: "Votações da Câmara", path: "/votacoes"},
    {name: "Metodologia", path: "/metodologia"}
  ],
  dynamicPaths: ids.deputados.map((id) => `/deputado/${id}`),
  footer:
    'Dados: Câmara dos Deputados e Senado Federal (dados abertos). ' +
    'Resultados são associações estatísticas, não prova de conduta individual. ' +
    '<a href="https://github.com/gustavoaguiar-cmd/projeto-congresso">Código aberto</a> · ' +
    'Contato: ceticonv@gmail.com',
  toc: false
};
