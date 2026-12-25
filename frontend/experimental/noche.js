// S234. Ficha nocturna de Landsat para Villarrica (laboratorio). Lee data/laboratorio_noche/villarrica/serie.json y
// estado.json (los escribe swir/noche_landsat.py) y los recortes PNG. Sólo muestra: el estado de cada toma y el cruce con
// el aviso ya vienen calculados. Nunca da potencia de Landsat ni anuncia luz lejos del cráter.
"use strict";
const BASE = "../data/laboratorio_noche/villarrica/";
const LUZ = "#f28c1e", GRIS = "#a3b4c9", AVISO = "#ffd54f", AZUL = "#7fb2e6";
const ICO = {
  luz: `<circle cx="7" cy="7" r="5.5" fill="${LUZ}"/>`,
  luz_nube: `<circle cx="7" cy="7" r="5.5" fill="${LUZ}"/><path d="M1 7H13" stroke="#16213e" stroke-width="2"/>`,
  sin_luz: `<circle cx="7" cy="7" r="5" fill="none" stroke="${AZUL}" stroke-width="2"/>`,
  tapado: `<path d="M2.5 2.5L11.5 11.5M11.5 2.5L2.5 11.5" stroke="${GRIS}" stroke-width="2"/>`,
  revisar: `<path d="M7 1L13.5 12.5H.5Z" fill="none" stroke="${AVISO}" stroke-width="1.8"/>`,
  sin_toma: `<rect x="1.5" y="1.5" width="11" height="11" fill="none" stroke="${GRIS}" stroke-width="1.6" stroke-dasharray="2.5 2"/>`,
  sin_leer: `<path d="M3 7H11" stroke="${GRIS}" stroke-width="2.5"/>`,
};
ICO.sin_datos = ICO.sin_leer;
const NOM = { luz: "luz en el cráter", luz_nube: "luz en el cráter, con nube", sin_luz: "despejado, sin luz", tapado: "tapado",
  revisar: "para revisar", sin_toma: "sin toma esa noche", sin_leer: "toma sin leer", sin_datos: "toma sin datos" };
const MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
const DIA = 864e5;

const ms = (s) => Date.parse(s.replace(" ", "T").replace(/Z?$/, "Z"));
const coma = (x, n = 2) => Number(x).toFixed(n).replace(".", ",");
const mw = (x) => (x < 0.005 ? "menos de 0,01" : coma(x));
function fechaLarga(s, conAnio = true) { const [a, m, d] = s.slice(0, 10).split("-"); return `${+d} de ${MES[m - 1]}${conAnio ? ` de ${a}` : ""}`; }
function fechaCorta(s) { const [a, m, d] = s.slice(0, 10).split("-"); return `${+d} ${MES[m - 1].slice(0, 3)} ${a}`; }
function diferencia(min) {
  const a = Math.abs(min);
  if (a < 1) return "a la misma hora que el aviso";
  return `${a === 1 ? "1 minuto" : a < 90 ? `${a} minutos` : `${coma(a / 60, 1)} horas`} ${min > 0 ? "después" : "antes"} del aviso`;
}
const nd = (d) => (d === 1 ? "1 día" : `${d} días`);

// Por qué una toma no responde. Un control sin dato es terreno que no se miró: sin él no se sabe si el cráter destaca.
const FALTA = { termico: "la banda térmica alrededor del volcán", crater: "el cráter", corona: "la corona de la cumbre, que dice si había nube" };
function causa(t) {
  if (!t || !t.faltan || !t.faltan.length) return "La toma de esa noche viene sin datos suficientes.";
  const zonas = t.faltan.filter((k) => FALTA[k]).map((k) => FALTA[k]), out = [];
  if (zonas.length) out.push(`falta ${zonas.join("; ")}`);
  if (t.faltan.includes("controles")) out.push(`sólo ${t.n_controles} de los 21 círculos de control están completos`);
  return `La toma de esa noche llegó incompleta: ${out.join("; además, ")}. Así no se puede decir si había luz en el cráter.`;
}
// Las tomas leídas antes del 2026-12-24 no guardaron el conteo: se dice, no se supone.
const controles = (t) => (t.n_controles != null ? `Controles completos: ${t.n_controles} de 21.`
  : "No quedó guardado cuántos controles estaban completos: la toma se leyó antes de exigir los 21. De las 320 tomas leídas así, en 157 se comprobó con los datos originales que estaban completas; en las otras 163 no se ha comprobado.");

// La respuesta en una frase. Seis respuestas posibles; si la toma existe y no se pudo leer, o el catálogo no se ha revisado
// desde el aviso, se dice que falta la respuesta en vez de «no hay toma».
function textos(f, t, porId, estado) {
  const av = f.aviso, cuando = av && f.dif_min != null ? `, ${diferencia(f.dif_min)}` : "";
  const sinAviso = av ? "" : " Esa noche no hay calor publicado por VRP Chile ni por MIROVA.";
  const sigue = av ? " El aviso sigue en pie: esta toma no lo confirma ni lo descarta." : "";
  switch (f.respuesta) {
    case "luz": return { titulo: "El calor está en el cráter",
      texto: `Landsat vio luz a ${t.foco.dist_m} m al ${t.foco.rumbo} del centro${cuando}.${sinAviso}` };
    case "luz_nube": return { titulo: "El calor está en el cráter, visto con nube",
      texto: `Landsat vio luz a ${t.foco.dist_m} m al ${t.foco.rumbo} del centro${cuando}. Había nube: el brillo real puede ser mayor.${sinAviso}` };
    case "sin_luz": return { titulo: "El cráter estaba despejado y no brillaba",
      texto: `Landsat no vio nada a cientos de grados${cuando}. No descarta calor tibio ni actividad bajo la superficie.${sinAviso}` };
    case "tapado": return { titulo: "No se pudo ver: el cráter estaba tapado", texto: `Había nube a la hora de la toma${cuando}.${sigue}${sinAviso}` };
    case "revisar": return { titulo: "Hay brillo, pero no se puede ubicar",
      texto: `Hay luz en el cráter, pero el punto más brillante está en otra parte. Puede ser nube, pluma o ruido. Una persona tiene que mirar la imagen.${sinAviso}` };
    case "sin_leer": return { titulo: "Todavía sin respuesta", texto: "USGS tiene una toma de esa noche, pero no se ha podido leer." + sigue };
    case "sin_datos": return { titulo: "Todavía sin respuesta", texto: causa(t) + (t && estado && estado.revisado_utc && ms(estado.revisado_utc) - ms(t.fecha_utc) < 30 * DIA
      ? " Se vuelve a leer en cada corrida, hasta 30 días después de la toma." : " Ya pasaron los 30 días en que se reintenta: una persona tiene que mirarla.") + sigue };
  }
  if (av && !(estado && estado.revisado_utc && ms(estado.revisado_utc) > ms(av.t)))
    return { titulo: "Todavía sin respuesta", texto: "El catálogo de USGS no se ha revisado desde este aviso." };
  const v = [[f.antes, "antes"], [f.despues, "después"]].filter(([x]) => x)
    .map(([[id, d], lado]) => `del ${fechaLarga(porId[id].fecha_utc)} (${nd(d)} ${lado})`);
  // USGS a veces publica una toma días después; la corrida diaria la busca durante 30 días.
  const tarde = ms(estado.revisado_utc) - ms(av.t) < 30 * DIA ? " USGS puede publicarla después: si llega, esta ficha cambia sola." : "";
  return { titulo: "No hay toma de esa noche", texto: (v.length === 2 ? `Las más cercanas son ${v.join(" y ")}. Sirven de contexto, no para confirmar este aviso.`
    : v.length ? `La más cercana es ${v[0]}. Sirve de contexto, no para confirmar este aviso.` : "") + " El aviso sigue en pie." + tarde };
}

// Qué escena se usó y por qué. USGS corta el recorrido del satélite en filas y el volcán puede quedar en dos vecinas, con el
// mismo cráter en la misma pasada: si una no sirve, se mira la otra (S238). La causa se dice en palabras corrientes y nunca
// se copia el texto del error.
const fila = (id) => +id.slice(13, 16), version = (id) => (id.endsWith("_RT") ? "preliminar" : "definitiva");
const falla = (c) => (/^llegó incompleta/.test(c) ? "llegó incompleta" : /RATE_LIMIT|límite de USGS/i.test(c) ? "quedó sin leer porque USGS limitó las descargas"
  : /USGS no entregó/.test(c) ? "no fue entregada por USGS" : "no se pudo leer");
function escena(f, t, pendientes) {
  const malas = (t ? t.en_lugar_de || [] : (pendientes || []).filter((p) => p.fecha === f.noche).map((p) => ({ id: p.id, causa: p.motivo }))).slice();
  if (!t && f.respuesta !== "sin_leer") return null;
  if (t && f.respuesta === "sin_datos") malas.push({ id: t.id, causa: "llegó incompleta" });
  const ids = malas.map((m) => m.id).concat(t ? t.id : []), mezcla = new Set(ids.map(version)).size > 1;
  const nombre = (id) => `la fila ${fila(id)}${mezcla ? ` (versión ${version(id)})` : ""}`;
  const partes = malas.map((m) => `la de ${nombre(m.id)} ${falla(m.causa)}`);
  const lista = partes.length > 1 ? `${partes.slice(0, -1).join(", ")} y ${partes[partes.length - 1]}` : partes[0];
  if (!t || f.respuesta === "sin_datos") return `Esa noche quedó sin medir${lista ? `: ${lista.replace("la de", "la escena de")}` : ""}.`;
  return lista ? `Se usó la escena de ${nombre(t.id)}, porque ${lista}. Son de la misma pasada del satélite e incluyen el cráter.`
    : `Se usó la escena de ${nombre(t.id)}, la elegida de esa noche.`;
}

// Dos causas distintas de una ficha vieja: USGS no tiene tomas nuevas, o nosotros no pudimos mirar.
function frescura(serie, estado, ahora) {
  const out = [], rev = estado.revisado_utc;
  const horas = rev ? (ahora - ms(rev)) / 36e5 : Infinity;
  if (horas > serie.max_horas_sin_revisar)
    return [`El catálogo de USGS no se ha revisado ${rev ? `desde el ${fechaLarga(rev)}` : "nunca"}. Es una falla nuestra: puede haber tomas que esta página no muestra.`];
  const pend = (serie.pendientes || []).map((p) => p.fecha).sort();
  if (pend.length) out.push(`Hay ${pend.length === 1 ? "una toma nocturna" : `${pend.length} tomas nocturnas`} de USGS que no hemos podido leer; la última es del ${fechaLarga(pend[pend.length - 1])}. Es una falla nuestra, no falta de tomas.`);
  const u = serie.tomas.length ? serie.tomas[serie.tomas.length - 1].fecha_utc : null;
  if (!u) return out.length ? out : ["Aún no hay tomas nocturnas leídas."];
  // La última toma que existe, leída o no: una sin leer no es falta de tomas.
  const existe = [u.slice(0, 10), ...pend].sort().pop();
  const dias = Math.floor((ahora - ms(existe + "T00:00")) / DIA);
  if (dias > serie.max_dias_sin_toma)
    out.push(`USGS no tiene tomas nocturnas de Villarrica desde el ${fechaLarga(existe)} (${nd(dias)}).${pend.length ? "" : " La página está al día: faltan las tomas."}`);
  return out;
}

// Noventa días en torno a la noche elegida, sin pasar del último día revisado.
function ventana(ref, ultimo) {
  const f = Math.max(Math.min(ms(ref + "T00:00") + 45 * DIA, ms(ultimo + "T00:00")), ms(ref + "T00:00"));
  const s = (x) => new Date(x).toISOString().slice(0, 10);
  return [s(f - 89 * DIA), s(f)];
}

// Nombre del sensor con su tamaño de píxel. VRP Chile escribe el satélite, la tabla de MIROVA el sensor (VIIRS a secas es
// el de 750 m) y su archivo v2.5 sólo la resolución.
function sensor(s) {
  if (/MODIS|^1000/.test(s)) return "MODIS, 1 km";
  return /^VIIRS$|750/.test(s) ? "VIIRS, 750 m" : /^VIIRS|^375/.test(s) ? "VIIRS, 375 m" : s;
}
const fuente = (a) => `${a.fuente}, ${sensor(a.sensor)}`;
const icono = (s, n = 14) => `<svg width="${n}" height="${n}" viewBox="0 0 14 14" aria-hidden="true">${ICO[s]}</svg>`;

function mapa(t) {                                  // recorte de 71 píxeles de 30 m: 2130 m de lado
  const k = 100 / 2130, x = (v) => 50 + v * k, y = (v) => 50 - v * k, f = t.foco;
  return `<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="${250 * k}" fill="none" stroke="${AZUL}" stroke-width=".5"/>
<rect x="${x(-187.5)}" y="${y(187.5)}" width="${375 * k}" height="${375 * k}" fill="none" stroke="#e6ecf5" stroke-width=".4" stroke-dasharray="1.5 1"/>
${f ? `<path d="M${x(f.dx) - 21} ${y(f.dy)}h7M${x(f.dx) + 21} ${y(f.dy)}h-7" stroke="${AVISO}" stroke-width=".8"/>` : ""}
<path d="M6 94h${500 * k}" stroke="#e6ecf5" stroke-width=".8"/><text x="6" y="91.5" font-size="3.8" fill="#e6ecf5">500 m</text><text x="94" y="9" text-anchor="end" font-size="3.8" fill="#e6ecf5">N ↑</text></svg>`;
}

function contexto(datos, f) {
  const [ini, fin] = ventana(f.noche, datos.ultimo), W = 1060, L = 112, R = 12, i0 = ms(ini + "T00:00");
  const dia = (s) => Math.round((ms(s.slice(0, 10) + "T00:00") - i0) / DIA), x = (d) => L + (d + .5) / 90 * (W - L - R);
  const y = (v) => 112 - (Math.log10(Math.min(Math.max(v, .05), 158)) + 1.3) / 3.5 * 104;
  let g = "", eje = "";
  for (const [v, t] of [[.1, "0,1"], [1, "1"], [10, "10"], [100, "100 MW"]])
    g += `<path d="M${L} ${y(v)}H${W - R}" stroke="#27466b"/>`, eje += `<text x="${L - 8}" y="${y(v) + 4}" text-anchor="end" font-size="13" fill="${GRIS}">${t}</text>`;
  g += `<path d="M${x(dia(f.noche))} 4V158" stroke="${AVISO}" stroke-dasharray="3 3"/>`;
  for (let d = 0; d < 90; d++) {
    const q = new Date(i0 + d * DIA);
    if (q.getUTCDate() === 1) g += `<path d="M${x(d)} 160v5" stroke="${GRIS}"/><text x="${Math.min(x(d), W - 36)}" y="180" text-anchor="middle" font-size="13" fill="${GRIS}">1 ${MES[q.getUTCMonth()].slice(0, 3)} ${q.getUTCFullYear()}</text>`;
  }
  const en = datos.serie.fichas.filter((q) => q.noche >= ini && q.noche <= fin), vistos = new Set();
  for (const q of en) if (q.aviso)
    g += `<circle cx="${x(dia(q.noche))}" cy="${y(q.aviso.mw)}" r="4" fill="${AVISO}" stroke="#16213e" stroke-width="1.5"/><circle class="h" data-n="${q.noche}" data-t="${q.aviso.t} UTC: ${mw(q.aviso.mw)} MW, ${fuente(q.aviso)}" cx="${x(dia(q.noche))}" cy="${y(q.aviso.mw)}" r="9" fill="transparent"/>`;
  eje += `<text x="${L - 8}" y="146" text-anchor="end" font-size="13" fill="${GRIS}">Landsat</text>`;
  const tomas = datos.serie.tomas.map((t) => ({ n: datos.nocheDe[t.id], t: `${t.fecha_utc.slice(0, 16).replace("T", " ")} UTC`, e: t.estado }))
    .concat(datos.serie.pendientes.map((p) => ({ n: p.fecha, t: p.fecha, e: "sin_leer" }))).filter((t) => t.n >= ini && t.n <= fin).sort((a, b) => a.t.localeCompare(b.t));
  for (const t of tomas) {
    vistos.add(t.e);
    g += `<g transform="translate(${x(dia(t.n)) - 4.9} 137) scale(.7)">${ICO[t.e]}<rect class="h" data-n="${t.n}" data-t="${t.t}: ${NOM[t.e]}" x="-3" y="-3" width="20" height="20" fill="transparent"/></g>`;
  }
  return { ini, fin, tomas, vistos: [...vistos], x: x(dia(f.noche)) / W,
    svg: `<svg class="eje" viewBox="0 0 ${L} 186" aria-hidden="true">${eje}</svg><svg class="datos" viewBox="${L} 0 ${W - L} 186" role="img" aria-label="VRP publicado y tomas nocturnas de Landsat del ${fechaLarga(ini)} al ${fechaLarga(fin)}; las tomas están en la tabla de abajo">${g}</svg>` };
}

function pintar(datos, f) {
  const t = f.toma ? datos.porId[f.toma] : null, av = f.aviso, x = textos(f, t, datos.porId, datos.estado), c = contexto(datos, f), usada = escena(f, t, datos.serie.pendientes);
  const img = t && t.estado !== "sin_datos", png = (s) => `${BASE}recortes/${t.id}${s}.png`;
  const conToma = !t && datos.serie.fichas.filter((q) => q.aviso && q.toma && q.noche < f.noche).pop();
  document.getElementById("ficha").innerHTML = `
<div class="cab"><span><b>Villarrica</b>, ${av ? "aviso" : "noche"} del ${fechaLarga(f.noche)}</span><span class="rotulo">Laboratorio</span></div>
<div class="resp">${icono(x.titulo === "Todavía sin respuesta" ? "sin_leer" : f.respuesta, 34)}<div><h2>${x.titulo}</h2><p>${x.texto}</p>${usada ? `<p class="usada">${usada}</p>` : ""}
${conToma ? `<button data-ir="${conToma.noche}">Ver el aviso anterior con toma: ${fechaLarga(conToma.noche)}</button>` : ""}</div></div>
<div class="cue"><div>${img ? `<div class="img"><img src="${png("")}" alt="Imagen nocturna de onda corta, 2 km alrededor del cráter: ${NOM[t.estado]}">${mapa(t)}</div>
<div class="esc"></div><div class="escn"><span>0,01</span><span>brillo en 2,2 µm (W/m²/sr/µm)</span><span>30 o más</span></div>
<p class="pie">Píxel de 30 m. Círculo azul: cráter, 250 m de radio. Cuadro punteado: tamaño de un píxel de VIIRS de 375 m, para comparar.${t.foco ? " Marcas amarillas: centro de la luz." : ""}${t.foco && t.foco.v > 25 ? " El brillo llega al máximo del sensor: el centro puede verse más oscuro de lo que es, y el halo no indica lava fuera del cráter." : ""}${t.estado === "sin_luz" && t.v > .02 ? " Se insinúa un brillo en el cráter, demasiado débil para distinguirlo del ruido: no cuenta como luz." : ""}</p>`
    : `<div class="img vacia"><span>${t ? "Toma sin datos: no se muestra la imagen, porque un hueco se vería igual que un terreno oscuro" : "Sin imagen"}</span></div>`}</div>
<div><dl><dt>Aviso</dt><dd>${av ? `${mw(av.mw)} MW, ${av.t.slice(11)} UTC<br>${fuente(av)}` : "Sin calor publicado esa noche"}</dd>
${f.otra ? `<dt>También</dt><dd>${mw(f.otra.mw)} MW, ${f.otra.t.slice(11)} UTC<br>${fuente(f.otra)}</dd>` : ""}
${t ? `<dt>Landsat</dt><dd>${t.fecha_utc.slice(11, 16)} UTC, Landsat ${t.plataforma.slice(-1)}${t.categoria === "RT" ? "<br>Versión preliminar de USGS" : ""}</dd>` : ""}
${t && f.dif_min != null ? `<dt>Entre las dos</dt><dd>${Math.abs(f.dif_min)} minutos</dd>` : ""}
${img ? `<dt>Cielo</dt><dd>${t.estado === "revisar" ? (t.grad <= -5 && t.corona >= -5 ? "Despejado" : "Con nube") : t.estado === "luz" || t.estado === "sin_luz" ? "Despejado" : "Con nube"}: ${t.grad >= 0 ? "el terreno no se enfría con la altura" : `el terreno se enfría ${coma(-t.grad, 1)} °C por km de altura`}${t.corona < -5 ? "; la cumbre está más fría de lo esperado" : ""}</dd>` : ""}
${t && t.foco ? `<dt>Luz</dt><dd>${t.foco.dist_m} m al ${t.foco.rumbo} del centro</dd>` : ""}</dl>
${img ? `<div class="ctx"><div class="img"><img src="${png("_10km")}" alt="Vista de 10 km alrededor del cráter"></div><span>10 km alrededor del cráter. Un píxel suelto lejos del cráter suele ser ruido del sensor.</span></div>` : ""}
${av && av.mw < 1 ? `<p class="pie" style="margin-bottom:14px">Aviso de menos de 1 MW: no se ha medido cuántas veces acierta la ficha con calor tan débil.</p>` : ""}
<h3>Lo que esta ficha no dice</h3><ul class="no"><li>Cuánta potencia tiene el calor: para eso está el VRP.</li><li>Si hay calor tibio, como fumarolas o suelo caliente.</li><li>Qué pasó después de la hora de la toma.</li></ul></div></div>
<div class="serie"><h3>Contexto: 90 días</h3><div class="ley"><span><svg viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="4" fill="${AVISO}"/></svg>VRP más alto de la noche</span>${c.vistos.map((s) => `<span>${icono(s)}${NOM[s]}</span>`).join("")}</div>
<div class="sc"><div>${c.svg}</div></div><div id="tip"></div>
<details><summary>Ver las tomas en tabla</summary><div class="tabla"><table><tr><th>Toma (UTC)</th><th>Qué se vio</th></tr>${c.tomas.map((q) => `<tr><td>${q.t.replace(" UTC", "")}</td><td>${NOM[q.e]}</td></tr>`).join("")}</table></div></details>
${t ? `<details><summary>Datos técnicos</summary>Escena ${t.id}. USGS corta el recorrido del satélite en filas; el volcán puede quedar en dos vecinas. Banda B7, 2,2 µm. Hay luz si el cráter supera 0,1 W/m²/sr/µm y también a los 21 círculos de control del cono; está en el cráter si además es lo más brillante en 5 km.${t.v != null ? ` Máximo en el cráter: ${coma(t.v, 3)}; en los controles: ${coma(t.control, 3)}.` : ""} ${controles(t)} Despejado: el terreno se enfría 5 °C o más por km y la cumbre no está más de 5 °C bajo lo esperado.</details>` : ""}</div>`;
  const z = document.querySelector(".serie"), tip = document.getElementById("tip"), sc = document.querySelector(".sc");
  sc.scrollLeft = c.x * sc.scrollWidth - sc.clientWidth * 0.6;
  z.querySelectorAll(".h").forEach((e) => {
    e.onmouseenter = () => {
      const a = e.getBoundingClientRect(), b = z.getBoundingClientRect();
      tip.textContent = e.dataset.t; tip.style.display = "block";
      tip.style.left = Math.max(8, Math.min(a.left - b.left - 60, b.width - tip.offsetWidth - 8)) + "px"; tip.style.top = a.top - b.top - 36 + "px";
    };
    e.onmouseleave = () => { tip.style.display = "none"; };
    e.onclick = () => datos.ir(e.dataset.n);
  });
  document.querySelectorAll("[data-ir]").forEach((b) => { b.onclick = () => datos.ir(b.dataset.ir); });
}

const FILTROS = { avisos: (f) => f.aviso, respondidos: (f) => f.aviso && f.toma, sinaviso: (f) => !f.aviso };

async function leer(n) {
  const r = await fetch(BASE + n, { cache: "no-cache" });
  if (!r.ok) throw new Error(`${n}: HTTP ${r.status}`);
  return r.json();
}

async function iniciar() {
  const $ = (i) => document.getElementById(i);
  try {
    const [serie, estado] = await Promise.all([leer("serie.json"), leer("estado.json")]);
    const fichas = serie.fichas, datos = { serie, estado, porId: Object.fromEntries(serie.tomas.map((t) => [t.id, t])), nocheDe: {} };
    fichas.forEach((f) => { if (f.toma) datos.nocheDe[f.toma] = f.noche; });
    // Una toma que comparte noche con otra ya usada queda igual en el gráfico, en su propia fecha.
    serie.tomas.forEach((t) => { datos.nocheDe[t.id] = datos.nocheDe[t.id] || t.fecha_utc.slice(0, 10); });
    datos.ultimo = [estado.revisado_utc || "", fichas[fichas.length - 1].noche].map((s) => s.slice(0, 10)).sort().pop();
    let lista = [], actual = null;
    const mostrar = (f) => {
      actual = f; const i = lista.indexOf(f);
      $("noche").value = fichas.indexOf(f); $("ant").disabled = i >= lista.length - 1; $("sig").disabled = i <= 0;
      history.replaceState(null, "", "?noche=" + f.noche + (f.aviso ? "" : "&toma=1")); pintar(datos, f);
    };
    const llenar = (cual) => {
      $("filtro").value = cual; lista = fichas.filter(FILTROS[cual]).reverse();        // lo más nuevo primero
      $("noche").innerHTML = lista.map((f) => `<option value="${fichas.indexOf(f)}">${fechaCorta(f.noche)}${f.aviso ? `, ${mw(f.aviso.mw)} MW` : ""}: ${NOM[f.respuesta]}</option>`).join("");
    };
    datos.ir = (n) => {
      const f = fichas.find((q) => q.noche === n && q.aviso) || fichas.find((q) => q.noche === n); if (!f) return;
      if (!lista.includes(f)) llenar(f.aviso ? "avisos" : "sinaviso");
      mostrar(f); $("ficha").scrollIntoView({ block: "start" });
    };
    const cuenta = (k) => fichas.filter(FILTROS[k]).length;
    $("filtro").options[0].text += ` (${cuenta("avisos")})`; $("filtro").options[1].text += ` (${cuenta("respondidos")})`; $("filtro").options[2].text += ` (${cuenta("sinaviso")})`;
    $("filtro").onchange = (e) => { llenar(e.target.value); if (lista.length) mostrar(lista[0]); };
    $("noche").onchange = (e) => mostrar(fichas[+e.target.value]);
    $("ant").onclick = () => mostrar(lista[lista.indexOf(actual) + 1]); $("sig").onclick = () => mostrar(lista[lista.indexOf(actual) - 1]);
    $("avisos").innerHTML = frescura(serie, estado, Date.now()).map((s) => `<p>${s}</p>`).join("");
    const ult = serie.tomas[serie.tomas.length - 1];
    $("pie").innerHTML = `Última toma nocturna: ${ult ? fechaLarga(ult.fecha_utc) : "ninguna"}. Catálogo de USGS revisado el ${estado.revisado_utc ? `${fechaLarga(estado.revisado_utc)}, ${estado.revisado_utc.slice(11, 16)} UTC` : "(nunca)"}. Un aviso es una noche con VRP mayor que cero a 5 km o menos de la cumbre, publicado por VRP Chile o por MIROVA; VRP Chile parte en febrero de 2025.
Fuentes: Landsat 8 and 9 data courtesy of the U.S. Geological Survey; VRP de VRP Chile; MIROVA (<a href="https://www.mirovaweb.it">mirovaweb.it</a> y su archivo v2.5, doi 10.17605/OSF.IO/ZM62W, CC BY 4.0); relieve: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.`;
    const p = new URLSearchParams(location.search), pide = p.get("noche");
    const f0 = pide && (p.has("toma") ? fichas.find((q) => q.noche === pide && !q.aviso) : fichas.find((q) => q.noche === pide));
    llenar(f0 && !f0.aviso ? "sinaviso" : "avisos"); mostrar(f0 || lista[0]);
  } catch (e) {
    $("ficha").innerHTML = `<div class="resp"><p>No se pudieron leer los datos de la ficha (${String(e.message).replace(/</g, "")}). Eso no dice nada sobre el volcán.</p></div>`;
  }
}
if (typeof module !== "undefined") module.exports = { textos, escena, frescura, ventana, diferencia, sensor, controles, NOM };
else iniciar();
