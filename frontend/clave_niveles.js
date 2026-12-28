// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: escribe la clave de los colores de nivel.
//
// POR QUÉ (S243, aprobado por Nicolás el 2026-12-27). En MIROVA el verde parte en 1 MW, el amarillo en 10, el naranjo en 100
// y el rojo en 1000. Aquí cada color estaba corrido un nivel hacia lo grave, y el gráfico del volcán ya usaba los de MIROVA:
// la misma página se contradecía. Ahora un color dice lo mismo en los dos tableros. Como quien ya se sabía los de antes va a
// leer un naranjo como «Moderado» cuando es «Alto», la clave va a la vista. El aviso del cambio, de un mes, se retiró antes (S246, aprobado por Nicolás el 2026-12-28).
// Los cortes en MW no están aquí: se leen de LEVELS de cada página. Los colores, de las variables --niv-* de su :root.
// Prueba: tests/test_colores_nivel_mirova_s243.py
(function (raiz) {
  "use strict";

  // [{clave, rotulo, rango}] desde LEVELS ({key, label, max}); el primero es «sin datos» y no lleva color de nivel.
  function tramos(levels) {
    let desde = 0;
    return levels.slice(1).map(l => {
      const rango = desde === 0 ? "menos de " + l.max : l.max === Infinity ? desde + " o más" : desde + " a " + l.max;
      desde = l.max;
      return { clave: l.key, rotulo: l.label.charAt(0) + l.label.slice(1).toLowerCase(), rango };
    });
  }

  function html(levels) {
    return "<b>Nivel en MW, con los colores de MIROVA:</b> " + tramos(levels).map(t =>
      '<span class="niv"><i style="background:var(--niv-' + t.clave + '-t)"></i>' + t.rotulo + ", " + t.rango + "</span>").join(" ");
  }

  function pintar(donde, levels) { if (donde) donde.innerHTML = html(levels); }

  function nodo(doc, levels) {
    const d = doc.createElement("div"); d.className = "clave-niveles"; pintar(d, levels);
    return d;
  }

  const api = { tramos, html, pintar, nodo };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.ClaveNiveles = api;
})(typeof window !== "undefined" ? window : globalThis);
