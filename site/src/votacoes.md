---
title: Votações da Câmara
---

# Votações nominais da Câmara

Cada votação nominal do plenário desde 2019: o projeto, o assunto, o que exatamente foi votado, a orientação do governo e quantos deputados a seguiram.

```js
import {tipoVotacao, tipoProjeto, explicar, fmt} from "./components/glossario.js";
const brutas = FileAttachment("data/camara_votacoes.csv").csv({typed: true});
```

```js
const votacoes = brutas.map((d) => ({
  ...d,
  o_que: explicar(tipoVotacao, d.tipo_votacao),
  tipo: explicar(tipoProjeto, d.tipo_projeto),
  temas: d.temas ?? "—"
}));
const assuntos = [...new Set(votacoes.flatMap((d) => (d.temas === "—" ? [] : d.temas.split(" · "))))].sort();
```

<details>
<summary>O que significa cada tipo de votação?</summary>

- **Texto principal do projeto:** a votação que aprova ou rejeita o projeto em si.
- **Pedido de urgência:** decide se o projeto pula etapas (como as comissões) e vai direto ao plenário. Aprovar a urgência não aprova o projeto.
- **Mudança proposta ao texto (emenda):** altera uma parte do projeto.
- **Trecho votado à parte (destaque):** um ponto do texto é separado e votado sozinho, para ser mantido ou retirado.
- **Pedido sobre o andamento (requerimento):** adiar, retirar de pauta, encerrar a discussão e outros pedidos de procedimento.

</details>

<div class="grid grid-cols-2">

```js
const oQue = view(Inputs.select(["Todos", ...Object.values(tipoVotacao)], {label: "O que se votou"}));
```

```js
const assunto = view(Inputs.select(["Todos", ...assuntos], {label: "Assunto"}));
```

</div>

```js
const filtradas = votacoes
  .filter((d) => oQue === "Todos" || d.o_que === oQue)
  .filter((d) => assunto === "Todos" || d.temas.includes(assunto));
const busca = view(Inputs.search(filtradas, {placeholder: "Buscar projeto ou palavra (ex.: PL 2338, PEC, saúde)", format: (n) => `${fmt(n)} votações`}));
```

Clique em uma linha para ver o resumo completo logo abaixo da tabela.

```js
const selecionada = view(Inputs.table(busca, {
  multiple: false,
  columns: ["data", "projetos", "tipo", "o_que", "temas", "ementa", "orient_governo", "votosSim", "votosNao", "pct_seguiu"],
  header: {
    data: "Data", projetos: "Projeto", tipo: "Tipo de proposta", o_que: "O que se votou", temas: "Assunto",
    ementa: "Resumo do projeto", orient_governo: "Governo orientou", votosSim: "Sim", votosNao: "Não",
    pct_seguiu: "% que seguiu o governo"
  },
  format: {data: (d) => d.toLocaleDateString("pt-BR", {timeZone: "UTC"})},
  width: {ementa: 320, projetos: 160, o_que: 200, temas: 180},
  locale: "pt-BR",
  rows: 25
}));
```

```js
// Detalhe da votação escolhida, com o texto inteiro (na tabela ele aparece cortado).
selecionada
  ? html`<div class="card">
      <h2>${selecionada.projetos} · ${selecionada.data.toLocaleDateString("pt-BR", {timeZone: "UTC"})}</h2>
      <p><b>O que se votou:</b> ${selecionada.o_que}<br>
         <b>Tipo de proposta:</b> ${selecionada.tipo}<br>
         <b>Assunto:</b> ${selecionada.temas}</p>
      <p><b>Resumo do projeto:</b> ${selecionada.ementa ?? "—"}</p>
      <p><b>Governo orientou:</b> ${selecionada.orient_governo ?? "não orientou"} ·
         <b>Placar:</b> ${fmt(selecionada.votosSim)} Sim × ${fmt(selecionada.votosNao)} Não ·
         <b>Seguiram o governo:</b> ${fmt(selecionada.pct_seguiu)}% dos deputados</p>
    </div>`
  : html`<p class="muted">Nenhuma votação selecionada.</p>`
```

<p class="muted">O tipo de votação é identificado pelo texto da descrição oficial (aproximação). O assunto vem da classificação temática da própria Câmara. Quando a orientação do governo não foi registrada, usa-se o voto do Líder do Governo.</p>
