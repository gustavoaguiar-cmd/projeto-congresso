---
title: Senador
---

```js
import {alinhamento, explicar, rotuloGoverno, fmt, t} from "../components/glossario.js";
import {listaVotacoes, tabelaParlamentares} from "../components/listas.js";
import {barraFiltros, campoBusca} from "../components/filtros.js";
import {resumoEmendas, reais} from "../components/emendas.js";
import {compartilhar} from "../components/compartilhar.js";
import {baseEleitoral} from "../components/base_eleitoral.js";
const sen = FileAttachment(`../data/senadores/${observable.params.id}.json`).json();
const votacoes = FileAttachment("../data/senado_votacoes.json").json();
const resumo = FileAttachment("../data/resumo.json").json();
```

```js
const atual = sen.por_governo.at(-1);
const rotulo = (mandato) => rotuloGoverno(resumo.governos.find((g) => g.mandato === mandato));
```

<p class="muted"><a href="../senado">← Senado Federal</a></p>

# ${sen.nome}

<div class="chips">
  <span class="chip">${atual.partido}</span>
  <span class="chip">${sen.uf}</span>
</div>

${resumoEmendas(sen.emendas, rotulo)}

${compartilhar(`${sen.nome}: como vota em relação ao governo e quanto foi pago nas emendas que indicou.`)}

## Votos com o governo

<div class="cartoes">
${sen.por_governo.map((g) => html`<div class="cartao">
  <div class="numero" style="border:none;padding:0">
    <div class="rotulo">${rotulo(g.governo)}</div>
    <div class="valor">${fmt(g.pct_com_governo)}%</div>
  </div>
  <div class="barra"><span style=${`width:${g.pct_com_governo ?? 0}%`}></span></div>
  <p>dos votos iguais à orientação do governo, em ${fmt(g.votos_comparaveis)} votos comparáveis. Partido no período: ${g.partido}. Ausências e licenças: ${fmt(g.ausencias)}. Votações secretas (sentido do voto não divulgado): ${fmt(g.votos_secretos)}.${g.amostra_pequena ? " Poucos votos: percentual instável." : ""}</p>
</div>`)}
</div>

<a id="destinos"></a>

## Para onde foi o dinheiro

```js
const destinos = (sen.emendas?.destinos ?? []).map(([governo, uf, municipio, pix, finalidade, total, quem, endereco]) =>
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

<a id="base-eleitoral"></a>

## Votos e emendas, município por município

```js
display(baseEleitoral(sen.base));
```

<p class="muted">Votos de cada município na eleição que deu o mandato, segundo o TSE; emendas individuais pagas a cada município do estado do começo do mandato até o último mês disponível, segundo o Portal da Transparência. Suplentes que assumiram a vaga não têm votos próprios: os votos são do titular da chapa. A tabela mostra os municípios onde teve mais votos e os que mais receberam emendas. A comparação é por município porque o Portal diz para qual cidade a emenda foi, nunca para qual bairro ou zona eleitoral. A relação vale nos dois sentidos (a emenda vai para onde há eleitores, e pode trazer eleitores) e não prova que uma coisa causou a outra. <a href="../eleicoes#base-eleitoral">Como funciona</a>.</p>

## Como votou, projeto por projeto

```js
const linhas = sen.votos.map(([id, voto, alin]) => {
  const v = votacoes[id] ?? {};
  return {
    data: v.data,
    projetos: v.projeto,
    tipo: v.tipo_projeto ?? "—",
    o_que: v.descricao ?? "—",
    temas: v.secreta ? "Votação secreta" : "—",
    ementa: v.ementa,
    // O Senado registra ausências com siglas (AP, LS, MIS...); traduzimos para o leitor.
    voto: alin === "voto secreto" ? "em sigilo (votação secreta)"
      : alin === "ausente ou licenciado" ? `— ausente ou de licença (${voto})`
      : alin === "presente sem votar" ? "— presente, sem votar"
      : voto ?? "—",
    orient_governo: v.orient_governo,
    resultado: explicar(alinhamento, alin),
    alin
  };
});
```

```js
const filtro = view(barraFiltros({
  resultado: Inputs.select(["Todos", alinhamento["seguiu"], alinhamento["contrariou"], alinhamento["voto secreto"], alinhamento["ausente ou licenciado"]], {label: "Em relação ao governo"})
}));
```

```js
const filtradas = linhas.filter((d) => filtro.resultado === "Todos" || d.resultado === filtro.resultado);
const busca = view(campoBusca(filtradas, {placeholder: "Projeto ou palavra da ementa", unidade: ["voto", "votos"]}));
```

Toque em uma votação para abrir o resumo. Verde: votou como o governo orientou. Vermelho: votou contra. Nas votações secretas o Senado registra só que o senador votou, não o sentido do voto.

```js
display(busca.length ? listaVotacoes(busca, {comVoto: true, limite: 300}) : html`<div class="vazio">Nenhum voto com esses filtros.</div>`);
```

<p class="muted">Votações nominais do plenário do Senado desde 2019. <a href="../metodologia">Como funciona</a>.</p>
