---
title: Senado Federal
---

# Senado Federal

```js
import {rotuloGoverno, fmt} from "./components/glossario.js";
import {tabelaParlamentares} from "./components/listas.js";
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
const dadosPartidos = partidos.filter((d) => d.governo === governo.presidente);
```

Quase metade das votações do Senado é secreta (indicação de autoridades, por exemplo). Nelas o sistema registra só que o senador votou, não o sentido do voto, e elas ficam fora do cálculo.

## Por partido

```js
display(resize((width) => Plot.plot({
  width,
  marginLeft: 110,
  height: dadosPartidos.length * 24 + 40,
  x: {domain: [0, 100], label: "% de votos iguais à orientação do governo", grid: true},
  y: {label: null},
  marks: [
    Plot.barX(dadosPartidos, {x: "pct_medio", y: "partido", sort: {y: "-x"}, fill: "#3b5bdb", tip: true}),
    Plot.text(dadosPartidos, {x: "pct_medio", y: "partido", text: (d) => fmt(d.pct_medio), dx: 18}),
    Plot.ruleX([0])
  ]
})));
```

## Cada senador

```js
const filtro = view(Inputs.form({
  partido: Inputs.select(["Todos", ...new Set(confiaveis.map((d) => d.partido).sort())], {label: "Partido"}),
  uf: Inputs.select(["Todos", ...new Set(confiaveis.map((d) => d.uf).sort())], {label: "Estado"}),
  ordem: Inputs.select(["% com o governo", "Estado", "Nome"], {label: "Ordenar por"})
}));
```

```js
const filtrados = confiaveis
  .filter((d) => filtro.partido === "Todos" || d.partido === filtro.partido)
  .filter((d) => filtro.uf === "Todos" || d.uf === filtro.uf);
const busca = view(Inputs.search(filtrados, {placeholder: "Buscar pelo nome", format: (n) => `${fmt(n)} senadores`}));
```

```js
const ordenados = [...busca].sort((a, b) =>
  filtro.ordem === "% com o governo" ? b.pct_com_governo - a.pct_com_governo
  : filtro.ordem === "Estado" ? a.uf.localeCompare(b.uf) || a.nome.localeCompare(b.nome)
  : a.nome.localeCompare(b.nome)
);
display(tabelaParlamentares(ordenados, [
  ["nome", "Senador"], ["partido", "Partido"], ["uf", "Estado"],
  ["pct_com_governo", "% com o governo"], ["votos_comparaveis", "Votos comparáveis"],
  ["ausencias", "Ausências e licenças"], ["votos_secretos", "Votos secretos"]
]));
```

<p class="muted">Senadores com menos de 20 votos comparáveis no período ficam fora da lista. <a href="./metodologia">Metodologia</a>.</p>
