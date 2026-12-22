// Base eleitoral e emendas no mandato: onde o parlamentar teve votos e para onde mandou emendas.
// Dados de transform/base_eleitoral.py, via data/_base_eleitoral.py.
import {html} from "npm:htl";
import {IDIOMA, LOCALE} from "./i18n.js";
import {reais} from "./emendas.js";
import {tabelaParlamentares} from "./listas.js";

const fmt = (x) => (x == null ? "—" : Number(x).toLocaleString(LOCALE));
const pct = (x) => (x == null ? "—" : `${Math.round(100 * x)}%`);
const mes = (ym) => (ym ? new Date(`${ym}-15`).toLocaleDateString(LOCALE, {month: "long", year: "numeric", timeZone: "UTC"}) : "—");

const TEXTO = {
  pt: {
    eleicao: (m) => `Eleição de ${m.ano_eleicao} · mandato ${m.inicio}–${m.fim}`,
    votos: (m) => `${fmt(m.votos)} votos no estado. Emendas individuais pagas a municípios do estado no mandato, até ${mes(m.ate)}: <b>${reais(m.emendas)}</b>, em ${fmt(m.municipios_com_emenda)} municípios.`,
    onde: (m) => `<b>${pct(m.fracao_votos_onde_mandou)}</b> dos votos vieram de municípios que receberam essas emendas, onde mora ${pct(m.fracao_populacao_onde_mandou)} da população do estado.`,
    base: (m) => `Metade dos votos veio de ${fmt(m.municipios_base)} município(s), com ${pct(m.fracao_populacao_base)} da população do estado; eles receberam <b>${pct(m.fracao_emendas_base)}</b> das emendas.`,
    sem: "Ainda sem emenda individual paga a município no mandato.",
    df: "No Distrito Federal, que é um município só, a comparação entre municípios não se aplica.",
    colunas: [["nome", "Município"], ["votos", "Votos"], ["emendas_txt", "Emendas no mandato"], ["por_voto", "Emendas por voto"]],
    vazio: "Sem eleição para este cargo ligada a este nome em 2018 ou 2022. Suplente de senador não tem votos próprios: os votos são do titular da chapa."
  },
  en: {
    eleicao: (m) => `${m.ano_eleicao} election · term ${m.inicio}–${m.fim}`,
    votos: (m) => `${fmt(m.votos)} votes in the state. Individual amendments paid to the state's municipalities during the term, up to ${mes(m.ate)}: <b>${reais(m.emendas)}</b>, in ${fmt(m.municipios_com_emenda)} municipalities.`,
    onde: (m) => `<b>${pct(m.fracao_votos_onde_mandou)}</b> of the votes came from municipalities that received these amendments, home to ${pct(m.fracao_populacao_onde_mandou)} of the state's population.`,
    base: (m) => `Half of the votes came from ${fmt(m.municipios_base)} municipality(ies), with ${pct(m.fracao_populacao_base)} of the state's population; they received <b>${pct(m.fracao_emendas_base)}</b> of the amendments.`,
    sem: "No individual amendment paid to a municipality during the term yet.",
    df: "The Federal District is a single municipality, so the comparison between municipalities does not apply.",
    colunas: [["nome", "Municipality"], ["votos", "Votes"], ["emendas_txt", "Amendments in the term"], ["por_voto", "Amendments per vote"]],
    vazio: "No election for this office linked to this name in 2018 or 2022. An alternate senator has no votes of their own: the votes belong to the ticket's main candidate."
  },
  es: {
    eleicao: (m) => `Elección de ${m.ano_eleicao} · mandato ${m.inicio}–${m.fim}`,
    votos: (m) => `${fmt(m.votos)} votos en el estado. Enmiendas individuales pagadas a municipios del estado en el mandato, hasta ${mes(m.ate)}: <b>${reais(m.emendas)}</b>, en ${fmt(m.municipios_com_emenda)} municipios.`,
    onde: (m) => `<b>${pct(m.fracao_votos_onde_mandou)}</b> de los votos vinieron de municipios que recibieron esas enmiendas, donde vive el ${pct(m.fracao_populacao_onde_mandou)} de la población del estado.`,
    base: (m) => `La mitad de los votos vino de ${fmt(m.municipios_base)} municipio(s), con el ${pct(m.fracao_populacao_base)} de la población del estado; recibieron el <b>${pct(m.fracao_emendas_base)}</b> de las enmiendas.`,
    sem: "Todavía sin enmienda individual pagada a un municipio en el mandato.",
    df: "En el Distrito Federal, que es un solo municipio, la comparación entre municipios no se aplica.",
    colunas: [["nome", "Municipio"], ["votos", "Votos"], ["emendas_txt", "Enmiendas en el mandato"], ["por_voto", "Enmiendas por voto"]],
    vazio: "Sin elección para este cargo vinculada a este nombre en 2018 o 2022. El suplente de senador no tiene votos propios: los votos son del titular de la fórmula."
  }
}[IDIOMA];

function paragrafo(texto) {
  const p = document.createElement("p");
  p.innerHTML = texto; // só números e textos fixos deste arquivo
  return p;
}

export function baseEleitoral(lista) {
  if (!lista?.length) return html`<div class="vazio">${TEXTO.vazio}</div>`;
  return html`<div class="cartoes">${lista.map((m) => html`<div class="cartao">
    <div class="numero" style="border:none;padding:0">
      <div class="rotulo">${TEXTO.eleicao(m)}</div>
      <div class="valor">${reais(m.emendas)}</div>
    </div>
    ${paragrafo(TEXTO.votos(m))}
    ${m.uf === "DF" ? paragrafo(TEXTO.df) : m.emendas > 0 ? [paragrafo(TEXTO.onde(m)), paragrafo(TEXTO.base(m))] : paragrafo(TEXTO.sem)}
    ${m.municipios.length ? tabelaParlamentares(m.municipios.map(([nome, endereco, votos, emendas]) =>
        ({nome, endereco, votos, emendas_txt: reais(emendas),
          por_voto: votos > 0 && emendas > 0 ? `R$ ${fmt(Math.round(emendas / votos))}` : "—"})), TEXTO.colunas,
        {limite: 30, link: (d) => (d.endereco ? `/municipio/${d.endereco}` : null)}) : ""}
  </div>`)}</div>`;
}
