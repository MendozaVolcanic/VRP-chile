// nubes.js (S222, aprobado por Nicolás el 2026-12-13). Símbolo de nubosidad en las tarjetas de index.html y mosaico.html:
// la del modelo meteorológico en la hora de la última pasada nocturna del volcán y la de ahora.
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
  let _mem = null, _pend = null, _fallaHasta = 0;
  function _reiniciar() { _mem = null; _pend = null; _fallaHasta = 0; }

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

  const NubesTablero = { UMBRAL_DESPEJADO, UMBRAL_CUBIERTO, ATRIBUCION, CLASES, clase, urlConsulta, parsear, nubeEn, horaDe,
                         cargar, linea, pintar, _reiniciar };
  if (typeof module !== "undefined" && module.exports) module.exports = NubesTablero;
  else raiz.NubesTablero = NubesTablero;
})(typeof window !== "undefined" ? window : this);
