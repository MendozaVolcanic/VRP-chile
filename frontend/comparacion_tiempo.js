// FICHA (Resolución CPLT N°372): módulo de presentación de comparacion.html. No detecta, no clasifica ni cambia ningún
// valor publicado: dibuja, para un volcán y un sensor, lo que ya calculó scripts/comparacion_via_k.py.
//
// POR QUÉ (S226, aprobado por Nicolás el 2026-12-14). El gráfico de la página del volcán (index.html) mezclaba nuestras
// pasadas con las series de referencia de MIROVA. El turno lee ese gráfico para saber qué hace el volcán; la comparación
// con MIROVA es otra pregunta. Desde S226 la página del volcán muestra sólo lo de VRP Chile y la comparación en el tiempo
// vive aquí, con selector de volcán, sensor, referencia y ventana. La página del volcán enlaza con
// comparacion.html?volcano=<nombre>&sensor=<sensor>#vk-tiempo.
// CÓMO, y por qué así. Los datos son las noches-satélite de data/audit_continuous/comparacion_via_k.json (los mismos de la
// franja «Noche a noche»): para cada una, lo que publicó la vía (producción) con el predicado del tablero y lo que alertó
// MIROVA. Así la comparación usa un solo juicio, el de la página de comparación, y no una cuarta copia de mirovaEqVrp. Es
// una marca por noche-satélite (el máximo de esa noche), no por pasada: la hora exacta de cada pasada está en la página
// del volcán y en la tabla de desacuerdos. Rótulos, colores y escala son los que tenía la página del volcán: «MODIS»,
// «VIIRS 750m», «VIIRS 375m» y «MIROVA <sensor> (ref.)» con triángulos, eje log de 0,01 MW a 10^5 MW y las clases de
// LEVELS más «Extremo (MIROVA)» (la prueba compara CLASES con clasesGraficoEvol de index.html).
// Guard: tests/test_grafico_volcan_sin_mirova_s226.py

(function (raiz) {
  "use strict";

  const DIA_MS = 86400000;
  // Mismo orden, rótulo y color que EVOL_SERIES de index.html. `b` es el sensor en comparacion_via_k.json.
  const SERIES = [
    { b: "MODIS",    label: "MODIS",      color: "#ff8c00" },
    { b: "VIIRS750", label: "VIIRS 750m", color: "#00bcd4" },
    { b: "VIIRS375", label: "VIIRS 375m", color: "#e91e63" },
  ];
  const SENSORES = [["COMB", "Combinado"], ["MODIS", "MODIS"], ["VIIRS375", "VIIRS 375 m"], ["VIIRS750", "VIIRS 750 m"]];
  const VOLCANES = [["Lascar", "Láscar"], ["Lastarria", "Lastarria"], ["Isluga", "Isluga"], ["Tupungatito", "Tupungatito"],
    ["PlanchonPeteroa", "Planchón-Peteroa"], ["NevadosDeChillan", "Nevados de Chillán"], ["Llaima", "Llaima"],
    ["Villarrica", "Villarrica"], ["Copahue", "Copahue"], ["PuyehueCordonCaulle", "Puyehue-Cordón Caulle"],
    ["Chaiten", "Chaitén"]];
  const VENTANAS = [[30, "Último mes"], [90, "Últimos 3 meses"], [365, "Último año"], [0, "Todo"]];
  // Clases del eje log: las de LEVELS de index.html (Muy Bajo < 1 MW, Bajo < 10, Moderado < 100, Alto < 1000, Muy Alto) y
  // «Extremo (MIROVA)» desde 10^4 MW, con los colores de línea de MIROVA (EVOL_COLOR_LINEA). Si index cambia, la prueba cae.
  const CLASES = [
    { desde: 0, hasta: 1, rotulo: "Muy Bajo", color: null },
    { desde: 1, hasta: 10, rotulo: "Bajo", color: "#2ecc40" },
    { desde: 10, hasta: 100, rotulo: "Moderado", color: "#ffdc00" },
    { desde: 100, hasta: 1000, rotulo: "Alto", color: "#ff851b" },
    { desde: 1000, hasta: 10000, rotulo: "Muy Alto", color: "#ff4136" },
    { desde: 10000, hasta: Infinity, rotulo: "Extremo (MIROVA)", color: "#e040fb" },
  ];
  const LOG_MIN_MW = 0.01, LOG_MAX_MW = 1e5;   // EVOL_LOG_MIN_MW y EVOL_LOG_MAX_MW de index.html

  // {campos, filas} del JSON a una lista de objetos.
  function filas(noches) {
    const c = (noches && noches.campos) || [];
    return ((noches && noches.filas) || []).map(f => Object.fromEntries(c.map((k, i) => [k, f[i]])));
  }

  // Volcán y sensor de la URL (los mismos parámetros que escribe index.html: ?volcano=<nombre>&sensor=<sensor>).
  function desdeUrl(search) {
    let q;
    try { q = new URLSearchParams(search || ""); } catch (e) { q = new URLSearchParams(""); }
    const vol = q.get("volcano");
    const sensor = q.get("sensor");
    return { vol: VOLCANES.some(v => v[0] === vol) ? vol : null,
             sens: SENSORES.some(s => s[0] === sensor) ? sensor : "COMB" };
  }

  // Datasets del gráfico. o = { vol, sensor ("COMB" o el de una serie), ref ("tabla" o "combinado"), dias (null o 0 =
  // todo), ahoraMs }. Primero nuestras series y después las de MIROVA, como estaban en la página del volcán.
  function datasets(lista, o) {
    const desde = o.dias ? o.ahoraMs - o.dias * DIA_MS : -Infinity;
    const lab = n => (o.ref === "combinado" ? n.lab_comb : n.lab_tabla);
    const prot = n => (o.ref === "combinado" ? n.prot_comb : n.prot_tabla) === 1;
    const series = SERIES.filter(s => o.sensor === "COMB" || s.b === o.sensor);
    const propias = [], mirova = [];
    for (const s of series) {
      const sel = (lista || []).filter(n => n.vol === o.vol && n.b === s.b)
        .map(n => ({ n, x: Date.parse(n.noche + "T12:00:00Z") }))
        .filter(p => Number.isFinite(p.x) && p.x >= desde)
        .sort((a, b) => a.x - b.x);
      const nuestras = sel.filter(p => p.n.via_pub === 1 && p.n.via_vrp > 0)
        .map(p => ({ x: p.x, y: p.n.via_vrp, noche: p.n.noche, sat: p.n.sat, dc: p.n.via_dc, dmc: p.n.via_dmc }));
      const alertas = sel.filter(p => lab(p.n) === "pos" && p.n.vrp_mirova > 0)
        .map(p => ({ x: p.x, y: p.n.vrp_mirova, noche: p.n.noche, sat: p.n.sat, protegida: prot(p.n),
                     viaPublica: p.n.via_pub === 1 }));
      if (nuestras.length) propias.push({ label: s.label, type: "scatter", data: nuestras, borderColor: s.color,
        backgroundColor: s.color, pointStyle: "circle", pointRadius: 3, pointHoverRadius: 5, order: 1 });
      if (alertas.length) mirova.push({ label: "MIROVA " + s.label + " (ref.)", type: "scatter", data: alertas,
        borderColor: s.color, backgroundColor: "transparent", pointStyle: "triangle", pointBorderWidth: 1.6,
        pointRadius: alertas.map(p => (p.protegida ? 6.5 : 5)), pointHoverRadius: 8, order: 2, mirova: true });
      // Triángulo hueco y debajo (order 2): nuestro círculo de la misma noche queda a la vista dentro de él.
    }
    return propias.concat(mirova);
  }

  // Primera noche del JSON (hoy, 2026-03-01: el cálculo empieza ahí). Las ventanas largas lo dicen y el eje no empieza
  // antes, para que «Todo» y «Último año» no den a entender más historia que la que hay (revisión del verificador de #1359).
  function inicioNoches(lista) {
    let m = null;
    for (const n of lista || []) if (n && n.noche && (m === null || n.noche < m)) m = n.noche;
    return m;
  }
  function rotuloVentana(dias, inicio) {
    const base = (VENTANAS.find(v => v[0] === dias) || [dias, dias + " días"])[1];
    return (dias === 0 || dias >= 365) && inicio ? base + " (noches desde el " + inicio + ")" : base;
  }
  function ejeXMin(dias, ahoraMs, inicio) {
    const t0 = inicio ? Date.parse(inicio + "T00:00:00Z") : -Infinity;
    const desde = dias ? ahoraMs - dias * DIA_MS : -Infinity;
    const m = Math.max(t0, desde);
    return Number.isFinite(m) ? m : ahoraMs - 365 * DIA_MS;
  }
  // Texto bajo el gráfico; sin datos, el aviso reemplaza al gráfico vacío.
  function nota(ds, inicio) {
    const desde = inicio ? " (noches desde el " + inicio + ")" : "";
    if (!ds || !ds.length) return "Sin noches con dato para este volcán y sensor en la ventana" + desde +
      ": ni publicación nuestra ni alerta de MIROVA.";
    const nN = ds.filter(d => !d.mirova).reduce((a, d) => a + d.data.length, 0);
    const nM = ds.filter(d => d.mirova).reduce((a, d) => a + d.data.length, 0);
    return nN + " noches-satélite con publicación nuestra y " + nM + " con alerta de MIROVA en la ventana" +
      (inicio ? ", noches desde el " + inicio : "") + ".";
  }

  function ejeLog(valores) {
    let min = LOG_MIN_MW, max = 100;   // S242: el mismo techo de partida que ejeLogEvol de index.html
    for (const v of valores) if (v > 0 && v < min) min = Math.pow(10, Math.floor(Math.log10(v)));
    for (const v of valores) while (v > 0.9 * max && max < LOG_MAX_MW) max *= 10;
    return { min, max };
  }

  // S242: el adaptador de fechas de Chart.js sólo trae inglés («Mar 1»).
  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  function fechaEje(ms) { const d = new Date(ms); return d.getDate() + " " + MESES[d.getMonth()]; }

  // ── Desde aquí, sólo navegador ──────────────────────────────────────────────────────────────────────────────────
  const clasesPlugin = {
    id: "clasesComparacion",
    beforeDatasetsDraw(chart) {
      const a = chart.chartArea, y = chart.scales.y;
      if (!a || !y) return;
      const ctx = chart.ctx; ctx.save(); ctx.font = "10px system-ui, sans-serif"; ctx.lineWidth = 1;
      for (const c of CLASES) {
        if (c.desde > y.min && c.desde < y.max) {
          const py = y.getPixelForValue(c.desde);
          ctx.strokeStyle = c.color ? c.color + "b0" : "rgba(150,165,185,0.45)"; ctx.setLineDash([4, 3]);
          ctx.beginPath(); ctx.moveTo(a.left, py); ctx.lineTo(a.right, py); ctx.stroke();
        }
        const lo = Math.max(c.desde, y.min), hi = Math.min(c.hasta, y.max);
        if (!(hi > lo)) continue;
        const pLo = y.getPixelForValue(lo), pHi = y.getPixelForValue(hi);
        if (Math.abs(pLo - pHi) < 11) continue;
        ctx.fillStyle = "#c3cfdd"; ctx.textAlign = "left"; ctx.textBaseline = "middle";
        ctx.fillText(c.rotulo.replace(" (MIROVA)", ""), a.right + 6, (pLo + pHi) / 2);   // S242: fuera de los datos
      }
      ctx.restore();
    },
  };

  const num = x => (x == null ? "sin dato" : Number(x).toFixed(3).replace(".", ","));

  function montar(doc, opciones) {
    const $ = id => doc.getElementById(id);
    const urlJson = opciones.urlJson;
    const est = Object.assign({ vol: VOLCANES[0][0], sens: "COMB", ref: "tabla", dias: 365 }, (() => {
      const u = desdeUrl(raiz.location ? raiz.location.search : "");
      return u.vol ? { vol: u.vol, sens: u.sens } : { sens: u.sens };
    })());
    let lista = [], grafico = null;
    const llenar = (sel, ops, valor) => {
      sel.innerHTML = "";
      for (const [v, t] of ops) { const op = doc.createElement("option"); op.value = String(v); op.textContent = t; sel.appendChild(op); }
      sel.value = String(valor);
    };
    llenar($("ct-vol"), VOLCANES, est.vol);
    llenar($("ct-sens"), SENSORES, est.sens);
    llenar($("ct-ref"), [["tabla", "Tabla de MIROVA (lo más creíble)"], ["combinado", "Tabla más lectura de imagen (OCR)"]], est.ref);
    llenar($("ct-vent"), VENTANAS, est.dias);
    let inicio = null;

    function escribirUrl() {
      try {
        const q = new URLSearchParams(raiz.location.search);
        q.set("volcano", est.vol);
        if (est.sens === "COMB") q.delete("sensor"); else q.set("sensor", est.sens);
        raiz.history.replaceState(null, "", raiz.location.pathname + "?" + q.toString() + raiz.location.hash);
      } catch (e) { /* vista sin history: la página funciona igual */ }
    }

    function pintar() {
      const ahora = Date.now();
      const ds = datasets(lista, { vol: est.vol, sensor: est.sens, ref: est.ref, dias: est.dias || null, ahoraMs: ahora });
      const eje = ejeLog(ds.flatMap(d => d.data.map(p => p.y)));
      const xmin = ejeXMin(est.dias, ahora, inicio);
      if (grafico) { grafico.destroy(); grafico = null; }
      $("ct-nota").textContent = nota(ds, inicio);
      const caja = $("ct-grafico").parentNode;
      caja.style.display = ds.length ? "" : "none";
      if (!ds.length) return;
      if (!raiz.Chart) { $("ct-nota").textContent += " No cargó Chart.js: el gráfico no se puede dibujar."; return; }
      grafico = new raiz.Chart($("ct-grafico").getContext("2d"), {
        type: "scatter",
        data: { datasets: ds },
        plugins: [clasesPlugin],
        options: {
          responsive: true, maintainAspectRatio: false, animation: false,
          layout: { padding: { right: 60 } },
          interaction: { mode: "nearest", intersect: true },
          plugins: {
            legend: { labels: { color: "#93a6ba", font: { size: 11 }, boxWidth: 10, padding: 10, usePointStyle: true } },
            tooltip: {
              backgroundColor: "#0f3460", borderColor: "#1a3a5c", borderWidth: 1, titleColor: "#e0e6f0", bodyColor: "#c0cad8",
              callbacks: {
                title: items => (items[0] && items[0].raw ? "Noche del " + items[0].raw.noche + " · " + items[0].raw.sat : ""),
                label: c => {
                  const p = c.raw || {};
                  if (c.dataset.mirova) return [" " + c.dataset.label + ": " + num(p.y) + " MW" + (p.protegida ? " (protegida)" : ""),
                    "  VRP Chile esa noche: " + (p.viaPublica ? "publicó" : "no publicó")];
                  return [" " + c.dataset.label + ": " + num(p.y) + " MW (VRP Chile)",
                    "  " + (p.dc === "summit" ? "en el cráter" : "fuera del cráter") + (p.dmc != null ? ", " + num(p.dmc) + " km del centro de la grilla de MIROVA" : "")];
                },
              },
            },
          },
          scales: {
            x: { type: "time", min: xmin, max: ahora + 0.02 * (ahora - xmin), time: { minUnit: "day", tooltipFormat: "yyyy-MM-dd" },
                 grid: { color: "rgba(26,58,92,0.6)" }, ticks: { color: "#93a6ba", font: { size: 10 }, maxRotation: 0, autoSkip: true, maxTicksLimit: 8,
                 callback: ms => fechaEje(ms) } },
            y: { type: "logarithmic", min: eje.min, max: eje.max, grid: { color: "rgba(26,58,92,0.45)" },
                 ticks: { color: "#93a6ba", font: { size: 10 },
                          callback: val => { const e = Math.log10(val); return Math.abs(e - Math.round(e)) < 1e-9 ? String(val).replace(".", ",") : null; } },
                 title: { display: true, text: "VRP (MW)", color: "#93a6ba", font: { size: 10 } } },
          },
        },
      });
    }

    const alCambiar = (id, clave, conv) => $(id).addEventListener("change", e => {
      est[clave] = conv ? conv(e.target.value) : e.target.value;
      if (clave === "vol" || clave === "sens") escribirUrl();
      pintar();
    });
    alCambiar("ct-vol", "vol"); alCambiar("ct-sens", "sens"); alCambiar("ct-ref", "ref"); alCambiar("ct-vent", "dias", Number);

    raiz.fetch(urlJson, { cache: "no-cache" }).then(r => (r.ok ? r.json() : null)).then(d => {
      if (!d || !d.noches) { $("ct-nota").textContent = "No se pudo leer " + urlJson + "."; return; }
      lista = filas(d.noches);
      inicio = inicioNoches(lista);
      llenar($("ct-vent"), VENTANAS.map(([v]) => [v, rotuloVentana(v, inicio)]), est.dias);
      pintar();
      if (desdeUrl(raiz.location.search).vol && raiz.location.hash === "#vk-tiempo") {
        const sec = $("vk-tiempo"); if (sec && sec.scrollIntoView) sec.scrollIntoView({ block: "start" });
      }
    }).catch(() => { $("ct-nota").textContent = "No se pudo leer " + urlJson + "."; });
  }

  const api = { SERIES, SENSORES, VOLCANES, CLASES, filas, desdeUrl, datasets, ejeLog, fechaEje, inicioNoches, rotuloVentana, ejeXMin, nota };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.ComparacionTiempo = Object.assign(api, { montar });
  // Se monta solo si la página tiene el gráfico (comparacion.html define BASE_PATH antes de cargar este módulo).
  if (raiz.document && raiz.document.getElementById("ct-grafico")) {
    montar(raiz.document, { urlJson: (typeof BASE_PATH === "string" ? BASE_PATH : "") + "data/audit_continuous/comparacion_via_k.json" });
  }
})(typeof window !== "undefined" ? window : this);
