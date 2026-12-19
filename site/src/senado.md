---
title: Senado Federal
---

# Senado Federal

```js
import {rotuloGoverno, fmt} from "./components/glossario.js";
import {tabelaParlamentares} from "./components/listas.js";
import {barraFiltros, campoBusca} from "./components/filtros.js";
import {barrasPartidos} from "./components/graficos.js";
const resumo = FileAttachment("data/resumo.json").json();
const parlamentares = FileAttachment("data/senado_parlamentares.csv").csv({typed: true});
const partidos = FileAttachment("data/senado_partidos.csv").csv({typed: true});
```

```js
const governos = [...resumo.governos].reverse();
const governo = view(Inputs.radio(governos, {label: "Período", format: rotuloGoverno, value: governos[0]}));
```

```js
const doPeriodo = parlamentares.filter((d) => d.governo === governo.presidente);
const confiaveis = doPeriodo.filter((d) => !d.amostra_pequena);
```

Quase metade das votações do Senado é secreta (indicação de autoridades, por exemplo). Nelas o sistema registra só que o senador votou, não o sentido do voto, e elas ficam fora do cálculo.

## Por partido

<div class="card">${resize((width) => barrasPartidos(partidos.filter((d) => d.governo === governo.presidente), {width}))}</div>

## Cada senador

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
  <p><b>Por que mais de 81?</b> O Senado tem 81 cadeiras, mas ao longo de um mandato mais gente passa por elas. Quando um senador se afasta (para ser ministro ou secretário, por licença, renúncia ou morte), o suplente assume a cadeira e passa a votar.</p>
  <p>No período ${rotuloGoverno(governo)}, <b>${fmt(doPeriodo.length)} pessoas</b> votaram em plenário como senadores${hojeConhecido ? html`; <b>${fmt(doPeriodoHoje.length)}</b> delas estão no exercício do mandato hoje` : ""}. A lista mostra quem tem pelo menos 20 votos comparáveis com a orientação do governo, para o percentual não ficar instável.</p>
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
const busca = view(campoBusca(filtrados, {placeholder: "Nome do senador", unidade: ["senador", "senadores"]}));
```
```js
const ordenados = [...busca].sort((a, b) =>
  filtro.ordem === "% com o governo" ? b.pct_com_governo - a.pct_com_governo
  : filtro.ordem === "Estado" ? a.uf.localeCompare(b.uf) || a.nome.localeCompare(b.nome)
  : a.nome.localeCompare(b.nome)
);
display(ordenados.length
  ? tabelaParlamentares(ordenados, [
      ["nome", "Senador"], ["partido", "Partido"], ["uf", "Estado"],
      ["pct_com_governo", "% com o governo"], ["votos_comparaveis", "Votos comparáveis"],
      ["ausencias", "Ausências e licenças"], ["votos_secretos", "Votos secretos"]
    ], {link: (d) => `./senador/${d.senador_id}`})
  : html`<div class="vazio">Nenhum senador com esses filtros.</div>`);
```

<p class="muted">Partido: o mais recente do senador no período. <a href="./metodologia">Como funciona</a>.</p>
