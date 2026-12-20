// Listas e tabelas feitas à mão, pensadas para celular e para leitura simples.
import {html} from "npm:htl";
import {t, LOCALE} from "./i18n.js";

const fmt = (x) => (x == null ? "—" : Number(x).toLocaleString(LOCALE));
const dataBR = (d) => (d ? new Date(d).toLocaleDateString(LOCALE, {timeZone: "UTC"}) : "—");

// Mostra no máximo `limite` itens e avisa quantos ficaram de fora.
function aviso(total, limite) {
  return total > limite
    ? html`<p class="muted">${t("Mostrando")} ${fmt(limite)} ${t("de")} ${fmt(total)}. ${t("Use os filtros ou a busca para encontrar o resto.")}</p>`
    : "";
}

// Uma votação por linha; clicar abre o detalhe logo abaixo (elemento <details>).
// Cada item: {data, projetos, tipo, o_que, temas, ementa, orient_governo, votosSim, votosNao, pct_seguiu, voto, resultado}
export function listaVotacoes(itens, {limite = 200, comVoto = false} = {}) {
  const mostrados = itens.slice(0, limite);
  return html`<div class="lista-votacoes">
    ${mostrados.map((v) => html`<details class="votacao">
      <summary>
        <span class="data">${dataBR(v.data)}</span>
        <b>${v.projetos ?? "—"}</b>
        <span class="o-que">${v.o_que}</span>
        ${comVoto
          ? html`<span class="selo ${v.alin === "seguiu" ? "seguiu" : v.alin === "contrariou" ? "contrariou" : ""}">${v.voto == null ? t("Sem registro de voto") : v.voto.startsWith("— ") ? v.voto.slice(2) : `${t("Votou")} ${t(v.voto)}`}</span>`
          : html`<span class="selo">${fmt(v.votosSim)} ${t("Sim")} × ${fmt(v.votosNao)} ${t("Não")}</span>`}
      </summary>
      <div class="detalhe">
        <p><b>${t("Assunto")}:</b> ${v.temas ?? "—"}<br><b>${t("Tipo de proposta")}:</b> ${v.tipo}</p>
        <p><b>${t("Resumo do projeto")}:</b> ${v.ementa ?? "—"}</p>
        <p><b>${t("Governo orientou")}:</b> ${t(v.orient_governo) ?? t("não orientou")}
          ${comVoto
            ? html` · <b>${t("Voto")}:</b> ${t(v.voto)} · <b>${t("Em relação ao governo")}:</b> ${v.resultado}`
            : html` · <b>${t("Placar")}:</b> ${fmt(v.votosSim)} ${t("Sim")} × ${fmt(v.votosNao)} ${t("Não")} · <b>${t("Seguiram o governo")}:</b> ${fmt(v.pct_seguiu)}% ${t("dos deputados")}`}
        </p>
      </div>
    </details>`)}
  </div>
  ${aviso(itens.length, limite)}`;
}

// Tabela simples de parlamentares, com o nome virando link quando há `link`.
export function tabelaParlamentares(linhas, colunas, {link, limite = 1000} = {}) {
  const mostradas = linhas.slice(0, limite);
  return html`<div class="tabela-rolagem"><table class="tabela">
    <thead><tr>${colunas.map(([, titulo]) => html`<th>${titulo}</th>`)}</tr></thead>
    <tbody>${mostradas.map((d) => html`<tr>${colunas.map(([chave]) => {
      const valor = d[chave];
      // data-rotulo: no celular a tabela vira cartões, e cada valor mostra o nome da coluna ao lado.
      const titulo = colunas.find(([c]) => c === chave)[1];
      const alvo = link?.(d);
      if (chave === "nome") return html`<td class="nome">${alvo ? html`<a href=${alvo}>${valor}</a>` : valor}</td>`;
      return html`<td data-rotulo=${titulo} class=${typeof valor === "number" ? "num" : ""}>${typeof valor === "number" ? fmt(valor) : valor ?? "—"}</td>`;
    })}</tr>`)}</tbody>
  </table></div>
  ${aviso(linhas.length, limite)}`;
}
