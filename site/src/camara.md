---
title: Câmara dos Deputados
---

# Câmara dos Deputados

```js
import {rotuloGoverno, fmt} from "./components/glossario.js";
import {tabelaParlamentares} from "./components/listas.js";
const resumo = FileAttachment("data/resumo.json").json();
const parlamentares = FileAttachment("data/camara_parlamentares.csv").csv({typed: true});
const partidos = FileAttachment("data/camara_partidos.csv").csv({typed: true});
```

```js
// Governos do mais recente ao mais antigo, com rótulo "2023–2026 · governo Lula".
const governos = [...resumo.governos].reverse();
const governo = view(Inputs.radio(governos, {
  label: "Período",
  format: rotuloGoverno,
  value: governos[0]
}));
```

```js
const doPeriodo = parlamentares.filter((d) => d.governo === governo.presidente);
const confiaveis = doPeriodo.filter((d) => !d.amostra_pequena);
const listaPartidos = [...new Set(confiaveis.map((d) => d.partido))].sort();
const listaUFs = [...new Set(confiaveis.map((d) => d.uf))].sort();
```

## Por partido

Média do % de votos iguais à orientação do governo, entre os deputados de cada partido.

```js
const dadosPartidos = partidos.filter((d) => d.governo === governo.presidente);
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

## Cada deputado

Escolha um partido ou estado, ou busque pelo nome. Clique no nome para ver como o deputado votou em cada projeto.

```js
const filtro = view(Inputs.form({
  partido: Inputs.select(["Todos", ...listaPartidos], {label: "Partido"}),
  uf: Inputs.select(["Todos", ...listaUFs], {label: "Estado"}),
  ordem: Inputs.select(["% com o governo", "Estado", "Nome"], {label: "Ordenar por"})
}));
```

```js
const filtrados = confiaveis
  .filter((d) => filtro.partido === "Todos" || d.partido === filtro.partido)
  .filter((d) => filtro.uf === "Todos" || d.uf === filtro.uf);
const busca = view(Inputs.search(filtrados, {
  placeholder: "Buscar pelo nome",
  format: (n) => `${fmt(n)} deputados`
}));
```

```js
// Ordena conforme a escolha: % (maior primeiro), estado ou nome (A a Z).
const ordenados = [...busca].sort((a, b) =>
  filtro.ordem === "% com o governo" ? b.pct_com_governo - a.pct_com_governo
  : filtro.ordem === "Estado" ? a.uf.localeCompare(b.uf) || a.nome.localeCompare(b.nome)
  : a.nome.localeCompare(b.nome)
);
display(tabelaParlamentares(ordenados, [
  ["nome", "Deputado"], ["partido", "Partido"], ["uf", "Estado"],
  ["pct_com_governo", "% com o governo"], ["votos_comparaveis", "Votos comparáveis"],
  ["pct_presenca", "Presença aprox. (%)"], ["mandatos", "Mandatos desde 1983"]
], {link: (d) => `./deputado/${d.deputado_id}`}));
```

<p class="muted">${fmt(confiaveis.length)} deputados com pelo menos 50 votos comparáveis no período (inclui suplentes que exerceram o mandato). Outros ${fmt(doPeriodo.length - confiaveis.length)} votaram pouco e ficam fora da lista, para não exibir um percentual instável. Partido: o mais recente do deputado no período. <a href="./metodologia">Metodologia</a>.</p>
