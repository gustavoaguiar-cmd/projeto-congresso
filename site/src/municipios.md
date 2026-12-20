---
title: Emendas por município
---

# Quanto chegou à sua cidade

<p class="lead">Emendas parlamentares pagas desde 2019 em cada município do Brasil: o total, o valor por habitante e, na página de cada cidade, quem mandou o dinheiro e de que tipo de emenda.</p>

```js
import {barraFiltros, campoBusca} from "./components/filtros.js";
import {tabelaParlamentares} from "./components/listas.js";
import {reais} from "./components/emendas.js";
const municipios = FileAttachment("data/municipios.csv").csv({typed: true});
```

```js
const ufs = [...new Set(municipios.map((d) => d.uf))].sort();
const filtro = view(barraFiltros({
  uf: Inputs.select(["Todos", ...ufs], {label: "Estado"}),
  ordem: Inputs.select(["total", "habitante", "nome"],
    {label: "Ordenar por", format: (k) => ({total: "Total pago", habitante: "Por habitante", nome: "Nome"})[k]})
}));
```

```js
const chave = {total: (d) => -d.total, habitante: (d) => -(d.por_habitante ?? 0)};
const filtrados = municipios
  .filter((d) => filtro.uf === "Todos" || d.uf === filtro.uf)
  .sort(filtro.ordem === "nome"
    ? (a, b) => a.nome.localeCompare(b.nome, "pt-BR")
    : (a, b) => chave[filtro.ordem](a) - chave[filtro.ordem](b));
const busca = view(campoBusca(filtrados, {placeholder: "Nome da cidade", unidade: ["município", "municípios"]}));
```

```js
const porHab = (v) => (v == null ? "—" : `R$ ${v.toLocaleString("pt-BR", {minimumFractionDigits: 2, maximumFractionDigits: 2})}`);
display(busca.length
  ? tabelaParlamentares(busca.map((d) => ({...d, total_txt: reais(d.total), hab_txt: porHab(d.por_habitante),
      posicao: `${d.posicao_uf}º de ${d.municipios_uf}`})), [
      ["nome", "Município"], ["uf", "Estado"], ["total_txt", "Total pago"], ["hab_txt", "Por habitante"],
      ["posicao", "Posição no estado"]
    ], {limite: 200, link: (d) => `/municipio/${d.endereco}`})
  : html`<div class="vazio">Nenhum município com esse nome.</div>`);
```

<p class="muted">Todas as emendas (individuais, de bancada, de comissão e de relator), pelo valor efetivamente pago no município, segundo o Portal da Transparência. Pagamentos ao governo do estado ou a órgãos estaduais não entram na conta das cidades. A posição no estado é pelo valor por habitante, com a estimativa de população mais recente do IBGE. As páginas de cada município estão em português. <a href="./metodologia">Como funciona</a>.</p>
