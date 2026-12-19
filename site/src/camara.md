---
title: Câmara dos Deputados
---

# Câmara dos Deputados

```js
const parlamentares = FileAttachment("data/camara_parlamentares.csv").csv({typed: true});
const partidos = FileAttachment("data/camara_partidos.csv").csv({typed: true});
```

```js
const legislatura = view(Inputs.radio(
  new Map([["57 (2023–2027) · governo Lula", 57], ["56 (2019–2023) · governo Bolsonaro", 56]]),
  {label: "Legislatura", value: 57}
));
```

```js
const doPeriodo = parlamentares.filter((d) => d.legislatura === legislatura);
const confiaveis = doPeriodo.filter((d) => !d.amostra_pequena);
const busca = view(Inputs.search(confiaveis, {placeholder: "Buscar por nome, partido ou UF"}));
```

## Por partido

```js
Plot.plot({
  marginLeft: 110,
  height: partidos.filter((d) => d.legislatura === legislatura).length * 22 + 40,
  x: {domain: [0, 100], label: "% de votos iguais à orientação do governo", grid: true},
  y: {label: null},
  marks: [
    Plot.barX(partidos.filter((d) => d.legislatura === legislatura),
      {x: "pct_medio", y: "partido", sort: {y: "-x"}, fill: "var(--theme-foreground-focus)", tip: true}),
    Plot.ruleX([0])
  ]
})
```

## Cada deputado

${confiaveis.length} deputados com pelo menos 50 votos comparáveis. Outros ${doPeriodo.length - confiaveis.length} votaram pouco (suplentes por pouco tempo, por exemplo) e ficam fora da lista para não exibir um percentual instável.

```js
Inputs.table(busca, {
  columns: ["nome", "partido", "uf", "pct_com_governo", "votos_comparaveis", "pct_presenca", "mandatos"],
  header: {
    nome: "Deputado", partido: "Partido", uf: "UF",
    pct_com_governo: "% com o governo", votos_comparaveis: "Votos comparáveis",
    pct_presenca: "Presença aprox. (%)", mandatos: "Mandatos desde 1983"
  },
  sort: "pct_com_governo", reverse: true, rows: 25
})
```

<p class="muted">Partido: o mais recente do deputado na legislatura. Presença: votos registrados ÷ votações nominais ocorridas enquanto ele votava (aproximação). <a href="./metodologia">Metodologia</a>.</p>
