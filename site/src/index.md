---
title: Início
---

```js
import {rotuloGoverno} from "./components/glossario.js";
import {barrasPartidos} from "./components/graficos.js";
const resumo = FileAttachment("data/resumo.json").json();
const camaraPartidos = FileAttachment("data/camara_partidos.csv").csv({typed: true});
const senadoPartidos = FileAttachment("data/senado_partidos.csv").csv({typed: true});
```

```js
const num = (x) => x.toLocaleString("pt-BR");
const governoAtual = resumo.governos.find((g) => g.atual) ?? resumo.governos.at(-1);
```

<div class="hero">
  <h1>Como cada deputado e senador vota, e quanto recebe em emendas</h1>
  <p>Todos os votos nominais da Câmara e do Senado desde 2019, comparados com a orientação do governo e cruzados com as emendas parlamentares pagas a cada um. Dados oficiais, método aberto.</p>
  <div class="botoes">
    <a class="botao cheio" href="./camara">Ver os deputados</a>
    <a class="botao vazado" href="./emendas">Emendas e votos</a>
    <a class="botao vazado" href="./municipios">Quanto chegou à sua cidade</a>
    <a class="botao vazado" href="./eleicoes">Fundo eleitoral e emendas</a>
    <a class="botao vazado" href="./votacoes">Ver as votações</a>
    <a class="botao vazado" href="./metodologia">Como funciona</a>
  </div>
</div>

<div class="faixa-projeto">
  <div class="faixa-texto">
    <h2>A ideia do projeto</h2>
    <p>Um estudo aberto de ciência política com uma pergunta simples: <b>os pagamentos de emendas andam junto com os votos a favor do governo?</b> Para responder, juntamos as votações da Câmara e do Senado e os pagamentos de emendas desde 2019, e mostramos tudo em linguagem simples, parlamentar por parlamentar. O resultado é uma associação estatística, não acusação contra ninguém.</p>
    <p>É gratuito, sem anúncios e de código aberto, mantido por uma pessoa com ajuda voluntária.</p>
  </div>
  <div class="faixa-apoio">
    <h3>Apoie o projeto</h3>
    <p>Doações ajudam a pagar domínio e serviços e a manter os dados em dia. As contas são abertas.</p>
    <a class="botao cheio" href="./sobre#doacoes">Como doar</a>
    <a class="botao vazado" href="./sobre">Sobre o projeto</a>
  </div>
</div>

<div class="numeros">
  <div class="numero"><div class="rotulo">Votações na Câmara</div><div class="valor">${num(resumo.camara_votacoes)}</div></div>
  <div class="numero"><div class="rotulo">Votos de deputados</div><div class="valor">${num(resumo.camara_votos)}</div></div>
  <div class="numero"><div class="rotulo">Votações no Senado</div><div class="valor">${num(resumo.senado_votacoes)}</div></div>
  <div class="numero"><div class="rotulo">Emendas pagas desde 2019</div><div class="valor">R$ ${num(resumo.emendas_pago_bi)} bi</div></div>
  <div class="numero"><div class="rotulo">Votação mais recente</div><div class="valor">${new Date(resumo.ultima_votacao + "T12:00").toLocaleDateString("pt-BR")}</div></div>
</div>

## Como ler os números

<div class="cartoes">
  <div class="cartao"><div class="passo">1</div><h3>Voto × orientação do governo</h3><p>Em cada votação nominal, o voto do parlamentar é comparado com o que o governo orientou: Sim ou Não.</p></div>
  <div class="cartao"><div class="passo">2</div><h3>Separado por governo</h3><p>O cálculo é feito para cada governo. Quem foi base de um pode ter sido oposição do outro.</p></div>
  <div class="cartao"><div class="passo">3</div><h3>Associação, não acusação</h3><p>Votar com o governo é normal para a base. Os números mostram padrões, não provam conduta individual.</p></div>
</div>

## Quanto cada partido vota com o governo

Média dos parlamentares de cada partido no período ${rotuloGoverno(governoAtual)}.

<div class="grid grid-cols-2">
  <div class="card">${resize((width) => barrasPartidos(camaraPartidos.filter((d) => d.governo === governoAtual.mandato), {width, titulo: "Câmara dos Deputados"}))}</div>
  <div class="card">${resize((width) => barrasPartidos(senadoPartidos.filter((d) => d.governo === governoAtual.mandato), {width, titulo: "Senado Federal"}))}</div>
</div>

<div class="cartoes">
  <a class="cartao" href="./emendas"><h3>Emendas e votos</h3><p>Quanto cada parlamentar e cada estado recebeu em emendas desde 2019, por tipo (individual, Pix, bancada, comissão, relator), e se o mesmo deputado vota mais com o governo depois de um pagamento.</p></a>
</div>

<p class="muted">Dados atualizados em ${resumo.gerado_em}, todos os dias de manhã.</p>
