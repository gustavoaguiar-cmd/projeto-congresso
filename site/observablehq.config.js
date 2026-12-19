// Configuração do site (Observable Framework).
import {existsSync, readFileSync} from "node:fs";

// Lista de deputados com página própria, gerada antes do build (publicar/ids_site.py).
const ids = existsSync("ids.json") ? JSON.parse(readFileSync("ids.json", "utf-8")) : {};

// Menu do topo. Os links são relativos à página atual, para funcionar tanto no
// endereço do GitHub (/projeto-congresso/...) quanto no domínio próprio.
function topo({path}) {
  const nivel = path.split("/").length - 2;
  const raiz = nivel > 0 ? "../".repeat(nivel) : "./";
  const item = (href, texto) =>
    `<a href="${raiz}${href}" class="${path === "/" + href ? "ativo" : ""}">${texto}</a>`;
  return `<nav class="topo">
    <a class="marca" href="${raiz}" aria-label="Projeto Congresso, início"><span class="marca-icone">◆</span><span class="marca-texto"> Projeto Congresso</span></a>
    <div class="menu">
      ${item("camara", "Câmara")}
      ${item("senado", "Senado")}
      ${item("votacoes", "Votações")}
      ${item("emendas", "Emendas")}
      ${item("metodologia", '<span class="longo">Como funciona</span><span class="curto">Método</span>')}
    </div>
  </nav>`;
}

export default {
  title: "Projeto Congresso",
  root: "src",
  lang: "pt-BR",
  style: "style.css",
  sidebar: false,
  pager: false,
  toc: false,
  header: topo,
  dynamicPaths: [
    ...(ids.deputados ?? []).map((id) => `/deputado/${id}`),
    ...(ids.senadores ?? []).map((id) => `/senador/${id}`)
  ],
  footer:
    '<div class="rodape">Dados: Câmara dos Deputados, Senado Federal e Portal da Transparência (dados abertos). ' +
    'Os resultados são associações estatísticas, não prova de conduta individual. ' +
    '<a href="https://github.com/gustavoaguiar-cmd/projeto-congresso">Código aberto</a> · ' +
    '<a href="mailto:ceticonv@gmail.com">Contato</a></div>'
};
