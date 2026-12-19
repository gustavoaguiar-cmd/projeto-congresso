---
title: Deputado
---

```js
import {tipoVotacao, tipoProjeto, alinhamento, explicar, rotuloGoverno, fmt} from "../components/glossario.js";
import {listaVotacoes} from "../components/listas.js";
import {barraFiltros, campoBusca} from "../components/filtros.js";
const dep = FileAttachment(`../data/deputados/${observable.params.id}.json`).json();
const votacoes = FileAttachment("../data/votacoes.json").json();
const resumo = FileAttachment("../data/resumo.json").json();
```

```js
const atual = dep.por_governo.at(-1);
const rotulo = (presidente) => rotuloGoverno(resumo.governos.find((g) => g.presidente === presidente));
```

<p class="muted"><a href="../camara">← Câmara dos Deputados</a></p>

# ${dep.nome}

<div class="chips">
  <span class="chip">${atual.partido}</span>
  <span class="chip">${dep.uf}</span>
  <span class="chip">${fmt(dep.mandatos)} mandato(s) desde 1983</span>
</div>

<div class="cartoes">
${dep.por_governo.map((g) => html`<div class="cartao">
  <div class="numero" style="border:none;padding:0">
    <div class="rotulo">${rotulo(g.governo)}</div>
    <div class="valor">${fmt(g.pct_com_governo)}%</div>
  </div>
  <div class="barra"><span style=${`width:${g.pct_com_governo ?? 0}%`}></span></div>
  <p>dos votos iguais à orientação do governo, em ${fmt(g.votos_comparaveis)} votos comparáveis. Partido no período: ${g.partido}. Presença aproximada: ${fmt(g.pct_presenca)}%.${g.amostra_pequena ? " Poucos votos: percentual instável." : ""}</p>
</div>`)}
</div>

## Como votou, projeto por projeto

```js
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
    resultado: explicar(alinhamento, alin)
  };
});
const assuntos = [...new Set(linhas.flatMap((d) => (d.temas === "—" ? [] : d.temas.split(" · "))))].sort();
```

```js
const filtro = view(barraFiltros({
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
const busca = view(campoBusca(filtradas, {placeholder: "Projeto ou palavra da ementa", unidade: ["voto", "votos"]}));
```

Toque em uma votação para abrir o resumo. Verde: votou como o governo orientou. Vermelho: votou contra.

```js
display(busca.length ? listaVotacoes(busca, {comVoto: true, limite: 300}) : html`<div class="vazio">Nenhum voto com esses filtros.</div>`);
```

<p class="muted">Votações nominais do plenário desde 2019. <a href="../metodologia">Como funciona</a>.</p>
