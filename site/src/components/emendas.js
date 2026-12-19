// Emendas de um parlamentar: resumo em destaque e lista de destinos (município por município).
import {html} from "npm:htl";
import {t, LOCALE, IDIOMA} from "./i18n.js";

// R$ 1,2 bi · R$ 35,4 mi · R$ 820 mil · R$ 950
export function reais(v) {
  if (v == null) return "—";
  const n = (x, c = 1) => x.toLocaleString(LOCALE, {maximumFractionDigits: c});
  const [bi, mi, mil] = IDIOMA === "en" ? ["bn", "M", "k"] : IDIOMA === "es" ? ["mil M", "M", "mil"] : ["bi", "mi", "mil"];
  if (Math.abs(v) >= 1e9) return `R$ ${n(v / 1e9)} ${bi}`;
  if (Math.abs(v) >= 1e6) return `R$ ${n(v / 1e6)} ${mi}`;
  if (Math.abs(v) >= 1e3) return `R$ ${n(v / 1e3, 0)} ${mil}`;
  return `R$ ${n(v, 0)}`;
}

// Bloco em destaque no alto da página: total desde 2019 e a divisão por governo e por tipo.
export function resumoEmendas(emendas, rotulo) {
  const periodos = emendas?.por_governo ?? [];
  if (!periodos.length) {
    return html`<div class="emendas-destaque vazio-suave">${t("Nenhum pagamento de emenda individual ligado a este nome desde 2019.")}</div>`;
  }
  const soma = (k) => periodos.reduce((s, g) => s + (g[k] ?? 0), 0);
  const municipios = new Set((emendas.destinos ?? []).map((d) => `${d[2]}|${d[1]}`)).size;
  return html`<div class="emendas-destaque">
    <div class="topo-emendas">
      <div>
        <div class="rotulo">${t("Emendas individuais pagas desde 2019")}</div>
        <div class="total">${reais(soma("total"))}</div>
      </div>
      <div class="partes">
        <div><b>${reais(soma("pix"))}</b><span>${t("emenda Pix (transferência especial)")}</span></div>
        <div><b>${reais(soma("finalidade"))}</b><span>${t("com finalidade definida")}</span></div>
        <div><b>${municipios.toLocaleString(LOCALE)}</b><span>${t(municipios === 1 ? "destino" : "destinos")} ${t("(municípios ou estado)")}</span></div>
      </div>
    </div>
    ${periodos.length > 1
      ? html`<div class="por-periodo">${periodos.map((g) => html`<span><b>${rotulo(g.governo)}:</b> ${reais(g.total)}</span>`)}</div>`
      : html`<div class="por-periodo"><span><b>${rotulo(periodos[0].governo)}</b></span></div>`}
    <a class="ir-destinos" href="#destinos">${t("Ver para onde foi o dinheiro ↓")}</a>
  </div>`;
}
