---
title: Votações da Câmara
---

# Votações da Câmara

Cada votação nominal do plenário desde 2019: o projeto, o assunto, o que exatamente foi votado, a orientação do governo e quantos deputados a seguiram.

```js
import {tipoVotacao, tipoProjeto, explicar, fmt} from "./components/glossario.js";
import {listaVotacoes} from "./components/listas.js";
import {barraFiltros, campoBusca} from "./components/filtros.js";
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

<details class="cartao">
<summary><b>O que significa cada tipo de votação?</b></summary>

- **Texto principal do projeto:** a votação que aprova ou rejeita o projeto em si.
- **Pedido de urgência:** decide se o projeto pula etapas (como as comissões) e vai direto ao plenário. Aprovar a urgência não aprova o projeto.
- **Mudança proposta ao texto (emenda):** altera uma parte do projeto.
- **Trecho votado à parte (destaque):** um ponto do texto é separado e votado sozinho, para ser mantido ou retirado.
- **Pedido sobre o andamento (requerimento):** adiar, retirar de pauta, encerrar a discussão e outros pedidos de procedimento.

</details>

```js
const filtro = view(barraFiltros({
  oQue: Inputs.select(["Todos", ...Object.values(tipoVotacao)], {label: "O que se votou"}),
  assunto: Inputs.select(["Todos", ...assuntos], {label: "Assunto"})
}));
```

```js
const filtradas = votacoes
  .filter((d) => filtro.oQue === "Todos" || d.o_que === filtro.oQue)
  .filter((d) => filtro.assunto === "Todos" || d.temas.includes(filtro.assunto));
const busca = view(campoBusca(filtradas, {placeholder: "Projeto ou palavra (ex.: PL 2338, PEC, saúde)", unidade: ["votação", "votações"]}));
```

Toque em uma votação para abrir o resumo completo.

```js
display(busca.length ? listaVotacoes(busca) : html`<div class="vazio">Nenhuma votação com esses filtros.</div>`);
```

<p class="muted">O tipo de votação é identificado pelo texto da descrição oficial (aproximação). O assunto vem da classificação temática da própria Câmara. Quando a orientação do governo não foi registrada, usa-se o voto do Líder do Governo.</p>
