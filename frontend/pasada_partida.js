// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia ningún
// valor guardado: decide cuál de dos archivos de una misma pasada se ve.
//
// POR QUÉ (S251). El satélite no se detiene, pero NASA corta su barrido en archivos de 5 minutos (MODIS) o 6 (VIIRS). Si el
// corte cae sobre el volcán, la misma pasada llega en dos archivos y cada uno ve un pedazo de la escena. El tablero mostraba
// los dos como si fueran dos miradas: Nevados de Chillán el 2026-12-28 salía a las 04:30 con 6,39 MW (media escena vacía y sin
// fondo que restar) y a las 04:36 con 14,99 MW.
//
// REGLA. Misma pasada = mismo volcán, mismo satélite y sensor (`sensor` del record) y no más de 7 minutos entre los dos
// archivos; la órbita siguiente del mismo satélite llega unos 100 minutos después. Se ve el archivo con menos celdas vacías
// (`celdas_sin_dato`); uno que no se pudo medir (`motivo_vacio` de escena) pierde siempre. No se oculta nada si:
//  - el archivo menos completo vio calor y el otro no: ahí la alerta sólo está en él, y borrarla sería peor que repetir;
//  - no se sabe cuál es más completo (records anteriores a la vía «código MIROVA»).
// Contado sobre toda la historia de los 11 (2026-12-29): 1.416 pares, 4 con calor en los dos archivos, 2 con calor sólo en el
// menos completo. El dato guardado no se toca y la descarga trae todas las filas, con la columna pasada_parcial.
//
// UN SOLO LUGAR para todas las vistas (A102). Prueba: tests/test_pasada_partida_s251.py
(function (raiz) {
  "use strict";

  const MAX_MIN = 7;
  const SIN_ESCENA = ["escena_invalida", "sin_radiancia_valida", "angulo_ausente", "crater_no_evaluado"];

  function ms(f) { return Date.parse(String(f || "").trim().slice(0, 16).replace(" ", "T") + ":00Z"); }

  // Celdas vacías de la escena: Infinity si no se midió, null si el record no lo dice.
  function vacias(r) {
    const d = (r && r.diag_codigo_mirova) || {};
    if (SIN_ESCENA.includes(d.motivo_vacio)) return Infinity;
    return typeof d.celdas_sin_dato === "number" ? d.celdas_sin_dato : null;
  }

  // De dos archivos de la misma pasada, el que no se muestra; null si se muestran los dos.
  function menosCompleto(a, b) {
    let x = vacias(a), y = vacias(b);
    x = x === null ? 0 : x; y = y === null ? 0 : y;   // sin el dato: data/serie no lo escribe cuando vale 0
    if (x === y && x !== Infinity) return null;   // iguales, o ninguno lo dice: no se sabe cuál sobra
    const peor = x >= y ? a : b, otro = peor === a ? b : a;
    return (peor.vrp_mw || 0) > 0 && !((otro.vrp_mw || 0) > 0) ? null : peor;
  }

  // Los records que son el pedazo menos completo de una pasada (Set).
  function parciales(records) {
    const porSensor = new Map(), fuera = new Set();
    for (const r of records || []) {
      const t = r ? ms(r.datetime_utc) : NaN;
      if (!Number.isFinite(t)) continue;
      if (!porSensor.has(r.sensor)) porSensor.set(r.sensor, []);
      porSensor.get(r.sensor).push({ t, r });
    }
    for (const l of porSensor.values()) {
      l.sort((a, b) => a.t - b.t);
      let previo = null;
      for (const x of l) {
        if (previo && x.t > previo.t && x.t - previo.t <= MAX_MIN * 60000) {
          const p = menosCompleto(previo.r, x.r);
          if (p) fuera.add(p);
          if (p === x.r) continue;   // sigue mandando el anterior
        }
        previo = x;
      }
    }
    return fuera;
  }

  // Para la pantalla: saca los parciales de la misma lista.
  function ocultar(records) {
    const fuera = parciales(records);
    if (!fuera.size) return records;
    let n = 0;
    for (const r of records) if (!fuera.has(r)) records[n++] = r;
    records.length = n;
    return records;
  }

  // Para la descarga: deja todas las filas y marca cuál es parcial.
  function marcar(records) {
    for (const r of parciales(records)) r._pasada_parcial = true;
    return records;
  }

  const api = { MAX_MIN, parciales, ocultar, marcar };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.PasadaPartida = api;
})(typeof window !== "undefined" ? window : this);
