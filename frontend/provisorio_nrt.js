// provisorio_nrt.js (S219, decisión 4 del bloque S219). Marca de sólo display «provisorio (NRT)».
//
// POR QUÉ. El sistema publica primero con el L1B rápido de NASA (NRT, minutos u horas después de la pasada) y
// pipeline/store.py reemplaza el record cuando llega la versión definitiva (Standard, horas o días después). Al pasar a
// Standard la potencia puede moverse unos puntos (medido en S218: hasta 8 % por la geolocalización; 25,33 a 24,28 MW en
// una alerta de Nevados de Chillán). El geólogo de turno tiene que saber qué dato todavía puede cambiar, sin un botón
// NRT/Standard: cada pasada sin su Standard lleva el rótulo, y el title dice qué significa.
//
// CRITERIO. Provisorio = product_version es un texto no vacío distinto de "standard" (sin distinguir mayúsculas). El
// pipeline sólo escribe "nrt" o "standard" (pipeline/product_version.py), y en origin/main del 2026-12-11 ningún record
// de data/mirova_equivalent, data/sombra_34 ni data/historia_34 viene sin el campo. Un record sin campo, con null o con
// texto vacío NO se marca: el rótulo afirmaría un origen que el record no dice (SIN DATO no es NRT).
//
// Esta marca no cambia la potencia publicada, ni el nivel, ni la clase, ni la frescura: sólo avisa.
//
// UN SOLO LUGAR para las tres vistas (A102), como crater_no_medido.js. Prueba: tests/test_tablero_provisorio_nrt_s219.py
(function (raiz) {
  "use strict";

  const ROTULO = "provisorio";   // S239: qué es (dato NRT) va en el globo
  const TITULO = "Pasada procesada con el dato rápido de NASA (NRT). Cuando NASA publica la versión definitiva " +
    "(Standard), horas o días después, esta pasada se reemplaza por esa versión y su potencia puede cambiar unos " +
    "puntos, por ejemplo por una posición más precisa de los píxeles. Esta marca no cambia el valor ni el nivel: sólo avisa.";

  function esProvisorio(r) {
    if (!r || typeof r.product_version !== "string") return false;
    const v = r.product_version.trim().toLowerCase();
    return v !== "" && v !== "standard";
  }

  // Conteo para una vista sin lista de pasadas (diario.html): «N detecciones provisorias (NRT)».
  function textoConteo(n) {
    if (!n) return "";
    return n === 1 ? "1 detección provisoria (NRT)" : n + " detecciones provisorias (NRT)";
  }

  function tituloConteo(n) {
    return (n === 1 ? "1 detección del período viene" : n + " detecciones del período vienen") +
      " del dato rápido de NASA (NRT). Cuando NASA publica la versión definitiva (Standard), horas o días después, " +
      "esas pasadas se reemplazan y su potencia puede cambiar unos puntos. Míralas en la tabla de pasadas de la página " +
      "del volcán. Sólo avisa: no cambia el conteo, el máximo ni el nivel.";
  }

  // Cuántos records de la lista son provisorios (conteo del diario).
  function contar(recs) {
    return (recs || []).filter(esProvisorio).length;
  }

  // Agrega el rótulo AL elemento `host` (celda, línea de tarjeta) si la pasada es provisoria y devuelve el span; si no,
  // null y no toca nada. Agregar aquí, y no en cada página, es lo que la prueba ejecuta: un rótulo creado y no agregado
  // no se ve.
  function poner(host, r, clase, texto) {
    if (!host || !esProvisorio(r)) return null;
    const s = document.createElement("span");
    s.className = clase || "";
    s.textContent = texto != null ? texto : " · " + ROTULO;
    s.title = TITULO;
    host.appendChild(s);
    return s;
  }

  // Línea para un popup de Leaflet (HTML). TITULO no lleva comillas ni signos de HTML.
  function htmlPopup(r) {
    return esProvisorio(r) ? '<span style="color:#b39ddb" title="' + TITULO + '">' + ROTULO + "</span><br>" : "";
  }

  // Línea para el tooltip de un gráfico (Chart.js, arreglo de líneas).
  function lineas(r) {
    return esProvisorio(r) ? ["  " + ROTULO] : [];
  }

  const api = { ROTULO, TITULO, esProvisorio, textoConteo, tituloConteo, contar, poner, htmlPopup, lineas };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.ProvisorioNrt = api;
})(typeof window !== "undefined" ? window : this);
