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
    menu: ["Câmara", "Senado", "Votações", "Emendas", "Como funciona", "Método", "Cidades", "Eleições"],
    rodape: "Dados: Câmara dos Deputados, Senado Federal e Portal da Transparência (dados abertos). Os resultados são associações estatísticas, não prova de conduta individual.",
    sobre: "Sobre o projeto e doações", codigo: "Código aberto", contato: "Contato", idioma: "Idioma"
  },
  en: {
    descricao: "How each Brazilian deputy and senator votes and how much they receive in budget amendments, since 2019. Official data, open method.",
    inicio: "Projeto Congresso, home",
    menu: ["Chamber", "Senate", "Votes", "Amendments", "How it works", "Method", "Cities", "Elections"],
    rodape: "Data: Chamber of Deputies, Federal Senate and Transparency Portal (open data). The results are statistical associations, not proof of individual conduct.",
    sobre: "About and donations", codigo: "Open source", contato: "Contact", idioma: "Language"
  },
  es: {
    descricao: "Cómo vota cada diputado y senador de Brasil y cuánto recibe en enmiendas parlamentarias, desde 2019. Datos oficiales, método abierto.",
    inicio: "Projeto Congresso, inicio",
    menu: ["Cámara", "Senado", "Votaciones", "Enmiendas", "Cómo funciona", "Método", "Ciudades", "Elecciones"],
    rodape: "Datos: Cámara de Diputados, Senado Federal y Portal de la Transparencia (datos abiertos). Los resultados son asociaciones estadísticas, no prueba de conducta individual.",
    sobre: "Sobre el proyecto y donaciones", codigo: "Código abierto", contato: "Contacto", idioma: "Idioma"
  }
};

// Idioma e caminho "sem idioma" de uma página: /en/camara -> ["en", "/camara"].
function separar(path) {
  const m = /^\/(en|es)(\/.*)$/.exec(path);
  return m ? [m[1], m[2]] : ["pt", path];
}

// Endereço público de uma página num idioma.
function endereco(idioma, base) {
  const limpo = base.replace(/\/index$/, "/").replace(/\.html$/, "");
  return SITE + (idioma === "pt" ? "" : `/${idioma}`) + (limpo === "/" && idioma !== "pt" ? "/" : limpo);
}

// Cabeçalho invisível de cada página: endereço canônico e as versões em outros
// idiomas (para o Google), descrição para buscadores e redes sociais, o idioma
// da página e o redirecionamento de quem chega pelos endereços antigos.
// Páginas de município só existem em português (são mais de 5 mil; ver ids_site.py).
const soPortugues = (base) => base.startsWith("/municipio/");

// Título, descrição e imagem de compartilhamento de cada página de parlamentar ou município.
// Os nomes vêm de ids.json; as imagens são geradas depois do build (publicar/cartoes.py).
function sobrePagina(idioma, base) {
  const nome = ids.nomes?.[base];
  if (!nome) return {imagem: `${SITE}/compartilhar/site-${idioma}.png`};
  const imagem = `${SITE}/compartilhar${base}.png`;
  if (base.startsWith("/municipio/")) {
    return {imagem, titulo: `Emendas parlamentares em ${nome}`,
      descricao: `Quanto chegou a ${nome} em emendas parlamentares desde 2019, quem mandou e de que tipo. Dados oficiais do Portal da Transparência.`};
  }
  const textos = {
    pt: [`${nome}: votos e emendas`, `Como ${nome} vota em relação ao governo e quanto foi pago nas emendas parlamentares que indicou, desde 2019.`],
    en: [`${nome}: votes and amendments`, `How ${nome} votes relative to the government and how much was paid in budget amendments they directed, since 2019.`],
    es: [`${nome}: votos y enmiendas`, `Cómo vota ${nome} en relación con el gobierno y cuánto se pagó en enmiendas parlamentarias que indicó, desde 2019.`]
  }[idioma];
  return {imagem, titulo: textos[0], descricao: textos[1]};
}

// Cabeçalho invisível de cada página: endereço canônico e as versões em outros
// idiomas (para o Google), descrição para buscadores e redes sociais, imagem de
// compartilhamento, o idioma da página e o redirecionamento de quem chega pelos
// endereços antigos.
function cabeca({title, path}) {
  const [idioma, base] = separar(path);
  const canonico = endereco(idioma, base);
  const pagina = sobrePagina(idioma, base);
  const titulo = `${pagina.titulo ?? title ?? ""}${pagina.titulo || title ? " | " : ""}Projeto Congresso`;
  const descricao = pagina.descricao ?? TEXTOS[idioma].descricao;
  const idiomas = soPortugues(base) ? ["pt"] : IDIOMAS;
  const alternativos = idiomas.map(
    (i) => `<link rel="alternate" hreflang="${i === "pt" ? "pt-BR" : i}" href="${endereco(i, base)}">`
  ).join("\n");
  const aspas = (x) => x.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
  return `<link rel="canonical" href="${canonico}">
${alternativos}
<link rel="alternate" hreflang="x-default" href="${endereco("pt", base)}">
<meta name="description" content="${aspas(descricao)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Projeto Congresso">
<meta property="og:title" content="${aspas(titulo)}">
<meta property="og:description" content="${aspas(descricao)}">
<meta property="og:url" content="${canonico}">
<meta property="og:image" content="${pagina.imagem}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<script>
  document.documentElement.lang = ${JSON.stringify({pt: "pt-BR", en: "en", es: "es"}[idioma])};
  ${pagina.titulo ? `document.title = ${JSON.stringify(titulo).replace(/</g, "\\u003c")};` : ""}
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
  // Links a partir da raiz do site (o Observable converte para relativos em cada página),
  // dentro do mesmo idioma.
  const raiz = idioma === "pt" ? "/" : `/${idioma}/`;
  const t = TEXTOS[idioma];
  const item = (href, texto) => `<a href="${raiz}${href}" class="${base === "/" + href ? "ativo" : ""}">${texto}</a>`;
  // Troca de idioma: a mesma página nos outros idiomas (endereços absolutos).
  // Página de município (só em português): os outros idiomas levam à lista de municípios.
  const destino = soPortugues(base) ? "/municipios" : base;
  const troca = IDIOMAS.map((i) => {
    const alvo = (i === "pt" ? "" : `/${i}`) + (i === "pt" ? base : destino).replace(/\/index$/, "/");
    return `<a href="${alvo}" lang="${i}" class="${i === idioma ? "ativo" : ""}">${i.toUpperCase()}</a>`;
  }).join("");
  return `<nav class="topo">
    <a class="marca" href="${raiz}" aria-label="${t.inicio}"><span class="marca-icone">◆</span><span class="marca-texto"> Projeto Congresso</span></a>
    <div class="menu">
      ${item("camara", t.menu[0])}
      ${item("senado", t.menu[1])}
      ${item("votacoes", t.menu[2])}
      ${item("emendas", t.menu[3])}
      ${item("municipios", t.menu[6])}
      ${item("eleicoes", t.menu[7])}
      ${item("metodologia", `<span class="longo">${t.menu[4]}</span><span class="curto">${t.menu[5]}</span>`)}
    </div>
    <div class="idiomas" aria-label="${t.idioma}">${troca}</div>
  </nav>`;
}

const rodape = ({path}) => {
  const [idioma, base] = separar(path);
  const t = TEXTOS[idioma];
  return `<div class="rodape">${t.rodape} ` +
    `<a href="${idioma === "pt" ? "/" : `/${idioma}/`}sobre">${t.sobre}</a> · ` +
    `<a href="https://github.com/gustavoaguiar-cmd/projeto-congresso">${t.codigo}</a> · ` +
    `<a href="mailto:${CONTATO}">${t.contato}</a></div>`;
};

// Páginas de cada deputado e senador, nos três idiomas.
const paginas = (prefixo) => [
  ...(ids.deputados ?? []).map((id) => `${prefixo}/deputado/${id}`),
  ...(ids.senadores ?? []).map((id) => `${prefixo}/senador/${id}`)
];
// Páginas de município, só em português: três idiomas passariam do limite de
// 20 mil arquivos por site do Cloudflare Pages.
const municipios = (ids.municipios ?? []).map((m) => `/municipio/${m}`);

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
  dynamicPaths: [...paginas(""), ...paginas("/en"), ...paginas("/es"), ...municipios]
};
