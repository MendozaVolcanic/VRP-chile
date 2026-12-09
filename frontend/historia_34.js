// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: baja, cuando hace falta, la historia ya publicada de un volcán de los 32 y la junta con su
// sombra diaria para mostrarla.
//
// POR QUÉ (plan docs/superpowers/plans/2026-11-13-historia-34-volcanos-via.md, Tarea 8; S205). Los 32 preliminares se
// procesan con la vía «código MIROVA» una vez al día desde el 2026-11-03 (data/sombra_34/). Su historia con la misma vía
// desde el 2025-02-15 está aparte, en data/historia_34/<V>.json, y sirve para saber cómo es cada volcán en una noche
// normal (fondo, artefactos que se repiten, estaciones) antes de leer una anomalía nueva. Pesa unos 14 MB por volcán:
// bajar los 32 al abrir la página serían unos 450 MB, así que se baja SÓLO la del volcán abierto y SÓLO cuando lo que se
// mira empieza antes del primer record de su sombra (el período elegido o la ventana del gráfico, la que empiece antes).
// Como la sombra, vive en el repo y no en Pages (pages-deploy.yml la saca del sitio por el techo de 1 GB), así que se
// lee desde raw.githubusercontent.com.
// Contrato (Tarea 8): se une por la clave (datetime_utc, sensor); la historia termina antes del 2026-11-03 00:00 UTC y
// la sombra empieza después, así que no chocan; si chocaran, gana la sombra. Un volcán sin historia todavía (404) se ve
// como hoy. Mientras baja, la página dice «cargando historia…»; si falla, lo dice y vuelve a pedirla cuando la vista se
// redibuja (el operador cambia período, sensor o ventana, o llegan datos nuevos), no antes de un minuto.
// No pasa por CambioDetector.notarRecords: las marcas de cambio de detector son globales (todas las vistas) y los 32
// nunca corrieron otra cosa que la vía (renderDetail ya les apaga esas líneas).
// Guard: tests/test_tablero_historia_34_s205.py

(function (raiz) {
  "use strict";

  const HISTORIA_34_BASE = "https://raw.githubusercontent.com/MendozaVolcanic/VRP-chile/main/data/historia_34/";
  const REINTENTO_MS = 60000;
  const MAX_EN_MEMORIA = 3;   // cada historia son unos 5.400 records: se guardan las de los últimos 3 volcanes abiertos

  const clave = r => (r && r.datetime_utc) + "|" + (r && r.sensor);
  const msUtc = dt => Date.parse(String(dt).replace(" ", "T") + (/[zZ]|[+-]\d\d:?\d\d$/.test(String(dt)) ? "" : "Z"));

  // Historia más sombra, por (datetime_utc, sensor), en orden de fecha; en un choque gana la sombra (es la más nueva).
  function unir(historia, sombra) {
    const s = sombra || [];
    if (!historia || !historia.length) return s;
    const enSombra = new Set(s.map(clave));
    const out = historia.filter(r => r && !enSombra.has(clave(r))).concat(s);
    return out.sort((a, b) => (a.datetime_utc < b.datetime_utc ? -1 : a.datetime_utc > b.datetime_utc ? 1 : 0));
  }

  // Primer record de la sombra (ms UTC); Infinity sin records.
  function primerRecordMs(records) {
    let t0 = Infinity;
    for (const r of records || []) { const t = r ? msUtc(r.datetime_utc) : NaN; if (t < t0) t0 = t; }
    return t0;
  }

  // ¿Hace falta la historia? Sí si lo que se mira empieza antes del primer record de la sombra (también «todo»,
  // que empieza en -Infinity). Sin sombra leída todavía no se sabe dónde empieza: no se pide.
  function necesita(desdeMs, primerSombraMs) {
    return Number.isFinite(primerSombraMs) && desdeMs < primerSombraMs;
  }

  const _estado = new Map();       // volcán -> { estado: cargando | lista | sin_historia | fallo, records, reintentarMs }
  const _primerSombra = new Map(); // volcán -> ms del primer record de su sombra

  function textoEstado(nombre) {
    const h = _estado.get(nombre);
    if (!h) return null;
    if (h.estado === "cargando") return "cargando historia…";
    // S215 (auditoría de Codex, ronda 7, R7FT-102). POR QUÉ este texto: ningún reloj vuelve a pedir la historia; se
    // pide de nuevo sólo cuando renderDetail o el selector de ventana llaman a pedir(), y no antes de REINTENTO_MS. El
    // texto anterior, «(se reintenta en un minuto)», prometía un reintento que no ocurría si el operador no tocaba
    // nada. Se eligió decir la verdad y no agregar un reloj: un reintento automático volvería a pedir unos 14 MB cada minuto
    // mientras la red siga fallando, también de un volcán que el operador ya dejó.
    if (h.estado === "fallo") return "no se pudo bajar la historia de antes del " + fechaCorta(_primerSombra.get(nombre)) +
                                     "; se muestra sólo la sombra diaria. Para reintentar, cambia el período, el " +
                                     "sensor o la ventana del gráfico (pasado un minuto)";
    return null;
  }
  // El aviso vive en la cabecera del volcán (renderDetail crea el nodo vacío): se pinta al empezar a bajar, también cuando
  // lo pide un cambio de ventana del gráfico, que no redibuja la página.
  function pintarEstado(nombre) {
    if (typeof document === "undefined" || !document.querySelectorAll) return;
    for (const n of document.querySelectorAll(".historia-34-estado")) {
      if (n.getAttribute && n.getAttribute("data-volcan") !== nombre) continue;
      n.textContent = textoEstado(nombre) || "";
    }
  }
  function fechaCorta(ms) { return Number.isFinite(ms) ? new Date(ms).toISOString().slice(0, 10) : "comienzo de la sombra"; }

  // Lo llama loadVolcano con cada lectura de la sombra: anota dónde empieza y, si la historia ya está, la une.
  function unirEnDatos(nombre, sombraLeida, datos) {
    if (Array.isArray(sombraLeida)) _primerSombra.set(nombre, primerRecordMs(sombraLeida));
    const h = _estado.get(nombre);
    if (datos && h && h.estado === "lista") datos.records = unir(h.records, datos.records);
  }

  function olvidarViejas(actual) {
    const listas = [..._estado.entries()].filter(([n, h]) => h.estado === "lista" && n !== actual);
    while (listas.length >= MAX_EN_MEMORIA) { const [n] = listas.shift(); _estado.delete(n); }
  }

  // Pide la historia de `v` si hace falta. o = { desdeMs, preparar(records), alListo() }: `preparar` deja los records
  // como loadVolcano deja los de la sombra (clase derivada, marca diurna); `alListo` redibuja (también tras una falla).
  function pedir(v, o) {
    if (!v || v.fuente !== "sombra_34" || !o) return;
    if (!necesita(o.desdeMs, _primerSombra.get(v.name))) return;
    const h = _estado.get(v.name);
    if (h && (h.estado !== "fallo" || Date.now() < h.reintentarMs)) return;   // ya está, ya se sabe que no hay, o bajando
    if (typeof fetch !== "function") return;
    const nuevo = { estado: "cargando" };
    _estado.set(v.name, nuevo);
    pintarEstado(v.name);
    const fallo = () => { nuevo.estado = "fallo"; nuevo.reintentarMs = Date.now() + REINTENTO_MS; };
    fetch(HISTORIA_34_BASE + v.name + ".json")
      .then(async r => {
        if (r.status === 404) { nuevo.estado = "sin_historia"; return; }   // tanda pendiente: se ve como hoy
        if (!r.ok) { fallo(); return; }
        const datos = await r.json();
        if (!datos || !Array.isArray(datos.records)) { fallo(); return; }
        if (typeof o.preparar === "function") o.preparar(datos.records);
        olvidarViejas(v.name);
        nuevo.records = datos.records;
        nuevo.estado = "lista";
      })
      .catch(fallo)
      .then(() => { pintarEstado(v.name); if (typeof o.alListo === "function") o.alListo(nuevo.estado); });
  }

  const api = { HISTORIA_34_BASE, unir, primerRecordMs, necesita };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.Historia34 = Object.assign(api, { pedir, unirEnDatos, textoEstado, estado: n => (_estado.get(n) || {}).estado || null });
})(typeof window !== "undefined" ? window : this);
