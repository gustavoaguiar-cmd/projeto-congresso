---
title: Deputado
---

```js
import {tipoVotacao, tipoProjeto, alinhamento, explicar, rotuloGoverno, fmt, t} from "../components/glossario.js";
import {listaVotacoes} from "../components/listas.js";
import {barraFiltros, campoBusca} from "../components/filtros.js";
import {resumoEmendas, reais} from "../components/emendas.js";
import {compartilhar} from "../components/compartilhar.js";
import {tabelaParlamentares} from "../components/listas.js";
const dep = FileAttachment(`../data/deputados/${observable.params.id}.json`).json();
const votacoes = FileAttachment("../data/votacoes.json").json();
const resumo = FileAttachment("../data/resumo.json").json();
```

```js
const atual = dep.por_governo.at(-1);
const rotulo = (mandato) => rotuloGoverno(resumo.governos.find((g) => g.mandato === mandato));
```

<p class="muted"><a href="../camara">← Câmara dos Deputados</a></p>

# ${dep.nome}

<div class="chips">
  <span class="chip">${atual.partido}</span>
  <span class="chip">${dep.uf}</span>
  <span class="chip">${fmt(dep.mandatos)} mandato(s) desde 1983</span>
</div>

${resumoEmendas(dep.emendas, rotulo)}

${compartilhar(`${dep.nome}: como vota em relação ao governo e quanto foi pago nas emendas que indicou.`)}

## Votos com o governo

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

<a id="destinos"></a>

## Para onde foi o dinheiro

```js
const destinos = (dep.emendas?.destinos ?? []).map(([governo, uf, municipio, pix, finalidade, total, quem, endereco]) =>
  ({governo, nome: t(municipio), uf, pix, finalidade, total, quem, endereco}));
const periodosDestino = [...new Set(destinos.map((d) => d.governo))];
const periodoDestino = view(Inputs.radio(["Desde 2019", ...periodosDestino],
  {label: "Período", format: (g) => (g === "Desde 2019" ? g : rotulo(g)), value: "Desde 2019"}));
```

```js
// Soma os períodos quando "Desde 2019": um município aparece uma vez só.
const agrupados = periodoDestino !== "Desde 2019"
  ? destinos.filter((d) => d.governo === periodoDestino)
  : [...d3.rollup(destinos, (v) => ({nome: v[0].nome, uf: v[0].uf, endereco: v[0].endereco, pix: d3.sum(v, (d) => d.pix),
      finalidade: d3.sum(v, (d) => d.finalidade), total: d3.sum(v, (d) => d.total),
      quem: [...new Set(v.flatMap((d) => (d.quem ? d.quem.split(" · ") : [])))].slice(0, 3).join(" · ")}), (d) => `${d.nome}|${d.uf}`).values()];
const buscaDestino = view(campoBusca(agrupados.sort((a, b) => b.total - a.total),
  {placeholder: "Nome do município", unidade: ["destino", "destinos"]}));
```

```js
display(buscaDestino.length
  ? tabelaParlamentares(buscaDestino.map((d) => ({...d, total_txt: reais(d.total), pix_txt: reais(d.pix), fin_txt: reais(d.finalidade)})), [
      ["nome", "Município"], ["uf", "Estado"], ["total_txt", "Total pago"], ["pix_txt", "Emenda Pix"], ["fin_txt", "Finalidade definida"], ["quem", "Quem recebeu"]
    ], {limite: 500, link: (d) => (d.endereco ? `/municipio/${d.endereco}` : null)})
  : html`<div class="vazio">${destinos.length ? "Nenhum município com esse nome." : "Sem pagamentos de emendas individuais ligados a este nome."}</div>`);
```

<p class="muted">Valor efetivamente pago (recebido pelo município, estado ou entidade), segundo o Portal da Transparência. "Emenda Pix" é a transferência especial, que cai direto no caixa do município ou do estado; "finalidade definida" vai para uma obra, serviço ou programa específico. Quando não há município, quem recebeu foi o próprio estado ou um órgão estadual. Quando o pagamento foi feito a quem opera ou executa a emenda (a Caixa e o Banco do Brasil, que repassam o dinheiro de convênios, um órgão federal ou uma empresa que vendeu um produto ou serviço), o endereço de quem recebeu não é onde o dinheiro foi aplicado: o município mostrado é o do convênio ou o indicado na própria emenda. A coluna "Quem recebeu" mostra quem foi pago.</p>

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
    resultado: explicar(alinhamento, alin),
    alin
  };
});
const assuntos = [...new Set(linhas.flatMap((d) => (d.temas === "—" ? [] : d.temas.split(" · "))))].sort();
```

```js
const filtro = view(barraFiltros({
  assunto: Inputs.select(["Todos", ...assuntos], {label: "Assunto"}),
  resultado: Inputs.select(["Todos", alinhamento["seguiu"], alinhamento["contrariou"]], {label: "Em relação ao governo"}),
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
