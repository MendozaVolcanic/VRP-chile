// S234. Funciones puras del visor del laboratorio NHI, separadas para probarlas en node
// (tests/test_lab_nhi_tablero_s231.py). Sólo muestran: no calculan detecciones.
"use strict";
(function (raiz) {
  // Área pedida por la dirección: ?area=<id> manda; si no, ?volcan=<nombre de volcanoes.yaml> elige la primera de ese volcán.
  function areaPedida(busqueda, areas) {
    const p = new URLSearchParams(busqueda), id = p.get("area"), v = p.get("volcan");
    if (id && areas.some((a) => a.id === id)) return id;
    const a = v ? areas.find((x) => x.volcan === v) : null;
    return a ? a.id : null;
  }

  // Volcán pedido que no tiene área: el visor lo dice en vez de mostrar otro volcán en silencio.
  function volcanSinArea(busqueda, areas) {
    const v = new URLSearchParams(busqueda).get("volcan");
    return v && !areas.some((a) => a.volcan === v) ? v : null;
  }

  // Cuántos días tiene la última toma del área (de indice.json): deja ver si la serie está al día.
  function textoFrescura(area, ahoraMs) {
    if (!area.ultima) return "sin tomas todavía";
    const dias = Math.max(0, Math.floor((ahoraMs - Date.parse(area.ultima)) / 864e5));
    return `última toma hace ${dias} ${dias === 1 ? "día" : "días"}`;
  }

  // Conteos que se muestran de una toma: los de la variante encendida si la toma la tiene; si no, los de v1.5.
  function conteos(t, vid) { return (vid && t.variantes && t.variantes[vid]) || t; }

  // El recorte de la variante existe sólo si se ve distinto del de v1.5 (campo png).
  function sufijoRecorte(t, vid) { return vid && t.variantes && t.variantes[vid] && t.variantes[vid].png ? `__${vid}` : ""; }

  const api = { areaPedida, volcanSinArea, textoFrescura, conteos, sufijoRecorte };
  if (typeof module !== "undefined") module.exports = api; else raiz.NHIX = api;
})(typeof window !== "undefined" ? window : globalThis);
