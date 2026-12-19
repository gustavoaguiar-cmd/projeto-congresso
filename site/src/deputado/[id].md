---
title: Deputado
---

```js
import {tipoVotacao, tipoProjeto, alinhamento, explicar, rotuloGoverno, fmt} from "../components/glossario.js";
import {listaVotacoes} from "../components/listas.js";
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
    data: v.data,
    projetos: v.projetos,
    tipo: explicar(tipoProjeto, v.tipo_projeto),
    o_que: explicar(tipoVotacao, v.tipo_votacao),
    temas: v.temas ?? "—",
    ementa: v.ementa,
    voto,
    orient_governo: v.orient_governo,
    resultado: explicar(alinhamento, alin),
    governo: v.governo
  };
});
const assuntos = [...new Set(linhas.flatMap((d) => (d.temas === "—" ? [] : d.temas.split(" · "))))].sort();
```

```js
const filtro = view(Inputs.form({
  assunto: Inputs.select(["Todos", ...assuntos], {label: "Assunto"}),
  resultado: Inputs.select(["Todos", "Votou como o governo orientou", "Votou contra a orientação do governo"], {label: "Em relação ao governo"}),
  oQue: Inputs.select(["Todos", ...Object.values(tipoVotacao)], {label: "O que se votou"})
}));
```

```js
const filtradas = linhas
  .filter((d) => filtro.assunto === "Todos" || d.temas.includes(filtro.assunto))
  .filter((d) => filtro.resultado === "Todos" || d.resultado === filtro.resultado)
  .filter((d) => filtro.oQue === "Todos" || d.o_que === filtro.oQue);
const busca = view(Inputs.search(filtradas, {placeholder: "Buscar projeto ou palavra da ementa", format: (n) => `${fmt(n)} votos`}));
```

Toque em uma votação para abrir o resumo completo. Verde: votou como o governo orientou; vermelho: votou contra.

```js
display(listaVotacoes(busca, {comVoto: true, limite: 300}));
```

<p class="muted">Votações nominais do plenário desde 2019. "O que se votou" e "Tipo de proposta" estão explicados em linguagem simples; veja a <a href="../metodologia">metodologia</a>.</p>
