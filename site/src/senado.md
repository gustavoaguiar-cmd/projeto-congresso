---
title: Senado Federal
---

# Senado Federal

```js
const parlamentares = FileAttachment("data/senado_parlamentares.csv").csv({typed: true});
const partidos = FileAttachment("data/senado_partidos.csv").csv({typed: true});
const governos = [...new Set(parlamentares.map((d) => d.governo))].sort().reverse();
```

```js
const governo = view(Inputs.radio(governos, {label: "Governo", value: governos[0]}));
```

```js
const doPeriodo = parlamentares.filter((d) => d.governo === governo);
const confiaveis = doPeriodo.filter((d) => !d.amostra_pequena);
const busca = view(Inputs.search(confiaveis, {placeholder: "Buscar por nome, partido ou UF"}));
```

Quase metade das votações do Senado é secreta (indicação de autoridades, por exemplo). Nelas o sistema registra só que o senador votou, não o sentido do voto, e elas ficam fora do cálculo.

## Por partido

```js
Plot.plot({
  marginLeft: 110,
  height: partidos.filter((d) => d.governo === governo).length * 22 + 40,
  x: {domain: [0, 100], label: "% de votos iguais à orientação do governo", grid: true},
  y: {label: null},
  marks: [
    Plot.barX(partidos.filter((d) => d.governo === governo),
      {x: "pct_medio", y: "partido", sort: {y: "-x"}, fill: "var(--theme-foreground-focus)", tip: true}),
    Plot.ruleX([0])
  ]
})
```

## Cada senador

```js
Inputs.table(busca, {
  columns: ["nome", "partido", "uf", "pct_com_governo", "votos_comparaveis", "ausencias", "votos_secretos"],
  header: {
    nome: "Senador", partido: "Partido", uf: "UF", pct_com_governo: "% com o governo",
    votos_comparaveis: "Votos comparáveis", ausencias: "Ausências e licenças", votos_secretos: "Votos secretos"
  },
  sort: "pct_com_governo", reverse: true, rows: 25
})
```

<p class="muted">Senadores com menos de 20 votos comparáveis no período ficam fora da lista. <a href="./metodologia">Metodologia</a>.</p>
