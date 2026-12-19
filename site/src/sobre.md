---
title: Sobre o projeto
---

# Sobre o projeto

<p class="lead">O Projeto Congresso junta, num lugar só e em linguagem simples, como cada deputado e senador vota e quanto cada um indicou em emendas ao Orçamento. Os dados são oficiais e públicos; o que fazemos é organizar, cruzar e explicar.</p>

## A ideia

Emendas parlamentares movimentam dezenas de bilhões de reais por ano e chegam a quase todos os municípios do país. Ao mesmo tempo, o governo precisa de votos no Congresso para aprovar o que propõe. A pergunta que move o projeto é de ciência política: **os pagamentos de emendas andam junto com os votos a favor do governo?**

Para responder, o projeto reúne todas as votações nominais da Câmara e do Senado desde 2019, a orientação do governo em cada uma e todos os pagamentos de emendas registrados no Portal da Transparência. O método está descrito em [Como funciona](./metodologia) e o código pode ser conferido por qualquer pessoa.

O resultado é sempre uma **associação estatística**. Ela ajuda a entender o funcionamento do sistema político, mas não é prova de troca de voto nem acusação contra ninguém. Votar com o governo, ou contra ele, e indicar emendas são atividades legítimas do mandato.

## Princípios

<div class="cartoes">
  <div class="cartao"><h3>Dados oficiais</h3><p>Câmara dos Deputados, Senado Federal e Portal da Transparência (CGU). Nada é digitado à mão; tudo é baixado e atualizado automaticamente todos os dias.</p></div>
  <div class="cartao"><h3>Código aberto</h3><p>Cada passo, da coleta ao cálculo, está no <a href="https://github.com/gustavoaguiar-cmd/projeto-congresso">GitHub</a>. Os dados tratados ficam livres para baixar no <a href="https://huggingface.co/datasets/gustavoaguiar-cmd/projeto-congresso-dados">Hugging Face</a>.</p></div>
  <div class="cartao"><h3>Linguagem neutra</h3><p>Mostramos o que os números dizem e o que eles não dizem. Os mesmos critérios valem para todos os partidos e todos os governos.</p></div>
  <div class="cartao"><h3>Gratuito e sem anúncios</h3><p>Qualquer pessoa pode usar, citar e reaproveitar, inclusive em pesquisa, jornalismo e sala de aula.</p></div>
</div>

## Como ajudar

O projeto é mantido por uma pessoa, no tempo livre, e se sustenta com ajuda voluntária. Há várias formas de contribuir:

- **Ideias e correções.** Viu um dado errado, um nome trocado ou uma explicação confusa? Abra uma [issue no GitHub](https://github.com/gustavoaguiar-cmd/projeto-congresso/issues) ou escreva para o contato abaixo. Pedidos de correção seguem o mesmo caminho público para todos.
- **Código e análise.** Quem programa ou estuda dados pode propor melhorias diretamente no repositório.
- **Divulgação.** Compartilhe uma página que tenha ajudado você a entender algo.
- **Doação.** Ajuda a pagar o domínio e os serviços e a manter o projeto atualizado.

<a id="doacoes"></a>

## Doações

<div class="explica">
<p><b>Doações voluntárias, sem nenhuma influência sobre o que é publicado.</b> Doar não dá direito a acesso antecipado, a pedido de análise nem a alteração ou retirada de dados.</p>
<p><b>Não aceitamos doações</b> de governos e órgãos públicos (União, estados, prefeituras, câmaras, consórcios e empresas públicas), de parlamentares no exercício do mandato (federais, estaduais e municipais) e seus gabinetes, nem de partidos políticos. Uma doação dessas fontes identificada depois é devolvida.</p>
<p><b>Contas abertas.</b> Tudo o que entra e sai fica registrado no arquivo <a href="https://github.com/gustavoaguiar-cmd/projeto-congresso/blob/main/FINANCAS.md">FINANCAS.md</a>, atualizado todo mês.</p>
</div>

```js
const pixCodigo = "00020126530014BR.GOV.BCB.PIX0131contato@projetocongresso.com.br5204000053039865802BR5925Gustavo de Antonio Aguiar6009SAO PAULO621405109zcqyVVnrG6304A056";
const botaoCopiar = html`<button class="botao cheio" type="button">Copiar código Pix</button>`;
botaoCopiar.onclick = async () => {
  try { await navigator.clipboard.writeText(pixCodigo); botaoCopiar.textContent = "Código copiado!"; }
  catch { botaoCopiar.textContent = "Selecione o código abaixo e copie"; }
};
```

<div class="pix">
  <div class="pix-qr"><img src="./pix-qr.svg" alt="QR code do Pix de doação ao Projeto Congresso" width="220" height="220"></div>
  <div class="pix-texto">
    <h3>Doe por Pix</h3>
    <p><b>Chave (e-mail):</b> contato@projetocongresso.com.br<br><b>Titular:</b> Gustavo de Antonio Aguiar, mantenedor do projeto</p>
    <p>Aponte a câmera do app do seu banco para o QR code ou use o "Pix copia e cola". O valor é livre.</p>
    ${botaoCopiar}
    <details><summary>Ver o código "copia e cola"</summary><code class="pix-codigo">${pixCodigo}</code></details>
  </div>
</div>

## Contato

<p>Dúvidas, sugestões, correções ou parcerias de pesquisa: <a href="mailto:contato@projetocongresso.com.br">contato@projetocongresso.com.br</a>.</p>

<p class="muted">Projeto independente, sem vínculo com partidos, governos ou com o Congresso Nacional. Feito por Gustavo.</p>
