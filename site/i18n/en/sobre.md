---
title: About the project
---

# About the project

<p class="lead">Projeto Congresso brings together, in one place and in plain language, how each Brazilian deputy and senator votes and how much each of them directed in federal budget amendments. The data are official and public; what we do is organize, cross-check and explain them.</p>

## The idea

Parliamentary budget amendments move tens of billions of reais a year and reach almost every municipality in Brazil. At the same time, the government needs votes in Congress to pass its proposals. The question behind the project is a political science one: **do amendment payments go hand in hand with votes for the government?**

To answer it, the project gathers every roll-call vote in the Chamber of Deputies and the Senate since 2019, the government's guidance on each one and every amendment payment recorded on the Transparency Portal. The method is described in [How it works](./metodologia) and anyone can check the code.

The result is always a **statistical association**. It helps to understand how the political system works, but it is not proof of vote trading nor an accusation against anyone. Voting with or against the government, and directing amendments, are legitimate parts of a legislator's job.

## Principles

<div class="cartoes">
  <div class="cartao"><h3>Official data</h3><p>Chamber of Deputies, Federal Senate and Transparency Portal (CGU). Nothing is typed by hand; everything is downloaded and updated automatically every day.</p></div>
  <div class="cartao"><h3>Open source</h3><p>Every step, from collection to calculation, is on <a href="https://github.com/gustavoaguiar-cmd/projeto-congresso">GitHub</a>. The processed data are free to download on <a href="https://huggingface.co/datasets/gustavoaguiar-cmd/projeto-congresso-dados">Hugging Face</a>.</p></div>
  <div class="cartao"><h3>Neutral language</h3><p>We show what the numbers say and what they do not. The same criteria apply to every party and every administration.</p></div>
  <div class="cartao"><h3>Free and ad-free</h3><p>Anyone can use, cite and reuse it, including in research, journalism and the classroom.</p></div>
</div>

## How to help

The project is maintained by one person, in their spare time, and relies on volunteer support. There are several ways to contribute:

- **Ideas and corrections.** Spotted wrong data, a mixed-up name or a confusing explanation? Open an [issue on GitHub](https://github.com/gustavoaguiar-cmd/projeto-congresso/issues) or write to the contact below. Correction requests follow the same public path for everyone.
- **Code and analysis.** Programmers and data people can propose improvements directly in the repository.
- **Spread the word.** Share a page that helped you understand something.
- **Donate.** It helps pay for the domain and services and keep the project up to date.

<a id="doacoes"></a>

## Donations

<div class="explica">
<p><b>Voluntary donations, with no influence whatsoever on what is published.</b> Donating gives no right to early access, to request analyses, or to change or remove data.</p>
<p><b>We do not accept donations</b> from governments and public bodies (federal, state and municipal governments, councils, consortia and state-owned companies), from legislators in office (federal, state and municipal) and their offices, or from political parties. A donation from these sources identified later is returned.</p>
<p><b>Open accounts.</b> Everything that comes in and goes out is recorded in the <a href="https://github.com/gustavoaguiar-cmd/projeto-congresso/blob/main/FINANCAS.md">FINANCAS.md</a> file, updated every month.</p>
</div>

```js
const pixCodigo = "00020126530014BR.GOV.BCB.PIX0131contato@projetocongresso.com.br5204000053039865802BR5925Gustavo de Antonio Aguiar6009SAO PAULO621405109zcqyVVnrG6304A056";
const botaoCopiar = html`<button class="botao cheio" type="button">Copy Pix code</button>`;
botaoCopiar.onclick = async () => {
  try { await navigator.clipboard.writeText(pixCodigo); botaoCopiar.textContent = "Code copied!"; }
  catch { botaoCopiar.textContent = "Select the code below and copy it"; }
};
```

<div class="pix">
  <div class="pix-qr"><img src="./pix-qr.svg" alt="Pix QR code for donations to Projeto Congresso" width="220" height="220"></div>
  <div class="pix-texto">
    <h3>Donate with Pix</h3>
    <p><b>Key (e-mail):</b> contato@projetocongresso.com.br<br><b>Account holder:</b> Gustavo de Antonio Aguiar, project maintainer</p>
    <p>Pix is Brazil's instant payment system: point your banking app's camera at the QR code or use "Pix copia e cola". Any amount is welcome. To donate from abroad, write to us.</p>
    ${botaoCopiar}
    <details><summary>Show the "copia e cola" code</summary><code class="pix-codigo">${pixCodigo}</code></details>
  </div>
</div>

## Contact

<p>Questions, suggestions, corrections or research partnerships: <a href="mailto:contato@projetocongresso.com.br">contato@projetocongresso.com.br</a>.</p>

<p class="muted">An independent project with no ties to parties, governments or the National Congress. Made by Gustavo.</p>
