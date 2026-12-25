// FICHA (Resolución CPLT N°372): módulo de presentación de series.html. No detecta, no clasifica ni cambia ningún valor
// publicado: ordena por fecha lo que otras partes del sistema ya calcularon y lo dibuja en paneles alineados.
//
// POR QUÉ (S237, aprobado por Nicolás el 2026-12-25). Cada instrumento ve una parte distinta del volcán: el infrarrojo
// medio de noche (VRP), el infrarrojo de onda corta de día (NHI), la luz del cráter de noche. Un cambio que aparece en
// varias series el mismo día dice más que en una sola, y hasta ahora cada serie vivía en su propia página. Aquí van una
// sobre otra, con el mismo eje de fechas.
//
// TRES REGLAS para no inducir a error:
//   1. Un panel por serie, cada uno con su unidad. Nunca dos magnitudes en un mismo eje vertical.
//   2. «No se midió», «cubierto» y «se miró sin detectar calor» se ven distintos (la banda bajo cada gráfico), y nada une un
//      punto con otro: una línea sobre un hueco inventaría lo que pasó en medio.
//   3. El VRP es el de la tarjeta: lo decide vrp_publicado.js, copia de mosaico.html.
//
// LA UNIDAD ES LA FECHA UTC: la noche chilena cae entera en la fecha UTC de su mañana (periodo.js), y la toma de
// Sentinel-2 o Landsat de esa mañana, cerca de las 14:30 UTC, comparte la fecha.
// Prueba: tests/test_series_volcan_s237.py
(function (raiz) {
  "use strict";

  const DIA = 86400000;
  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  // Los colores por sensor del tablero (EVOL_SERIES de index.html) y las formas de las tarjetas (TarjetaGrafico.FORMA).
  const SENSOR = {
    "VIIRS 375": { nombre: "VIIRS 375 m", color: "#e91e63", forma: "rect" },
    "VIIRS 750": { nombre: "VIIRS 750 m", color: "#00bcd4", forma: "circle" },
    "MODIS": { nombre: "MODIS 1 km", color: "#ff8c00", forma: "triangle" },
  };
  const S2 = { nombre: "Sentinel-2 (20 m)", color: "#b79bff", forma: "circle" };
  const LANDSAT = { nombre: "Landsat 8 y 9 (30 m)", color: "#57c785", forma: "rect" };
  const LUZ = { nombre: "luz en el cráter", color: "#ffd54f", forma: "circle" };
  // Estados de la banda. `alto` es la fracción de la banda que ocupa: la forma también distingue, no sólo el color.
  const ESTADOS = {
    calor: { nombre: "con calor (punto arriba)", color: null },
    cumbre: { nombre: "calor débil en la cumbre, sin potencia publicada", color: "#ffe14d" },
    lejos: { nombre: "calor sólo lejos de la cumbre", color: "#c9a27e" },
    nada: { nombre: "se miró, sin calor detectado", color: "#3d7fc0" },
    parcial: { nombre: "se miró con parte tapada, sin calor detectado", color: "#86a9c9" },
    sin_nube: { nombre: "se miró sin detectar calor, nube sin dato", color: "#2b4f78" },
    cubierto: { nombre: "cubierto", color: "#d5dde6" },
    fallo: { nombre: "no se midió", color: "#ffab40" },
    sin_pasada: { nombre: "sin pasada guardada", color: "#5b6b80" },
  };
  // Si varias fechas caen en el mismo píxel, manda la primera de esta lista: el calor y lo que no se midió no se esconden.
  const PRIORIDAD = ["calor", "cumbre", "fallo", "lejos", "nada", "parcial", "sin_nube", "cubierto", "sin_pasada"];

  const diaDe = t => Math.floor(t / DIA) * DIA;
  const msUtc = s => { let x = String(s).replace(" ", "T"); if (!/[zZ]$|[+-]\d\d:?\d\d$/.test(x)) x += "Z"; return Date.parse(x); };
  const iso = t => new Date(t).toISOString().slice(0, 10);
  const hora = t => new Date(t).toISOString().slice(11, 16) + " UTC";
  function fecha(t, conAnio) { const d = new Date(t); return d.getUTCDate() + " " + MESES[d.getUTCMonth()] + (conAnio === false ? "" : " " + d.getUTCFullYear()); }
  function num(v, dec) {
    const a = Math.abs(v), n = dec != null ? dec : a >= 100 ? 0 : a >= 10 ? 1 : a >= 0.01 || a === 0 ? 2 : 3;
    return v.toFixed(n).replace(".", ",");
  }
  const plural = (n, s, p) => n + " " + (n === 1 ? s : p);

  // ── De los records a las series ────────────────────────────────────────────────────────────────────────
  // `m` = {vrp(r) → MW publicados, radio (km de la cumbre), familia(sensor), crater (CraterNoMedido), nombre(sensor),
  // esDia(fecha UTC)}: los módulos del tablero.
  // Sólo pasadas nocturnas (r._diurna !== true), como el número de la tarjeta.

  function noches(desde, hasta, porDia, estadoDe) {
    const out = [];
    for (let d = desde; d <= hasta; d += DIA) out.push(Object.assign({ d }, estadoDe(d, porDia.get(d))));
    return out;
  }

  // POR QUÉ. Si el foco más fuerte de la pasada está lejos, la tarjeta no publica su potencia; pero esa noche sí se detectó
  // calor, y a veces también en la cumbre, más débil (cumbre.js). Decir «sin calor» sería falso. "cumbre", "lejos" o null.
  function calorNoPublicado(r, m) {
    const pc = r.primary_cluster;
    if (!pc || !(pc.vrp_mw > 0) || !(r.distance_class === "far" || pc.centroid_dist_km > m.radio)) return null;
    let d = r.cumbre_km;   // la serie liviana trae sólo la distancia del píxel alertado más cercano (build_serie_json.py)
    if (d == null) for (const p of r.anomaly_pixels || []) { const x = p.dist_clase_km != null ? p.dist_clase_km : p.dist_km; if (x != null && (d == null || x < d)) d = x; }
    return r.via_codigo_mirova === true && d != null && d <= m.radio ? "cumbre" : "lejos";
  }

  // POR QUÉ. Con el sensor saturado la cifra sale del tope de su escala, no de una medición; sin fondo estimado, puede estar
  // inflada. La tarjeta lo avisa en largo (crater_no_medido.js, los mismos criterios); aquí, en corto y con borde naranja.
  function avisoDe(r, m) {
    const c = m.crater.craterNoMedido(r), out = [];
    if (c && c.nSat) out.push(c.alTecho ? "sensor saturado: no es una medición" : "sensor saturado: puede ser mayor");
    if (c && (c.nMir || c.sinPosicion)) out.push("parte del cráter sin medir");
    if (m.crater.fondoNoEstimado(r)) out.push("fondo sin estimar: puede estar inflada");
    return out.join("; ");
  }

  function panelVrp(records, fam, m, faltas) {
    const puntos = [], porDia = new Map(); let ultima = null;
    for (const r of records || []) {
      if (!r || r._diurna === true || m.familia(r.sensor) !== fam) continue;
      const t = msUtc(r.datetime_utc);
      if (!Number.isFinite(t)) continue;
      const d = diaDe(t);
      if (!porDia.has(d)) porDia.set(d, { mide: [], falla: [], calor: 0, otro: null });
      const n = porDia.get(d), vacia = !!(r.diag_codigo_mirova && r.diag_codigo_mirova.motivo_vacio), v = m.vrp(r);
      if (v > 0) { puntos.push({ t, v, s: fam, quien: m.nombre(r.sensor), aviso: avisoDe(r, m) }); n.calor++; }
      else if (!vacia && n.otro !== "cumbre") n.otro = calorNoPublicado(r, m) || n.otro;
      const c = vacia ? null : m.crater.craterNoMedido(r);
      if (vacia || m.crater.esNoMedido(c)) n.falla.push(t); else { n.mide.push(t); if (ultima === null || t > ultima) ultima = t; }
    }
    puntos.sort((a, b) => a.t - b.t);
    const falta = new Map();
    for (const it of faltas || []) {
      if (m.familia(it.plataforma) !== fam) continue;
      // Una pasada de día que no se midió no dice nada de la noche.
      if (it.motivo === "pasadas_no_medidas" && (it.pasadas || []).length && it.pasadas.every(p => p.minuto && m.esDia(p.minuto))) continue;
      falta.set(msUtc(it.fecha + "T00:00"), it.motivo === "pasadas_no_medidas" ? "la pasada no se pudo bajar o leer" : "la búsqueda en NASA no respondió");
    }
    // Las faltas también corren el final: si NASA falla justo en las últimas noches, no hay record y es cuando más importa.
    const dias = [...porDia.keys(), ...falta.keys()];
    if (!dias.length) return { puntos, dias: [], desde: null, ultima: null };
    const desde = Math.min(...dias), hasta = Math.max(...dias);
    return { puntos, desde, ultima, dias: noches(desde, hasta, porDia, (d, n) => {
      if (n && n.calor) return { e: "calor" };
      if (n && n.otro) return { e: n.otro, txt: n.otro === "cumbre" ? "el foco más fuerte está lejos: la tarjeta no publica esa potencia" : "la tarjeta no lo publica" };
      if (n && n.mide.length) return { e: "nada", ts: n.mide, txt: n.falla.length || falta.has(d) ? "otra pasada de esa noche no se midió" : "" };
      if (n) return { e: "fallo", txt: "la escena llegó sin datos sobre el cráter" };
      if (falta.has(d)) return { e: "fallo", txt: falta.get(d) };
      return { e: "sin_pasada" };
    }) };
  }

  // POR QUÉ. El infrarrojo no atraviesa la nube: una noche sin detección con el cráter tapado no es una noche tranquila. Es
  // «cubierto» si el modelo da 80 % o más en TODAS las pasadas que midieron, el criterio del rótulo de la tarjeta
  // (nubes.js, cubiertoEn48). Con una pasada bajo 80 % hubo oportunidad de ver. Sin dato del modelo, se dice.
  function conNubes(dias, nubeEn, umbral) {
    return dias.map(x => {
      if (x.e !== "nada" || !x.ts) return x;
      const n = x.ts.map(nubeEn);
      if (n.some(v => v !== null && v < umbral)) return x;
      return Object.assign({}, x, { e: n.some(v => v === null) ? "sin_nube" : "cubierto" });
    });
  }

  const FAM_MIROVA = { VIIRS375: "VIIRS 375", VIIRS: "VIIRS 750", MODIS: "MODIS" };
  // Tabla de MIROVA (latest.php): alertas y, en pasadas_tabla, las pasadas que listó sin alerta. El OCR va en otro panel.
  function panelMirova(doc, fuente, esDia) {
    const puntos = [], porDia = new Map(); let ultima = null;
    const nota = (t, clave) => {
      const d = diaDe(t); if (!porDia.has(d)) porDia.set(d, { calor: 0, rutina: [], lejos: 0 });
      const n = porDia.get(d); if (clave === "rutina") n.rutina.push(t); else n[clave]++;
      if (ultima === null || t > ultima) ultima = t;
    };
    for (const r of (doc && doc.records) || []) {
      if (r.source !== fuente || r.dia === true || !(r.VRP_MW > 0) || !FAM_MIROVA[r.sensor]) continue;
      const t = msUtc(r.datetime_utc);
      if (!Number.isFinite(t) || esDia(r.datetime_utc)) continue;
      puntos.push({ t, v: r.VRP_MW, s: FAM_MIROVA[r.sensor], sinDist: r.distancia_km == null,
        quien: "MIROVA " + SENSOR[FAM_MIROVA[r.sensor]].nombre + (r.distancia_km == null ? ", distancia desconocida" : "") }); nota(t, "calor");
    }
    puntos.sort((a, b) => a.t - b.t);
    // La lectura de imagen sólo guarda alertas: de un día sin alerta no se sabe si miró. Por eso no lleva banda.
    if (fuente === "ocr") return { puntos, dias: [], desde: puntos.length ? diaDe(puntos[0].t) : null, ultima };
    const p = (doc && doc.pasadas_tabla) || {};
    for (const [clave, grupo] of [["rutina", p.rutina], ["lejos", p.fuera_radio]])
      for (const l of Object.values(grupo || {})) for (const s of l) if (!esDia(s)) nota(msUtc(s), clave);
    const ds = [...porDia.keys()];
    if (!ds.length) return { puntos, dias: [], desde: null, ultima: null };
    return { puntos, desde: Math.min(...ds), ultima, dias: noches(Math.min(...ds), Math.max(...ds), porDia, (d, n) =>
      !n ? { e: "sin_pasada", txt: "la tabla no trae pasadas de esa noche" } : n.calor ? { e: "calor" }
        // Casi todas las noches traen además una pasada sin alerta: no puede tapar a la que sí vio calor.
        : n.lejos ? { e: "lejos", txt: "MIROVA lo listó fuera de su radio" } : { e: "nada", ts: n.rutina }) };
  }

  // Temperatura de brillo del píxel más caliente y de su fondo, sólo en las pasadas que publican VRP. POR QUÉ sólo esas: el
  // detector no guarda temperatura cuando no alerta, y en una pasada lejana la que guarda es la del foco lejano.
  function panelTemperatura(records, m) {
    const puntos = []; let desde = null;   // desde: la primera noche mirada, no la primera con temperatura
    for (const r of records || []) {
      if (r && r._diurna !== true) { const d = diaDe(msUtc(r.datetime_utc)); if (Number.isFinite(d) && (desde === null || d < desde)) desde = d; }
      if (!r || r._diurna === true || !(r.t_max_k > 0) || !(m.vrp(r) > 0)) continue;
      const bg = m.crater.fondoK(r), t = msUtc(r.datetime_utc);
      puntos.push({ t, v: r.t_max_k - 273.15, v0: bg === null ? null : bg - 273.15, s: m.familia(r.sensor), quien: m.nombre(r.sensor), aviso: avisoDe(r, m) });
    }
    puntos.sort((a, b) => a.t - b.t);
    return { puntos, dias: [], desde, ultima: puntos.length ? puntos[puntos.length - 1].t : null };
  }

  // Nube o nieve sobre el área: copia de esNube de experimental/nhi.js (la prueba exige que sea igual).
  const NUBE_PCT = 50, FRAC_705 = 0.5;
  function esNube(t) {
    if (t.n_total !== 0) return false;
    if (t.frac_area_brillante != null) return t.frac_area_brillante >= FRAC_705;
    return (t.nubes_escena_pct ?? 0) > NUBE_PCT;
  }
  // Porcentaje tapado de una toma que igual se cuenta (copia de pctTapado de experimental/nhi.js). Un cero con 45 % del área
  // bajo nube no dice lo mismo que uno despejado.
  function pctTapado(t) {
    const f = t.frac_area_brillante;
    if (esNube(t) || !f) return 0;
    return f < FRAC_705 ? Math.min(100 * FRAC_705 - 1, Math.max(1, Math.round(100 * f))) : Math.round(100 * f);
  }
  // POR QUÉ hectáreas: un píxel de Landsat cubre 2,25 veces uno de Sentinel-2; contar píxeles compararía cosas distintas.
  // `sinPunto`: las pasadas sin medición (NHIX.pasosSinPunto).
  function panelNhi(serie, sinPunto) {
    const puntos = [], porDia = new Map(); let ultima = null;
    const poner = (t, e, txt) => {
      const d = diaDe(t), a = porDia.get(d);
      if (!a || PRIORIDAD_TOMA.indexOf(e) < PRIORIDAD_TOMA.indexOf(a.e)) porDia.set(d, { d, e, txt });
    };
    for (const x of (serie && serie.tomas) || []) {
      const t = Date.parse(x.fecha_utc), landsat = (x.sensor || "S2") !== "S2", quien = landsat ? "Landsat " + x.sensor.slice(1) : "Sentinel-2";
      if (!Number.isFinite(t)) continue;
      if (ultima === null || t > ultima) ultima = t;
      if (x.n_total > 0) {
        puntos.push({ t, v: x.n_total * (x.pixel_m || 20) ** 2 / 1e4, s: landsat ? "L" : "S2", quien: quien + ", " + plural(x.n_total, "píxel", "píxeles") });
        poner(t, "calor");
      } else if (esNube(x)) poner(t, "cubierto", quien + ", nube o nieve sobre el área");
      else { const k = pctTapado(x); poner(t, k ? "parcial" : "nada", quien + (k ? ", " + k + " % del área tapada" : "")); }
    }
    for (const h of sinPunto || []) poner(h.x, "fallo", h.plataforma + ": " + h.texto);
    puntos.sort((a, b) => a.t - b.t);
    const dias = [...porDia.values()].sort((a, b) => a.d - b.d);
    return { puntos, dias, desde: dias.length ? dias[0].d : null, ultima };
  }
  const PRIORIDAD_TOMA = ["calor", "nada", "parcial", "cubierto", "fallo"];

  // Luz del cráter de noche (laboratorio_noche). El estado de cada toma ya viene decidido en el archivo.
  const ESTADO_NOCHE = { luz: ["calor"], luz_nube: ["calor"], sin_luz: ["nada", "despejado, sin luz"], tapado: ["cubierto", "cráter tapado"],
    revisar: ["fallo", "no se puede ubicar: falta que lo mire una persona", "hay brillo por revisar"], sin_datos: ["fallo", "la toma llegó sin datos suficientes"] };
  function panelNoche(serie) {
    const puntos = [], porDia = new Map(); let ultima = null;
    const poner = (d, e, txt, nombre) => { const a = porDia.get(d); if (!a || PRIORIDAD_TOMA.indexOf(e) < PRIORIDAD_TOMA.indexOf(a.e)) porDia.set(d, { d, e, txt, nombre }); };
    for (const x of (serie && serie.tomas) || []) {
      const t = Date.parse(x.fecha_utc), [e, txt, nombre] = ESTADO_NOCHE[x.estado] || ["fallo", "estado desconocido: " + x.estado];
      if (!Number.isFinite(t)) continue;
      if (ultima === null || t > ultima) ultima = t;
      if (e === "calor") puntos.push({ t, v: x.v, s: "luz", quien: x.plataforma.replace("landsat-", "Landsat ") + (x.estado === "luz_nube" ? ", con nube" : "") });
      poner(diaDe(t), e, txt, nombre);
    }
    for (const p of (serie && serie.pendientes) || []) poner(msUtc(String(p.fecha).slice(0, 10) + "T00:00"), "fallo", "la toma existe y no se ha podido leer");
    puntos.sort((a, b) => a.t - b.t);
    const dias = [...porDia.values()].sort((a, b) => a.d - b.d);
    return { puntos, dias, desde: dias.length ? dias[0].d : null, ultima };
  }

  // Nubosidad del modelo a la hora de las pasadas de cada noche (NubesTablero.noches).
  function panelNubes(celdas) {
    const puntos = celdas.map(c => ({ t: diaDe(c.t0 + DIA) + 5 * 3600000, v: c.pct, s: "nubes", quien: c.clase, clase: c.clase }));
    return { puntos, dias: [], desde: puntos.length ? diaDe(puntos[0].t) : null, ultima: puntos.length ? puntos[puntos.length - 1].t : null };
  }

  // ── Lectura de una fecha ──────────────────────────────────────────────────────────────────────────────
  function indicePorDia(panel) {
    const p = new Map(), e = new Map();
    for (const x of panel.puntos) { const d = diaDe(x.t); if (!p.has(d)) p.set(d, []); p.get(d).push(x); }
    for (const x of panel.dias) e.set(x.d, x);
    return { p, e };
  }
  function valorTexto(def, x) {
    if (def.eje === "temp") return num(x.v, 1) + " °C" + (x.v0 == null ? "" : " (fondo " + num(x.v0, 1) + " °C)");
    if (def.eje === "pct") return num(x.v, 0) + " %";
    return num(x.v) + " " + def.unidad;
  }
  // Lo que dice el panel de esa fecha: {e, valor, detalle}. e es un estado, "pct" o "nada_que_decir".
  function lectura(def, panel, d) {
    const ix = panel.ix || (panel.ix = indicePorDia(panel)), pts = ix.p.get(d), c = ix.e.get(d);
    if (pts) {
      const x = pts.reduce((a, b) => (b.v > a.v ? b : a));
      if (def.eje === "pct") return { e: "pct", valor: valorTexto(def, x), detalle: x.quien };
      return { e: "calor", valor: valorTexto(def, x), detalle: x.quien + ", " + hora(x.t) + (pts.length > 1 ? ", la mayor de " + pts.length : "") + (x.aviso ? ". ⊘ " + x.aviso : "") };
    }
    if (c) return { e: c.e, valor: c.nombre || ESTADOS[c.e].nombre, detalle: c.txt || "" };
    if (panel.desde === null) return { e: "", valor: "sin datos", detalle: "" };
    if (d < panel.desde) return { e: "", valor: "sin serie", detalle: (def.inicio || "la serie empieza el") + " " + fecha(panel.desde) };
    // Sin banda (OCR, temperatura) un día vacío es sólo eso: no se sabe si falta por llegar.
    if (!def.sinCelda && panel.ultima !== null && d > diaDe(panel.ultima)) return { e: "", valor: "todavía sin dato", detalle: "" };
    return { e: "", valor: def.sinCelda || "sin toma ese día", detalle: "" };
  }

  // ── Ejes ──────────────────────────────────────────────────────────────────────────────────────────────
  // Marcas del eje de fechas en días redondos (o primeros de mes), con lugar para `ancho` píxeles.
  function marcasX(t0, t1, ancho) {
    const max = Math.max(2, Math.floor(ancho / 74)), dias = (t1 - t0) / DIA, out = [];
    for (const paso of [1, 2, 5, 10]) if (dias / paso <= max) {
      for (let d = Math.ceil(t0 / DIA) * DIA; d <= t1; d += DIA)
        if (Math.round(d / DIA) % paso === 0) out.push({ t: d, texto: fecha(d, false) });
      return out;
    }
    const meses = [1, 2, 3, 6, 12, 24].find(k => dias / 30.4 / k <= max) || 60, i = new Date(t0);
    for (let a = i.getUTCFullYear(), n = 0; n < 400; n++) {
      const t = Date.UTC(a, n * meses, 1); if (t > t1) break;
      const f = new Date(t);
      if (t >= t0) out.push({ t, texto: meses >= 12 ? String(f.getUTCFullYear()) : MESES[f.getUTCMonth()] + " " + String(f.getUTCFullYear()).slice(2) });
    }
    return out;
  }
  function ejeLineal(min, max, n) {
    if (!(max > min)) { max = min + 1; }
    const e = (max - min) / n, p = Math.pow(10, Math.floor(Math.log10(e))), k = [1, 2, 5, 10].find(q => q * p >= e * (1 - 1e-9)) * p;
    const a = Math.floor(min / k + 1e-9) * k, b = Math.ceil(max / k - 1e-9) * k, marcas = [];
    for (let v = a; v <= b + k / 1e6; v += k) marcas.push(Number(v.toPrecision(10)));
    return { min: a, max: b, marcas };
  }
  function puntosEnVista(panel, t0, t1) { return panel.puntos.filter(p => p.t >= t0 && p.t <= t1); }
  // Lo que dice un panel sin puntos a la vista. Con calor lejano o débil en la cumbre en la banda, no puede decir «sin calor».
  function textoQuieto(def, panel, t0, t1) {
    if (panel.desde === null) return "sin datos";
    if (!def.banda) return "sin puntos en este período";
    const e = new Set(panel.dias.filter(x => x.d >= diaDe(t0) && x.d < t1).map(x => x.e));
    if (!e.size) return "sin datos en este período";
    return e.has("lejos") || e.has("cumbre") ? "sin potencia publicada en este período" : "sin calor detectado en este período";
  }
  // Eje vertical de un panel. Los paneles de VRP (nuestros y de MIROVA) comparten escala: `valoresMw` son los de todos.
  function ejeY(def, pts, valoresMw, log, tarjeta) {
    if (def.eje === "mw") return Object.assign(tarjeta.ejeY(valoresMw, log), { log });
    if (def.eje === "pct") return { min: 0, max: 100, marcas: [0, 50, 100] };
    if (def.eje === "temp") {
      const v = pts.flatMap(p => (p.v0 == null ? [p.v] : [p.v, p.v0]));
      return v.length ? ejeLineal(Math.min(...v), Math.max(...v), 3) : ejeLineal(-20, 20, 3);
    }
    return ejeLineal(0, Math.max(...pts.map(p => p.v), 0) * 1.08 || 1, 3);
  }

  // ── Qué paneles lleva un volcán y cuáles no existen ───────────────────────────────────────────────────
  function catalogo(v, areas) {
    const nuestro = v.hasMirova ? "VRP Chile" : "VRP Chile, preliminar (sin referencia de MIROVA)", out = [];
    for (const [id, fam] of [["v375", "VIIRS 375"], ["v750", "VIIRS 750"], ["modis", "MODIS"]])
      out.push({ id, datos: "vrp", fam, eje: "mw", unidad: "MW", titulo: "VRP " + SENSOR[fam].nombre, fuente: nuestro, sensores: [fam] });
    if (v.hasMirova) {
      out.push({ id: "mtabla", datos: "mirova", origen: "consolidado", eje: "mw", unidad: "MW", titulo: "VRP de MIROVA, su tabla", fuente: "MIROVA (latest.php)", sensores: Object.keys(SENSOR) });
      out.push({ id: "mocr", datos: "mirova", origen: "ocr", eje: "mw", unidad: "MW", titulo: "VRP de MIROVA, leído de sus imágenes", fuente: "MIROVA por lectura automática de imagen (OCR), menos segura que la tabla",
        sensores: Object.keys(SENSOR), sinCelda: "sin alerta leída", inicio: "la primera alerta leída es del", ultimo: "última alerta leída", nota: "Sólo guarda alertas: un día vacío no dice si MIROVA miró. Marca hueca: distancia desconocida, el calor puede no ser del volcán." });
    }
    out.push({ id: "temp", datos: "vrp", eje: "temp", unidad: "°C", lab: true, titulo: "Temperatura del píxel más caliente", fuente: "VRP Chile, brillo en infrarrojo medio de cada pasada con VRP",
      sensores: Object.keys(SENSOR), sinCelda: "sin temperatura guardada", ultimo: "última guardada", nota: "Punto: píxel más caliente; raya: hasta su fondo. No es la temperatura de la lava: el píxel mezcla el foco con el terreno. Sin detección no se guarda temperatura: un hueco no es frío." });
    for (const a of areas.filter(x => x.volcan === v.name))
      out.push({ id: "nhi:" + a.id, datos: "nhi", area: a.id, eje: "ha", unidad: "ha", lab: true, titulo: "NHI: " + a.nombre.replace(/^[^,]*, /, ""), fuente: "Sentinel-2 y Landsat, de día", sensores: ["S2", "L"],
        enlace: "experimental/nhi.html?area=" + a.id, nota: "Superficie con píxeles calientes en infrarrojo de onda corta." });
    if (v.name === "Villarrica")
      out.push({ id: "noche", datos: "noche", eje: "rad", unidad: "W/m²/sr/µm", lab: true, titulo: "Luz nocturna del cráter", fuente: "Landsat de noche, 2,2 µm", sensores: ["luz"], enlace: "experimental/noche.html" });
    out.push({ id: "nubes", datos: "vrp", eje: "pct", unidad: "%", titulo: "Nubes sobre el volcán", fuente: "modelo meteorológico (Open-Meteo), a la hora de las pasadas", sensores: [], sinCelda: "sin dato del modelo", nota: "Un modelo regional, no una observación del cráter." });
    const faltan = [];
    if (!v.hasMirova) faltan.push("VRP de MIROVA: MIROVA no publica este volcán.");
    if (!areas.some(a => a.volcan === v.name)) faltan.push("NHI (Sentinel-2 y Landsat): el laboratorio todavía no tiene un área en este volcán. No significa que no haya calor.");
    if (v.name !== "Villarrica") faltan.push("Luz nocturna de Landsat: sólo se lee en Villarrica.");
    faltan.push("Térmico de Landsat: no hay una serie publicada para ningún volcán.");
    return { paneles: out, faltan };
  }

  // Filas de la tabla y del CSV: una por fecha a la vista en que algún panel tenga celda o punto, la más nueva arriba.
  // `fallas`: {id del panel: motivo}. Una columna vacía sin explicación se leería como calma.
  function filasTabla(defs, datos, t0, t1, fallas) {
    const ds = new Set();
    for (const f of defs) { const p = datos[f.id]; if (!p) continue;
      for (const x of p.puntos) if (x.t >= t0 && x.t <= t1) ds.add(diaDe(x.t));
      for (const x of p.dias) if (x.d >= diaDe(t0) && x.d <= t1) ds.add(x.d); }
    return [...ds].sort((a, b) => b - a).map(d => [iso(d)].concat(defs.map(f => {
      if (!datos[f.id]) return (fallas || {})[f.id] ? "no se pudo leer" : "sin leer todavía";
      const l = lectura(f, datos[f.id], d); return l.valor + (l.detalle ? " (" + l.detalle + ")" : "");
    })));
  }

  const api = { DIA, SENSOR, ESTADOS, PRIORIDAD, diaDe, msUtc, fecha, num, panelVrp, conNubes, panelMirova, panelTemperatura, calorNoPublicado, avisoDe, esNube, panelNhi,
    panelNoche, panelNubes, lectura, marcasX, ejeLineal, ejeY, puntosEnVista, textoQuieto, catalogo, filasTabla, S2, LANDSAT, LUZ };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.SeriesVolcan = api;
})(typeof window !== "undefined" ? window : globalThis);
