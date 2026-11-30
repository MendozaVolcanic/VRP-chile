// leyenda_comun.js (S205): una sola leyenda para los 11 gráficos de la vista diaria (frontend/diario.html).
//
// POR QUÉ. Cada gráfico de la vista diaria traía la leyenda de Chart.js con sus propias series (hasta ocho: las tres
// barras nuestras, las tres líneas de MIROVA, el sol de MIROVA y el sol nuestro). Repetida once veces dice lo mismo y,
// en una pantalla angosta, ocupa varios renglones encima de cada gráfico y lo empuja hacia abajo: el turno tiene que
// bajar más para ver menos. Una leyenda arriba de la grilla, con los mismos colores y los mismos textos, lo resuelve.
//
// QUÉ GARANTIZA. (1) Ninguna entrada se pierde: la leyenda es la UNIÓN de las series de todos los gráficos, así que una
// serie que sólo tiene un volcán (por ejemplo el sol de MIROVA) aparece igual, y dice en cuántos gráficos está.
// (2) Como la leyenda de Chart.js, un clic oculta o muestra la serie, ahora en los once gráficos a la vez (y en el
// ampliado), para comparar volcanes con la misma selección. (3) El estilo de cada cuadrito se lee del dataset igual que
// lo hace Chart.js (relleno, borde, línea discontinua), así que no hay una segunda tabla de colores que pueda divergir.
//
// Sólo presentación: no cambia ningún dato, ningún valor publicado ni qué se dibuja; ocultar una serie es lo mismo que
// ya hacía el clic en la leyenda de cada gráfico. Prueba: tests/test_diario_leyenda_comun_s205.py.
(function (raiz) {
  "use strict";

  // Estilo del cuadrito, con las mismas propiedades que usa la leyenda de Chart.js (fillStyle = backgroundColor,
  // strokeStyle = borderColor, lineDash = borderDash).
  function estilo(ds) {
    const d = ds || {};
    const fondo = typeof d.backgroundColor === "string" ? d.backgroundColor : "transparent";
    const borde = typeof d.borderColor === "string" ? d.borderColor : fondo;
    const ancho = Number.isFinite(d.borderWidth) ? Math.max(1, Math.min(2, d.borderWidth)) : 1;
    const discontinua = Array.isArray(d.borderDash) && d.borderDash.length > 0;
    return { fondo, borde, ancho, discontinua };
  }

  // Entradas de la leyenda común. `listas` es un arreglo con los datasets de cada gráfico; `orden` es el orden
  // preferido de los rótulos (el de buildDatasets). Un rótulo que no esté en `orden` va al final, en el orden en que
  // apareció: así una serie nueva que alguien agregue a un gráfico no desaparece de la leyenda.
  function entradas(listas, orden) {
    const porRotulo = new Map();
    let llegada = 0;
    for (const lista of listas || []) {
      const vistos = new Set();
      for (const ds of lista || []) {
        const r = ds && ds.label;
        if (typeof r !== "string" || r === "" || vistos.has(r)) continue;
        vistos.add(r);
        if (!porRotulo.has(r)) porRotulo.set(r, { label: r, n: 0, llegada: llegada++, ...estilo(ds) });
        porRotulo.get(r).n += 1;
      }
    }
    const pos = new Map((orden || []).map((r, i) => [r, i]));
    const clave = e => (pos.has(e.label) ? pos.get(e.label) : (orden || []).length + e.llegada);
    return [...porRotulo.values()].sort((a, b) => clave(a) - clave(b))
      .map(({ label, n, fondo, borde, ancho, discontinua }) => ({ label, n, fondo, borde, ancho, discontinua }));
  }

  // Conjunto de rótulos ocultos después de un clic (no muta el de entrada).
  function alternar(ocultas, label) {
    const s = new Set(ocultas || []);
    if (s.has(label)) s.delete(label); else s.add(label);
    return s;
  }

  // Lleva a un gráfico el estado de la leyenda común: cada dataset cuyo rótulo esté oculto se oculta, el resto se
  // muestra. Usa la misma API que el clic de la leyenda de Chart.js (setDatasetVisibility), así que las marcas que
  // miran isDatasetVisible (la línea de la vía de MODIS, frontend/cambio_detector.js) siguen la selección.
  function aplicar(chart, ocultas) {
    if (!chart || !chart.data || !Array.isArray(chart.data.datasets)) return false;
    const s = ocultas instanceof Set ? ocultas : new Set(ocultas || []);
    chart.data.datasets.forEach((ds, i) => chart.setDatasetVisibility(i, !s.has(ds && ds.label)));
    chart.update();
    return true;
  }

  // Dibuja las entradas en `cont`. Cada entrada es un botón (se puede usar con teclado) con aria-pressed: oprimido =
  // serie oculta, tachada como en Chart.js. `alClic(label)` decide qué pasa; esta función sólo dibuja.
  function pintar(cont, lista, ocultas, totalGraficos, alClic, doc) {
    const d = doc || (typeof document !== "undefined" ? document : null);
    if (!cont || !d) return;
    while (cont.firstChild) cont.removeChild(cont.firstChild);
    const s = ocultas instanceof Set ? ocultas : new Set(ocultas || []);
    for (const e of lista || []) {
      const b = d.createElement("button");
      b.type = "button";
      b.className = "legend-item legend-btn" + (s.has(e.label) ? " legend-oculta" : "");
      b.setAttribute("aria-pressed", s.has(e.label) ? "true" : "false");
      b.title = "Está en " + e.n + " de " + totalGraficos + " gráficos. Clic para " +
        (s.has(e.label) ? "mostrarla" : "ocultarla") + " en todos.";
      const caja = d.createElement("span");
      caja.className = "legend-box legend-box-serie";
      caja.style.background = e.fondo;
      caja.style.border = e.ancho + "px " + (e.discontinua ? "dashed " : "solid ") + e.borde;
      const txt = d.createElement("span");
      txt.className = "legend-txt";
      txt.textContent = e.label;
      b.appendChild(caja);
      b.appendChild(txt);
      if (alClic) b.addEventListener("click", () => alClic(e.label));
      cont.appendChild(b);
    }
  }

  const LeyendaComun = { estilo, entradas, alternar, aplicar, pintar };

  if (typeof module !== "undefined" && module.exports) module.exports = LeyendaComun;
  else raiz.LeyendaComun = LeyendaComun;
})(typeof window !== "undefined" ? window : this);
