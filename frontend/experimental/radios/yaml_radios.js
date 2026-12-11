/* S220: arma el YAML de radios del edificio que la pestaña Laboratorio entrega para el repositorio.
 *
 * POR QUÉ un módulo aparte: es la única salida de la página hacia el repo (público), así que se prueba sola con node
 * (tests/test_lab_radios_s220.py). Sólo escribe la fecha y un número por volcán de la partición: aunque lo guardado en
 * el navegador traiga otros campos, ningún texto libre sale de aquí. scripts/radios_laboratorio.py aplicar lo valida
 * otra vez y lo mete al config.
 */
(function (raiz, fabrica) {
  if (typeof module === "object" && module.exports) module.exports = fabrica();
  else raiz.YamlRadios = fabrica();
})(this, function () {
  "use strict";

  function numero(r) {
    var x = Number(r);
    if (!isFinite(x)) return null;
    // Un decimal como en el config (10.0); si trae más (12.25), se escribe tal cual, sin redondear.
    var t = String(x);
    return t.indexOf(".") < 0 && t.indexOf("e") < 0 ? x.toFixed(1) : t;
  }

  // guardados: {Volcan: {radio_flanco_km, ...}}; vigentes: el contenido de vigentes.json; hoy: "AAAA-MM-DD".
  function generar(guardados, vigentes, hoy) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(String(hoy))) throw new Error("fecha inválida");
    var lineas = [
      "# Radios del edificio volcánico (flanco), en km, fijados en la pestaña Laboratorio del tablero.",
      "# Se aplican al repositorio con: python scripts/radios_laboratorio.py aplicar <este archivo>",
      'exportado: "' + hoy + '"',
      "radios_flanco_km:"
    ];
    var n = 0;
    (vigentes.volcanes || []).forEach(function (v) {
      var g = guardados && Object.prototype.hasOwnProperty.call(guardados, v.nombre) ? guardados[v.nombre] : null;
      if (!g || !/^[A-Za-z]+$/.test(v.nombre)) return;
      var t = numero(g.radio_flanco_km);
      if (t === null) return;
      lineas.push("  " + v.nombre + ": " + t);
      n++;
    });
    if (!n) lineas[lineas.length - 1] = "radios_flanco_km: {}";
    return lineas.join("\n") + "\n";
  }

  return { generar: generar };
});
