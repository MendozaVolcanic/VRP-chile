// nubes.js (S222, aprobado por Nicolás el 2026-12-13). Símbolo de nubosidad en las tarjetas de index.html y mosaico.html:
// la del modelo meteorológico en la hora de la última pasada nocturna del volcán y la de ahora. Las tarjetas dejaron de
// mostrarla en S225 (#1356). Desde S236 la leen otra vez, sólo para no decir «Sin anomalía» si la nube tapó todas las
// pasadas de 48 h (rotulo). Desde S227 (aprobado por Nicolás el 2026-12-15) va en el gráfico del volcán: una franja bajo
// las fechas, una celda por noche, con la nubosidad a la hora de las pasadas nocturnas de esa noche (promedio). La serie
// del año sale del archivo de pronósticos de Open-Meteo (historical-forecast), el mismo tipo de modelo.
//
// POR QUÉ. El infrarrojo medio y el térmico no atraviesan las nubes: con el cielo cubierto el satélite ve la cima de la
// nube, no el cráter, y la pasada sale «sin anomalía» aunque haya calor debajo. MIROVA no usa máscara de nubes y la vía
// tampoco (una pasada vacía no guarda ninguna señal de nube), así que el observador de turno no tenía cómo distinguir
// «se miró y no había calor» de «no se pudo mirar». Este símbolo da esa pista. No la resuelve: es un modelo regional,
// no una observación del píxel (abajo).
//
// FUENTE. Open-Meteo (https://open-meteo.com/, datos CC BY 4.0, sin clave), endpoint de pronóstico con horas pasadas
// (past_days): una sola consulta para todas las coordenadas desde el navegador, con caché en memoria y en localStorage.
// La nubosidad es «cloud_cover» (fracción total del cielo, %) del modelo que Open-Meteo elige para la zona («best
// match»), en la celda del modelo que contiene al volcán (la respuesta trae sus coordenadas y el globo las dice). Las
// horas pasadas también son salida del modelo, no observación. LIMITACIÓN: como el ERA5 de
// experiments/_s221_series/series.py (reanálisis a 0,25°), el modelo no ve la nube sobre el píxel del cráter, sólo el
// cielo de la región; una nube chica o una capa baja bajo la cumbre pueden no coincidir con lo que vio el satélite.
//
// UMBRALES. Despejado bajo 20 %, parcial de 20 a 79 %, cubierto desde 80 %. Son los tramos medidos con ERA5 en
// experiments/_s221_series (series.py, prueba_nube_salida.txt): en los 11 con MIROVA, la fracción de pasadas VIIRS
// 375 con calor bajo 0 a 20 % de nubosidad contra 80 a 100 % fue, por ejemplo, 72 contra 24 % en Cordón Caulle y 60
// contra 24 % en Tupungatito; 80 % es el umbral NUBE_PCT de esa serie, el tramo con menos detecciones. Son de ERA5 y
// aquí se aplican a otro modelo: sirven de guía, no de corte validado. POR QUÉ ○ y no ☀ para despejado: en las tres
// vistas ☀ ya significa «pasada de día» (diurno.js); el círculo vacío es el de cielo despejado (0 octas) del modelo de
// estación sinóptico.
//
// QUÉ NO HACE. Sólo display: no cambia ninguna detección, ningún valor publicado ni el nivel, y ningún umbral lo lee.
// Si la API no responde, el símbolo no aparece y el resto de la tarjeta sigue igual. Prueba:
// tests/test_tarjetas_dia_agua_nubes_s222.py
(function (raiz) {
  "use strict";

  const UMBRAL_DESPEJADO = 20;   // bajo esto, despejado
  const UMBRAL_CUBIERTO = 80;    // desde esto, cubierto
  const URL_BASE = "https://api.open-meteo.com/v1/forecast";
  const PAST_DAYS = 3;           // la última pasada nocturna de un preliminar puede tener unas 37 h (sombra diaria)
  const VIGENCIA_MS = 30 * 60000;    // el modelo cambia por hora: dos consultas por hora y navegador como máximo
  const ESPERA_FALLA_MS = 10 * 60000;   // tras una falla no se reintenta en cada redibujo de las tarjetas
  const CLAVE = "vrp_nubes_v1";
  const H = 3600000;
  const ATRIBUCION = "Open-Meteo, open-meteo.com, datos CC BY 4.0";

  const CLASES = {
    despejado: { clave: "despejado", simbolo: "○", texto: "despejado" },
    parcial: { clave: "parcial", simbolo: "⛅", texto: "parcial" },
    cubierto: { clave: "cubierto", simbolo: "☁", texto: "cubierto" },
  };
  function clase(p) {
    if (typeof p !== "number" || !Number.isFinite(p)) return null;
    return p < UMBRAL_DESPEJADO ? CLASES.despejado : p < UMBRAL_CUBIERTO ? CLASES.parcial : CLASES.cubierto;
  }

  // Una consulta para todas las coordenadas (latitude y longitude separadas por comas; Open-Meteo devuelve una lista).
  function urlConsulta(puntos) {
    const lat = puntos.map(p => Number(p.lat).toFixed(3)).join(",");
    const lon = puntos.map(p => Number(p.lon).toFixed(3)).join(",");
    return URL_BASE + "?latitude=" + lat + "&longitude=" + lon + "&hourly=cloud_cover&past_days=" + PAST_DAYS +
      "&forecast_days=1&timezone=GMT";
  }

  function msDeHora(s) {   // "AAAA-MM-DDTHH:MM" en GMT
    const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/.exec(String(s || ""));
    return m ? Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]) : NaN;
  }

  // Respuesta de la API -> Map nombre -> {lat, lon, t0, cc}. Con una sola coordenada la API devuelve un objeto y no una
  // lista. null si no se puede leer o si no trae una serie por coordenada (no se adivina cuál es cuál).
  function parsear(json, nombres) {
    if (!json || !nombres || !nombres.length) return null;
    const lista = Array.isArray(json) ? json : [json];
    if (lista.length !== nombres.length) return null;
    // S245 (Codex, ronda 19, B-05). POR QUÉ: cada respuesta trae el número del punto pedido (location_id; el primero va sin él). Si
    // llegaran en otro orden, un volcán tomaría la nube de otro. Sin número en ninguna vale el orden; repetido, no se adivina.
    const conId = lista.some(x => x && Number.isInteger(x.location_id));
    if (conId) {
      const orden = [];
      for (const x of lista) orden[x && Number.isInteger(x.location_id) ? x.location_id : 0] = x;
      for (let i = 0; i < nombres.length; i++) if (!orden[i]) return null;
      lista.splice(0, lista.length, ...orden.slice(0, nombres.length));
    }
    const out = new Map();
    for (let i = 0; i < lista.length; i++) {
      const x = lista[i], h = x && x.hourly;
      if (!h || !Array.isArray(h.time) || !Array.isArray(h.cloud_cover) || !h.time.length) return null;
      const t0 = msDeHora(h.time[0]);
      if (!Number.isFinite(t0)) return null;
      out.set(nombres[i], { lat: x.latitude, lon: x.longitude, t0, cc: h.cloud_cover.slice() });
    }
    return out;
  }

  // Índice de la hora más cercana; la media hora redondea hacia arriba, como nube_de de experiments/_s221_series/series.py.
  function indice(serie, tMs) {
    if (!serie || !Number.isFinite(tMs)) return -1;
    const i = Math.floor((tMs - serie.t0 + H / 2) / H);
    return i >= 0 && i < serie.cc.length ? i : -1;
  }
  function nubeEn(serie, tMs) {
    const i = indice(serie, tMs);
    const v = i < 0 ? null : serie.cc[i];
    return typeof v === "number" && Number.isFinite(v) ? v : null;
  }
  function horaDe(serie, tMs) {
    const i = indice(serie, tMs);
    return i < 0 ? null : new Date(serie.t0 + i * H).toISOString().slice(0, 13).replace("T", " ") + ":00";
  }

  // ── caché y consulta ─────────────────────────────────────────────────────────────────────────────────────────────
  let _mem = null, _pend = null, _fallaHasta = 0;   // _fallaHasta > 0: ya se preguntó y falló
  function _reiniciar() { _mem = null; _pend = null; _fallaHasta = 0; for (const k of Object.keys(_anio)) delete _anio[k]; }

  function aMapa(guardado) {
    const m = new Map();
    for (const k of Object.keys(guardado || {})) m.set(k, guardado[k]);
    return m;
  }
  function leerAlmacen(almacen, url, ahora) {
    try {
      const o = JSON.parse(almacen.getItem(CLAVE) || "null");
      if (o && o.url === url && ahora - o.t < VIGENCIA_MS && o.series) return { t: o.t, series: aMapa(o.series) };
    } catch (e) { /* ilegible o bloqueado: se consulta */ }
    return null;
  }
  function guardarAlmacen(almacen, url, t, series) {
    try { almacen.setItem(CLAVE, JSON.stringify({ url, t, series: Object.fromEntries(series) })); } catch (e) { /* lleno o bloqueado */ }
  }

  // Promise<Map|null>. Nunca rechaza: sin red, con error HTTP o con una respuesta ilegible devuelve null (sin símbolo).
  // o = {fetch, almacen, ahora} para las pruebas; en el navegador, los de la página.
  function cargar(puntos, o) {
    o = o || {};
    const ahora = Number.isFinite(o.ahora) ? o.ahora : Date.now();
    const pts = (puntos || []).filter(p => p && Number.isFinite(p.lat) && Number.isFinite(p.lon));
    if (!pts.length) return Promise.resolve(null);
    const url = urlConsulta(pts);
    if (_mem && _mem.url === url && ahora - _mem.t < VIGENCIA_MS) return Promise.resolve(_mem.series);
    if (_pend && _pend.url === url) return _pend.p;
    if (ahora < _fallaHasta) return Promise.resolve(null);
    const almacen = o.almacen || (function () { try { return raiz.localStorage; } catch (e) { return null; } })();
    const guardado = almacen ? leerAlmacen(almacen, url, ahora) : null;
    if (guardado) { _mem = { url, t: guardado.t, series: guardado.series }; return Promise.resolve(guardado.series); }
    const f = o.fetch || (typeof fetch !== "undefined" ? fetch : null);
    if (!f) return Promise.resolve(null);
    const nombres = pts.map(p => p.nombre);
    const ctl = typeof AbortController !== "undefined" ? new AbortController() : null;
    const reloj = ctl ? setTimeout(() => ctl.abort(), 15000) : null;
    const p = Promise.resolve().then(() => f(url, ctl ? { signal: ctl.signal } : undefined))
      .then(r => (r && r.ok ? r.json() : null))
      .then(j => parsear(j, nombres))
      .catch(() => null)
      .then(series => {
        if (reloj) clearTimeout(reloj);
        _pend = null;
        if (!series) {
          _fallaHasta = ahora + ESPERA_FALLA_MS;
          if (typeof console !== "undefined" && !o.fetch) console.warn("VRP Chile: Open-Meteo no respondió; las tarjetas van sin el símbolo de nubosidad");
          return null;
        }
        _mem = { url, t: ahora, series };
        if (almacen) guardarAlmacen(almacen, url, ahora, series);
        // S245: si la página ya dijo «nube sin dato» y la respuesta llega por la consulta de otra parte, se corrige ahora.
        if (_avisada === "falla" && _alVolver) { _avisada = series; Promise.resolve().then(_alVolver); }
        return series;
      });
    _pend = { url, p };
    return p;
  }

  // ── texto ────────────────────────────────────────────────────────────────────────────────────────────────────────
  function pct(v) { return Math.round(v) + " %"; }
  function fmtCoord(x) { return typeof x === "number" ? x.toFixed(2) : "sin dato"; }

  // {texto, title} o null. nocheUtc: "AAAA-MM-DD HH:MM" de la última pasada nocturna (null si no hay); fmtHora la pone
  // en la hora de la vista (Chile). Sin la hora de esa pasada en la serie (más vieja que past_days), sólo «ahora».
  // breve (tarjetas compactas de los preliminares): el texto lleva una sola cifra, la de la noche si la hay; el globo, las dos.
  function linea(serie, nocheUtc, ahoraMs, fmtHora, breve) {
    if (!serie) return null;
    const tN = nocheUtc ? Date.parse(String(nocheUtc).slice(0, 16).replace(" ", "T") + "Z") : NaN;
    const vN = nubeEn(serie, tN), vA = nubeEn(serie, ahoraMs);
    if (vN === null && vA === null) return null;
    const cN = clase(vN), cA = clase(vA), partes = [], globo = [];
    if (cN) {
      partes.push("noche " + cN.simbolo + " " + pct(vN));
      globo.push("«noche»: la última pasada nocturna, " + String(nocheUtc).slice(0, 16) + " UTC" + (fmtHora ? ", " + fmtHora(nocheUtc) : "") +
        "; nubosidad del modelo a las " + horaDe(serie, tN) + " UTC, la hora más cercana: " + pct(vN) + " (" + cN.texto + ").");
    }
    if (cA) {
      if (!(breve && cN)) partes.push("ahora " + cA.simbolo + " " + pct(vA));
      globo.push("Ahora, " + horaDe(serie, ahoraMs) + " UTC: " + pct(vA) + " (" + cA.texto + ").");
    }
    return {
      texto: "nubes: " + partes.join(" · "),
      title: globo.join(" ") + " El infrarrojo no atraviesa las nubes: con el cielo cubierto «sin anomalía» no dice que " +
        "no haya calor. Es la nubosidad total de un modelo meteorológico regional (" + ATRIBUCION + ") en la celda del " +
        "modelo que contiene al volcán (" + fmtCoord(serie.lat) + ", " + fmtCoord(serie.lon) + "), no una observación del píxel: " +
        "una nube sobre el cráter puede no estar en el modelo, y al revés. " + CLASES.despejado.simbolo + " bajo " +
        UMBRAL_DESPEJADO + " %, " + CLASES.parcial.simbolo + " de " + UMBRAL_DESPEJADO + " a " + (UMBRAL_CUBIERTO - 1) +
        " %, " + CLASES.cubierto.simbolo + " desde " + UMBRAL_CUBIERTO + " %. No cambia ninguna detección, valor ni nivel.",
    };
  }

  // Navegador: llena `host` cuando llega la nubosidad (de la caché, en el acto). Vacío, no se ve (CSS :empty).
  // puntos: los volcanes de la página ({name, lat, lon}), la misma lista en index y mosaico para compartir la caché.
  function pintar(host, nombre, nocheUtc, volcanes, fmtHora, breve) {
    if (!host) return;
    const pts = (volcanes || []).map(v => ({ nombre: v.name, lat: v.lat, lon: v.lon }));
    cargar(pts).then(series => {
      const l = series ? linea(series.get(nombre), nocheUtc, Date.now(), fmtHora, breve) : null;
      if (!l || !host.isConnected) return;
      host.textContent = l.texto;
      host.title = l.title;
    });
  }

  // ── S236: «Sin anomalía» bajo nube (aprobado por Nicolás el 2026-12-24; reabre en parte lo de S225) ───────────────
  // POR QUÉ. Con la nube encima el satélite ve su cima y no el cráter. Si eso pasó en todas las pasadas de 48 h, decir
  // «Sin anomalía» se lee como volcán tranquilo y nadie lo pudo ver. Se exige que TODAS estén tapadas y con dato del
  // modelo: con una sola más despejada hubo oportunidad de ver calor y vale el rótulo de siempre. Sólo cambia el texto; el
  // nivel, el color y la detección no.
  const TEXTO_CUBIERTO = "Nublado, sin detección"   /* S239: que es un modelo y no una observación va en el globo (tituloCubierto) */;
  // pasadas: fechas UTC («AAAA-MM-DD HH:MM») de las pasadas nocturnas que midieron el cráter. {n, min} o null.
  function cubiertoEn48(nombre, pasadas, ahoraMs) {
    const serie = _mem && _mem.series.get(nombre);
    if (!serie) return null;
    const ts = (pasadas || []).map(f => Date.parse(String(f).slice(0, 16).replace(" ", "T") + "Z")).filter(t => t <= ahoraMs && ahoraMs - t <= 48 * H);
    const ns = ts.map(t => nubeEn(serie, t));
    if (!ns.length || ns.some(n => n === null || n < UMBRAL_CUBIERTO)) return null;
    return { n: ns.length, min: Math.min(...ns) };
  }
  // S237 (anoche.js): hay nubosidad del modelo para todas esas pasadas. Sin ella, «Sin anomalía» no sabe si hubo nube.
  function hayDato(nombre, pasadas) {
    const serie = _mem && _mem.series.get(nombre);
    return (pasadas || []).every(f => nubeEn(serie, Date.parse(String(f).slice(0, 16).replace(" ", "T") + "Z")) !== null);
  }
  // S245 (Codex, ronda 19, B-04). POR QUÉ: sin dato de nube no se sabe si el satélite pudo ver el cráter, y la tarjeta se
  // veía igual que con el cielo despejado. Se dice sólo si ninguna otra pasada de 48 h tuvo menos nube que el umbral: con
  // una así ya hubo oportunidad de ver calor. Mientras la primera respuesta no llega, nada. {n, de} o null.
  const TEXTO_SIN_DATO = "Sin anomalía, nube sin dato";
  function faltaEn48(nombre, pasadas, ahoraMs) {
    if (!_mem && !_fallaHasta) return null;
    const serie = _mem && _mem.series.get(nombre);
    const ns = (pasadas || []).map(f => Date.parse(String(f).slice(0, 16).replace(" ", "T") + "Z"))
      .filter(t => t <= ahoraMs && ahoraMs - t <= 48 * H).map(t => nubeEn(serie, t));
    const n = ns.filter(x => x === null).length;
    return !n || ns.some(x => x !== null && x < UMBRAL_CUBIERTO) ? null : { n, de: ns.length };
  }
  function rotulo(base, nombre, pasadas, ahoraMs) {
    if (base !== "Sin anomalía") return base;
    return cubiertoEn48(nombre, pasadas, ahoraMs) ? TEXTO_CUBIERTO : faltaEn48(nombre, pasadas, ahoraMs) ? TEXTO_SIN_DATO : base;
  }
  // S245 (B-03): el globo del mapa no tiene texto al pasar el puntero; la reserva va a la vista, bajo el rótulo.
  function htmlReserva(texto) { return texto === TEXTO_CUBIERTO ? "<br><small>Nube según un modelo, no una observación</small>" : ""; }
  function tituloCubierto(nombre, pasadas, ahoraMs) {
    const c = cubiertoEn48(nombre, pasadas, ahoraMs), f = c ? null : faltaEn48(nombre, pasadas, ahoraMs);
    if (f) return "Falta el dato de nube " + (f.de === 1 ? "de la única pasada nocturna" : f.n === f.de ? "de las " + f.de + " pasadas nocturnas" : "de " + f.n + " de las " + f.de + " pasadas nocturnas") +
      " de las últimas 48 h: no se sabe si el satélite pudo ver el cráter. La nube la da un modelo meteorológico (" + ATRIBUCION + ").";
    return !c ? "" : (c.n === 1 ? "La única pasada nocturna" : "Las " + c.n + " pasadas nocturnas") + " de las últimas 48 h " +
      (c.n === 1 ? "tuvo" : "tuvieron") + " " + pct(c.min) + (c.min < 99.5 ? " o más" : "") + " de nube a esa hora, según un modelo meteorológico regional (" + ATRIBUCION +
      "; cubierto desde " + UMBRAL_CUBIERTO + " %). El infrarrojo no atraviesa las nubes: que no haya detección no dice que el volcán esté " +
      "tranquilo. Es un modelo, no una observación del cráter: puede haber estado despejado.";
  }
  // Pide la nubosidad de los volcanes de la página y llama a `redibujar` una vez por respuesta nueva. Si no llega, nada cambia.
  let _avisada = null, _alVolver = null;
  function alLlegar(volcanes, redibujar, o) {
    _alVolver = redibujar;
    return cargar((volcanes || []).map(v => ({ nombre: v.name, lat: v.lat, lon: v.lon })), o).then(series => {
      const v = series || (_mem ? null : "falla");   // S245: sin ninguna respuesta también se redibuja, una vez, para decirlo
      if (!v || v === _avisada) return;
      _avisada = v;
      redibujar();
    });
  }

  // ── S227: franja del gráfico del volcán ──────────────────────────────────────────────────────────────────────────
  const URL_ANIO = "https://historical-forecast-api.open-meteo.com/v1/forecast";
  const DIAS_ANIO = 366, DIA = 24 * H;
  const ALTO_FRANJA = 16;   // px bajo el eje: 8 de franja y el aire
  const COLOR = { despejado: "#2f78b7", parcial: "#8496a8", cubierto: "#e6ebf1" };
  // Las pasadas nocturnas de Chile van de 01 a 10 UTC: la celda se corre para que la noche quede al medio (cerca de 05 UTC).
  const CORRIMIENTO = 7 * H;
  const _anio = {};

  function urlAnio(v, ahora) {
    const f = ms => new Date(ms).toISOString().slice(0, 10);
    return URL_ANIO + "?latitude=" + Number(v.lat).toFixed(3) + "&longitude=" + Number(v.lon).toFixed(3) +
      "&hourly=cloud_cover&start_date=" + f(ahora - DIAS_ANIO * DIA) + "&end_date=" + f(ahora) + "&timezone=GMT";
  }
  // Promise<serie|null>; nunca rechaza. Una consulta por volcán y media hora; tras una falla espera antes de reintentar.
  function cargarAnio(v, o) {
    o = o || {};
    const ahora = Number.isFinite(o.ahora) ? o.ahora : Date.now();
    if (!v || !Number.isFinite(v.lat) || !Number.isFinite(v.lon)) return Promise.resolve(null);
    const g = _anio[v.name];
    if (g && ahora < g.hasta) return g.p;
    const f = o.fetch || (typeof fetch !== "undefined" ? fetch : null);
    if (!f) return Promise.resolve(null);
    const e = _anio[v.name] = { hasta: ahora + VIGENCIA_MS };
    const ctl = typeof AbortController !== "undefined" ? new AbortController() : null;
    const reloj = ctl ? setTimeout(() => ctl.abort(), 20000) : null;
    e.p = Promise.resolve().then(() => f(urlAnio(v, ahora), ctl ? { signal: ctl.signal } : undefined))
      .then(r => (r && r.ok ? r.json() : null))
      .then(j => { const m = parsear(j, [v.name]); return m ? m.get(v.name) : null; })
      .catch(() => null)
      .then(s => { if (reloj) clearTimeout(reloj); if (!s) e.hasta = ahora + ESPERA_FALLA_MS; return s; });
    return e.p;
  }
  // Una celda por fecha UTC con pasadas nocturnas: [{ t0, t1, pct, clase }]. Las de día (p.dia) no cuentan: lo publicado
  // es de la noche. Una fecha sin pasadas nocturnas o sin dato del modelo no lleva celda (no se adivina).
  function noches(serie, pasadas) {
    const m = new Map();
    for (const p of pasadas || []) {
      if (!p || p.dia) continue;
      const n = nubeEn(serie, p.t);
      if (n === null) continue;
      const d = Math.floor(p.t / DIA) * DIA;
      if (!m.has(d)) m.set(d, []);
      m.get(d).push(n);
    }
    return [...m.keys()].sort((a, b) => a - b).map(d => {
      const l = m.get(d), x = l.reduce((a, b) => a + b, 0) / l.length;
      return { t0: d - CORRIMIENTO, t1: d - CORRIMIENTO + DIA, pct: x, clase: clase(x).clave };
    });
  }
  const franjaPlugin = {
    id: "franjaNubes",
    afterDraw(chart, args, o) {
      const a = chart.chartArea, x = chart.scales && chart.scales.x;
      if (!a || !x || !o || !o.noches || !o.noches.length) return;
      const ctx = chart.ctx, y = chart.height - 10;
      ctx.save();
      for (const n of o.noches) {
        if (n.t1 <= x.min || n.t0 >= x.max) continue;
        const x0 = Math.max(a.left, x.getPixelForValue(n.t0)), x1 = Math.min(a.right, x.getPixelForValue(n.t1));
        ctx.fillStyle = COLOR[n.clase];
        ctx.fillRect(x0, y, Math.max(0.8, x1 - x0 - (x1 - x0 > 5 ? 1 : 0)), 8);
      }
      ctx.fillStyle = "#93a6ba"; ctx.font = "10px system-ui, sans-serif"; ctx.textAlign = "right"; ctx.textBaseline = "middle";
      ctx.fillText("nubes", a.left - 4, y + 4);
      ctx.restore();
    },
  };
  function lineaGlobo(serie, tMs) {
    const n = nubeEn(serie, tMs);
    return n === null ? [] : ["  nubes " + pct(n) + " (" + clase(n).texto + ", modelo)"];
  }
  function leyendaFranja(doc, serie) {
    const d = doc.createElement("div"); d.className = "evol-nubes";
    const t = doc.createElement("span"); t.textContent = "Nubes a la hora de las pasadas de cada noche, según un modelo:"; d.appendChild(t);
    for (const [k, txt] of [["despejado", "despejado (menos de " + UMBRAL_DESPEJADO + " %)"], ["parcial", "parcial"], ["cubierto", "cubierto (" + UMBRAL_CUBIERTO + " % o más)"]]) {
      const s = doc.createElement("span"), i = doc.createElement("i");
      i.style.background = COLOR[k]; s.appendChild(i); s.appendChild(doc.createTextNode(txt)); d.appendChild(s);
    }
    d.title = "El infrarrojo no atraviesa las nubes: una noche cubierta sin anomalía no dice que no haya calor. Es la nubosidad " +
      "total de un modelo meteorológico regional (" + ATRIBUCION + ") en la celda que contiene al volcán (" + fmtCoord(serie.lat) + ", " +
      fmtCoord(serie.lon) + "), no una observación del cráter: puede no coincidir con lo que vio el satélite. Sin celda: sin pasadas " +
      "nocturnas esa noche. No cambia ninguna detección ni valor.";
    return d;
  }

  const NubesTablero = { TEXTO_CUBIERTO, TEXTO_SIN_DATO, cubiertoEn48, faltaEn48, hayDato, rotulo, htmlReserva, tituloCubierto, alLlegar, urlAnio, cargarAnio, noches, franjaPlugin, lineaGlobo, leyendaFranja, ALTO_FRANJA, COLOR, UMBRAL_DESPEJADO, UMBRAL_CUBIERTO, ATRIBUCION, CLASES, clase, urlConsulta, parsear, nubeEn, horaDe,
                         cargar, linea, pintar, _reiniciar };
  if (typeof module !== "undefined" && module.exports) module.exports = NubesTablero;
  else raiz.NubesTablero = NubesTablero;
})(typeof window !== "undefined" ? window : this);
