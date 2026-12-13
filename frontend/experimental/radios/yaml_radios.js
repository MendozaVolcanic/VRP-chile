/* S220: lógica de la página de radios del edificio (pestaña Laboratorio) que se prueba con node.
 *
 * POR QUÉ un módulo aparte: el YAML es la única salida de la página hacia el repo (público), y lo que la página deja
 * guardar tiene que ser lo mismo que scripts/radios_laboratorio.py aplicar acepta; así se prueba sin navegador
 * (tests/test_lab_radios_s220.py). Tres funciones:
 *   unir(calor, vigentes): los volcanes de la foto de calor que están en la partición, con el radio interno y el radio
 *     vigente tomados de vigentes.json (de volcanoes.yaml y del config, las fuentes con que valida aplicar), no de la
 *     foto de calor, que es de S196 (verificador de #1305, g1).
 *   limpiar(crudo, vigentes): lo guardado en el navegador, sin otro campo que el radio y la hora, y sólo si el radio
 *     es válido (g2).
 *   generar(guardados, vigentes, hoy): el YAML, con sólo la fecha y un número por volcán; aunque lo guardado traiga
 *     otros campos, ningún texto libre sale de aquí. Redondea a 0,5 km, como el deslizador, y deja fuera todo radio
 *     que aplicar rechazaría (no numérico, fuera de 0,5 a 30 km o que no pasa del radio interno), para que un valor
 *     malo no tumbe la aplicación de los demás (g2). Una fecha imposible se rechaza aquí y no en aplicar (g3).
 */
(function (raiz, fabrica) {
  if (typeof module === "object" && module.exports) module.exports = fabrica();
  else raiz.YamlRadios = fabrica();
})(this, function () {
  "use strict";

  var RADIO_MIN = 0.5, RADIO_MAX = 30;      // los de scripts/radios_laboratorio.py

  function porNombre(vigentes) {
    var m = {};
    ((vigentes && vigentes.volcanes) || []).forEach(function (v) {
      if (/^[A-Za-z]+$/.test(v.nombre)) m[v.nombre] = v;
    });
    return m;
  }

  // Radio redondeado a 0,5 km si aplicar lo aceptaría para ese volcán; si no, null.
  function radioValido(r, vig) {
    if (typeof r !== "number" || !isFinite(r) || !vig) return null;
    var x = Math.round(r * 2) / 2;
    if (x < RADIO_MIN || x > RADIO_MAX) return null;
    var cr = vig.radio_crater_km != null ? vig.radio_crater_km : vig.inner_radius_km;   // S221: cráter del laboratorio
    if (cr == null || x <= cr) return null;
    return x;
  }

  function unir(calor, vigentes) {
    var vg = porNombre(vigentes);
    return ((calor && calor.volcanes) || []).filter(function (v) { return vg[v.nombre]; }).map(function (v) {
      var c = {};
      Object.keys(v).forEach(function (k) { c[k] = v[k]; });
      c.inner_km = vg[v.nombre].radio_crater_km != null ? vg[v.nombre].radio_crater_km : vg[v.nombre].inner_radius_km;   // S221: cráter del laboratorio
      c.radio_actual_km = vg[v.nombre].radio_flanco_km;
      return c;
    });
  }

  function limpiar(crudo, vigentes) {
    var vg = porNombre(vigentes), out = {};
    if (!crudo || typeof crudo !== "object") return out;
    Object.keys(crudo).forEach(function (k) {
      var g = crudo[k];
      if (!vg[k] || !g || typeof g !== "object") return;
      var x = radioValido(g.radio_flanco_km, vg[k]);
      if (x === null) return;
      out[k] = { radio_flanco_km: x, cuando: typeof g.cuando === "string" ? g.cuando : "" };
    });
    return out;
  }

  function fechaValida(hoy) {
    if (typeof hoy !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(hoy)) return false;
    var d = new Date(hoy + "T00:00:00Z");
    return !isNaN(d.getTime()) && d.toISOString().slice(0, 10) === hoy;   // descarta 2026-13-40 y 2026-02-30
  }

  // guardados: {Volcan: {radio_flanco_km, ...}}; vigentes: el contenido de vigentes.json; hoy: "AAAA-MM-DD".
  function generar(guardados, vigentes, hoy) {
    if (!fechaValida(hoy)) throw new Error("fecha inválida");
    var lineas = [
      "# Radios del edificio volcánico (flanco), en km, fijados en la pestaña Laboratorio del tablero.",
      "# Se aplican al repositorio con: python scripts/radios_laboratorio.py aplicar <este archivo>",
      'exportado: "' + hoy + '"',
      "radios_flanco_km:"
    ];
    var vg = porNombre(vigentes), n = 0;
    ((vigentes && vigentes.volcanes) || []).forEach(function (v) {
      var g = guardados && Object.prototype.hasOwnProperty.call(guardados, v.nombre) ? guardados[v.nombre] : null;
      if (!g || !vg[v.nombre]) return;
      var x = radioValido(g.radio_flanco_km, vg[v.nombre]);
      if (x === null) return;
      lineas.push("  " + v.nombre + ": " + x.toFixed(1));
      n++;
    });
    if (!n) lineas[lineas.length - 1] = "radios_flanco_km: {}";
    return lineas.join("\n") + "\n";
  }

  return { generar: generar, limpiar: limpiar, unir: unir };
});
