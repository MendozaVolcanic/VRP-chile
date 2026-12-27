// S244. MAQUETA: panel térmico de Landsat para el visor NHI. Usa estado, linea y grafico de nhi.js. Sólo muestra.
"use strict";
(function () {
  // POR QUÉ dos gráficos: de día el sol calienta el terreno; comparar una toma de día con una de noche inventaría un cambio.
  const caja = document.createElement("div");
  caja.innerHTML = `<h2 id="tit-tn"></h2><div class="graf" style="height:190px"><canvas id="g-tn"></canvas></div>
    <h2 id="tit-td"></h2><div class="graf" style="height:190px"><canvas id="g-td"></canvas></div>
    <div id="nota-termico" style="font-size:.76rem;color:var(--muted);line-height:1.45;margin-bottom:10px"></div>`;
  document.getElementById("fuentes").before(caja);
  const JUICIO = { si: "se separa del terreno", no: "no sirve para afirmar cambios", no_se_puede_decir: "todavía no se puede decir" };
  const coma = (n) => n.toFixed(1).replace(".", ",");
  function uno(id, tit, letra, s, dia) {
    // POR QUÉ dos juicios: un año trae pocas tomas despejadas y puede no bastar para lo que la serie larga sí muestra (Láscar).
    const corto = Number(document.getElementById("sel-periodo").value), anio = corto > 0 && corto <= 365;
    const [x0] = estado.rango, p = anio ? "12_meses" : "toda", m = dia ? "dia" : "noche", v = s.veredicto[p][m], X = (t) => Date.parse(t.fecha_utc);
    const ts = s.tomas.filter((t) => t.dia === dia && t.util && t.despejada && X(t) >= x0);
    const c = (t) => t.dif_controles.filter((k) => k !== null), hay = s.tomas.some((t) => t.dia === dia);
    document.getElementById(tit).textContent = `(${letra}) Cráter en el térmico, ${dia ? "de día" : "de noche"}: ` +
      (hay ? JUICIO[((s.reservas || {})[p] || {})[m] ? "no_se_puede_decir" : v.sirve] : "Landsat no lo toma de noche") + (hay ? (anio ? " (últimos 12 meses)" : " (serie desde 09-2022)") : "");
    // POR QUÉ se muestran aparte: con lava, la máscara de USGS suele marcar nube sobre el cráter y bota justo esas tomas.
    const tapadas = s.tomas.filter((t) => t.dia === dia && !t.despejada && t.dif != null && t.dif >= 20 && X(t) >= x0);
    const piso = Math.min(0, ...ts.flatMap(c), ...ts.map((t) => t.dif)) - 6;
    document.getElementById(id).parentElement.hidden = !hay;
    const borde = (f, extra) => linea("", ts.map((t) => ({ x: X(t), y: f(...c(t)), globo: `controles: ${coma(Math.min(...c(t)))} a ${coma(Math.max(...c(t)))} °C` })), "#8fa3ba", { borderWidth: 1, pointRadius: 0, ...extra });
    const sin = dia ? [] : s.noches_sin_bajar.map((d) => ({ x: Date.parse(d + "T03:00:00Z"), y: piso, globo: "noche con toma, sin bajar: no dice si había calor", dia: d })).filter((p) => p.x >= x0);
    grafico(id, [
      linea("cráter, °C sobre el entorno", ts.map((t) => ({ x: X(t), y: t.dif, globo: `cráter ${coma(t.t_max)} °C · entorno ${coma(t.t_entorno)} °C · diferencia ${coma(t.dif)} °C` })), "#ff7a45", { showLine: false, pointRadius: 3 }),
      { ...borde(Math.max, { fill: "+1", backgroundColor: "rgba(143,163,186,.28)" }), label: "ocho controles sin calor (mínimo a máximo)" }, borde(Math.min),
      ...(tapadas.length ? [linea("20 °C o más, toma marcada con nube", tapadas.map((t) => ({ x: X(t), y: t.dif, globo: `marcada con nube, no se usa · cráter ${coma(t.t_max)} °C · diferencia ${coma(t.dif)} °C` })), "#ff7a45", { showLine: false, pointRadius: 3, backgroundColor: "transparent" })] : []),
      ...(sin.length ? [linea("noche sin bajar", sin, "#ff8fd0", { showLine: false, pointStyle: "rectRot", pointRadius: 3 })] : []),
    ], {});
    const g = estado.graficos[id]; g.options.plugins.legend.labels.filter = (l) => l.text !== ""; g.update("none");
  }
  // POR QUÉ dos cifras: el ruido de los controles dice cuánto se mueve el terreno; el cráter se mueve por su cuenta aun sin calor
  // publicado. Las tomas sin ningún dato de VRP se cuentan aparte: no prueban calma.
  function cifras(s, m) {
    const n = m === "noche" ? "De noche" : "De día", g = s.comparacion[m] || {}, c = g.calma_o_sin_dato || {}, q = c.cambio_hasta_9_dias || {};
    return q.pares ? `${n}: ruido de los controles ${coma(s.veredicto.toda[m].ruido)} °C; sin VRP publicado de 1 MW o más, el cráter solo ya cambia hasta ${coma(q.p95)} °C entre tomas vecinas (${q.pares} pares; ${g.sin_dato_de_vrp.tomas} de ${c.tomas} tomas sin dato de VRP). ` : "";
  }
  const antes = pintarGraficos;
  pintarGraficos = function () {
    antes();
    const s = (window.TERMICO || {})[estado.area];
    caja.hidden = !s; if (!s) return;
    uno("g-tn", "tit-tn", "d", s, false); uno("g-td", "tit-td", "e", s, true);
    document.getElementById("nota-termico").innerHTML = `Landsat 8/9, banda de 10,9 µm: ve también lo tibio, que el NHI no ve. Es temperatura de brillo con píxel de 100 m, así que un
      foco chico se ve más tibio de lo que es. ${cifras(s, "noche")}${cifras(s, "dia")}Sólo tomas despejadas. Si la franja gris se mueve junto con el cráter, el cambio es del día y no del volcán.`;
  };
})();
