---
title: Senado Federal
---

# Senado Federal

```js
import {rotuloGoverno, fmt} from "./components/glossario.js";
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

<div class="grid grid-cols-3">

```js
const partido = view(Inputs.select(["Todos", ...new Set(confiaveis.map((d) => d.partido).sort())], {label: "Partido"}));
```

```js
const uf = view(Inputs.select(["Todos", ...new Set(confiaveis.map((d) => d.uf).sort())], {label: "Estado"}));
```

```js
const ordem = view(Inputs.select(["% com o governo", "Estado", "Nome"], {label: "Ordenar por"}));
```

</div>

```js
const filtrados = confiaveis
  .filter((d) => partido === "Todos" || d.partido === partido)
  .filter((d) => uf === "Todos" || d.uf === uf);
const busca = view(Inputs.search(filtrados, {placeholder: "Buscar pelo nome", format: (n) => `${fmt(n)} senadores`}));
```

```js
const chaves = {"% com o governo": "pct_com_governo", "Estado": "uf", "Nome": "nome"};
Inputs.table(busca, {
  columns: ["nome", "partido", "uf", "pct_com_governo", "votos_comparaveis", "ausencias", "votos_secretos"],
  header: {
    nome: "Senador", partido: "Partido", uf: "Estado", pct_com_governo: "% com o governo",
    votos_comparaveis: "Votos comparáveis", ausencias: "Ausências e licenças", votos_secretos: "Votos secretos"
  },
  sort: chaves[ordem],
  reverse: ordem === "% com o governo",
  locale: "pt-BR",
  rows: 30
})
```

<p class="muted">Senadores com menos de 20 votos comparáveis no período ficam fora da lista. <a href="./metodologia">Metodologia</a>.</p>
