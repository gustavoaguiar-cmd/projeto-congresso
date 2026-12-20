---
title: Emendas parlamentares
---

# Emendas e votos

<p class="lead">Emenda parlamentar é o dinheiro do Orçamento da União que cada deputado e senador indica para um município, um estado ou uma entidade. Aqui você vê quanto foi pago a cada um e se os pagamentos andam junto com os votos a favor do governo.</p>

<p><a href="./municipios">Quanto chegou à sua cidade →</a></p>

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

- **Individual**: dentro de cada Casa, todos têm a mesma cota por ano, e o governo é obrigado a pagar (emenda impositiva). Desde 2023 a cota de um senador é maior que a de um deputado: 0,45% da receita corrente líquida vai para os 81 senadores e 1,55% para os 513 deputados. Pode ir com finalidade definida (para uma obra ou serviço) ou como **transferência especial**, a chamada "emenda Pix", que cai direto no caixa do município ou do estado.
- **Bancada estadual**: indicada em conjunto pelos parlamentares de um estado.
- **Comissão**: indicada por uma comissão da Câmara ou do Senado.
- **Relator**: indicada pelo relator do Orçamento. Foi usada até 2022, quando o STF a declarou inconstitucional.

Nesta página, o cruzamento com os votos usa só as **individuais**, porque são as únicas em que a fonte diz qual parlamentar indicou cada real.

</details>

## A pergunta principal

```js
const res = modelo.find((m) => m.governo === governo.mandato);
const coef = (nome, variavel) => res?.modelos?.[nome]?.find((c) => c.variavel === variavel);
const mi = {antes: coef("milhoes", "mi_mes_anterior"), mes: coef("milhoes", "mi_no_mes"), controle: coef("milhoes", "mi_mes_seguinte")};
const sn = {antes: coef("recebeu", "recebeu_mes_anterior"), mes: coef("recebeu", "recebeu_no_mes"), controle: coef("recebeu", "recebeu_mes_seguinte")};
const num1 = (x, casas = 1) => x.toLocaleString("pt-BR", {maximumFractionDigits: casas});
const pp = (x, casas = 1) => `${x > 0 ? "+" : ""}${num1(x, casas)}`;
const ATE = " a "; // "de 1 a 3", entre os dois números de um intervalo
// "Claro" = o intervalo de confiança de 95% não inclui o zero.
const claro = (c) => c && (c.ic95_pp[0] > 0 || c.ic95_pp[1] < 0);
const robustez = res?.robustez ?? [];
const robustosPos = robustez.filter((r) => claro(r.mes_anterior) && r.mes_anterior.efeito_pp > 0).length;
const controleFalhou = claro(mi.controle) || claro(sn.controle);
const tipico = res?.pagamento_tipico ?? {};
// Frase principal, sempre como associação e com as ressalvas que os próprios testes impõem.
const leitura = !mi.antes ? null
  : !claro(mi.antes)
    ? "Não encontramos associação clara entre o valor de emenda pago no mês anterior e a frequência com que o mesmo deputado vota com o governo."
  : mi.antes.efeito_pp < 0
    ? "Os meses depois de pagamentos maiores aparecem ligados a um pouco menos de votos com o governo, mas o efeito é pequeno."
  : controleFalhou
    ? `Há um padrão pequeno: depois de meses com pagamento maior, o deputado votou um pouco mais com o governo (${pp(mi.antes.efeito_pp, 2)} ponto percentual a cada R$ 1 milhão). Mas um dos testes de controle também deu diferente de zero, o que indica que parte do padrão pode ter outra explicação.`
    : `Há um padrão pequeno: depois de meses com pagamento maior, o deputado votou um pouco mais com o governo (${pp(mi.antes.efeito_pp, 2)} ponto percentual a cada R$ 1 milhão), e os testes de controle não mostram o mesmo padrão.`;
const leituraTamanho = !mi.antes || !claro(mi.antes) || !tipico.mediana_mi ? null
  : `Para ter uma ideia do tamanho: num mês em que recebe algo, o deputado recebe tipicamente R$ ${num1(tipico.mediana_mi)} milhão(ões) (mediana; em 10% dos meses, mais de R$ ${num1(tipico.p90_mi)} milhões). Isso corresponde a cerca de ${pp(mi.antes.efeito_pp * tipico.mediana_mi)} ponto percentual num mês típico, sobre uma base de ${num1(res.pct_seguiu)}% de votos com o governo.`;
const leituraRobustez = !robustez.length ? null
  : `O resultado do mês anterior continua positivo e claro em ${robustosPos} de ${robustez.length} versões alternativas do modelo (veja a tabela abaixo).`;
const cartao = (rotulo, c, casas = 1) => html`<div class="numero"><div class="rotulo">${rotulo}</div>
  <div class="valor">${pp(c.efeito_pp, casas)} p.p.</div>
  <div class="nota">margem de ${pp(c.ic95_pp[0], casas)}${ATE}${pp(c.ic95_pp[1], casas)}${claro(c) ? "" : " · inclui o zero"}</div></div>`;
```

```js
display(!res
  ? html`<div class="vazio">O modelo ainda não rodou para este período.</div>`
  : html`<div class="resultado">
      <p class="frase">${leitura}</p>
      ${leituraTamanho ? html`<p>${leituraTamanho}</p>` : ""}
      ${leituraRobustez ? html`<p>${leituraRobustez}</p>` : ""}
      <div class="numeros">
        ${cartao("A cada R$ 1 milhão a mais pago no mês anterior à votação", mi.antes, 2)}
        ${cartao("Teste de controle: R$ 1 milhão pago no mês seguinte", mi.controle, 2)}
        ${cartao("Recebeu algum valor no mês anterior (sim ou não)", sn.antes)}
        ${cartao("Teste de controle da medida sim ou não", sn.controle)}
      </div>
      <p class="muted">Base: ${fmt(res.votos)} votos de ${fmt(res.deputados)} deputados em votações em que o governo orientou; ${fmt(res.pct_seguiu)}% deles seguiram a orientação. Em ${fmt(res.pct_votos_com_pagamento_no_mes_anterior)}% dos votos o deputado tinha recebido algum pagamento no mês anterior. "p.p." = pontos percentuais; a margem é o intervalo de confiança de 95% (se inclui o zero, não dá para dizer que há diferença).</p>
    </div>`);
```

<details class="glossario">
<summary>Todos os números do modelo e os testes de robustez</summary>

```js
// Textos das linhas (ficam aqui, e não no arquivo do modelo, para poderem ser traduzidos).
const descCoef = {
  mi_mes_anterior: "R$ 1 milhão a mais pago no mês anterior à votação",
  mi_no_mes: "R$ 1 milhão a mais pago no mesmo mês da votação",
  mi_mes_seguinte: "R$ 1 milhão a mais pago no mês seguinte (controle)",
  recebeu_mes_anterior: "Recebeu pagamento no mês anterior à votação",
  recebeu_no_mes: "Recebeu pagamento no mesmo mês da votação",
  recebeu_mes_seguinte: "Recebeu pagamento no mês seguinte (controle)"
};
const descRobustez = {
  erro_duas_vias: "Erro-padrão agrupado por deputado e por mês",
  deputado_ano: "Cada deputado comparado com ele mesmo dentro de cada ano",
  partido_votacao: "Comparação só entre colegas do mesmo partido na mesma votação",
  log: "Valor em escala logarítmica",
  sem_primeiro_ano: "Sem o primeiro ano de cada legislatura (2019 e 2023)",
  sem_meses_extremos: "Valores mensais limitados ao percentil 99"
};
const linhaCoef = (c) => html`<tr><td>${descCoef[c.variavel] ?? c.descricao}</td><td class="num">${pp(c.efeito_pp, 2)}</td>
  <td class="num">${pp(c.ic95_pp[0], 2)}${ATE}${pp(c.ic95_pp[1], 2)}</td><td class="num">${c.p_valor.toLocaleString("pt-BR")}</td></tr>`;
display(!res ? "" : html`
  <p><b>Modelo principal</b> (efeito fixo de deputado e de votação; erro agrupado por deputado):</p>
  <div class="tabela-rolagem"><table class="tabela tabela-fixa">
    <thead><tr><th>Medida</th><th>Efeito (p.p.)</th><th>Intervalo de 95%</th><th>p</th></tr></thead>
    <tbody>${[...res.modelos.milhoes, ...res.modelos.recebeu].map(linhaCoef)}</tbody>
  </table></div>
  <p><b>Versões alternativas</b> (medida em R$ milhões; cada linha muda uma escolha do modelo):</p>
  <div class="tabela-rolagem"><table class="tabela tabela-fixa">
    <thead><tr><th>Versão</th><th>Mês anterior (p.p.)</th><th>Controle: mês seguinte (p.p.)</th></tr></thead>
    <tbody>${robustez.map((r) => html`<tr><td>${descRobustez[r.nome] ?? r.descricao}</td>
      <td class="num">${pp(r.mes_anterior.efeito_pp, 2)} (${pp(r.mes_anterior.ic95_pp[0], 2)}${ATE}${pp(r.mes_anterior.ic95_pp[1], 2)})</td>
      <td class="num">${pp(r.controle.efeito_pp, 2)} (${pp(r.controle.ic95_pp[0], 2)}${ATE}${pp(r.controle.ic95_pp[1], 2)})</td></tr>`)}</tbody>
  </table></div>
  <p class="muted">Na versão em escala logarítmica e na versão com valores limitados, o efeito não é "por R$ 1 milhão"; compare só o sinal e se o intervalo inclui o zero.</p>`);
```

</details>

### Antes e depois do pagamento

Cada ponto é a ligação entre o pagamento feito num mês e o voto: à esquerda, pagamentos de 1 a 3 meses <i>antes</i> da votação; à direita, de 1 a 3 meses <i>depois</i>. Se o dinheiro estivesse ligado ao voto seguinte, os pontos da esquerda ficariam acima de zero e os da direita, perto de zero.

```js
const evento = res?.evento ?? [];
// Pagamentos de 2 ou 3 meses antes com sinal contrário ao do mês anterior não combinam
// com uma relação simples entre dinheiro e voto; o site avisa.
const antesContrario = evento.some((d) => d.mes <= -2 && claro(d) && mi.antes && Math.sign(d.efeito_pp) !== Math.sign(mi.antes.efeito_pp));
```

<div class="card">${!evento.length ? html`<div class="vazio">Sem dados.</div>` : resize((width) => Plot.plot({
  width, height: 280, marginLeft: 60,
  x: {label: "Mês do pagamento em relação à votação (negativo = antes) →", ticks: [-3, -2, -1, 0, 1, 2, 3]},
  y: {label: "↑ Efeito por R$ 1 milhão (p.p.)", grid: true},
  marks: [
    Plot.ruleY([0], {stroke: "#94a3b8"}),
    Plot.ruleX(evento, {x: "mes", y1: (d) => d.ic95_pp[0], y2: (d) => d.ic95_pp[1], stroke: "#0f766e", strokeWidth: 2}),
    Plot.dot(evento, {x: "mes", y: "efeito_pp", r: 5, fill: "#0f766e", tip: true,
      title: (d) => `Pagamento no mês ${d.mes > 0 ? "+" : ""}${d.mes}: ${pp(d.efeito_pp, 2)} p.p. (de ${pp(d.ic95_pp[0], 2)}${ATE}${pp(d.ic95_pp[1], 2)})`})
  ]
}))}</div>

${antesContrario ? html`<p class="aviso">Atenção: pagamentos feitos 2 ou 3 meses antes da votação aparecem ligados ao voto no sentido contrário ao do mês anterior. Isso não combina com uma relação simples em que o dinheiro puxa o voto seguinte, e é mais um motivo para ler o resultado com cautela.</p>` : ""}

<div class="explica">
<p><b>Como a conta é feita.</b> Cada deputado é comparado com ele mesmo: quem é da base vota mais com o governo em qualquer mês, e isso não pode ser confundido com o efeito do dinheiro. Cada votação também é comparada só com ela mesma, o que tira tudo o que é comum a um mês, como o fim do ano ou o período eleitoral. O teste de controle usa o pagamento do mês <i>seguinte</i>: se ele também aparece ligado ao voto, o padrão pode ter outra explicação, como tendências próprias de cada deputado ou partido, ou o governo pagar depois das votações. Por isso um controle diferente de zero não prova que o padrão é falso, e um controle perto de zero também não prova que ele é verdadeiro: ele serve de alerta.</p>
<p><b>O que o resultado não diz.</b> É uma associação estatística, não prova de troca de voto nem de conduta de nenhuma pessoa. As emendas individuais são obrigatórias; o governo tem influência sobre quando pagar, mas o momento também depende de regras do orçamento, do tipo de emenda e de quem recebe.</p>
</div>

## Quem recebeu quanto

```js
const casa = view(Inputs.radio(new Map([["Câmara", "camara"], ["Senado", "senado"]]), {label: "Casa", value: "camara"}));
```

```js
const daCasa = parlamentares.filter((d) => d.governo === governo.mandato && d.casa === casa);
```

Cada ponto é um ${casa === "camara" ? "deputado" : "senador"}: à direita, quem votou mais com o governo; no alto, quem teve mais emendas individuais pagas no período. Como a cota individual é igual para todos dentro da mesma Casa, a maior parte da diferença vem de quanto tempo a pessoa ficou no mandato e de quanto o governo pagou de cada cota.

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
// O arquivo traz um código por tipo; aqui vira o nome mostrado.
const nomeTipo = {individual: "Individual", bancada: "Bancada estadual", comissao: "Comissão", relator: "Relator", outras: "Outras"};
const ufs = estados.filter((d) => d.governo === governo.mandato)
  .map((d) => ({...d, tipo: nomeTipo[d.tipo] ?? d.tipo, valor: porHab ? d.reais_por_habitante : d.pago_mi}));
const ordemUf = d3.groupSort(ufs, (v) => -d3.sum(v, (d) => d.valor), (d) => d.uf);
const anoPop = estados.find((d) => d.ano_populacao)?.ano_populacao;
```

<div class="card">${resize((width) => Plot.plot({
  width, height: Math.max(420, ordemUf.length * 18), marginLeft: 40,
  x: {label: porHab ? "Reais por habitante →" : "Pago (R$ milhões) →", grid: true},
  y: {label: null, domain: ordemUf},
  color: {legend: true, domain: Object.values(nomeTipo),
          range: ["#0f766e", "#5eead4", "#f59e0b", "#94a3b8", "#cbd5e1"]},
  marks: [
    Plot.barX(ufs, {x: "valor", y: "uf", fill: "tipo", tip: true,
      title: (d) => `${d.uf} · ${d.tipo}\n${reais(d.pago_mi)}${d.reais_por_habitante != null ? ` · R$ ${d.reais_por_habitante.toLocaleString("pt-BR")} por habitante` : ""}`}),
    Plot.ruleX([0])
  ]
}))}</div>

<p class="muted">${temPop ? `População: estimativa do IBGE para ${anoPop}. ` : "A população do IBGE ainda não foi carregada; por enquanto só o valor total. "}Pagamentos feitos à Caixa, ao Banco do Brasil, a órgãos federais ou a empresas fornecedoras entram no estado do convênio ou do local indicado na emenda, e não no endereço de quem recebeu.</p>

## De onde vêm os dados

<p class="muted">Pagamentos: Portal da Transparência (CGU), arquivo de emendas parlamentares, valores efetivamente recebidos por mês, de 2019 em diante. A fonte traz o nome do autor da emenda, e nós ligamos esse nome ao cadastro da Câmara e do Senado${resumo.emendas_pct_ligado ? html` (${fmt(resumo.emendas_pct_ligado)}% do valor das emendas individuais ficou ligado a um parlamentar; o resto tem nome ambíguo ou não encontrado e fica de fora, para não atribuir dinheiro à pessoa errada)` : ""}. <a href="./metodologia">Como funciona</a>.</p>
