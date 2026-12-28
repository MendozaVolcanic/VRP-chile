// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: decide qué se ve en la pantalla del mosaico y cada cuánto cambia.
//
// POR QUÉ (S246, aprobado por Nicolás el 2026-12-28). En una pantalla de pared nadie toca los botones. El gráfico dice cuánto
// calor y cuándo; el mapa, dónde: alternarlos solos deja ver las dos cosas. Y los 53 volcanes no caben legibles a la vez:
// van por tandas de una pantalla, primero los que se comparan con MIROVA.
// CUIDADOS:
//   - Con las dos rotaciones a la vez, cada tanda muestra sus tarjetas y después su mapa, y recién ahí pasa a la siguiente.
//   - Se detiene mientras alguien usa la página (mueve el puntero, amplía una tarjeta) o la pestaña no se ve.
//   - Un preliminar nunca comparte tanda con los que tienen MIROVA: son otra calidad de dato.
// Prueba: tests/test_rotacion_mosaico_s246.py
(function (raiz) {
  "use strict";
  const SEGUNDOS = 10, POR_PANTALLA = 12, PAUSA_USO_MS = 4000;

  // [[volcanes de una pantalla], ...]: los con MIROVA y luego los preliminares, en tandas parejas (42 dan 11, 11, 10 y 10).
  function tandas(conMirova, preliminares, max = POR_PANTALLA) {
    const out = [];
    for (const l of [conMirova || [], preliminares || []]) {
      const n = Math.ceil(l.length / max);
      for (let i = 0, desde = 0; i < n; i++) { const k = Math.ceil((l.length - desde) / (n - i)); out.push(l.slice(desde, desde + k)); desde += k; }
    }
    return out;
  }

  // Lo que toca después de `e` = {mapa, i}. `o` = {vista, tandas, n}: qué rotaciones están encendidas y cuántas tandas hay.
  function siguiente(e, o) {
    if (o.vista && !e.mapa) return { mapa: true, i: e.i };
    return { mapa: o.vista ? false : e.mapa, i: o.tandas && o.n > 0 ? (e.i + 1) % o.n : e.i };
  }

  // Reloj de un segundo. o: {activo(), enUso(), avanzar(), mostrar(segundosQueFaltan)}. Devuelve {latido, reiniciar}.
  function reloj(o, segundos = SEGUNDOS) {
    let faltan = segundos;
    return {
      reiniciar() { faltan = segundos; },
      latido() {
        if (!o.activo()) { faltan = segundos; return; }
        if (o.enUso()) { o.mostrar(null); return; }   // espera sin perder lo contado
        if (--faltan <= 0) { faltan = segundos; o.avanzar(); }
        o.mostrar(faltan);
      },
    };
  }

  const api = { SEGUNDOS, POR_PANTALLA, PAUSA_USO_MS, tandas, siguiente, reloj };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.RotacionMosaico = api;
})(typeof window !== "undefined" ? window : globalThis);
