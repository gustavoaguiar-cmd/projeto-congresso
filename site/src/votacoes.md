---
title: Votações da Câmara
---

# Votações nominais da Câmara

Cada votação nominal do plenário, com o projeto votado, a orientação do governo e quantos deputados a seguiram.

```js
const votacoes = FileAttachment("data/camara_votacoes.csv").csv({typed: true});
```

```js
const tipo = view(Inputs.select(["todos", "mérito", "urgência", "emenda", "destaque", "requerimento"], {label: "Tipo"}));
```

```js
const filtradas = tipo === "todos" ? votacoes : votacoes.filter((d) => d.tipo_votacao === tipo);
const busca = view(Inputs.search(filtradas, {placeholder: "Buscar projeto ou tema (ex.: PL 2338, PEC, saúde)"}));
```

```js
Inputs.table(busca, {
  columns: ["data", "projetos", "ementa", "tipo_votacao", "orient_governo", "votosSim", "votosNao", "pct_seguiu"],
  header: {
    data: "Data", projetos: "Projeto", ementa: "Ementa", tipo_votacao: "Tipo",
    orient_governo: "Governo orientou", votosSim: "Sim", votosNao: "Não", pct_seguiu: "% que seguiu o governo"
  },
  format: {data: (d) => d.toLocaleDateString("pt-BR", {timeZone: "UTC"})},
  width: {ementa: 320, projetos: 160},
  rows: 25
})
```

<p class="muted">Tipo classificado pelo texto da descrição da votação (aproximação). Quando a orientação do governo não foi registrada, usa-se o voto do Líder do Governo, marcado como inferida no conjunto de dados.</p>
