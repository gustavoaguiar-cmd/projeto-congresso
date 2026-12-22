---
title: Fundo eleitoral e emendas
---

# Fundo eleitoral, emendas e votos

<p class="lead">Quanto o fundo eleitoral pesa para se eleger deputado federal? E quem já era deputado: quanto tinha entre as emendas pagas no mandato e o fundo eleitoral da campanha, e onde estavam os votos dele? Eleições de 2018, 2022 e 2026, com os dados do TSE e do Portal da Transparência.</p>

```js
import {fmt} from "./components/glossario.js";
import {reais} from "./components/emendas.js";
import {barraFiltros, campoBusca} from "./components/filtros.js";
import {tabelaParlamentares} from "./components/listas.js";
import {compartilhar} from "./components/compartilhar.js";
const dados = FileAttachment("data/eleicoes.json").json();
```

```js
const anos = (dados.por_ano ?? []).map((d) => d.ano).sort((a, b) => b - a);
const ano = view(Inputs.radio(anos, {label: "Eleição", format: String, value: anos[0]}));
```

```js
const pct = (x, casas = 0) => (x == null ? "—" : `${(100 * x).toLocaleString("pt-BR", {maximumFractionDigits: casas})}%`);
const num = (x, casas = 1) => x.toLocaleString("pt-BR", {maximumFractionDigits: casas});
const sinal = (x, casas = 1) => `${x > 0 ? "+" : ""}${num(x, casas)}`;
const ATE = " a ";
const geral = dados.por_ano?.find((d) => d.ano === ano);
const faixas = (dados.quintis ?? []).filter((d) => d.ano === ano);
const quartis = (dados.quartis ?? []).filter((d) => d.ano === ano);
const regional = dados.modelos?.regional?.resumo?.find((d) => d.ano === ano);
const modelo = dados.modelos?.modelos?.[`reeleicao_${ano}`];
const titulares = dados.modelos?.modelos?.reeleicao_titulares;
const barras = (itens) => html`<div class="barras-tipo">${itens.map(([rotulo, valor, texto]) => html`<div class="barra-tipo">
  <div class="barra-tipo-texto"><span>${rotulo}</span><b>${texto}</b></div>
  <div class="barra"><span style=${`width:${Math.max(0, Math.min(100, 100 * valor))}%`}></span></div>
</div>`)}</div>`;
```

```js
display(!geral ? html`<div class="vazio">Os dados das eleições ainda não foram carregados.</div>` : html`<div class="numeros">
  <div class="numero"><div class="rotulo">Fundo eleitoral para candidatos a deputado federal</div>
    <div class="valor">${reais(geral.fefc_total)}</div>
    <div class="nota">${pct(geral.fracao_fefc_receita)} de tudo o que as campanhas receberam</div></div>
  <div class="numero"><div class="rotulo">Parte do fundo que foi para os eleitos</div>
    <div class="valor">${pct(geral.fracao_fefc_eleitos)}</div>
    <div class="nota">${fmt(geral.eleitos)} eleitos entre ${fmt(geral.com_votos)} candidatos com voto</div></div>
  <div class="numero"><div class="rotulo">Fundo típico de um eleito</div>
    <div class="valor">${reais(geral.fefc_mediano_eleitos)}</div>
    <div class="nota">de quem não se elegeu: ${reais(geral.fefc_mediano_nao_eleitos)} (mediana)</div></div>
  <div class="numero"><div class="rotulo">Eleitos sem nenhum fundo eleitoral</div>
    <div class="valor">${fmt(geral.eleitos_sem_fefc)}</div>
    <div class="nota">de ${fmt(geral.eleitos)} eleitos</div></div>
</div>`);
```

${compartilhar("Fundo eleitoral, emendas e votos: quanto pesa o dinheiro para se eleger deputado federal.")}

## Mais fundo eleitoral, mais chance de se eleger?

Os candidatos de cada estado foram divididos em cinco grupos do mesmo tamanho, do que recebeu menos fundo eleitoral ao que recebeu mais. A barra mostra quantos de cada grupo se elegeram.

```js
const nomesFaixa = {1: "20% com menos fundo", 2: "Segundo grupo", 3: "Grupo do meio", 4: "Quarto grupo", 5: "20% com mais fundo"};
display(faixas.length
  ? barras(faixas.map((d) => [`${nomesFaixa[d.faixa]} (típico: ${reais(d.fefc_mediano)})`, d.fracao_eleitos, `${pct(d.fracao_eleitos, 1)} eleitos`]))
  : html`<div class="vazio">Sem dados para esta eleição.</div>`);
```

<p class="muted">Só candidatos que tiveram pelo menos um voto. "Típico" é a mediana do grupo. O fundo eleitoral é o Fundo Especial de Financiamento de Campanha (FEFC), dinheiro público que cada partido distribui entre os seus candidatos; aqui conta tudo o que o candidato recebeu desse fundo, do partido ou de outros candidatos.</p>

## Quem tentou a reeleição

```js
display(!geral ? "" : html`<p>Em ${ano}, <b>${fmt(geral.tentaram_reeleicao)}</b> deputados que estavam na Câmara concorreram de novo a deputado federal, e <b>${fmt(geral.reeleitos)}</b> se reelegeram (${pct(geral.reeleitos / geral.tentaram_reeleicao)}).</p>`);
```

Somamos o que cada um tinha para trabalhar: as **emendas individuais pagas no mandato** (até o mês anterior à eleição) e o **fundo eleitoral da campanha**. Os deputados foram divididos em quatro grupos, do que tinha menos ao que tinha mais.

```js
const nomesQuartil = {1: "25% com menos recursos", 2: "Segundo grupo", 3: "Terceiro grupo", 4: "25% com mais recursos"};
display(quartis.length
  ? barras(quartis.map((d) => [`${nomesQuartil[d.faixa]} (típico: ${reais(d.emendas_mediana)} em emendas + ${reais(d.fefc_mediana)} de fundo)`,
      d.fracao_reeleitos, `${pct(d.fracao_reeleitos)} reeleitos`]))
  : html`<div class="vazio">Sem dados para esta eleição.</div>`);
```

```js
const ponto = (c) => (c ? c.estimativa * 100 : null);
const claro = (c) => c && c.ic_baixo != null && (c.ic_baixo > 0 || c.ic_alto < 0);
const margem = (c) => `margem de ${sinal(c.ic_baixo * 100)}${ATE}${sinal(c.ic_alto * 100)}`;
const em = modelo?.coeficientes?.emendas_mi;
const fu = modelo?.coeficientes?.fefc_mi;
const emT = titulares?.coeficientes?.emendas_mi;
const emTLog = dados.modelos?.modelos?.reeleicao_titulares_log?.coeficientes?.log_emendas;
const leitura = !em ? null
  : claro(em) && em.estimativa > 0
    ? `Levando em conta o estado e o partido de cada um, quem teve mais emendas pagas no mandato se reelegeu com mais frequência: ${sinal(ponto(em))} ponto percentual a cada R$ 1 milhão (${margem(em)}).`
    : `Levando em conta o estado e o partido de cada um, não há associação clara entre as emendas pagas no mandato e a reeleição (${sinal(ponto(em))} ponto percentual a cada R$ 1 milhão; ${margem(em)}).`;
const leituraFundo = !fu ? null
  : claro(fu)
    ? `Para o fundo eleitoral, entre quem já era deputado: ${sinal(ponto(fu))} pontos percentuais a cada R$ 1 milhão (${margem(fu)}).`
    : `Para o fundo eleitoral, entre quem já era deputado, a associação não é clara (${sinal(ponto(fu))} pontos percentuais a cada R$ 1 milhão; ${margem(fu)}).`;
const leituraTitulares = !emT ? null
  : `Contando só os titulares eleitos na eleição anterior (sem suplentes, que ficam menos tempo no cargo e recebem menos emendas), nas eleições de 2022 e 2026 juntas: ${sinal(ponto(emT))} ponto percentual a cada R$ 1 milhão em emendas (${margem(emT)}).${emTLog && !claro(emTLog) ? " Medida em escala logarítmica, essa associação entre os titulares não é clara: o resultado depende da forma de medir." : ""}`;
display(!leitura ? html`<div class="vazio">O modelo ainda não rodou para esta eleição.</div>` : html`<div class="resultado">
  <p class="frase">${leitura}</p>
  ${leituraFundo ? html`<p>${leituraFundo}</p>` : ""}
  ${leituraTitulares ? html`<p>${leituraTitulares}</p>` : ""}
  <p class="muted">Base: ${fmt(modelo.n)} deputados que tentaram a reeleição em ${ano}, ${fmt(modelo.eleitos)} reeleitos. Modelo de probabilidade linear com efeitos fixos de estado e de partido; a margem é o intervalo de confiança de 95% (se inclui o zero, não dá para dizer que há diferença).${ano === 2018 ? " Em 2018, os pagamentos do Portal começam praticamente em 2016: o primeiro ano do mandato fica de fora." : ""}</p>
</div>`);
```

## Onde estão os votos

```js
display(!regional ? html`<div class="vazio">Sem dados para esta eleição.</div>` : html`<div class="numeros">
  <div class="numero"><div class="rotulo">Votos que vieram de municípios onde o deputado mandou emendas</div>
    <div class="valor">${num(regional.mediana_pct_votos_onde_mandou, 0)}%</div>
    <div class="nota">deputado típico (mediana), fora o Distrito Federal</div></div>
  <div class="numero"><div class="rotulo">População do estado que mora nesses municípios</div>
    <div class="valor">${num(regional.mediana_pct_populacao_onde_mandou, 0)}%</div>
    <div class="nota">se os votos viessem por igual de todo o estado, os dois números seriam parecidos</div></div>
  <div class="numero"><div class="rotulo">Municípios com emenda do deputado</div>
    <div class="valor">${num(regional.mediana_municipios_com_emenda, 0)}</div>
    <div class="nota">deputado típico (mediana)</div></div>
</div>`);
```

<p class="muted">A relação vale nos dois sentidos: o deputado manda emendas para onde já tem eleitores, e as emendas podem ajudar a conquistar votos ali. Os números não separam uma coisa da outra.</p>

<a id="base-eleitoral"></a>

## Depois da eleição: as emendas vão para onde estão os eleitores?

<p>Para cada deputado federal e senador: os votos que teve em cada município na eleição que deu o mandato e as emendas individuais pagas a cada município durante esse mandato. O "parlamentar típico" é a mediana; o Distrito Federal, que é um município só, fica de fora.</p>

```js
const base = dados.base?.medianas ?? [];
display(!base.length ? html`<div class="vazio">Sem dados.</div>` : tabelaParlamentares(base.map((d) => ({
    nome: `${d.casa === "senado" ? "Senado" : "Câmara"}, eleição de ${d.ano_eleicao} (mandato ${d.inicio}–${d.fim})`,
    parlamentares: d.parlamentares,
    votos: pct(d.votos_onde_mandou), pop: pct(d.populacao_onde_mandou),
    mun_base: num(d.municipios_base, 0), pop_base: pct(d.populacao_base), emendas_base: pct(d.emendas_base)
  })), [
    ["nome", "Mandato"], ["parlamentares", "Parlamentares"],
    ["votos", "Votos de municípios que receberam emenda"], ["pop", "População desses municípios"],
    ["mun_base", "Municípios que deram metade dos votos"], ["pop_base", "População deles"],
    ["emendas_base", "Emendas que foram para eles"]
  ]));
```

<p class="muted">Como ler: se as emendas fossem espalhadas sem olhar para os votos, a fração das emendas que vai para os municípios que deram metade dos votos seria parecida com a fração da população que mora neles. Emendas individuais pagas a municípios do estado do parlamentar, do começo do mandato até ${dados.base?.ate ?? "o último mês disponível"}, segundo o Portal da Transparência; votos segundo o TSE. Entram só parlamentares que já tiveram emenda paga no mandato. Suplentes de deputado que assumiram entram com os próprios votos; suplentes de senador, não, porque os votos são do titular. A comparação é por município porque o Portal diz para qual cidade a emenda foi, nunca para qual bairro ou zona eleitoral. O resultado é uma associação: a emenda pode ir para onde já há eleitores e também pode ajudar a conquistá-los.</p>

## Deputado por deputado

```js
const lista = (dados.deputados ?? [])
  .map(([a, id, nome, uf, partido, eleito, titular, votos, fefc, emendas, fracao, temPagina]) =>
    ({ano: a, id, nome, uf, partido, eleito, titular, votos, fefc, emendas, fracao, temPagina}))
  .filter((d) => d.ano === ano);
const ufs = [...new Set(lista.map((d) => d.uf))].sort();
const filtro = view(barraFiltros({
  uf: Inputs.select(["Todos", ...ufs], {label: "Estado"}),
  resultado: Inputs.select(["Todos", "Reeleitos", "Não reeleitos"], {label: "Resultado"})
}));
```

```js
const filtrados = lista
  .filter((d) => filtro.uf === "Todos" || d.uf === filtro.uf)
  .filter((d) => filtro.resultado === "Todos" || (filtro.resultado === "Reeleitos") === d.eleito);
const busca = view(campoBusca(filtrados, {placeholder: "Nome do deputado", unidade: ["deputado", "deputados"]}));
```

```js
display(busca.length
  ? tabelaParlamentares(busca.map((d) => ({...d, partido_uf: `${d.partido}-${d.uf}`,
      emendas_txt: reais(d.emendas), fefc_txt: reais(d.fefc), soma_txt: reais(d.emendas + d.fefc),
      votos_onde: d.fracao == null ? "—" : pct(d.fracao), resultado: d.eleito ? "Reeleito" : "Não reeleito"})), [
      ["nome", "Deputado"], ["partido_uf", "Partido-UF"], ["emendas_txt", "Emendas no mandato"], ["fefc_txt", "Fundo eleitoral"],
      ["soma_txt", "Soma"], ["votos", "Votos"], ["votos_onde", "Votos onde mandou emendas"], ["resultado", "Resultado"]
    ], {limite: 600, link: (d) => (d.temPagina ? `./deputado/${d.id}#eleicoes` : null)})
  : html`<div class="vazio">Nenhum deputado com esses filtros.</div>`);
```

<p class="muted">Emendas individuais pagas a cada deputado desde o começo da legislatura até o mês anterior à eleição, segundo o Portal da Transparência; fundo eleitoral e votos segundo o TSE. O partido é o da candidatura. Somar emendas e fundo eleitoral mostra os recursos com que cada um contou, mas são dinheiros diferentes: a emenda vai para o município ou a entidade, não para o deputado; o fundo eleitoral paga a campanha. Os resultados são associações estatísticas, não prova de que dinheiro compra voto. <a href="./metodologia">Como funciona</a>.</p>
