// aviso_nuevo.js (S222, aprobado por Nicolás el 2026-12-13). Aviso de dato nuevo del mosaico: recuadro rojo que
// parpadea en la tarjeta del volcán y, si se activa, un sonido. Sólo display: no cambia ninguna detección ni ningún valor.
//
// POR QUÉ. El mosaico se deja abierto en una pantalla y se refresca solo cada 15 min; sin aviso, una pasada con calor
// que llega a las 4 de la mañana se ve sólo si alguien compara el gráfico con el de antes. El patrón viene del «aviso de
// datos nuevos» de Mirova-v1 (su index.html); las diferencias y su porqué están en el cuerpo del PR #1329 y en
// tests/test_mosaico_alertas_s222.py.
//
// QUÉ ES NUEVO. Una pasada con anomalía (la que el mosaico dibuja como punto: nocturna con potencia publicada, o de
// día con su sol) que este navegador no había visto. La clave de una pasada es «sensor|datetime_utc». Se guarda en
// localStorage el CONJUNTO de pasadas vistas por volcán, no la fecha máxima como Mirova-v1: la pasada de un sensor que
// llega horas después que la de otro (más vieja pero no vista) también es nueva. Reglas:
//   * Primera vez que el navegador ve un volcán (nada guardado): línea base, todo queda como visto y nada se enciende.
//   * Sólo cuentan pasadas de las últimas 48 h (VENTANA_MS), la ventana de la tarjeta: una pasada más vieja que aparece
//     por un reproceso no es una llegada.
//   * Lo visto se olvida a los 7 días (RETENCION_MS, mayor que la ventana, para que nada vuelva a parecer nuevo).
//   * Una lectura que falla (archivo sin leer, cero pasadas) no borra lo visto.
//   * El recuadro queda guardado (pendiente) hasta el acuse o DURACION_MS: recargar la página no lo apaga ni suena.
//   * Un record ya visto sin anomalía que después pasa a tenerla (por ejemplo, el reemplazo del dato rápido NRT por el
//     Standard de la misma pasada, con la misma clave) cuenta como nuevo si es de las últimas 48 h, y puede sonar: es una
//     anomalía que la tarjeta no mostraba. El reemplazo de una pasada que ya tenía anomalía no repite (misma clave).
//   * Sin localStorage útil (bloqueado o con la cuota llena), la memoria de la página es el respaldo: guardar() devuelve
//     false y cargar() usa el último estado en memoria en vez de releer un almacén vacío o viejo (verificador de #1329:
//     antes no avisaba nunca con el almacén bloqueado y, con la cuota llena, la misma pasada sonaba en cada refresco).
//   * Varias pestañas comparten lo guardado: la pasada que una ya guardó como vista no es nueva para la otra (sólo
//     suenan las dos si las dos ven la llegada antes de que cualquiera guarde), y el acuse de una llega a la otra por el
//     evento «storage» del navegador (mosaico.html lo escucha).
//
//   * Cada página puede guardar lo visto con su propia clave (argumento `clave` de leer, guardar y cargar; sin él, la del
//     mosaico). index.html usa CLAVE_VISTOS_INDEX: sondea cada 5 min y el mosaico cada 15, así que con la clave compartida
//     index guardaría casi siempre primero la pasada como vista y el mosaico de la pantalla de pared no la vería llegar ni
//     sonaría (S222, aprobado por Nicolás el 2026-12-13). El costo es dar por vista la pasada en cada pantalla.
//
// UN SOLO LUGAR para la lógica (A102); mosaico.html e index.html la usan. Pruebas: tests/test_mosaico_alertas_s222.py y
// tests/test_index_tarjetas_s222.py
(function (raiz) {
  "use strict";

  const H = 3600000;
  const CLAVE_VISTOS = "vrp_mosaico_vistos_v1";
  const CLAVE_VISTOS_INDEX = "vrp_index_vistos_v1";   // S222: lo visto en las tarjetas de index.html (ver arriba)
  const CLAVE_SONIDO = "vrp_mosaico_sonido";
  const VENTANA_MS = 48 * H;
  const RETENCION_MS = 7 * 24 * H;
  // POR QUÉ 12 h. Las pasadas nocturnas caen entre 00 y 09 UTC y llegan con unas 3 h de latencia de LANCE, así que la
  // llegada de una noche termina hacia las 12 UTC. Doce horas desde la última llegada apagan el recuadro hacia las 00 UTC,
  // antes de que empiece a llegar la noche siguiente: un volcán que detecta casi cada noche (Láscar, Nevados de Chillán)
  // no queda encendido para siempre, que es lo que pasaría con las 24 h de Mirova-v1, y una pasada que llegó de
  // madrugada sigue marcada toda la mañana aunque nadie haya mirado la pantalla.
  const DURACION_MS = 12 * H;

  function claveDePasada(r) {
    return String((r && r.sensor) || "") + "|" + String((r && r.datetime_utc) || "");
  }

  // POR QUÉ tolerante: localStorage puede estar bloqueado (modo privado, política del navegador) o traer basura de una
  // versión anterior; el aviso se degrada a «sin memoria» y la página sigue.
  function leer(storage, clave) {
    try {
      const o = JSON.parse(storage.getItem(clave || CLAVE_VISTOS));
      if (o && typeof o === "object" && o.v && typeof o.v === "object") return o;
    } catch (e) { /* sin memoria */ }
    return { v: {} };
  }

  // Devuelve true si guardó. Sólo se guarda `v` (la marca _almacenFallo es de la página, no del almacén).
  function guardar(storage, estado, clave) {
    try { storage.setItem(clave || CLAVE_VISTOS, JSON.stringify({ v: estado.v })); return true; } catch (e) { return false; }
  }

  // Estado de trabajo de un ciclo. `memoria` es el último estado de esta página (null en la carga). Si la última escritura
  // falló (memoria._almacenFallo), lo guardado no sirve (vacío o viejo) y manda la memoria. Si no, manda lo guardado,
  // porque trae el acuse de otra pestaña, unido con lo visto en memoria (lo visto sólo crece, así que unir no revive nada).
  function cargar(storage, memoria, clave) {
    if (memoria && memoria._almacenFallo) return memoria;
    const g = leer(storage, clave);
    if (!memoria || !memoria.v) return g;
    for (const n of Object.keys(memoria.v)) {
      const m = memoria.v[n];
      if (!g.v[n]) { g.v[n] = { vistas: Object.assign({}, m.vistas) }; continue; }
      if (!g.v[n].vistas || typeof g.v[n].vistas !== "object") g.v[n].vistas = {};
      for (const k of Object.keys(m.vistas || {})) if (!(k in g.v[n].vistas)) g.v[n].vistas[k] = m.vistas[k];
    }
    return g;
  }

  // pasadas: [{clave, t (ms), nocturna}]. Devuelve {nuevas, lineaBase} y actualiza `estado`.
  function revisar(estado, volcan, pasadas, ahoraMs) {
    const enVentana = (pasadas || []).filter(p => p && p.clave && Number.isFinite(p.t) && p.t >= ahoraMs - VENTANA_MS);
    let reg = estado.v[volcan];
    const lineaBase = !reg;
    if (!reg) reg = estado.v[volcan] = { vistas: {} };
    if (!reg.vistas || typeof reg.vistas !== "object") reg.vistas = {};
    const nuevas = lineaBase ? [] : enVentana.filter(p => !(p.clave in reg.vistas));
    for (const p of enVentana) reg.vistas[p.clave] = p.t;
    for (const k of Object.keys(reg.vistas)) if (!(reg.vistas[k] >= ahoraMs - RETENCION_MS)) delete reg.vistas[k];
    // POR QUÉ desde = ahora: el plazo cuenta desde que este navegador vio llegar la pasada, no desde la hora de la
    // pasada (una de hace 6 h que recién llega es noticia ahora). Cada llegada nueva reinicia el plazo.
    if (nuevas.length) reg.pendiente = { desde: ahoraMs, claves: nuevas.map(p => p.clave) };
    return { nuevas, lineaBase };
  }

  function pendiente(estado, volcan, ahoraMs) {
    const reg = estado && estado.v && estado.v[volcan];
    return !!(reg && reg.pendiente && ahoraMs - reg.pendiente.desde < DURACION_MS);
  }

  function pendientes(estado, volcanes, ahoraMs) {
    return (volcanes || []).filter(n => pendiente(estado, n, ahoraMs));
  }

  function reconocer(estado, volcan) {
    const reg = estado && estado.v && estado.v[volcan];
    if (reg) delete reg.pendiente;
  }

  // POR QUÉ estas tres condiciones. (1) En la carga no suena: el navegador tampoco deja sonar sin un gesto, y lo llegado
  // mientras la página estaba cerrada ya queda con su recuadro. (2) Los preliminares no suenan: su paridad con MIROVA no
  // está medida y su calor no tiene revisión experta (puede ser fumarola, lago tibio o campo geotermal), como dice su
  // sección del mosaico; tienen recuadro. (3) La pasada de día no suena: puede ser reflejo solar y no fija el valor ni el
  // nivel de la tarjeta; tiene recuadro.
  function debeSonar(nuevas, opciones) {
    const o = opciones || {};
    if (o.cargaInicial || o.preliminar) return false;
    return (nuevas || []).some(p => p && p.nocturna === true);
  }

  // Sonido con Web Audio, sin archivo externo. Estados: "sin_audio" (el navegador no tiene Web Audio), "apagado" (nadie
  // lo activó o se silenció), "bloqueado" (activado, pero el navegador espera un gesto en la página) y "activo".
  // POR QUÉ apagado por defecto: el tablero es público y se proyecta; suena sólo donde alguien apretó «activar sonido»,
  // y desde ahí la preferencia queda en localStorage. POR QUÉ sonar() devuelve false si no emitió: un aviso que no sonó
  // no puede fingir que sonó (la guía de alertas, «nunca fallar en silencio»); el botón lo muestra en ámbar.
  function crearSonido(storage, ClaseContexto) {
    let ctx = null;
    let pref = "off";
    try { pref = storage.getItem(CLAVE_SONIDO) === "on" ? "on" : "off"; } catch (e) { /* apagado */ }

    function contexto() {
      if (ctx || !ClaseContexto) return ctx;
      try { ctx = new ClaseContexto(); } catch (e) { ctx = null; }
      return ctx;
    }
    function estado() {
      if (!ClaseContexto) return "sin_audio";
      if (pref !== "on") return "apagado";
      const c = contexto();
      return c && c.state === "running" ? "activo" : "bloqueado";
    }
    function nota(c, freq, t0, dur, vol) {
      const o = c.createOscillator(), g = c.createGain();
      o.type = "sine"; o.frequency.value = freq;
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(vol, t0 + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      o.connect(g).connect(c.destination);
      o.start(t0); o.stop(t0 + dur + 0.02);
    }
    function sonar() {
      if (estado() !== "activo") return false;
      // Tres notas ascendentes (La5, Do#6, Mi6), el arpegio de Mirova-v1, cerca de un segundo.
      const t = ctx.currentTime + 0.02;
      nota(ctx, 880.00, t, 0.26, 0.3);
      nota(ctx, 1108.73, t + 0.16, 0.26, 0.28);
      nota(ctx, 1318.51, t + 0.32, 0.42, 0.3);
      return true;
    }
    async function desbloquear() {
      if (pref !== "on") return estado();
      const c = contexto();
      if (c && c.state !== "running") { try { await c.resume(); } catch (e) { /* sigue bloqueado */ } }
      return estado();
    }
    async function alternar() {
      if (estado() === "activo") pref = "off";
      else {
        pref = "on";
        await desbloquear();
        sonar();   // confirmación audible de que quedó activo
      }
      try { storage.setItem(CLAVE_SONIDO, pref); } catch (e) { /* la preferencia vale sólo en esta página */ }
      return estado();
    }
    return { estado, sonar, alternar, desbloquear };
  }

  const api = { CLAVE_VISTOS, CLAVE_VISTOS_INDEX, CLAVE_SONIDO, VENTANA_MS, RETENCION_MS, DURACION_MS, claveDePasada, leer, guardar, cargar, revisar,
                pendiente, pendientes, reconocer, debeSonar, crearSonido };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.AvisoNuevo = api;
})(typeof window !== "undefined" ? window : this);
