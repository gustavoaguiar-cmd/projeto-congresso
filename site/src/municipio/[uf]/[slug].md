---
title: Município
---

```js
import {rotuloGoverno, fmt} from "../../components/glossario.js";
import {tabelaParlamentares} from "../../components/listas.js";
import {campoBusca} from "../../components/filtros.js";
import {reais} from "../../components/emendas.js";
import {compartilhar} from "../../components/compartilhar.js";
const estado = FileAttachment(`../../data/municipios/${observable.params.uf}.json`).json();
const resumo = FileAttachment("../../data/resumo.json").json();
```

```js
const m = estado[observable.params.slug];
const rotulo = (mandato) => rotuloGoverno(resumo.governos.find((g) => g.mandato === mandato));
const ordemGovernos = resumo.governos.map((g) => g.mandato);
const porGoverno = d3.rollups(m.por_tipo, (v) => d3.sum(v, (d) => d[2]), (d) => d[0])
  .sort((a, b) => ordemGovernos.indexOf(a[0]) - ordemGovernos.indexOf(b[0]));
const porHab = (v) => (m.populacao ? `R$ ${(v / m.populacao).toLocaleString("pt-BR", {minimumFractionDigits: 2, maximumFractionDigits: 2})}` : "—");
```

<p class="muted"><a href="../../municipios">← Todos os municípios</a></p>

# Emendas parlamentares em ${m.nome} (${m.uf})

<div class="chips">
  <span class="chip">${m.uf}</span>
  <span class="chip">${m.populacao ? `${fmt(m.populacao)} habitantes (IBGE, ${m.ano_populacao})` : "população não informada"}</span>
</div>

```js
display(m.total > 0
  ? html`<div class="emendas-destaque">
      <div class="topo-emendas">
        <div>
          <div class="rotulo">Emendas parlamentares pagas desde 2019</div>
          <div class="total">${reais(m.total)}</div>
        </div>
        <div class="partes">
          <div><b>${porHab(m.total)}</b><span>por habitante</span></div>
          <div><b>${fmt(m.posicao_uf)}º de ${fmt(m.municipios_uf)}</b><span>no estado, por habitante</span></div>
        </div>
      </div>
      <div class="por-periodo">${porGoverno.map(([g, v]) => html`<span><b>${rotulo(g)}:</b> ${reais(v)}</span>`)}</div>
    </div>`
  : html`<div class="emendas-destaque vazio-suave">Nenhum pagamento de emenda parlamentar aplicado em ${m.nome} desde 2019, segundo o Portal da Transparência.</div>`);
```

```js
display(compartilhar(m.total > 0
  ? `${m.nome} (${m.uf}) recebeu ${reais(m.total)} em emendas parlamentares desde 2019. Veja quem mandou:`
  : `Emendas parlamentares em ${m.nome} (${m.uf}):`));
```

## Por tipo de emenda

```js
const NOMES_TIPO = {
  pix: "Individual, emenda Pix (transferência especial)",
  individual: "Individual, com finalidade definida",
  bancada: "De bancada estadual",
  comissao: "De comissão",
  relator: "De relator-geral (até 2022)",
  outras: "Outras"
};
const periodoTipo = view(Inputs.radio(["Desde 2019", ...porGoverno.map(([g]) => g)],
  {label: "Período", format: (g) => (g === "Desde 2019" ? g : rotulo(g)), value: "Desde 2019"}));
```

```js
const tipos = d3.rollups(m.por_tipo.filter((d) => periodoTipo === "Desde 2019" || d[0] === periodoTipo),
  (v) => d3.sum(v, (d) => d[2]), (d) => d[1]).sort((a, b) => b[1] - a[1]);
const somaTipos = d3.sum(tipos, (d) => d[1]);
display(tipos.length
  ? html`<div class="barras-tipo">${tipos.map(([tipo, v]) => html`<div class="barra-tipo">
      <div class="barra-tipo-texto"><span>${NOMES_TIPO[tipo] ?? tipo}</span><b>${reais(v)}</b></div>
      <div class="barra"><span style=${`width:${(100 * v) / somaTipos}%`}></span></div>
    </div>`)}</div>`
  : html`<div class="vazio">Sem pagamentos no período.</div>`);
```

<p class="muted">Individual: indicada por um deputado ou senador. De bancada: pelos parlamentares do estado em conjunto. De comissão: por uma comissão da Câmara ou do Senado. De relator-geral: pelo relator do Orçamento, até 2022. <a href="../../emendas">Mais sobre os tipos de emenda</a>.</p>

## Quem mandou emendas individuais para ${m.nome}

```js
const quem = m.parlamentares.map(([casa, id, nome, partido, uf, governo, total, pix, finalidade]) =>
  ({casa, id, comPagina: nome != null, nome: nome ?? "(nome não encontrado)", partido: partido ?? "—", uf: uf ?? "—",
    governo, total, pix, finalidade}));
const periodoQuem = view(Inputs.radio(["Desde 2019", ...new Set(quem.map((d) => d.governo))],
  {label: "Período", format: (g) => (g === "Desde 2019" ? g : rotulo(g)), value: "Desde 2019"}));
```

```js
// "Desde 2019" soma os dois governos: cada parlamentar aparece uma vez, com o partido mais recente.
const agrupadosQuem = periodoQuem !== "Desde 2019"
  ? quem.filter((d) => d.governo === periodoQuem)
  : [...d3.rollup(quem, (v) => ({...v.sort((a, b) => ordemGovernos.indexOf(b.governo) - ordemGovernos.indexOf(a.governo))[0],
      total: d3.sum(v, (d) => d.total), pix: d3.sum(v, (d) => d.pix), finalidade: d3.sum(v, (d) => d.finalidade)}),
      (d) => `${d.casa}|${d.id}`).values()];
const buscaQuem = view(campoBusca(agrupadosQuem.sort((a, b) => b.total - a.total),
  {placeholder: "Nome do parlamentar", unidade: ["parlamentar", "parlamentares"]}));
```

```js
display(buscaQuem.length
  ? tabelaParlamentares(buscaQuem.map((d) => ({...d, casa_txt: d.casa === "senado" ? "Senador(a)" : "Deputado(a)",
      partido_uf: d.partido === "—" ? "—" : `${d.partido}-${d.uf}`, total_txt: reais(d.total), pix_txt: reais(d.pix), fin_txt: reais(d.finalidade)})), [
      ["nome", "Parlamentar"], ["casa_txt", "Cargo"], ["partido_uf", "Partido-UF"], ["total_txt", "Total pago"],
      ["pix_txt", "Emenda Pix"], ["fin_txt", "Finalidade definida"]
    ], {limite: 300, link: (d) => (d.comPagina ? `../../${d.casa === "senado" ? "senador" : "deputado"}/${d.id}` : null)})
  : html`<div class="vazio">${quem.length ? "Nenhum parlamentar com esse nome." : "Nenhuma emenda individual ligada a um parlamentar foi aplicada aqui desde 2019."}</div>`);
```

<p class="muted">Valor efetivamente pago, segundo o Portal da Transparência; o partido é o do parlamentar no período. Contam os pagamentos à prefeitura, aos fundos municipais e às entidades da cidade, e os feitos por meio da Caixa, do Banco do Brasil, de órgãos federais ou de empresas fornecedoras quando o convênio ou a própria emenda indica este município. Pagamentos ao governo do estado ou a órgãos estaduais não entram aqui, mesmo quando o endereço deles é nesta cidade, porque o dinheiro pode ser aplicado em qualquer lugar do estado. Também não entram fundações e associações com sede aqui que receberam emenda de parlamentar de outro estado sem local definido (nacional ou em vários lugares): a sede delas não diz onde o projeto foi feito. O valor por habitante usa a estimativa de população mais recente do IBGE. Os números mostram para onde foi o dinheiro, não avaliam a conduta de ninguém. <a href="../../metodologia">Como funciona</a>.</p>

<a id="votos-emendas"></a>

## Votos e emendas dos parlamentares atuais

```js
const atuais = (m.votos_emendas ?? []).map(([casa, id, nome, ano, votos, emendas, comPagina]) =>
  ({casa, id, comPagina, nome: nome ?? "(nome não encontrado)", casa_txt: casa === "senado" ? "Senador(a)" : "Deputado(a)",
    eleicao: String(ano), votos, emendas, emendas_txt: reais(emendas),
    por_voto: votos > 0 && emendas > 0 ? `R$ ${fmt(Math.round(emendas / votos))}` : "—"}));
display(atuais.length
  ? tabelaParlamentares(atuais, [
      ["nome", "Parlamentar"], ["casa_txt", "Cargo"], ["eleicao", "Eleito em"], ["votos", "Votos aqui"],
      ["emendas_txt", "Emendas pagas aqui no mandato"], ["por_voto", "Emendas por voto"]
    ], {limite: 300, link: (d) => (d.comPagina ? `../../${d.casa === "senado" ? "senador" : "deputado"}/${d.id}` : null)})
  : html`<div class="vazio">Sem dados de votos e emendas dos mandatos em curso para ${m.nome}.</div>`);
```

<p class="muted">Deputados federais e senadores com mandato em curso: os votos que tiveram em ${m.nome} na eleição que deu o mandato (TSE) e as emendas individuais pagas aqui desde o começo desse mandato (Portal da Transparência). Aparecem todos os que mandaram emenda para cá e, em cada Casa, os dez que tiveram mais votos aqui. Senadores eleitos em 2018 estão no mandato desde 2019; os eleitos em 2022, desde 2023. Suplentes de senador não aparecem, porque não têm votos próprios. A relação vale nos dois sentidos e não prova que uma coisa causou a outra. <a href="../../eleicoes#base-eleitoral">Como funciona</a>.</p>
