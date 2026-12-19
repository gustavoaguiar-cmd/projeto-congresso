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
const filtro = view(barraFiltros({
  partido: Inputs.select(["Todos", ...new Set(confiaveis.map((d) => d.partido).sort())], {label: "Partido"}),
  uf: Inputs.select(["Todos", ...new Set(confiaveis.map((d) => d.uf).sort())], {label: "Estado"}),
  ordem: Inputs.select(["% com o governo", "Estado", "Nome"], {label: "Ordenar por"})
}));
```

```js
const filtrados = confiaveis
  .filter((d) => filtro.partido === "Todos" || d.partido === filtro.partido)
  .filter((d) => filtro.uf === "Todos" || d.uf === filtro.uf);
const busca = view(campoBusca(filtrados, {placeholder: "Nome do senador", unidade: "senadores"}));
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
    ])
  : html`<div class="vazio">Nenhum senador com esses filtros.</div>`);
```

<p class="muted">Senadores com menos de 20 votos comparáveis no período ficam fora da lista. <a href="./metodologia">Como funciona</a>.</p>
