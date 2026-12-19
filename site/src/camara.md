---
title: Câmara dos Deputados
---

# Câmara dos Deputados

```js
import {rotuloGoverno, fmt} from "./components/glossario.js";
import {tabelaParlamentares} from "./components/listas.js";
import {barraFiltros, campoBusca} from "./components/filtros.js";
import {barrasPartidos} from "./components/graficos.js";
const resumo = FileAttachment("data/resumo.json").json();
const parlamentares = FileAttachment("data/camara_parlamentares.csv").csv({typed: true});
const partidos = FileAttachment("data/camara_partidos.csv").csv({typed: true});
```

```js
const governos = [...resumo.governos].reverse();
const governo = view(Inputs.radio(governos, {label: "Período", format: rotuloGoverno, value: governos[0]}));
```

```js
const doPeriodo = parlamentares.filter((d) => d.governo === governo.presidente);
const confiaveis = doPeriodo.filter((d) => !d.amostra_pequena);
```

## Por partido

Média do % de votos iguais à orientação do governo, entre os deputados de cada partido.

<div class="card">${resize((width) => barrasPartidos(partidos.filter((d) => d.governo === governo.presidente), {width}))}</div>

## Cada deputado

Filtre por partido ou estado, ou busque pelo nome. Toque no nome para ver todos os votos do deputado.

```js
const hojeConhecido = parlamentares.some((d) => d.em_exercicio);
const atual = governo === governos[0];
const quem = view(Inputs.radio(
  hojeConhecido ? ["Em exercício hoje", "Todos que exerceram o mandato no período"] : ["Todos que exerceram o mandato no período"],
  {label: "Mostrar", value: hojeConhecido && atual ? "Em exercício hoje" : "Todos que exerceram o mandato no período"}
));
```

```js
const doPeriodoHoje = doPeriodo.filter((d) => d.em_exercicio);
display(html`<div class="explica">
  <p><b>Por que mais de 513?</b> A Câmara tem 513 cadeiras, mas ao longo de um mandato mais gente passa por elas. Quando um deputado se afasta (para ser ministro ou secretário, por licença, renúncia ou morte), o suplente assume a cadeira e passa a votar.</p>
  <p>No período ${rotuloGoverno(governo)}, <b>${fmt(doPeriodo.length)} pessoas</b> votaram em plenário como deputados${hojeConhecido ? html`; <b>${fmt(doPeriodoHoje.length)}</b> delas estão no exercício do mandato hoje` : ""}. A lista mostra quem tem pelo menos 50 votos comparáveis com a orientação do governo, para o percentual não ficar instável.</p>
</div>`);
```

```js
const base = quem === "Em exercício hoje" ? confiaveis.filter((d) => d.em_exercicio) : confiaveis;
const filtro = view(barraFiltros({
  partido: Inputs.select(["Todos", ...new Set(base.map((d) => d.partido).sort())], {label: "Partido"}),
  uf: Inputs.select(["Todos", ...new Set(base.map((d) => d.uf).sort())], {label: "Estado"}),
  ordem: Inputs.select(["% com o governo", "Estado", "Nome"], {label: "Ordenar por"})
}));
```

```js
const filtrados = base
  .filter((d) => filtro.partido === "Todos" || d.partido === filtro.partido)
  .filter((d) => filtro.uf === "Todos" || d.uf === filtro.uf);
const busca = view(campoBusca(filtrados, {placeholder: "Nome do deputado", unidade: ["deputado", "deputados"]}));
```
```js
const ordenados = [...busca].sort((a, b) =>
  filtro.ordem === "% com o governo" ? b.pct_com_governo - a.pct_com_governo
  : filtro.ordem === "Estado" ? a.uf.localeCompare(b.uf) || a.nome.localeCompare(b.nome)
  : a.nome.localeCompare(b.nome)
);
display(ordenados.length
  ? tabelaParlamentares(ordenados, [
      ["nome", "Deputado"], ["partido", "Partido"], ["uf", "Estado"],
      ["pct_com_governo", "% com o governo"], ["votos_comparaveis", "Votos comparáveis"],
      ["pct_presenca", "Presença aprox. (%)"], ["mandatos", "Mandatos"]
    ], {link: (d) => `./deputado/${d.deputado_id}`})
  : html`<div class="vazio">Nenhum deputado com esses filtros.</div>`);
```

<p class="muted">Partido: o mais recente do deputado no período. Mandatos: contados desde 1983. Presença aproximada: votos registrados ÷ votações do período em que a pessoa estava na Câmara. <a href="./metodologia">Como funciona</a>.</p>
