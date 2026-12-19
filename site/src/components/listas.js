// Listas e tabelas feitas à mão, pensadas para celular e para leitura simples.
import {html} from "npm:htl";

const fmt = (x) => (x == null ? "—" : Number(x).toLocaleString("pt-BR"));
const dataBR = (d) => (d ? new Date(d).toLocaleDateString("pt-BR", {timeZone: "UTC"}) : "—");

// Mostra no máximo `limite` itens e avisa quantos ficaram de fora.
function aviso(total, limite) {
  return total > limite
    ? html`<p class="muted">Mostrando ${fmt(limite)} de ${fmt(total)}. Use os filtros ou a busca para encontrar o resto.</p>`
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
          ? html`<span class="selo ${v.resultado?.startsWith("Votou como") ? "seguiu" : v.resultado?.startsWith("Votou contra") ? "contrariou" : ""}">${v.voto?.startsWith("— ") ? v.voto.slice(2) : `Votou ${v.voto}`}</span>`
          : html`<span class="selo">${fmt(v.votosSim)} Sim × ${fmt(v.votosNao)} Não</span>`}
      </summary>
      <div class="detalhe">
        <p><b>Assunto:</b> ${v.temas ?? "—"}<br><b>Tipo de proposta:</b> ${v.tipo}</p>
        <p><b>Resumo do projeto:</b> ${v.ementa ?? "—"}</p>
        <p><b>Governo orientou:</b> ${v.orient_governo ?? "não orientou"}
          ${comVoto
            ? html` · <b>Voto:</b> ${v.voto} · <b>Em relação ao governo:</b> ${v.resultado}`
            : html` · <b>Placar:</b> ${fmt(v.votosSim)} Sim × ${fmt(v.votosNao)} Não · <b>Seguiram o governo:</b> ${fmt(v.pct_seguiu)}% dos deputados`}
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
      if (chave === "nome") return html`<td class="nome">${link ? html`<a href=${link(d)}>${valor}</a>` : valor}</td>`;
      return html`<td data-rotulo=${titulo} class=${typeof valor === "number" ? "num" : ""}>${typeof valor === "number" ? fmt(valor) : valor ?? "—"}</td>`;
    })}</tr>`)}</tbody>
  </table></div>
  ${aviso(linhas.length, limite)}`;
}
