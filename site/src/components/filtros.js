// Barra de filtros: vários seletores lado a lado, que se reorganizam no celular.
import {html} from "npm:htl";
import * as Inputs from "npm:@observablehq/inputs";

export function barraFiltros(campos) {
  return Inputs.form(campos, {template: (entradas) => html`<div class="filtros">${Object.values(entradas)}</div>`});
}

// Campo de busca com o rótulo em cima. `unidade` = [singular, plural], ex.: ["deputado", "deputados"].
export function campoBusca(dados, {placeholder, unidade: [singular, plural]}) {
  const busca = Inputs.search(dados, {
    label: "Buscar",
    placeholder,
    format: (n) => `${n.toLocaleString("pt-BR")} ${n === 1 ? singular : plural}`
  });
  busca.classList.add("busca");
  return busca;
}
