// Configuração do site (Observable Framework).
import {existsSync, readFileSync} from "node:fs";

// Lista de deputados com página própria, gerada antes do build (publicar/ids_site.py).
const ids = existsSync("ids.json") ? JSON.parse(readFileSync("ids.json", "utf-8")) : {};

// Menu do topo. Os links são relativos à página atual, para funcionar tanto no
// endereço do GitHub (/projeto-congresso/...) quanto no domínio próprio.
// Endereço oficial do site: os outros (GitHub Pages, pages.dev) apontam para ele.
const SITE = "https://projetocongresso.com.br";
const DESCRICAO =
  "Como cada deputado e senador vota e quanto recebe em emendas parlamentares, desde 2019. Dados oficiais, método aberto.";

// Cabeçalho invisível de cada página: endereço canônico (para o Google não ver
// páginas repetidas), descrição para buscadores e redes sociais, e o
// redirecionamento de quem chega pelos endereços antigos.
function cabeca({title, path}) {
  const canonico = SITE + path.replace(/\/index$/, "/").replace(/\.html$/, "");
  const titulo = title ? `${title} | Projeto Congresso` : "Projeto Congresso";
  return `<link rel="canonical" href="${canonico}">
<meta name="description" content="${DESCRICAO}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Projeto Congresso">
<meta property="og:title" content="${titulo}">
<meta property="og:description" content="${DESCRICAO}">
<meta property="og:url" content="${canonico}">
<meta name="twitter:card" content="summary">
<script>
  // Quem abrir pelo GitHub Pages ou pelo pages.dev vai para o domínio oficial.
  (function () {
    var h = location.hostname;
    if (h.endsWith("github.io") || h.endsWith("pages.dev")) {
      location.replace(${JSON.stringify(SITE)} + location.pathname.replace(/^\/projeto-congresso/, "") + location.search + location.hash);
    }
  })();
</script>`;
}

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
  head: cabeca,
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
