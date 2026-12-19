// Barra de filtros: vários seletores lado a lado, que se reorganizam no celular.
import {html} from "npm:htl";
import * as Inputs from "npm:@observablehq/inputs";
import {t, LOCALE} from "./i18n.js";

export function barraFiltros(campos) {
  return Inputs.form(campos, {template: (entradas) => html`<div class="filtros">${Object.values(entradas)}</div>`});
}

// Campo de busca com o rótulo em cima. `unidade` = [singular, plural], ex.: ["deputado", "deputados"].
export function campoBusca(dados, {placeholder, unidade: [singular, plural]}) {
  const busca = Inputs.search(dados, {
    label: t("Buscar"),
    placeholder,
    format: (n) => `${n.toLocaleString(LOCALE)} ${n === 1 ? singular : plural}`
  });
  busca.classList.add("busca");
  return busca;
}
