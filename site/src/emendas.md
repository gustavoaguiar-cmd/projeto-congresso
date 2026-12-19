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
const mi = {antes: coef("milhoes", "mi_mes_anterior"), controle: coef("milhoes", "mi_mes_seguinte")};
const sn = {antes: coef("recebeu", "recebeu_mes_anterior"), controle: coef("recebeu", "recebeu_mes_seguinte")};
const num1 = (x, casas = 1) => x.toLocaleString("pt-BR", {maximumFractionDigits: casas});
const pp = (x, casas = 1) => `${x > 0 ? "+" : ""}${num1(x, casas)}`;
// "Claro" = o intervalo de confiança de 95% não inclui o zero.
const claro = (c) => c && (c.ic95_pp[0] > 0 || c.ic95_pp[1] < 0);
// Frase principal em linguagem simples, a partir da medida por valor pago (sempre como associação).
const leitura = !mi.antes ? null
  : !claro(mi.antes) ? "Não encontramos associação clara: o valor de emenda pago no mês anterior não muda, de forma consistente, a frequência com que o mesmo deputado vota com o governo."
  : claro(mi.controle) ? "Há um padrão ligado aos pagamentos, mas o teste de controle (pagamento do mês seguinte) também aparece. Outra coisa pode explicar o padrão, não necessariamente o dinheiro."
  : mi.antes.efeito_pp > 0
    ? `Quanto mais emenda o deputado recebeu no mês anterior, mais ele votou com o governo, comparado com ele mesmo nos outros meses: cerca de ${pp(mi.antes.efeito_pp, 2)} ponto percentual a cada R$ 1 milhão (R$ 10 milhões ≈ ${pp(10 * mi.antes.efeito_pp)} pontos). O teste de controle não mostra o mesmo padrão.`
    : `Quanto mais emenda o deputado recebeu no mês anterior, menos ele votou com o governo, comparado com ele mesmo nos outros meses: cerca de ${pp(mi.antes.efeito_pp, 2)} ponto percentual a cada R$ 1 milhão.`;
const leituraSimNao = !sn.antes ? null
  : (claro(sn.antes)
      ? `Olhando só se recebeu algum valor no mês anterior (sim ou não), a diferença é de ${pp(sn.antes.efeito_pp)} pontos.`
      : "Olhando só se recebeu algum valor no mês anterior (sim ou não), sem considerar quanto, não há diferença clara.")
    + (claro(sn.controle) ? " Nessa medida o teste de controle deu diferente de zero, o que pede cautela na leitura." : "");
const cartao = (rotulo, c, casas = 1) => html`<div class="numero"><div class="rotulo">${rotulo}</div>
  <div class="valor">${pp(c.efeito_pp, casas)} p.p.</div>
  <div class="nota">margem de ${pp(c.ic95_pp[0], casas)} a ${pp(c.ic95_pp[1], casas)}${claro(c) ? "" : " · inclui o zero"}</div></div>`;
```

```js
display(!res
  ? html`<div class="vazio">O modelo ainda não rodou para este período.</div>`
  : html`<div class="resultado">
      <p class="frase">${leitura}</p>
      <p>${leituraSimNao}</p>
      <div class="numeros">
        ${cartao("A cada R$ 1 milhão a mais pago no mês anterior à votação", mi.antes, 2)}
        ${cartao("Teste de controle: R$ 1 milhão pago no mês seguinte (deveria dar perto de zero)", mi.controle, 2)}
        ${cartao("Recebeu algum valor no mês anterior (sim ou não)", sn.antes)}
        ${cartao("Teste de controle da medida sim ou não", sn.controle)}
      </div>
      <p class="muted">Base: ${fmt(res.votos)} votos de ${fmt(res.deputados)} deputados em votações em que o governo orientou; ${fmt(res.pct_seguiu)}% deles seguiram a orientação. Em ${fmt(res.pct_votos_com_pagamento_no_mes_anterior)}% dos votos o deputado tinha recebido algum pagamento no mês anterior. "p.p." = pontos percentuais; a margem é o intervalo de confiança de 95% (se inclui o zero, não dá para dizer que há diferença).</p>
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
    ], {link: (d) => `./${casa === "camara" ? "deputado" : "senador"}/${d.id}`, limite: 600})
  : html`<div class="vazio">Ninguém com esses filtros.</div>`);
```

## Por estado

Todas as emendas pagas no período (individuais, de bancada, de comissão e de relator), pelo estado onde o dinheiro foi aplicado. Estados mais populosos recebem mais em valor absoluto; o valor por habitante permite comparar.

```js
const medida = view(Inputs.radio(["Por habitante", "Valor total"], {label: "Mostrar", value: "Por habitante"}));
```

```js
const temPop = estados.some((d) => d.populacao);
const porHab = medida === "Por habitante" && temPop;
const ufs = estados.filter((d) => d.governo === governo.presidente)
  .map((d) => ({...d, valor: porHab ? d.reais_por_habitante : d.pago_mi}));
const ordemUf = d3.groupSort(ufs, (v) => -d3.sum(v, (d) => d.valor), (d) => d.uf);
const anoPop = estados.find((d) => d.ano_populacao)?.ano_populacao;
```

<div class="card">${resize((width) => Plot.plot({
  width, height: Math.max(420, ordemUf.length * 18), marginLeft: 40,
  x: {label: porHab ? "Reais por habitante →" : "Pago (R$ milhões) →", grid: true},
  y: {label: null, domain: ordemUf},
  color: {legend: true, domain: ["Individual", "Bancada estadual", "Comissão", "Relator", "Outras"],
          range: ["#0f766e", "#5eead4", "#f59e0b", "#94a3b8", "#cbd5e1"]},
  marks: [
    Plot.barX(ufs, {x: "valor", y: "uf", fill: "tipo", tip: true,
      title: (d) => `${d.uf} · ${d.tipo}\n${reais(d.pago_mi)}${d.reais_por_habitante != null ? ` · R$ ${d.reais_por_habitante.toLocaleString("pt-BR")} por habitante` : ""}`}),
    Plot.ruleX([0])
  ]
}))}</div>

<p class="muted">${temPop ? `População: estimativa do IBGE para ${anoPop}. ` : "A população do IBGE ainda não foi carregada; por enquanto só o valor total. "}Pagamentos feitos à Caixa, ao Banco do Brasil ou a empresas em Brasília entram no estado do convênio ou do local indicado na emenda, e não no Distrito Federal.</p>

## De onde vêm os dados

<p class="muted">Pagamentos: Portal da Transparência (CGU), arquivo de emendas parlamentares, valores efetivamente recebidos por mês, de 2019 em diante. A fonte traz o nome do autor da emenda, e nós ligamos esse nome ao cadastro da Câmara e do Senado${resumo.emendas_pct_ligado ? html` (${fmt(resumo.emendas_pct_ligado)}% do valor das emendas individuais ficou ligado a um parlamentar; o resto tem nome ambíguo ou não encontrado e fica de fora, para não atribuir dinheiro à pessoa errada)` : ""}. <a href="./metodologia">Como funciona</a>.</p>
