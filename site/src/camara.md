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
const busca = view(campoBusca(filtrados, {placeholder: "Nome do deputado", unidade: "deputados"}));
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

<p class="muted">${fmt(confiaveis.length)} deputados com pelo menos 50 votos comparáveis no período, incluindo suplentes que exerceram o mandato. Outros ${fmt(doPeriodo.length - confiaveis.length)} votaram pouco e ficam fora da lista, para não exibir um percentual instável. Partido: o mais recente do deputado no período. Mandatos: contados desde 1983. <a href="./metodologia">Como funciona</a>.</p>
