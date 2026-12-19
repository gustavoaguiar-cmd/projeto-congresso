// Gráfico de barras por partido, usado na página inicial, na Câmara e no Senado.
import * as Plot from "npm:@observablehq/plot";
import {t, LOCALE} from "./i18n.js";

export function barrasPartidos(dados, {width, titulo} = {}) {
  return Plot.plot({
    title: titulo,
    width,
    marginLeft: 115,
    marginRight: 40,
    height: dados.length * 26 + 50,
    style: {fontSize: "13px"},
    x: {domain: [0, 100], label: t("% de votos iguais à orientação do governo →"), grid: true, labelAnchor: "left"},
    y: {label: null},
    marks: [
      Plot.barX(dados, {x: "pct_medio", y: "partido", sort: {y: "-x"}, fill: "#0f766e", rx: 3,
        title: (d) => `${d.partido}: ${d.pct_medio.toLocaleString(LOCALE)}% · ${d.parlamentares} ${t("parlamentares")}`}),
      Plot.text(dados, {x: "pct_medio", y: "partido", text: (d) => d.pct_medio.toLocaleString(LOCALE), dx: 6, textAnchor: "start", fill: "#0f172a", fontWeight: 600}),
      Plot.ruleX([0])
    ]
  });
}
