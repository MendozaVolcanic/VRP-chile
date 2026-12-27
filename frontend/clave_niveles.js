// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: escribe la clave de los colores de nivel y el aviso, con fecha de término, de que cambiaron.
//
// POR QUÉ (S243, aprobado por Nicolás el 2026-12-27). En MIROVA el verde parte en 1 MW, el amarillo en 10, el naranjo en 100
// y el rojo en 1000. Aquí cada color estaba corrido un nivel hacia lo grave, y el gráfico del volcán ya usaba los de MIROVA:
// la misma página se contradecía. Ahora un color dice lo mismo en los dos tableros. Como quien ya se sabía los de antes va a
// leer un naranjo como «Moderado» cuando es «Alto», la clave va a la vista y el cambio se avisa durante un mes.
// Los cortes en MW no están aquí: se leen de LEVELS de cada página. Los colores, de las variables --niv-* de su :root.
// Prueba: tests/test_colores_nivel_mirova_s243.py
(function (raiz) {
  "use strict";

  const FIN_AVISO_UTC = "2027-01-28T03:00:00Z";   // medianoche de Chile: el 27 de enero es el último día con aviso
  const ID_AVISO = "aviso-colores", CLAVE_VISTO = "vrp_aviso_colores_s243";
  let cerrado = false;   // «Entendido» vale en esta página aunque el navegador no deje guardar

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

  // Pone el aviso bajo la cabecera, o lo retira si venció. Se puede llamar en cada refresco: las pantallas quedan abiertas días.
  function avisar(doc, almacen, ahoraMs) {
    const hay = doc.getElementById(ID_AVISO);
    let visto = cerrado;
    try { visto = visto || almacen.getItem(CLAVE_VISTO) === "si"; } catch (e) { /* sin almacén: se muestra */ }
    if (visto || !(ahoraMs < Date.parse(FIN_AVISO_UTC))) { if (hay) hay.remove(); return; }
    if (hay) return;
    const d = doc.createElement("div"), t = doc.createElement("span"), b = doc.createElement("button");
    d.id = ID_AVISO; d.className = "aviso-colores"; d.setAttribute("role", "note");
    t.textContent = "Cambiaron los colores de nivel: ahora son los colores de MIROVA, y un mismo valor puede verse menos alarmante " +
      "que antes (102 MW era rojo y ahora es naranjo). Los valores y los cortes en MW no cambiaron. Este aviso sale hasta el 27 de enero.";
    b.type = "button"; b.textContent = "Entendido";
    b.addEventListener("click", () => {
      cerrado = true; d.remove();
      try { almacen.setItem(CLAVE_VISTO, "si"); } catch (e) { /* vale sólo en esta página */ }
    });
    d.append(t, b);
    const h = doc.querySelector("header");
    if (h) h.after(d); else doc.body.prepend(d);
  }

  // window.localStorage puede lanzar al leerlo (navegador que bloquea el almacenamiento).
  function almacen() { try { return raiz.localStorage; } catch (e) { return null; } }

  const api = { tramos, html, pintar, nodo, avisar, almacen };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.ClaveNiveles = api;
})(typeof window !== "undefined" ? window : globalThis);
