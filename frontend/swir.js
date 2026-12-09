// S216 (SWIR-P): lógica y dibujo de la página aparte de la capa SWIR diurna (frontend/swir.html). Sólo display.
//
// POR QUÉ ESTÁ APARTE. Nicolás pidió el 2026-12-09 tener en la misma plataforma la capa SWIR de 20 a 30 m
// (Sentinel-2 MSI y Landsat 8/9 OLI) en dos pisos: el piso A replica la capa OLI/MSI de MIROVA (Massimetti et al.
// 2020) y el piso B es experimental (Layana et al. 2020), «No es MIROVA». La vista principal (index, diario,
// mosaico) es la réplica de MIROVA en MW y no lee nada de aquí (guarda en tests/test_swir_pagina_s216.py). Este
// archivo no comparte código con ella: no usa su función de VRP ni ningún cálculo de VRP.
//
// QUÉ LEE. data/swir/<Volcan>/escenas.json (esquema swir-escenas-v1, contrato de S216) y, a pedido, el datos.json
// PUBLICADO del visor hermano de Nevados de Chillán (nunca su carpeta local).
//
// REGLA CENTRAL (A7). «Sin dato» (escena con error o piso_a null) no es «cero alertas» (escena procesada sin
// píxeles calientes). Las funciones estadoPisoA y textoRadiancia lo deciden y las prueba node sin navegador.
(function (raiz) {
  "use strict";

  // Los 11 Tier A (radius_km 25 en volcanoes.yaml), de norte a sur. El centro es el lat/lon de volcanoes.yaml, el
  // mismo que usa swir/volcanes.py para la caja; la prueba compara esta lista con el yaml.
  const VOLCANES_SWIR = [
    { nombre: "Isluga", display: "Isluga", lat: -19.15, lon: -68.83 },
    { nombre: "Lascar", display: "Láscar", lat: -23.369, lon: -67.732 },
    { nombre: "Lastarria", display: "Lastarria", lat: -25.168, lon: -68.507 },
    { nombre: "Tupungatito", display: "Tupungatito", lat: -33.4, lon: -69.8 },
    { nombre: "PlanchonPeteroa", display: "Planchón-Peteroa", lat: -35.24, lon: -70.568 },
    { nombre: "NevadosDeChillan", display: "Nevados de Chillán", lat: -36.863, lon: -71.377 },
    { nombre: "Copahue", display: "Copahue", lat: -37.856, lon: -71.183 },
    { nombre: "Llaima", display: "Llaima", lat: -38.692, lon: -71.729 },
    { nombre: "Villarrica", display: "Villarrica", lat: -39.42, lon: -71.93 },
    { nombre: "PuyehueCordonCaulle", display: "Puyehue-Cordón Caulle", lat: -40.59, lon: -72.117 },
    { nombre: "Chaiten", display: "Chaitén", lat: -42.833, lon: -72.646 },
  ];

  const ESQUEMA = "swir-escenas-v1";
  const URL_CHILLAN = "https://mendozavolcanic.github.io/Chillan-Landsat-Termico/";
  const SIN_DATO = "sin dato";

  // ------------------------------------------------------------------------------------------ lógica pura
  // POR QUÉ: una escena que no se pudo leer o procesar no dice nada del volcán; mostrarla como 0 haría creer que
  // se miró y no había calor. Sólo un n_pix_alerta numérico, sin error, es una medición.
  function estadoPisoA(e) {
    if (!e || e.error) return "sin_dato";
    const a = e.piso_a;
    if (!a) return "sin_dato";
    const n = a.n_pix_alerta;
    if (typeof n !== "number" || !isFinite(n)) return "sin_dato";
    return n === 0 ? "cero" : "alerta";
  }

  function textoAlertas(e) {
    return estadoPisoA(e) === "sin_dato" ? SIN_DATO : String(e.piso_a.n_pix_alerta);
  }

  function fmtNum(x) {
    if (typeof x !== "number" || !isFinite(x)) return SIN_DATO;
    return String(Number(x.toPrecision(4)));
  }

  // Piso B: radiancia de la banda pedida («swir1», «swir2» o «tir»). Sin bloque o sin banda es «sin dato»; una banda
  // medida sin píxeles calientes es «0 (sin píxeles)».
  function textoRadiancia(e, banda) {
    if (!e || e.error || !e.piso_b) return SIN_DATO;
    const b = e.piso_b[banda];
    if (!b) return SIN_DATO;
    if (b.n_pix === 0) return "0 (sin píxeles)";
    return fmtNum(b.radiancia_w_m2_sr_um);
  }

  function valorRadiancia(e, banda) {
    if (!e || e.error || !e.piso_b || !e.piso_b[banda]) return null;
    const b = e.piso_b[banda];
    if (b.n_pix === 0) return 0;
    return typeof b.radiancia_w_m2_sr_um === "number" && isFinite(b.radiancia_w_m2_sr_um) ? b.radiancia_w_m2_sr_um : null;
  }

  // Posición de un píxel en km al este y al norte del centro de la caja. Aproximación local (equirectangular): en
  // una caja de 10 km el error es despreciable para un esquema.
  function kmDesdeCentro(lat, lon, caja) {
    const lat0 = caja.centro_lat, lon0 = caja.centro_lon;
    const este = (lon - lon0) * 111.320 * Math.cos(lat0 * Math.PI / 180);
    const norte = (lat - lat0) * 110.574;
    return [este, norte];
  }

  function documentoValido(doc) {
    return !!doc && doc.esquema === ESQUEMA && Array.isArray(doc.escenas);
  }

  // POR QUÉ: «todavía no hay archivo» (404) es normal mientras la capa no corre; una falla de red o del servidor no
  // es lo mismo y no puede leerse como «cero alertas».
  function mensajeCarga(status, display) {
    if (status === 404) {
      return `Sin escenas procesadas todavía para ${display}. La capa SWIR se llena cuando corre su proceso diario.`;
    }
    if (!status) {
      return `No se pudo leer el archivo de escenas de ${display} (sin conexión o archivo bloqueado). Esto no significa cero alertas.`;
    }
    return `No se pudo leer el archivo de escenas de ${display} (HTTP ${status}). Esto no significa cero alertas.`;
  }

  // Resumen honesto del datos.json publicado del visor de Chillán: última pasada y último conteo nocturno de su
  // criterio de lava. No reinterpreta su método.
  function resumenChillan(d) {
    if (!d || !Array.isArray(d.escenas) || !d.escenas.length) return null;
    const esc = d.escenas.slice().sort((a, b) => `${a.fecha} ${a.hora}`.localeCompare(`${b.fecha} ${b.hora}`));
    const u = esc[esc.length - 1];
    const lc = d.lava_criterio || {};
    const noches = Object.keys(lc.por_noche || {}).sort();
    const fn = noches.length ? noches[noches.length - 1] : null;
    return {
      generado: d.generado || null,
      n_escenas: esc.length,
      ultima: {
        fecha: u.fecha || null, hora: u.hora || null, satelite: u.satelite || null, tipo: u.tipo || null,
        nivel: u.nivel || null, nube_escena: typeof u.nube_escena === "number" ? u.nube_escena : null,
      },
      ultima_noche: fn ? { fecha: fn, celdas: lc.por_noche[fn] } : null,
      umbral_c: typeof lc.umbral_c === "number" ? lc.umbral_c : null,
    };
  }

  const API = { VOLCANES_SWIR, estadoPisoA, textoAlertas, textoRadiancia, valorRadiancia, kmDesdeCentro,
                documentoValido, mensajeCarga, resumenChillan, fmtNum };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  raiz.SwirPagina = API;
  if (typeof document === "undefined") return;

  // ------------------------------------------------------------------------------------------ dibujo
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const COLOR = { s2: "#00bcd4", landsat: "#ff7043", sinDato: "#7a8fa6", alfa: "#00d084", beta: "#f44336", swir1: "#ffc107", swir2: "#e91e63" };
  const esLandsat = (e) => /^Landsat/.test(e.plataforma || "");
  const fechaCorta = (s) => (s || "").replace("T", " ").replace(/:\d\dZ$/, " UTC");

  let estado = { volcan: null, doc: null, sel: null };

  function textoNube(e) {
    const c = e.calidad;
    if (!c) return "·";
    if (typeof c.frac_nube_caja === "number") return `${Math.round(c.frac_nube_caja * 100)} %`;
    return c.metodo_nube ? SIN_DATO : "sin máscara";
  }

  // Palitos por escena, como los gráficos de MIROVA: un palito por pasada con alerta, un círculo hueco sobre la base
  // si se procesó y dio 0, y una cruz gris bajo la base si no hay dato.
  function svgPalitos(escenas, series, unidad) {
    const W = 900, H = 240, ml = 56, mr = 14, mt = 12, mb = 46;
    const t = escenas.map((e) => Date.parse(e.fecha_utc));
    const dia = 86400000;
    let t0 = Math.min(...t) - dia, t1 = Math.max(...t) + dia;
    if (!isFinite(t0)) { t0 = 0; t1 = dia; }
    let vmax = 0;
    for (const s of series) for (const e of escenas) { const v = s.valor(e); if (v !== null && v > vmax) vmax = v; }
    if (vmax <= 0) vmax = 1;
    const X = (x) => ml + (x - t0) / (t1 - t0) * (W - ml - mr);
    const Y = (v) => H - mb - v / vmax * (H - mb - mt);
    const out = [`<svg viewBox="0 0 ${W} ${H}" class="grafico" role="img" aria-label="${esc(unidad)} por escena">`];
    for (const f of [0, 0.5, 1]) {
      const v = vmax * f, y = Y(v);
      out.push(`<line x1="${ml}" x2="${W - mr}" y1="${y}" y2="${y}" class="rejilla"/>`);
      out.push(`<text x="${ml - 6}" y="${y + 4}" class="eje" text-anchor="end">${esc(fmtNum(v))}</text>`);
    }
    const nt = 6;
    for (let k = 0; k <= nt; k++) {
      const tk = t0 + (t1 - t0) * k / nt;
      const anc = k === 0 ? "start" : (k === nt ? "end" : "middle");
      out.push(`<text x="${X(tk)}" y="${H - mb + 30}" class="eje" text-anchor="${anc}">${new Date(tk).toISOString().slice(0, 10)}</text>`);
    }
    out.push(`<text x="14" y="${(H - mb) / 2}" class="eje" transform="rotate(-90 14 ${(H - mb) / 2})" text-anchor="middle">${esc(unidad)}</text>`);
    const desp = series.length > 1 ? 3 : 0;
    escenas.forEach((e, i) => {
      const x = X(t[i]);
      series.forEach((s, j) => {
        const xx = x + (j - (series.length - 1) / 2) * desp * 2;
        const v = s.valor(e);
        const tit = `<title>${esc(fechaCorta(e.fecha_utc))} ${esc(e.plataforma)}: ${esc(s.nombre)} ${esc(s.texto(e))}</title>`;
        if (v === null) {
          out.push(`<g class="marca" data-i="${i}"><path d="M${xx - 4} ${H - mb + 6} l8 8 M${xx + 4} ${H - mb + 6} l-8 8" stroke="${COLOR.sinDato}" stroke-width="1.5"/>${tit}</g>`);
        } else if (v === 0) {
          out.push(`<g class="marca" data-i="${i}"><circle cx="${xx}" cy="${Y(0)}" r="3.5" fill="none" stroke="${s.color(e)}" stroke-width="1.5"/>${tit}</g>`);
        } else {
          out.push(`<g class="marca" data-i="${i}"><line x1="${xx}" x2="${xx}" y1="${Y(0)}" y2="${Y(v)}" stroke="${s.color(e)}" stroke-width="3"/>${tit}</g>`);
        }
      });
    });
    out.push(`<line x1="${ml}" x2="${W - mr}" y1="${Y(0)}" y2="${Y(0)}" class="base"/>`);
    out.push("</svg>");
    return out.join("");
  }

  // Esquema de la caja: píxeles alertados (lista «pixeles», a lo más 200 por escena) en km respecto del centro de la
  // caja. Verde: condición alfa; rojo: condición beta (colores de las figuras de Massimetti et al. 2020).
  // Semiancho de la vista: la caja entera si no hay píxeles; si no, el escalón (0,5, 1, 2 km o la caja) que contiene
  // al píxel más alejado con margen, para que un foco de 100 m no quede en un punto.
  function semianchoVista(e) {
    const caja = e.caja || {};
    const sl = typeof caja.semilado_km === "number" ? caja.semilado_km : 5;
    const pix = (e.piso_a && Array.isArray(e.piso_a.pixeles)) ? e.piso_a.pixeles : [];
    if (!pix.length) return sl;
    let lejos = 0;
    for (const p of pix) { const [x, y] = kmDesdeCentro(p[0], p[1], caja); lejos = Math.max(lejos, Math.abs(x), Math.abs(y)); }
    for (const w of [0.5, 1, 2]) if (lejos * 1.3 <= w && w < sl) return w;
    return sl;
  }

  function svgMapa(e) {
    const caja = e.caja || {};
    const sl = semianchoVista(e);
    const S = 360, m = 30;
    const P = (km) => m + (km + sl) / (2 * sl) * S;
    const Q = (km) => m + (sl - km) / (2 * sl) * S;
    const out = [`<svg viewBox="0 0 ${S + 2 * m} ${S + 2 * m}" class="mapa" role="img" aria-label="Píxeles alertados en la caja">`];
    out.push(`<rect x="${m}" y="${m}" width="${S}" height="${S}" class="caja"/>`);
    const paso = sl / 5;
    for (let j = -5; j <= 5; j++) {
      const k = j * paso;
      out.push(`<line x1="${P(k)}" x2="${P(k)}" y1="${m}" y2="${m + S}" class="rejilla"/><line y1="${Q(k)}" y2="${Q(k)}" x1="${m}" x2="${m + S}" class="rejilla"/>`);
    }
    out.push(`<text x="${m}" y="${m + S + 18}" class="eje">${-sl} km</text><text x="${m + S}" y="${m + S + 18}" class="eje" text-anchor="end">+${sl} km (este)</text>`);
    out.push(`<text x="${m - 4}" y="${m + 4}" class="eje" text-anchor="end">N</text>`);
    const c = [P(0), Q(0)];
    out.push(`<path d="M${c[0] - 9} ${c[1]} h18 M${c[0]} ${c[1] - 9} v18" stroke="#e0e6f0" stroke-width="1.5"/>`);
    const pix = (e.piso_a && Array.isArray(e.piso_a.pixeles)) ? e.piso_a.pixeles : [];
    const lado = Math.max(4, (e.pixel_m || 20) / 1000 / (2 * sl) * S);
    for (const p of pix) {
      const [este, norte] = kmDesdeCentro(p[0], p[1], caja);
      const col = p[3] === "beta" ? COLOR.beta : COLOR.alfa;
      out.push(`<rect x="${P(este) - lado / 2}" y="${Q(norte) - lado / 2}" width="${lado}" height="${lado}" fill="${col}" fill-opacity="0.85"><title>TI ${esc(fmtNum(p[2]))}, condición ${esc(p[3])}, ${esc(este.toFixed(2))} km E, ${esc(norte.toFixed(2))} km N</title></rect>`);
    }
    out.push("</svg>");
    return out.join("");
  }

  function celda(txt, clase) {
    return `<td class="${clase || ""}">${esc(txt)}</td>`;
  }

  function claseValor(txt) {
    return txt === SIN_DATO ? "sindato" : "";
  }

  function pintarTablaA(doc) {
    const filas = doc.escenas.map((e, i) => ({ e, i })).reverse().map(({ e, i }) => {
      const a = e.piso_a, st = estadoPisoA(e), ta = textoAlertas(e);
      const sel = estado.sel === i ? " seleccionada" : "";
      return `<tr data-i="${i}" class="fila ${st}${sel}">` +
        celda(fechaCorta(e.fecha_utc)) + celda(`${e.plataforma} ${e.sensor}`) +
        celda(`${e.nivel}${e.categoria ? " " + e.categoria : ""}`) + celda(textoNube(e), claseValor(textoNube(e))) +
        celda(ta, claseValor(ta) + " num") +
        celda(st === "sin_dato" ? "·" : String(a.n_cumulos ?? "·"), "num") +
        celda(st === "alerta" ? fmtNum(a.ti_max) : "·", "num") +
        celda(st === "alerta" && typeof a.dist_crater_km === "number" ? fmtNum(a.dist_crater_km) : "·", "num") +
        celda(e.error ? e.error : "·", e.error ? "error" : "") + "</tr>";
    });
    $("tabla-a").innerHTML = "<thead><tr><th>Fecha (UTC)</th><th>Satélite</th><th>Nivel</th><th>Nube en la caja</th>" +
      "<th>Píxeles alertados</th><th>Cúmulos</th><th>TI máx.</th><th title=\"Distancia del centroide de los píxeles alertados al centro de la caja (coordenadas del volcán en volcanoes.yaml)\">Dist. al centro de la caja (km)</th><th>Error</th></tr></thead><tbody>" +
      filas.join("") + "</tbody>";
  }

  function pintarTablaB(doc) {
    const filas = doc.escenas.slice().reverse().map((e) => {
      const b = e.piso_b, tir = b && b.tir;
      const s1 = textoRadiancia(e, "swir1"), s2 = textoRadiancia(e, "swir2");
      const tTxt = !esLandsat(e) ? "· (Sentinel-2 no tiene térmico)" :
        (tir ? `${textoRadiancia(e, "tir")} W/m²/sr/µm; Tb máx. ${fmtNum(tir.tb_max_k)} K; ${fmtNum(tir.flujo_radiativo_mw)} MW` : SIN_DATO);
      const adv = b && Array.isArray(b.advertencias) && b.advertencias.length ? b.advertencias.join("; ") : "·";
      return "<tr>" + celda(fechaCorta(e.fecha_utc)) + celda(`${e.plataforma} ${e.sensor}`) +
        celda(s1, claseValor(s1) + " num") + celda(s2, claseValor(s2) + " num") + celda(tTxt, claseValor(tTxt)) +
        celda(e.error ? e.error : adv, e.error ? "error" : "") + "</tr>";
    });
    $("tabla-b").innerHTML = "<thead><tr><th>Fecha (UTC)</th><th>Satélite</th><th>SWIR1 (W/m²/sr/µm)</th><th>SWIR2 (W/m²/sr/µm)</th>" +
      "<th>Térmico (sólo Landsat; flujo experimental, no es el VRP de MIROVA)</th><th>Error o advertencias</th></tr></thead><tbody>" +
      filas.join("") + "</tbody>";
  }

  function pintarMapa(doc) {
    const e = doc.escenas[estado.sel];
    const cont = $("mapa-swir"), pie = $("mapa-pie");
    if (!e) {
      cont.innerHTML = "";
      pie.textContent = "Ninguna escena con píxeles alertados para dibujar.";
      return;
    }
    cont.innerHTML = svgMapa(e);
    const a = e.piso_a, st = estadoPisoA(e);
    const n = a && Array.isArray(a.pixeles) ? a.pixeles.length : 0;
    let txt = `Escena ${fechaCorta(e.fecha_utc)}, ${e.plataforma}. `;
    if (st === "sin_dato") txt += "Sin dato: la escena no se pudo procesar" + (e.error ? ` (${e.error}).` : ".");
    else if (st === "cero") txt += "Procesada, cero píxeles alertados.";
    else txt += `${n} de ${a.n_pix_alerta} píxeles alertados dibujados (el archivo guarda a lo más 200, los de mayor TI).`;
    const w = semianchoVista(e), cajaSl = e.caja && typeof e.caja.semilado_km === "number" ? e.caja.semilado_km : 5;
    txt += w < cajaSl ? ` Vista acercada: ${w} km a cada lado del centro (la caja completa es de ${cajaSl} km a cada lado).` :
      ` Vista: la caja completa, ${cajaSl} km a cada lado del centro.`;
    txt += " La cruz es el centro de la caja (coordenadas del volcán en volcanoes.yaml), no necesariamente el cráter activo.";
    if (estado.volcan && estado.volcan.nombre === "PuyehueCordonCaulle") {
      txt += " En Puyehue-Cordón Caulle ese centro queda a unos 8 km del cráter de 2011 y la caja de 10 km puede dejarlo afuera (divergencia abierta D-SWIR-1).";
    }
    pie.textContent = txt;
  }

  function seleccionar(i) {
    estado.sel = i;
    pintarTablaA(estado.doc);
    pintarMapa(estado.doc);
  }

  function pintarDoc(doc) {
    estado.doc = doc;
    $("aviso-prueba").hidden = doc.prueba !== true;
    const es = doc.escenas;
    const cuenta = { alerta: 0, cero: 0, sin_dato: 0 };
    es.forEach((e) => { cuenta[estadoPisoA(e)]++; });
    $("estado-carga").textContent = es.length ?
      `${es.length} escenas entre ${fechaCorta(es[0].fecha_utc)} y ${fechaCorta(es[es.length - 1].fecha_utc)}: ` +
      `${cuenta.alerta} con píxeles alertados, ${cuenta.cero} procesadas sin alerta, ${cuenta.sin_dato} sin dato. ` +
      `Archivo generado ${fechaCorta(doc.generado_utc)}.` :
      `${mensajeCarga(404, estado.volcan.display)}`;
    $("contenido").hidden = !es.length;
    if (!es.length) return;
    const serieA = [{ nombre: "píxeles alertados", valor: (e) => estadoPisoA(e) === "sin_dato" ? null : e.piso_a.n_pix_alerta,
      texto: textoAlertas, color: (e) => esLandsat(e) ? COLOR.landsat : COLOR.s2 }];
    $("grafico-a").innerHTML = svgPalitos(es, serieA, "Píxeles alertados (n_pix_alerta)");
    const serieB = ["swir1", "swir2"].map((b) => ({ nombre: b.toUpperCase(), valor: (e) => valorRadiancia(e, b),
      texto: (e) => textoRadiancia(e, b), color: () => COLOR[b] }));
    $("grafico-b").innerHTML = svgPalitos(es, serieB, "Radiancia SWIR (W/m²/sr/µm)");
    let sel = null;
    es.forEach((e, i) => { if (estadoPisoA(e) === "alerta") sel = i; });
    estado.sel = sel === null ? es.length - 1 : sel;
    pintarTablaA(doc);
    pintarTablaB(doc);
    pintarMapa(doc);
  }

  async function cargar(v) {
    estado = { volcan: v, doc: null, sel: null };
    $("titulo-volcan").textContent = v.display;
    $("aviso-prueba").hidden = true;
    $("contenido").hidden = true;
    $("estado-carga").textContent = `Leyendo las escenas de ${v.display}...`;
    let r;
    try {
      r = await fetch(`data/swir/${v.nombre}/escenas.json`, { cache: "no-cache" });
    } catch (err) {
      $("estado-carga").textContent = mensajeCarga(0, v.display);
      return;
    }
    if (estado.volcan !== v) return;
    if (!r.ok) { $("estado-carga").textContent = mensajeCarga(r.status, v.display); return; }
    let doc;
    try { doc = await r.json(); } catch (err) { doc = null; }
    if (estado.volcan !== v) return;
    if (!documentoValido(doc)) {
      $("estado-carga").textContent = `El archivo de escenas de ${v.display} no tiene el esquema ${ESQUEMA}. Esto no significa cero alertas.`;
      return;
    }
    pintarDoc(doc);
  }

  async function cargarChillan() {
    const caja = $("chillan-resumen");
    caja.textContent = "Leyendo el datos.json publicado del visor...";
    try {
      const r = await fetch(URL_CHILLAN + "datos.json", { cache: "no-cache" });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const s = resumenChillan(await r.json());
      if (!s) throw new Error("sin pasadas");
      const u = s.ultima;
      const partes = [
        `<li>Archivo del visor generado el ${esc(s.generado || "·")}; ${s.n_escenas} pasadas publicadas.</li>`,
        `<li>Última pasada: ${esc(u.fecha)} ${esc(u.hora)} UTC, ${esc(u.satelite)}, ${u.tipo === "noche" ? "de noche" : "de día"}, nivel ${esc(u.nivel)}` +
          (u.nube_escena !== null ? `, nubes en la escena completa ${esc(fmtNum(u.nube_escena))} %` : "") + ".</li>",
      ];
      if (s.ultima_noche) {
        partes.push(`<li>Última noche en su criterio de lava (${esc(s.ultima_noche.fecha)}): ${esc(String(s.ultima_noche.celdas))} celdas de la ventana ` +
          `sobre el umbral${s.umbral_c !== null ? ` de ${esc(fmtNum(s.umbral_c))} °C sobre la mediana` : ""}. Una noche nublada también da 0: ` +
          "revisa la ficha de esa noche en el visor.</li>");
      }
      caja.innerHTML = `<ul>${partes.join("")}</ul>`;
    } catch (err) {
      caja.textContent = "No se pudo leer el resumen del visor; usa el enlace.";
    }
  }

  function init() {
    const selv = $("sel-volcan");
    selv.innerHTML = VOLCANES_SWIR.map((v) => `<option value="${v.nombre}">${esc(v.display)}</option>`).join("");
    const q = new URLSearchParams(location.search).get("volcan");
    const ini = VOLCANES_SWIR.find((v) => v.nombre === q) || VOLCANES_SWIR[1];
    selv.value = ini.nombre;
    selv.addEventListener("change", () => {
      const v = VOLCANES_SWIR.find((x) => x.nombre === selv.value);
      const u = new URL(location.href); u.searchParams.set("volcan", v.nombre); history.replaceState(null, "", u);
      cargar(v);
    });
    const alClic = (ev) => {
      const g = ev.target.closest("[data-i]");
      if (g && estado.doc) seleccionar(Number(g.getAttribute("data-i")));
    };
    $("grafico-a").addEventListener("click", alClic);
    $("tabla-a").addEventListener("click", alClic);
    let chillanLeido = false;
    $("chillan-detalle").addEventListener("toggle", (ev) => {
      if (ev.target.open && !chillanLeido) { chillanLeido = true; cargarChillan(); }
    });
    cargar(ini);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})(typeof window !== "undefined" ? window : globalThis);
