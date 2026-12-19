// Configuração do site (Observable Framework).
import {existsSync, readFileSync} from "node:fs";

// Lista de deputados com página própria, gerada antes do build (publicar/ids_site.py).
const ids = existsSync("ids.json") ? JSON.parse(readFileSync("ids.json", "utf-8")) : {};

// Menu do topo. Os links são relativos à página atual, para funcionar tanto no
// endereço do GitHub (/projeto-congresso/...) quanto no domínio próprio.
// Endereço de contato (um lugar só, para trocar fácil).
const CONTATO = "contato@projetocongresso.com.br";

// Caminho relativo até a raiz do site, a partir da página atual.
function raizDe(path) {
  const nivel = path.split("/").length - 2;
  return nivel > 0 ? "../".repeat(nivel) : "./";
}

function topo({path}) {
  const raiz = raizDe(path);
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
  footer: ({path}) =>
    '<div class="rodape">Dados: Câmara dos Deputados, Senado Federal e Portal da Transparência (dados abertos). ' +
    'Os resultados são associações estatísticas, não prova de conduta individual. ' +
    `<a href="${raizDe(path)}sobre">Sobre o projeto e doações</a> · ` +
    '<a href="https://github.com/gustavoaguiar-cmd/projeto-congresso">Código aberto</a> · ' +
    `<a href="mailto:${CONTATO}">Contato</a></div>`
};
