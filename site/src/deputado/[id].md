---
title: Deputado
---

```js
import {tipoVotacao, tipoProjeto, alinhamento, explicar, rotuloGoverno, fmt} from "../components/glossario.js";
const dep = FileAttachment(`../data/deputados/${observable.params.id}.json`).json();
const votacoes = FileAttachment("../data/votacoes.json").json();
const resumo = FileAttachment("../data/resumo.json").json();
```

```js
const atual = dep.por_governo.at(-1);
const rotulo = (presidente) => rotuloGoverno(resumo.governos.find((g) => g.presidente === presidente));
```

# ${dep.nome}

<p class="muted">${atual.partido} · ${dep.uf} · ${fmt(dep.mandatos)} mandato(s) na Câmara desde 1983 · <a href="../camara">voltar à lista</a></p>

<div class="grid grid-cols-2">
${dep.por_governo.map((g) => html`<div class="card">
  <h2>${rotulo(g.governo)}</h2>
  <span class="big">${fmt(g.pct_com_governo)}%</span>
  <p>dos votos iguais à orientação do governo, em ${fmt(g.votos_comparaveis)} votos comparáveis · partido ${g.partido} · presença aprox. ${fmt(g.pct_presenca)}%${g.amostra_pequena ? " · poucos votos: percentual instável" : ""}</p>
</div>`)}
</div>

## Como votou, projeto por projeto

```js
// Junta cada voto (código da votação + voto) com os detalhes da votação.
const linhas = dep.votos.map(([id, voto, alin]) => {
  const v = votacoes[id] ?? {};
  return {
    data: new Date(v.data + "T12:00"),
    projeto: v.projetos,
    tipo: explicar(tipoProjeto, v.tipo_projeto),
    o_que: explicar(tipoVotacao, v.tipo_votacao),
    assunto: v.temas ?? "—",
    ementa: v.ementa,
    voto,
    governo_orientou: v.orient_governo ?? "—",
    resultado: explicar(alinhamento, alin),
    governo: v.governo
  };
});
const assuntos = [...new Set(linhas.flatMap((d) => (d.assunto === "—" ? [] : d.assunto.split(" · "))))].sort();
```

<div class="grid grid-cols-3">

```js
const assunto = view(Inputs.select(["Todos", ...assuntos], {label: "Assunto"}));
```

```js
const resultado = view(Inputs.select(
  ["Todos", "Votou como o governo orientou", "Votou contra a orientação do governo"],
  {label: "Em relação ao governo"}
));
```

```js
const oQue = view(Inputs.select(["Todos", ...Object.values(tipoVotacao)], {label: "O que se votou"}));
```

</div>

```js
const filtradas = linhas
  .filter((d) => assunto === "Todos" || d.assunto.includes(assunto))
  .filter((d) => resultado === "Todos" || d.resultado === resultado)
  .filter((d) => oQue === "Todos" || d.o_que === oQue);
const busca = view(Inputs.search(filtradas, {placeholder: "Buscar projeto ou palavra da ementa", format: (n) => `${fmt(n)} votos`}));
```

Clique em uma linha para ver o resumo completo logo abaixo da tabela.

```js
const selecionado = view(Inputs.table(busca, {
  multiple: false,
  columns: ["data", "projeto", "tipo", "o_que", "assunto", "ementa", "voto", "governo_orientou", "resultado"],
  header: {
    data: "Data", projeto: "Projeto", tipo: "Tipo de proposta", o_que: "O que se votou",
    assunto: "Assunto", ementa: "Resumo do projeto", voto: "Voto", governo_orientou: "Governo orientou",
    resultado: "Em relação ao governo"
  },
  format: {data: (d) => d.toLocaleDateString("pt-BR")},
  width: {ementa: 320, projeto: 150, o_que: 200, assunto: 180, resultado: 200},
  locale: "pt-BR",
  rows: 25
}));
```

```js
selecionado
  ? html`<div class="card">
      <h2>${selecionado.projeto} · ${selecionado.data.toLocaleDateString("pt-BR")}</h2>
      <p><b>O que se votou:</b> ${selecionado.o_que}<br>
         <b>Tipo de proposta:</b> ${selecionado.tipo}<br>
         <b>Assunto:</b> ${selecionado.assunto}</p>
      <p><b>Resumo do projeto:</b> ${selecionado.ementa ?? "—"}</p>
      <p><b>Voto de ${dep.nome}:</b> ${selecionado.voto} · <b>Governo orientou:</b> ${selecionado.governo_orientou} ·
         <b>Resultado:</b> ${selecionado.resultado}</p>
    </div>`
  : html`<p class="muted">Nenhum voto selecionado.</p>`
```

<p class="muted">Votações nominais do plenário desde 2019. "O que se votou" e "Tipo de proposta" estão explicados em linguagem simples; veja a <a href="../metodologia">metodologia</a>.</p>
