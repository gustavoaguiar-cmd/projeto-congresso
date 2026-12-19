---
title: Início
---

# Projeto Congresso

Como deputados e senadores votam em relação à orientação do governo, votação por votação, desde 2019. Em breve: cruzamento com as emendas parlamentares pagas a cada um.

```js
const resumo = FileAttachment("data/resumo.json").json();
const camaraPartidos = FileAttachment("data/camara_partidos.csv").csv({typed: true});
const senadoPartidos = FileAttachment("data/senado_partidos.csv").csv({typed: true});
```

```js
import {rotuloGoverno} from "./components/glossario.js";
const num = (x) => x.toLocaleString("pt-BR");
const governoAtual = resumo.governos.find((g) => g.fim === null);
```

<div class="grid grid-cols-4">
  <div class="card"><h2>Votações na Câmara</h2><span class="big">${num(resumo.camara_votacoes)}</span></div>
  <div class="card"><h2>Votos de deputados</h2><span class="big">${num(resumo.camara_votos)}</span></div>
  <div class="card"><h2>Votações no Senado</h2><span class="big">${num(resumo.senado_votacoes)}</span></div>
  <div class="card"><h2>Votação mais recente</h2><span class="big">${new Date(resumo.ultima_votacao + "T12:00").toLocaleDateString("pt-BR")}</span></div>
</div>

## Alinhamento à orientação do governo, por partido

Média dos parlamentares de cada partido no período ${rotuloGoverno(governoAtual)}. Só entram votos em que o governo orientou Sim ou Não e parlamentares com votos suficientes.

```js
function barras(dados, titulo, width) {
  return Plot.plot({
    title: titulo,
    width,
    marginLeft: 110,
    height: dados.length * 22 + 40,
    x: {domain: [0, 100], label: "% de votos iguais à orientação do governo", grid: true},
    y: {label: null},
    marks: [
      Plot.barX(dados, {x: "pct_medio", y: "partido", sort: {y: "-x"}, fill: "#3b5bdb"}),
      Plot.text(dados, {x: "pct_medio", y: "partido", text: (d) => d.pct_medio.toLocaleString("pt-BR"), dx: 18}),
      Plot.ruleX([0])
    ]
  });
}
```

<div class="grid grid-cols-2">
  <div class="card">${resize((width) => barras(camaraPartidos.filter((d) => d.governo === governoAtual.presidente), "Câmara dos Deputados", width))}</div>
  <div class="card">${resize((width) => barras(senadoPartidos.filter((d) => d.governo === governoAtual.presidente), "Senado Federal", width))}</div>
</div>

<p class="muted">Dados atualizados em ${resumo.gerado_em}. Veja <a href="./camara">cada deputado</a> e <a href="./votacoes">cada votação</a>. Fontes: dados abertos da Câmara dos Deputados e do Senado Federal. <a href="./metodologia">Como os votos são classificados</a>.</p>
