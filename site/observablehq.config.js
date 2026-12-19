// Configuração do site (Observable Framework).
import {existsSync, readFileSync} from "node:fs";

// Lista de deputados e senadores com página própria, gerada antes do build (publicar/ids_site.py).
const ids = existsSync("ids.json") ? JSON.parse(readFileSync("ids.json", "utf-8")) : {};

// Endereço oficial do site: os outros (GitHub Pages, pages.dev) apontam para ele.
const SITE = "https://projetocongresso.com.br";
// Endereço de contato (um lugar só, para trocar fácil).
const CONTATO = "contato@projetocongresso.com.br";

// Três idiomas: português na raiz, inglês em /en e espanhol em /es
// (as páginas em/es são geradas por site/i18n/gerar.py).
const IDIOMAS = ["pt", "en", "es"];
const TEXTOS = {
  pt: {
    descricao: "Como cada deputado e senador vota e quanto recebe em emendas parlamentares, desde 2019. Dados oficiais, método aberto.",
    inicio: "Projeto Congresso, início",
    menu: ["Câmara", "Senado", "Votações", "Emendas", "Como funciona", "Método"],
    rodape: "Dados: Câmara dos Deputados, Senado Federal e Portal da Transparência (dados abertos). Os resultados são associações estatísticas, não prova de conduta individual.",
    sobre: "Sobre o projeto e doações", codigo: "Código aberto", contato: "Contato", idioma: "Idioma"
  },
  en: {
    descricao: "How each Brazilian deputy and senator votes and how much they receive in budget amendments, since 2019. Official data, open method.",
    inicio: "Projeto Congresso, home",
    menu: ["Chamber", "Senate", "Votes", "Amendments", "How it works", "Method"],
    rodape: "Data: Chamber of Deputies, Federal Senate and Transparency Portal (open data). The results are statistical associations, not proof of individual conduct.",
    sobre: "About and donations", codigo: "Open source", contato: "Contact", idioma: "Language"
  },
  es: {
    descricao: "Cómo vota cada diputado y senador de Brasil y cuánto recibe en enmiendas parlamentarias, desde 2019. Datos oficiales, método abierto.",
    inicio: "Projeto Congresso, inicio",
    menu: ["Cámara", "Senado", "Votaciones", "Enmiendas", "Cómo funciona", "Método"],
    rodape: "Datos: Cámara de Diputados, Senado Federal y Portal de la Transparencia (datos abiertos). Los resultados son asociaciones estadísticas, no prueba de conducta individual.",
    sobre: "Sobre el proyecto y donaciones", codigo: "Código abierto", contato: "Contacto", idioma: "Idioma"
  }
};

// Idioma e caminho "sem idioma" de uma página: /en/camara -> ["en", "/camara"].
function separar(path) {
  const m = /^\/(en|es)(\/.*)$/.exec(path);
  return m ? [m[1], m[2]] : ["pt", path];
}

// Caminho relativo até a raiz do site, a partir da página atual.
function raizDe(path) {
  const nivel = path.split("/").length - 2;
  return nivel > 0 ? "../".repeat(nivel) : "./";
}

// Endereço público de uma página num idioma.
function endereco(idioma, base) {
  const limpo = base.replace(/\/index$/, "/").replace(/\.html$/, "");
  return SITE + (idioma === "pt" ? "" : `/${idioma}`) + (limpo === "/" && idioma !== "pt" ? "/" : limpo);
}

// Cabeçalho invisível de cada página: endereço canônico e as versões em outros
// idiomas (para o Google), descrição para buscadores e redes sociais, o idioma
// da página e o redirecionamento de quem chega pelos endereços antigos.
function cabeca({title, path}) {
  const [idioma, base] = separar(path);
  const canonico = endereco(idioma, base);
  const titulo = title ? `${title} | Projeto Congresso` : "Projeto Congresso";
  const alternativos = IDIOMAS.map(
    (i) => `<link rel="alternate" hreflang="${i === "pt" ? "pt-BR" : i}" href="${endereco(i, base)}">`
  ).join("\n");
  return `<link rel="canonical" href="${canonico}">
${alternativos}
<link rel="alternate" hreflang="x-default" href="${endereco("pt", base)}">
<meta name="description" content="${TEXTOS[idioma].descricao}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Projeto Congresso">
<meta property="og:title" content="${titulo}">
<meta property="og:description" content="${TEXTOS[idioma].descricao}">
<meta property="og:url" content="${canonico}">
<meta name="twitter:card" content="summary">
<script>
  document.documentElement.lang = ${JSON.stringify({pt: "pt-BR", en: "en", es: "es"}[idioma])};
  // Quem abrir pelo GitHub Pages ou pelo pages.dev vai para o domínio oficial.
  (function () {
    var h = location.hostname;
    if (h.endsWith("github.io") || h.endsWith("pages.dev")) {
      location.replace(${JSON.stringify(SITE)} + location.pathname.replace(/^\\/projeto-congresso/, "") + location.search + location.hash);
    }
  })();
</script>`;
}

function topo({path}) {
  const [idioma, base] = separar(path);
  // Links relativos dentro do mesmo idioma: calculados pelo caminho sem o /en ou /es.
  const raiz = raizDe(base);
  const t = TEXTOS[idioma];
  const item = (href, texto) => `<a href="${raiz}${href}" class="${base === "/" + href ? "ativo" : ""}">${texto}</a>`;
  // Troca de idioma: a mesma página nos outros idiomas (endereços absolutos).
  const troca = IDIOMAS.map((i) => {
    const alvo = (i === "pt" ? "" : `/${i}`) + base.replace(/\/index$/, "/");
    return `<a href="${alvo}" lang="${i}" class="${i === idioma ? "ativo" : ""}">${i.toUpperCase()}</a>`;
  }).join("");
  return `<nav class="topo">
    <a class="marca" href="${raiz}" aria-label="${t.inicio}"><span class="marca-icone">◆</span><span class="marca-texto"> Projeto Congresso</span></a>
    <div class="menu">
      ${item("camara", t.menu[0])}
      ${item("senado", t.menu[1])}
      ${item("votacoes", t.menu[2])}
      ${item("emendas", t.menu[3])}
      ${item("metodologia", `<span class="longo">${t.menu[4]}</span><span class="curto">${t.menu[5]}</span>`)}
    </div>
    <div class="idiomas" aria-label="${t.idioma}">${troca}</div>
  </nav>`;
}

const rodape = ({path}) => {
  const [idioma, base] = separar(path);
  const t = TEXTOS[idioma];
  return `<div class="rodape">${t.rodape} ` +
    `<a href="${raizDe(base)}sobre">${t.sobre}</a> · ` +
    `<a href="https://github.com/gustavoaguiar-cmd/projeto-congresso">${t.codigo}</a> · ` +
    `<a href="mailto:${CONTATO}">${t.contato}</a></div>`;
};

// Páginas de cada deputado e senador, nos três idiomas.
const paginas = (prefixo) => [
  ...(ids.deputados ?? []).map((id) => `${prefixo}/deputado/${id}`),
  ...(ids.senadores ?? []).map((id) => `${prefixo}/senador/${id}`)
];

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
  footer: rodape,
  dynamicPaths: [...paginas(""), ...paginas("/en"), ...paginas("/es")]
};
