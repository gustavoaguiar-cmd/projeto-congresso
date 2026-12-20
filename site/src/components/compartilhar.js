// Botões para compartilhar a página: WhatsApp, copiar o link e, no celular, o menu do aparelho.
import {html} from "npm:htl";
import {t} from "./i18n.js";

// Endereço oficial da página (sem o idioma trocado e sem parâmetros de rastreio).
function enderecoDaPagina() {
  return "https://projetocongresso.com.br" + location.pathname.replace(/^\/projeto-congresso/, "").replace(/\.html$/, "");
}

export function compartilhar(texto) {
  const url = enderecoDaPagina();
  const whats = `https://wa.me/?text=${encodeURIComponent(`${texto} ${url}`)}`;
  const aviso = html`<span class="compartilhar-aviso" role="status"></span>`;
  const copiar = html`<button type="button" class="botao vazado">${t("Copiar link")}</button>`;
  copiar.onclick = async () => {
    try {
      await navigator.clipboard.writeText(url);
      aviso.textContent = t("Link copiado.");
    } catch {
      aviso.textContent = url;
    }
  };
  // O menu de compartilhar do celular (Instagram, Telegram, e-mail...) só existe em alguns navegadores.
  const nativo = typeof navigator !== "undefined" && navigator.share
    ? Object.assign(html`<button type="button" class="botao vazado">${t("Compartilhar")}</button>`, {
        onclick: () => navigator.share({title: document.title, text: texto, url}).catch(() => {})
      })
    : "";
  return html`<div class="compartilhar">
    <a class="botao cheio" href=${whats} target="_blank" rel="noopener">${t("Enviar no WhatsApp")}</a>
    ${nativo}
    ${copiar}
    ${aviso}
  </div>`;
}
