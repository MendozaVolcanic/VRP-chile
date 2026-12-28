// S230. Visor de laboratorio: píxeles calientes de Sentinel-2 (20 m) y Landsat 8/9 (30 m, S231) por intensidad NHI y
// VRP nocturno del mismo volcán.
// Lee data/laboratorio_nhi/indice.json y data/laboratorio_nhi/<id>/serie.json (esquema lab-nhi-v1, los escribe
// swir/laboratorio_nhi.py) y los recortes PNG de cada toma. Sólo muestra: no calcula detecciones.
"use strict";
const BASE = "../data/laboratorio_nhi/";
const COL = { media: "#e6c200", alta: "#e8371b", extrema: "#9b1fa8", total: "#d0d6de", b11: "#4f7bff", b12: "#2fbf5a" };
// Un cero con el área tapada se marca como «posible nube», no como frío: la mitad o más del área tapada (Sentinel-2: 705
// nm sobre 70, el filtro de nube y nieve del propio NHI Tool; Landsat: nube, cirro o nieve en QA_PIXEL de USGS) o, en
// tomas sin ese dato, la escena más de 50 % nublada.
const NUBE_PCT = 50, FRAC_705 = 0.5;
const estado = { serie: null, area: null, todas: [], tomas: [], visibles: [], huecos: [], huecosVisibles: [], rango: [0, 0], sel: -1, sinPintar: false, graficos: {},
                 sensor: "s2", unidad: "px", variante: null };   // variante: null es el NHI Tool v1.5
const $ = (id) => document.getElementById(id);

function esNube(t) {
  if (t.n_total !== 0) return false;
  if (t.frac_area_brillante != null) return t.frac_area_brillante >= FRAC_705;
  return (t.nubes_escena_pct ?? 0) > NUBE_PCT;
}
// S235 (auditoría de Codex, ronda 18, B-01) POR QUÉ: bajo la mitad tapada el conteo se muestra, pero un cero con 49 % del
// área bajo nube no dice lo mismo que uno despejado. El porcentaje va en la ficha y esos ceros llevan su marca en (a).
// Bajo la mitad nunca dice «50 %», ni «0 %» si algo había tapado.
function pctTapado(t) {
  const f = t.frac_area_brillante;
  if (esNube(t) || !f) return 0;
  return f < FRAC_705 ? Math.min(100 * FRAC_705 - 1, Math.max(1, Math.round(100 * f))) : Math.round(100 * f);
}
function fecha(t) { return t.fecha_utc.slice(0, 10); }
function esLandsat(t) { return (t.sensor || "S2") !== "S2"; }
// POR QUÉ hectáreas: un píxel de Landsat (30 m) cubre 2,25 veces el área de uno de Sentinel-2 (20 m); contar píxeles
// de los dos en el mismo eje compara cosas distintas. En hectáreas (píxeles por su área) y la radiancia por su área
// (suma por el área del píxel, en kW sr-1 µm-1) quedan en la misma escala, aunque Landsat mezcla más (ver la página).
function porArea(t, v) { return estado.unidad === "ha" ? v * (t.pixel_m || 20) ** 2 / 1e4 : v; }
function radPorArea(t, v) { return estado.unidad === "ha" ? v * (t.pixel_m || 20) ** 2 / 1e3 : v; }

async function json(url) {
  const r = await fetch(url, { cache: "no-cache" });
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.json();
}

function cargarImagen(src) {
  return new Promise((ok, mal) => { const i = new Image(); i.onload = () => ok(i); i.onerror = mal; i.src = src; });
}

// Dibuja el recorte agrandado sin suavizar, el círculo del área y una barra de 100 m. Con `mediaVentanaM`, sólo una
// ventana de ese semilado alrededor del centro del área (el mosaico la usa para acercarse al cráter, como la lámina).
function dibujar(canvas, img, t, ancho, mediaVentanaM) {
  const area = estado.serie.area, pm = t.pixel_m || 20;
  let [cx, cy] = t.centro_px || [img.width / 2, img.height / 2];
  let sx = 0, sy = 0, sw = img.width, sh = img.height;
  if (mediaVentanaM) {
    const h = Math.min(Math.ceil(mediaVentanaM / pm), Math.floor(img.width / 2));
    sx = Math.max(0, Math.round(cx) - h); sy = Math.max(0, Math.round(cy) - h);
    sw = Math.min(img.width - sx, 2 * h); sh = Math.min(img.height - sy, 2 * h);
    cx -= sx; cy -= sy;
  }
  // Escala entera (píxeles nítidos) para que el lienzo quede cerca de `ancho` sea cual sea el tamaño del recorte.
  const escala = Math.max(1, Math.round(ancho / sw));
  canvas.width = sw * escala; canvas.height = sh * escala;
  const c = canvas.getContext("2d");
  c.imageSmoothingEnabled = false;
  c.drawImage(img, sx, sy, sw, sh, 0, 0, canvas.width, canvas.height);
  c.strokeStyle = "rgba(255,255,255,.85)"; c.lineWidth = Math.max(1, escala / 4);
  c.beginPath();
  if (area.forma === "circulo") c.arc(cx * escala, cy * escala, (area.radio_m / pm) * escala, 0, 2 * Math.PI);
  else { const s = (area.semilado_m / pm) * escala; c.rect(cx * escala - s, cy * escala - s, 2 * s, 2 * s); }
  c.stroke();
  const barraM = sw * pm > 1500 ? 1000 : 100;
  const largo = (barraM / pm) * escala, y = canvas.height - 2.5 * escala, letra = Math.max(10, Math.round(canvas.width / 28));
  c.fillStyle = "#fff"; c.fillRect(canvas.width - largo - 2 * escala, y, largo, Math.max(2, escala / 2));
  if (canvas.width >= 300) { c.font = `${letra}px sans-serif`; c.fillText(barraM === 1000 ? "1 km" : "100 m", canvas.width - largo - 2 * escala, y - letra / 2); }
  if (esLandsat(t) && canvas.width >= 120) { c.font = `bold ${letra}px sans-serif`; c.fillStyle = "#7fd3ff"; c.fillText(t.sensor, 4, letra + 2); }
}

// Semilado de la ventana del mosaico: 1,6 veces el área, al menos 120 m.
function ventanaMosaico() {
  const a = estado.serie.area;
  return Math.max(120, 1.6 * (a.forma === "circulo" ? a.radio_m : a.semilado_m));
}

function urlRecorte(t, sinPintar) {
  // Sin píxeles NHI se guarda una sola imagen (pintada y sin pintar son iguales): png_sin_pintar false.
  const img = sinPintar && t.png_sin_pintar !== false;
  return `${BASE}${estado.area}/recortes/${t.id}${img ? "_img" : sinPintar ? "" : NHIX.sufijoRecorte(t, estado.variante)}.png`;
}

function pintarHueco(d, h) {
  d.className = "ficha sinmedir";
  d.insertAdjacentHTML("beforeend", `<div class="f">${h.fecha} · ${h.plataforma}</div><div class="n"><b>sin medición</b>: ${h.texto}</div>`);
  d.onclick = () => abrirHueco(h);
}

async function pintarMosaico() {
  const m = $("mosaico"); m.innerHTML = "";
  // Lo más nuevo arriba. Las pasadas sin medición (S237) van en su fecha, salvo que se pidan sólo tomas con píxeles NHI.
  const huecos = $("chk-solo-nhi").checked ? [] : estado.huecosVisibles;
  const lista = $("sel-recortes").value === "mes" ? NHIX.unaPorMes(estado.visibles, huecos) : [...estado.visibles, ...huecos]
    .map((v) => [v.x || Date.parse(v.fecha_utc), v]).sort((a, b) => b[0] - a[0]).map((v) => v[1]);
  if (!lista.length) {
    const leidas = estado.tomas.filter((t) => Date.parse(t.fecha_utc) >= estado.rango[0]).length;
    m.innerHTML = `<div class="vacio">${NHIX.textoVacio(leidas, estado.huecosVisibles.length)}</div>`; return;
  }
  for (const t of lista) {
    const d = document.createElement("div");
    if (estado.huecos.includes(t)) { pintarHueco(d, t); m.appendChild(d); continue; }
    d.className = "ficha" + (esLandsat(t) ? " landsat" : "") + (esNube(t) ? " nube" : "") + (estado.tomas.indexOf(t) === estado.sel ? " sel" : "");
    const cv = document.createElement("canvas"), n = NHIX.conteos(t, estado.variante);
    d.appendChild(cv);
    d.insertAdjacentHTML("beforeend", `<div class="f">${fecha(t)}</div><div class="n">${esNube(t) ? "nube o nieve" :
      `${n.n_total} px${n.n_total ? ` <span style="color:${COL.alta}">${n.n_alta}</span>/<span style="color:${COL.media}">${n.n_media_baja}</span>/<span style="color:#c45bd6">${n.n_extrema}</span>` : ""}${n.n_total !== t.n_total ? ` <span style="color:var(--muted)">(v1.5: ${t.n_total})</span>` : ""}${pctTapado(t) ? ` · ${pctTapado(t)} % tapado` : ""}`}</div>`);
    d.onclick = () => abrir(estado.tomas.indexOf(t));
    m.appendChild(d);
    cargarImagen(urlRecorte(t, estado.sinPintar)).then((img) => dibujar(cv, img, t, 240, ventanaMosaico()))
      .catch(() => { cv.height = 0; d.insertAdjacentHTML("beforeend", '<div class="n">recorte no disponible</div>'); });
  }
}

// Línea del detalle con lo que marca la variante encendida; el conteo principal del detalle es siempre el de v1.5.
function detalleVariante(t) {
  if (!estado.variante) return "";
  const v = (t.variantes || {})[estado.variante];
  return v ? `Variante de laboratorio: <b>${v.n_total}</b> (alta ${v.n_alta}, media-baja ${v.n_media_baja}, extrema ${v.n_extrema}); los de arriba son del NHI Tool v1.5<br>`
    : `Variante de laboratorio: ${esLandsat(t) ? "no aplica a Landsat" : "todavía sin calcular en esta toma"}<br>`;
}

// S239: incrustado, el detalle se centra en el marco, que puede quedar a medias bajo el borde de la ventana: se lleva a la vista.
function aLaVista() { if (new URLSearchParams(location.search).has("incrustado") && window.frameElement) window.frameElement.scrollIntoView({ block: "start" }); }

let turnoToma = 0, turnoArea = 0;   // S235: sólo la última petición pinta
async function abrir(i) {
  if (!Number.isInteger(i) || i < 0 || i >= estado.tomas.length) return;
  estado.sel = i;
  const t = estado.tomas[i], cv = $("m-canvas"), url = urlRecorte(t, estado.sinPintar), mio = ++turnoToma;
  let img = null;
  try { img = await cargarImagen(url); } catch (e) { /* se dice abajo, junto a los datos de la toma */ }
  // S235 (B-04) POR QUÉ: la imagen y las cifras del detalle son siempre de la misma toma. Si el recorte no carga, el
  // lienzo queda vacío (antes seguía el de la toma anterior y el aviso se borraba); si llega tarde, no pisa al siguiente.
  if (mio !== turnoToma) return;
  if (img) dibujar(cv, img, t, 560); else cv.width = cv.height = 0;
  const pm = t.pixel_m || 20, ha = (n) => (n * pm * pm / 1e4).toFixed(2);
  $("m-det").innerHTML = `${img ? "" : "<b>No se pudo cargar el recorte de esta toma.</b><br>"}<b>${t.fecha_utc.replace("T", " ")}</b> · ${t.plataforma} · ${esLandsat(t) ? "ruta y fila" : "tesela"} ${t.tesela}
    · píxel de ${pm} m · nubes de la escena ${(t.nubes_escena_pct ?? 0).toFixed(0)} %<br>
    Píxeles NHI en el área: <b>${t.n_total}</b> de ${t.n_pix_area} (alta ${t.n_alta}, media-baja ${t.n_media_baja}, extrema ${t.n_extrema}) = ${ha(t.n_total)} ha<br>
    ${detalleVariante(t)}Área tapada por nube o nieve (${(t.banda_brillo || "B5 705 nm").startsWith("QA") ? "máscara QA_PIXEL de USGS" : (t.banda_brillo || "B5 705 nm") + " brillante"}): ${t.frac_area_brillante != null ? Math.round(100 * t.frac_area_brillante) + " %" : "sin dato"}<br>
    Radiancia sumada: ${esLandsat(t) ? "B6" : "B11"} ${t.suma_b1600.toFixed(0)} · ${esLandsat(t) ? "B7" : "B12"} ${t.suma_b2200.toFixed(0)} W m⁻² sr⁻¹ µm⁻¹${t.href_l2a_corregido ? "<br>Ruta del catálogo corregida al bucket L1C." : ""}`;
  $("modal").style.display = "flex"; aLaVista();
  marcarFecha(Date.parse(t.fecha_utc));
}

// S237. Detalle de una pasada sin medición: sin imagen ni cifras. `sel` queda a medio camino entre la toma anterior y la
// siguiente, para que las flechas sigan andando desde ahí.
function abrirHueco(h) {
  turnoToma++;
  const cv = $("m-canvas"); cv.width = cv.height = 0;
  estado.sel = estado.tomas.filter((t) => fecha(t) <= h.fecha).length - 0.5;
  $("m-det").innerHTML = `<b>${h.fecha}</b> · ${h.plataforma}<br><b>Sin medición:</b> ${h.texto}.<br>
    El satélite pasó, pero esa toma no dice si había calor o no.`;
  $("modal").style.display = "flex"; aLaVista();
  marcarFecha(h.x);
}

function marcarFecha(x) {
  for (const g of Object.values(estado.graficos)) {
    g.options.plugins.lineaFecha = { x };
    g.update("none");
  }
}

const pluginLinea = {
  id: "lineaFecha",
  afterDraw(ch) {
    const o = ch.options.plugins.lineaFecha; if (!o || !o.x) return;
    const x = ch.scales.x.getPixelForValue(o.x); if (x < ch.chartArea.left || x > ch.chartArea.right) return;
    const c = ch.ctx; c.save(); c.strokeStyle = "#ffd54f"; c.setLineDash([4, 3]);
    c.beginPath(); c.moveTo(x, ch.chartArea.top); c.lineTo(x, ch.chartArea.bottom); c.stroke(); c.restore();
  },
};

function grafico(id, datasets, opcionesY, logY) {
  if (estado.graficos[id]) estado.graficos[id].destroy();
  const [x0, x1] = estado.rango;
  estado.graficos[id] = new Chart($(id), {
    type: "line", data: { datasets },
    options: {
      animation: false, maintainAspectRatio: false, parsing: false, normalized: true,
      onClick: (ev, els, ch) => {
        const x = ch.scales.x.getValueForPixel(ev.x); let mejor = -1, d = Infinity;
        estado.tomas.forEach((t, i) => { const dd = Math.abs(Date.parse(t.fecha_utc) - x); if (dd < d) { d = dd; mejor = i; } });
        const hueco = estado.huecosVisibles.find((h) => Math.abs(h.x - x) < d && estado.huecosVisibles.every((o) => Math.abs(h.x - x) <= Math.abs(o.x - x)));
        if (hueco) abrirHueco(hueco); else abrir(mejor);
      },
      scales: { x: { type: "time", min: x0, max: x1, time: { tooltipFormat: "dd-MM-yyyy HH:mm", displayFormats: { day: "dd-MM-yy", week: "dd-MM-yy", month: "MM-yyyy", quarter: "MM-yyyy" } }, ticks: { color: "#8fa3ba" }, grid: { color: "#22344c" } },
                y: Object.assign({ type: logY ? "logarithmic" : "linear", ticks: { color: "#8fa3ba" }, grid: { color: "#22344c" } }, opcionesY) },
      plugins: { legend: { labels: { color: "#cfd8e3", boxWidth: 10, font: { size: 10 }, usePointStyle: id === "g-vrp" } }, lineaFecha: {},
                 tooltip: { callbacks: { label: (c) => c.raw.globo, title: (v) => (v.length ? v[0].raw.dia : undefined) } } },
    },
    plugins: [pluginLinea],
  });
}

// Una serie por sensor: Sentinel-2 con línea continua y círculos, Landsat con línea cortada y cuadrados.
function serieTomas(campo, landsat, f) {
  return estado.visibles.filter((t) => !esNube(t) && esLandsat(t) === landsat)
    .map((t) => ({ x: Date.parse(t.fecha_utc), y: (f || porArea)(t, t[campo]) }));
}
function porSensor(label, campo, color, f) {
  const out = [];
  if (estado.sensor !== "landsat") out.push(linea(label + (estado.sensor === "ambos" ? " (S2)" : ""), serieTomas(campo, false, f), color));
  if (estado.sensor !== "s2") out.push(linea(label + (estado.sensor === "ambos" ? " (Landsat)" : ""), serieTomas(campo, true, f), color,
    { borderDash: [5, 3], pointStyle: "rect", pointRadius: 2.6 }));
  return out;
}

function linea(label, data, color, extra) {
  return Object.assign({ label, data, borderColor: color, backgroundColor: color, borderWidth: 1.2, pointRadius: 1.8, tension: 0 }, extra || {});
}

// Total de la variante encendida, junto a las líneas de v1.5 (que no cambian).
function lineaVariante() {
  if (!estado.variante) return [];
  const con = estado.visibles.filter((t) => !esNube(t) && t.variantes && t.variantes[estado.variante]);
  return [linea("total, variante de laboratorio (Sentinel-2)", con.map((t) => ({ x: Date.parse(t.fecha_utc), y: porArea(t, t.variantes[estado.variante].n_total) })),
    "#4dd0e1", { borderDash: [2, 2], pointStyle: "triangle" })];
}

// Aviso de la variante encendida: qué es y su límite, tal como vienen en la serie (swir/nhi_variantes.py).
function pintarNotaVariante() {
  const v = estado.variante && (estado.serie.variantes || {})[estado.variante], n = $("nota-variante");
  n.hidden = !estado.variante;
  if (estado.variante) n.innerHTML = v ? `<b>Variante ${v.nombre}.</b> Fórmula: ${v.fuente}. <b>Límite:</b> ${v.limite}
    Sólo Sentinel-2. El mosaico pinta la variante; en (a) va como línea aparte y (b) sigue siendo el NHI Tool v1.5.`
    : "Esta área no tiene la variante calculada: se muestra el NHI Tool v1.5.";
}

function pintarGraficos() {
  const nubes = estado.visibles.filter(esNube).map((t) => ({ x: Date.parse(t.fecha_utc), y: 0 }));
  const parciales = estado.visibles.filter((t) => t.n_total === 0 && pctTapado(t)).map((t) => ({ x: Date.parse(t.fecha_utc), y: 0 }));
  const area = estado.serie.area;
  const t0 = estado.visibles[0];
  // Techo del eje: el área entera si es chica (Villarrica, 80 píxeles); en áreas grandes (el cráter de Cordón Caulle,
  // unos 38 mil) el área entera aplastaría la serie, así que se usa el máximo observado con margen.
  const maxObs = Math.max(0, ...estado.visibles.map((t) => porArea(t, Math.max(t.n_total, NHIX.conteos(t, estado.variante).n_total))));
  const techo = t0 ? Math.min(porArea(t0, t0.n_pix_area), Math.max(porArea(t0, 20), 1.3 * maxObs)) : 80;
  grafico("g-pix", [
    ...porSensor("media-baja", "n_media_baja", COL.media),
    ...porSensor("alta", "n_alta", COL.alta),
    ...porSensor("extrema", "n_extrema", COL.extrema),
    ...porSensor("total", "n_total", COL.total),
    ...lineaVariante(),
    ...(estado.huecosVisibles.length ? [linea("sin medición", estado.huecosVisibles.map((h) => ({ x: h.x, y: 0, globo: `sin medición: ${h.plataforma}`, dia: h.fecha })),
      "#ff8fd0", { showLine: false, pointStyle: "rectRot", pointRadius: 4 })] : []),
    linea("no observable (cero con el área tapada por nube o nieve)", nubes, "#777", { showLine: false, pointStyle: "crossRot", pointRadius: 3 }),
    linea("cero con parte del área tapada", parciales, "#c9a26b", { showLine: false, pointStyle: "triangle", pointRadius: 3 }),
  ], { min: 0, suggestedMax: techo });
  grafico("g-rad", [...porSensor("1,6 µm", "suma_b1600", COL.b11, radPorArea), ...porSensor("2,2 µm", "suma_b2200", COL.b12, radPorArea),
    linea("no observable", nubes, "#777", { showLine: false, pointStyle: "crossRot", pointRadius: 3 })], { min: 0 });
  $("tit-pix").textContent = `(a) ${estado.unidad === "ha" ? "Hectáreas" : "Píxeles"} NHI en el área, por intensidad`;
  $("tit-rad").textContent = estado.unidad === "ha"
    ? "(b) Radiancia SWIR de esos píxeles por su área (kW sr⁻¹ µm⁻¹; de día, emitida y reflejada)"
    : "(b) Radiancia SWIR sumada de esos píxeles (W m⁻² sr⁻¹ µm⁻¹; de día, emitida y reflejada)";
  const v = estado.serie.vrp || {}, x0 = new Date(estado.rango[0]).toISOString().slice(0, 10);
  const pts = (arr) => (arr || []).filter((r) => r[0] >= x0).map((r) => ({ x: Date.parse(r[0].replace(" ", "T") + "Z"), y: Math.max(r[1], 0.01) }));
  const puntos = (label, arr, color, estilo) => linea(label, pts(arr), color, { showLine: false, pointRadius: 2.2, pointStyle: estilo || "circle" });
  // S245 (ronda 19 de Codex, B-15) POR QUÉ: lo más caliente de una pasada puede estar a kilómetros del cráter (un salar, un
  // incendio) y el gráfico lo dibujaba como calor del volcán. Se separa con la clase publicada en el record (cuarto dato de la
  // fila), con el gris hueco y el rótulo del tablero principal; la leyenda de (c) muestra la forma del punto, porque MIROVA va en otro gris. Una serie guardada antes de S245 no trae la clase: se dice.
  const hueco = (label, arr, color) => { const d = puntos(label, arr, color); return d.data.length ? [{ ...d, pointBackgroundColor: "transparent", pointBorderColor: color }] : []; };
  const propios = v.vrp_chile || [], CLASES = ["summit", "far"];
  grafico("g-vrp", [
    ...(propios.some((r) => r[3] === "summit") ? [puntos("VRP Chile, en el cráter (vía código MIROVA)", propios.filter((r) => r[3] === "summit"), "#ff7a45")] : []),
    ...hueco("VRP Chile, fuera del cráter: no publicada", propios.filter((r) => r[3] === "far"), "#8a94a3"),
    ...hueco("VRP Chile, sin dato de si fue en el cráter", propios.filter((r) => !CLASES.includes(r[3])), "#ff7a45"),
    puntos("MIROVA, tabla del sitio (2026)", v.mirova_tabla, "#9aa4ad", "crossRot"),
    puntos("MIROVA, archivo OSF v2.5 (hasta 2025)", v.mirova_osf, "#11a5c9"),
  ], {}, true);
  const f = estado.serie.fuentes || {};
  // S231: cada área dice qué foco mira y de dónde sale su radio (config/laboratorio_nhi.yaml, foco y fuente_radio).
  const FOCO = { lago_de_lava: "lago de lava", respiradero: "respiradero", crater_activo: "cráter activo", domo: "domo",
                 campo_geotermal: "campo geotermal" };
  const radio = area.fuente_radio ? ` Foco: ${FOCO[area.foco] || area.foco}. Radio: ${area.fuente_radio}` : "";
  // La tesela y el centro mueven el conteo de 0 a 7 píxeles por toma (informe de causas S231): el visor dice cuáles usa.
  const centro = ` Centro: ${area.lat.toFixed(5)}, ${area.lon.toFixed(5)}${area.fuente_centro ? ` (${area.fuente_centro.trim().replace(/\.$/, "")})` : ""}.`;
  // S239: cómo se eligió el área es bitácora del laboratorio: plegada (se queda abierta al cambiar de área). Las fuentes, a la vista.
  const abierto = !!$("fuentes").querySelector && !!$("fuentes").querySelector("details[open]");
  $("fuentes").innerHTML = `Fuentes: ${Object.values(f).join(" · ")}. El VRP está en escala logarítmica. Clic en un gráfico abre la toma más cercana. Generado ${estado.serie.generado_utc || "?"}.
    <details${abierto ? " open" : ""}><summary>Cómo se eligió el área</summary><b>${area.nombre}.</b> Tesela Sentinel-2: ${area.tesela}.${centro}${radio}</details>`;
}

function filtrar() {
  const dias = Number($("sel-periodo").value), solo = $("chk-solo-nhi").checked;
  estado.tomas = estado.todas.filter((t) => estado.sensor === "ambos" || esLandsat(t) === (estado.sensor === "landsat"));
  // S235 (ronda 18, V18-B2-702 y B-08) POR QUÉ el eje de los tres gráficos va del inicio del período hasta HOY: antes iba de
  // la primera a la última toma visible, y el VRP nocturno posterior quedaba fuera sin aviso (en Planchón-Peteroa, con
  // «sólo tomas con píxeles NHI», un año entero). «90 días» son los últimos 90 días, no los 90 previos a la última toma.
  const hoy = Date.now(), primera = [...estado.todas.slice(0, 1).map((t) => Date.parse(t.fecha_utc)), ...estado.huecos.slice(0, 1).map((h) => h.x)];
  const inicio = primera.length ? Math.min(...primera) : hoy - 90 * 864e5;
  estado.rango = [dias ? hoy - dias * 864e5 : inicio, hoy];
  estado.visibles = estado.tomas.filter((t) => Date.parse(t.fecha_utc) >= estado.rango[0] && (!solo || t.n_total > 0));
  estado.huecosVisibles = estado.huecos.filter((h) => (estado.sensor === "ambos" || h.landsat === (estado.sensor === "landsat")) && h.x >= estado.rango[0]);
  const conNhi = estado.visibles.filter((t) => t.n_total > 0).length;
  $("tit-mosaico").textContent = `Recortes por fecha, ${conNhi} con calor${estado.huecosVisibles.length ? ` (${estado.huecosVisibles.length} sin medición)` : ""}`;
  if ($("sel-recortes").value === "mes") $("tit-mosaico").textContent = "Un recorte por mes: la toma con más superficie caliente de cada uno";
  pintarNotaVariante(); pintarMosaico(); pintarGraficos();
}

// S235 (B-02 y B-03) POR QUÉ: el área y su serie se cambian juntas y sólo cuando la serie llegó. Antes el selector podía
// decir un volcán y las cifras ser del anterior, si la bajada fallaba o si dos respuestas llegaban en desorden.
async function cargarArea(id) {
  const mio = ++turnoArea;
  $("estado").textContent = "cargando…";
  let serie;
  try {
    serie = await json(`${BASE}${id}/serie.json`);
    if (!serie || !serie.area) throw new Error("la serie vino vacía");
  } catch (e) {
    if (mio !== turnoArea) return;
    if (!estado.serie) { $("estado").textContent = `No se pudieron leer los datos del laboratorio NHI (${nombres[id] || id}): ${e.message}`; return; }
    $("sel-area").value = estado.area;
    $("estado").textContent = `No se pudo leer ${nombres[id] || id} (${e.message}). Se sigue mostrando ${estado.serie.area.nombre}.`;
    return;
  }
  if (mio !== turnoArea) return;
  turnoToma++; $("modal").style.display = "none";   // el detalle del área anterior ni queda abierto ni llega tarde
  estado.area = id; estado.serie = serie;
  estado.todas = (estado.serie.tomas || []).slice().sort((a, b) => a.fecha_utc.localeCompare(b.fecha_utc));
  estado.huecos = NHIX.pasosSinPunto(serie, Date.now());
  estado.sel = -1;
  // S235 (B-08): la frescura va por satélite; con una sola fecha, uno al día escondía que el otro dejó de llegar.
  const resumen = (nombre, tomas) => `${tomas.length} tomas ${nombre} (${NHIX.textoFrescura({ ultima: (tomas[tomas.length - 1] || {}).fecha_utc }, Date.now())})`;
  $("estado").textContent = `${resumen("Sentinel-2", estado.todas.filter((t) => !esLandsat(t)))} y ${resumen("Landsat", estado.todas.filter(esLandsat))}`;
  const p = new URLSearchParams(location.search); p.set("area", id); p.delete("volcan"); history.replaceState(null, "", "?" + p);
  filtrar();
}

const nombres = {};   // id del área: su nombre en el selector
async function iniciar() {
  try {
    const ind = await json(`${BASE}indice.json`);
    const sel = $("sel-area");
    // S239: dentro de series.html (?incrustado=1) la página muestra sólo el volcán elegido allá, un recorte por mes y los
    // últimos dos años. La explicación larga queda en la página completa del Laboratorio.
    if (new URLSearchParams(location.search).has("incrustado")) {
      const a = ind.areas.find((x) => x.id === NHIX.areaPedida(location.search, ind.areas));
      ind.areas = ind.areas.filter((x) => a && x.volcan === a.volcan);
      document.body.classList.add("incrustado"); document.body.classList.toggle("una-area", ind.areas.length === 1);
      $("sel-recortes").value = "mes"; $("sel-periodo").value = "730";
    }
    for (const a of ind.areas) nombres[a.id] = a.nombre;
    for (const a of ind.areas) sel.insertAdjacentHTML("beforeend", `<option value="${a.id}">${a.nombre}</option>`);
    const pedida = NHIX.areaPedida(location.search, ind.areas), sinArea = NHIX.volcanSinArea(location.search, ind.areas);
    if (pedida) sel.value = pedida;
    $("chk-variante").onchange = (e) => { estado.variante = e.target.checked ? "junto_a_calor" : null; filtrar(); };
    sel.onchange = () => cargarArea(sel.value);
    $("sel-periodo").onchange = filtrar; $("chk-solo-nhi").onchange = filtrar;
    $("sel-recortes").onchange = filtrar;
    // Al mirar Landsat (solo o junto a Sentinel-2) el eje pasa a hectáreas; se puede volver a píxeles a mano.
    $("sel-sensor").onchange = (e) => { estado.sensor = e.target.value; estado.unidad = estado.sensor === "s2" ? "px" : "ha";
      $("sel-unidad").value = estado.unidad; filtrar(); };
    $("sel-unidad").onchange = (e) => { estado.unidad = e.target.value; pintarGraficos(); };
    $("chk-sin-pintar").onchange = (e) => { estado.sinPintar = e.target.checked; pintarMosaico(); };
    $("m-cerrar").onclick = () => { $("modal").style.display = "none"; };
    $("modal").onclick = (e) => { if (e.target.id === "modal") $("modal").style.display = "none"; };
    const anterior = () => abrir(Math.ceil(estado.sel - 1)), siguiente = () => abrir(Math.floor(estado.sel + 1));
    $("m-ant").onclick = anterior; $("m-sig").onclick = siguiente;
    $("m-pintar").onclick = () => { estado.sinPintar = !estado.sinPintar; $("chk-sin-pintar").checked = estado.sinPintar; abrir(estado.sel); pintarMosaico(); };
    document.addEventListener("keydown", (e) => {
      if ($("modal").style.display !== "flex") return;
      if (e.key === "Escape") $("modal").style.display = "none";
      if (e.key === "ArrowLeft") anterior();
      if (e.key === "ArrowRight") siguiente();
    });
    await cargarArea(sel.value);
    // textContent, no innerHTML: el nombre viene de la dirección.
    if (sinArea && !pedida && estado.serie) $("estado").textContent = `«${sinArea}» no tiene área en el laboratorio NHI; se muestra ${sel.selectedOptions[0].textContent}`;
  } catch (e) {
    $("estado").textContent = "No se pudieron leer los datos del laboratorio NHI: " + e.message;
  }
}
iniciar();
