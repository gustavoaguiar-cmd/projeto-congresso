---
title: Emendas parlamentares
---

# Emendas e votos

<p class="lead">Emenda parlamentar é o dinheiro do Orçamento da União que cada deputado e senador indica para um município, um estado ou uma entidade. Aqui você vê quanto foi pago a cada um e se os pagamentos andam junto com os votos a favor do governo.</p>

```js
import {rotuloGoverno, fmt} from "./components/glossario.js";
import {tabelaParlamentares} from "./components/listas.js";
import {barraFiltros, campoBusca} from "./components/filtros.js";
const resumo = FileAttachment("data/resumo.json").json();
const parlamentares = FileAttachment("data/emendas_parlamentares.csv").csv({typed: true});
const estados = FileAttachment("data/emendas_uf.csv").csv({typed: true});
const modelo = FileAttachment("data/modelo_emendas.json").json();
```

```js
const reais = (mi) => mi >= 1000
  ? `R$ ${(mi / 1000).toLocaleString("pt-BR", {maximumFractionDigits: 1})} bi`
  : `R$ ${mi.toLocaleString("pt-BR", {maximumFractionDigits: 1})} mi`;
const governos = [...resumo.governos].reverse();
const governo = view(Inputs.radio(governos, {label: "Período", format: rotuloGoverno, value: governos[0]}));
```

<details class="glossario">
<summary>Os tipos de emenda, em uma frase cada</summary>

- **Individual**: cada deputado e senador tem a mesma cota por ano, e o governo é obrigado a pagar (emenda impositiva). Pode ir com finalidade definida (para uma obra ou serviço) ou como **transferência especial**, a chamada "emenda Pix", que cai direto no caixa do município ou do estado.
- **Bancada estadual**: indicada em conjunto pelos parlamentares de um estado.
- **Comissão**: indicada por uma comissão da Câmara ou do Senado.
- **Relator**: indicada pelo relator do Orçamento. Foi usada até 2022, quando o STF a declarou inconstitucional.

Nesta página, o cruzamento com os votos usa só as **individuais**, porque são as únicas em que a fonte diz qual parlamentar indicou cada real.

</details>

## A pergunta principal

```js
const res = modelo.find((m) => m.governo === governo.presidente);
const coef = (nome, variavel) => res?.modelos?.[nome]?.find((c) => c.variavel === variavel);
const antes = coef("recebeu", "recebeu_mes_anterior");
const depois = coef("recebeu", "recebeu_mes_seguinte");
const antesMi = coef("milhoes", "mi_mes_anterior");
const pp = (x) => `${x > 0 ? "+" : ""}${x.toLocaleString("pt-BR", {maximumFractionDigits: 1})}`;
const claro = (c) => c && (c.ic95_pp[0] > 0 || c.ic95_pp[1] < 0);
// Frase em linguagem simples a partir dos números do modelo (sempre como associação).
const leitura = !antes ? null
  : !claro(antes) ? "Não encontramos diferença clara: depois de receber pagamento de emenda, o mesmo deputado votou com o governo na mesma proporção de sempre."
  : claro(depois) ? "Os números mudam depois de pagamentos, mas o teste de controle (pagamento do mês seguinte) também aparece. Isso indica que outra coisa explica o padrão, não necessariamente o dinheiro."
  : antes.efeito_pp > 0 ? "No mês seguinte a um pagamento de emenda, o mesmo deputado votou com o governo com mais frequência do que nos outros meses, e o teste de controle não mostrou o mesmo padrão."
  : "No mês seguinte a um pagamento de emenda, o mesmo deputado votou com o governo com menos frequência do que nos outros meses.";
```

```js
display(!res
  ? html`<div class="vazio">O modelo ainda não rodou para este período.</div>`
  : html`<div class="resultado">
      <p class="frase">${leitura}</p>
      <div class="numeros">
        <div class="numero"><div class="rotulo">Mudança no % de votos com o governo, no mês depois de um pagamento</div>
          <div class="valor">${pp(antes.efeito_pp)} p.p.</div>
          <div class="nota">margem de ${pp(antes.ic95_pp[0])} a ${pp(antes.ic95_pp[1])}</div></div>
        <div class="numero"><div class="rotulo">Teste de controle: pagamento do mês seguinte (deveria dar perto de zero)</div>
          <div class="valor">${pp(depois.efeito_pp)} p.p.</div>
          <div class="nota">margem de ${pp(depois.ic95_pp[0])} a ${pp(depois.ic95_pp[1])}</div></div>
        <div class="numero"><div class="rotulo">A cada R$ 1 milhão a mais pago no mês anterior</div>
          <div class="valor">${pp(antesMi.efeito_pp)} p.p.</div>
          <div class="nota">margem de ${pp(antesMi.ic95_pp[0])} a ${pp(antesMi.ic95_pp[1])}</div></div>
      </div>
      <p class="muted">Base: ${fmt(res.votos)} votos de ${fmt(res.deputados)} deputados em votações em que o governo orientou. Em ${fmt(res.pct_votos_com_pagamento_no_mes_anterior)}% desses votos o deputado tinha recebido algum pagamento no mês anterior. "p.p." = pontos percentuais; a margem é o intervalo de confiança de 95%.</p>
    </div>`);
```

<div class="explica">
<p><b>Como a conta é feita.</b> Cada deputado é comparado com ele mesmo: quem é da base vota mais com o governo em qualquer mês, e isso não pode ser confundido com o efeito do dinheiro. Cada votação também é comparada só com ela mesma, para que votações que quase todos aprovam não pesem. O teste de controle pergunta se o pagamento do mês <i>seguinte</i> "explica" o voto de hoje; como o futuro não muda o passado, ali o resultado deveria ser perto de zero.</p>
<p><b>O que o resultado não diz.</b> É uma associação estatística, não prova de troca de voto nem de conduta de nenhuma pessoa. As emendas individuais são obrigatórias, mas o governo escolhe quando pagar, e é esse momento que o modelo observa.</p>
</div>

## Quem recebeu quanto

```js
const casa = view(Inputs.radio(new Map([["Câmara", "camara"], ["Senado", "senado"]]), {label: "Casa", value: "camara"}));
```

```js
const daCasa = parlamentares.filter((d) => d.governo === governo.presidente && d.casa === casa);
```

Cada ponto é um ${casa === "camara" ? "deputado" : "senador"}: à direita, quem votou mais com o governo; no alto, quem teve mais emendas individuais pagas no período. Como a cota individual é igual para todos, a maior parte da diferença vem de quanto tempo a pessoa ficou no mandato e de quanto o governo pagou de cada cota.

<div class="card">${resize((width) => Plot.plot({
  width, height: 360, marginLeft: 60,
  x: {label: "% de votos com o governo →", domain: [0, 100], grid: true},
  y: {label: "↑ Pago (R$ milhões)", grid: true},
  marks: [
    Plot.dot(daCasa.filter((d) => !d.amostra_pequena && d.pct_com_governo != null), {
      x: "pct_com_governo", y: "pago_mi", r: 3.5, fill: "#0f766e", fillOpacity: 0.55,
      tip: true, title: (d) => `${d.nome} (${d.partido}-${d.uf})\n${reais(d.pago_mi)} pagos\n${d.pct_com_governo}% com o governo`
    })
  ]
}))}</div>

```js
const filtro = view(barraFiltros({
  partido: Inputs.select(["Todos", ...new Set(daCasa.map((d) => d.partido).filter(Boolean).sort())], {label: "Partido"}),
  uf: Inputs.select(["Todos", ...new Set(daCasa.map((d) => d.uf).filter(Boolean).sort())], {label: "Estado"}),
  ordem: Inputs.select(["Mais pago", "% com o governo", "Emenda Pix", "Nome"], {label: "Ordenar por"})
}));
```

```js
const filtrados = daCasa
  .filter((d) => filtro.partido === "Todos" || d.partido === filtro.partido)
  .filter((d) => filtro.uf === "Todos" || d.uf === filtro.uf);
const busca = view(campoBusca(filtrados, {placeholder: "Nome", unidade: ["parlamentar", "parlamentares"]}));
```

```js
const ordenados = [...busca].sort((a, b) =>
  filtro.ordem === "Mais pago" ? b.pago_mi - a.pago_mi
  : filtro.ordem === "% com o governo" ? (b.pct_com_governo ?? -1) - (a.pct_com_governo ?? -1)
  : filtro.ordem === "Emenda Pix" ? b.pix_mi - a.pix_mi
  : a.nome.localeCompare(b.nome)
);
display(ordenados.length
  ? tabelaParlamentares(ordenados, [
      ["nome", casa === "camara" ? "Deputado" : "Senador"], ["partido", "Partido"], ["uf", "Estado"],
      ["pago_mi", "Pago (R$ mi)"], ["pix_mi", "Emenda Pix (R$ mi)"], ["municipios_atendidos", "Municípios"],
      ["pct_com_governo", "% com o governo"]
    ], {link: casa === "camara" ? (d) => `./deputado/${d.id}` : null, limite: 600})
  : html`<div class="vazio">Ninguém com esses filtros.</div>`);
```

## Por estado

Todas as emendas pagas no período (individuais, de bancada, de comissão e de relator), pelo estado de quem recebeu o dinheiro.

```js
const ufs = estados.filter((d) => d.governo === governo.presidente);
const ordemUf = d3.groupSort(ufs, (v) => -d3.sum(v, (d) => d.pago_mi), (d) => d.uf);
```

<div class="card">${resize((width) => Plot.plot({
  width, height: Math.max(420, ordemUf.length * 18), marginLeft: 40,
  x: {label: "Pago (R$ milhões) →", grid: true},
  y: {label: null, domain: ordemUf},
  color: {legend: true, domain: ["Individual", "Bancada estadual", "Comissão", "Relator", "Outras"],
          range: ["#0f766e", "#5eead4", "#f59e0b", "#94a3b8", "#cbd5e1"]},
  marks: [
    Plot.barX(ufs, {x: "pago_mi", y: "uf", fill: "tipo", tip: true,
      title: (d) => `${d.uf} · ${d.tipo}\n${reais(d.pago_mi)}`}),
    Plot.ruleX([0])
  ]
}))}</div>

<p class="muted">Ainda não dividimos pela população de cada estado; o valor por habitante entra numa próxima versão.</p>

## De onde vêm os dados

<p class="muted">Pagamentos: Portal da Transparência (CGU), arquivo de emendas parlamentares, valores efetivamente recebidos por mês, de 2019 em diante. A fonte traz o nome do autor da emenda, e nós ligamos esse nome ao cadastro da Câmara e do Senado${resumo.emendas_pct_ligado ? html` (${fmt(resumo.emendas_pct_ligado)}% do valor das emendas individuais ficou ligado a um parlamentar; o resto tem nome ambíguo ou não encontrado e fica de fora, para não atribuir dinheiro à pessoa errada)` : ""}. <a href="./metodologia">Como funciona</a>.</p>
