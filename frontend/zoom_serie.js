// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia ningún
// valor publicado: sólo decide qué tramo del gráfico se ve y lleva el mapa a la pasada tocada.
//
// POR QUÉ (S254). Las tarjetas de Mirova-v1 dejan acercar un tramo arrastrando y volver con doble clic; aquí no se podía.
// Y un clic en un punto de la serie del volcán no llevaba a ninguna parte: ahora lleva al mapa y muestra esa pasada.
// El eje vertical se ajusta a lo que queda a la vista. Sólo con ratón: en el celular el arrastre desplaza la página.
// Prueba: tests/test_zoom_y_clic_al_mapa_s254.py
(function (raiz) {
  "use strict";
  const MINIMO_PX = 8;

  // Entre dos posiciones en píxeles, el tramo del eje; null si el arrastre fue un clic o salió vacío.
  function tramo(escala, x0, x1) {
    if (Math.abs(x1 - x0) <= MINIMO_PX) return null;
    const a = escala.getValueForPixel(Math.min(x0, x1)), b = escala.getValueForPixel(Math.max(x0, x1));
    return Number.isFinite(a) && Number.isFinite(b) && b > a ? { min: a, max: b } : null;
  }

  // Techo del eje lineal con lo visible; null si en el tramo no hay ningún valor.
  function techo(datasets, t) {
    let m = 0;
    for (const d of datasets) if (!d.hidden) for (const p of d.data || []) if (p && p.x >= t.min && p.x <= t.max && p.y > m) m = p.y;
    return m > 0 ? m * 1.15 : null;
  }

  function aplicar(chart, t) {
    const sc = chart.options.scales, tg = chart.options.plugins && chart.options.plugins.tarjetaGrafico;
    if (!chart.$zoomPrevio) chart.$zoomPrevio = { xmin: sc.x.min, xmax: sc.x.max, ymax: sc.y.max, pasadas: tg && tg.pasadas };
    sc.x.min = t.min; sc.x.max = t.max;
    if (sc.y.type !== "logarithmic" && !sc.y.reverse) { const h = techo(chart.data.datasets, t); if (h != null) sc.y.max = h; }
    if (tg) tg.tramo = true;   // los rótulos dicen «del tramo», no «última»
    if (tg && chart.$zoomPrevio.pasadas) tg.pasadas = chart.$zoomPrevio.pasadas.filter(p => p.t >= t.min && p.t <= t.max);   // rótulos de máxima y última: sólo lo visible
    chart.update("none");
  }

  function volver(chart) {
    const p = chart.$zoomPrevio;
    if (!p) return;
    const sc = chart.options.scales;
    sc.x.min = p.xmin; sc.x.max = p.xmax; sc.y.max = p.ymax;
    if (p.pasadas) { chart.options.plugins.tarjetaGrafico.pasadas = p.pasadas; chart.options.plugins.tarjetaGrafico.tramo = false; }
    chart.$zoomPrevio = null;
    chart.update("none");
  }

  const plugin = {
    id: "zoomSerie",
    afterInit(chart) {
      const c = chart.canvas;
      if (!c || !c.addEventListener) return;
      const x = e => e.clientX - c.getBoundingClientRect().left;
      const h = {
        pointerdown(e) {
          chart.$arrastro = false;
          const a = chart.chartArea;
          if (e.pointerType === "mouse" && e.button === 0 && a && x(e) >= a.left && x(e) <= a.right) chart.$sel = { x0: x(e), x1: x(e) };
        },
        pointermove(e) { if (chart.$sel) { chart.$sel.x1 = x(e); chart.draw(); } },
        pointerup() {
          const s = chart.$sel;
          if (!s) return;
          chart.$sel = null;
          const t = tramo(chart.scales.x, s.x0, s.x1);
          if (Math.abs(s.x1 - s.x0) > MINIMO_PX) chart.$arrastro = true;   // el «click» que sigue no es un clic en un punto
          if (t) aplicar(chart, t); else chart.draw();
        },
        pointerleave() { if (chart.$sel) h.pointerup(); },
        dblclick() { volver(chart); },
      };
      for (const k in h) c.addEventListener(k, h[k]);
      chart.$zoomOyentes = h;
      c.title = "Arrastra para acercar un tramo; doble clic para volver";
    },
    afterDraw(chart) {
      const s = chart.$sel, a = chart.chartArea;
      if (!s) return;
      const ctx = chart.ctx;
      ctx.save();
      ctx.fillStyle = "rgba(79,195,247,0.18)";
      ctx.fillRect(Math.max(a.left, Math.min(s.x0, s.x1)), a.top, Math.min(Math.abs(s.x1 - s.x0), a.right - a.left), a.bottom - a.top);
      ctx.restore();
    },
    beforeDestroy(chart) {
      for (const k in chart.$zoomOyentes || {}) chart.canvas.removeEventListener(k, chart.$zoomOyentes[k]);
    },
  };

  // Lleva el mapa del volcán a la pasada tocada en la serie. refs = window._mapRefs de index.html.
  function verEnMapa(refs, r, mapaEl) {
    if (!refs || !refs.map || !r) return false;
    const marca = refs.markers && refs.markers.get(r.datetime_utc + "|" + r.sensor);
    const caja = refs.medir ? refs.medir(r) : null;
    const lat = r.final_hotspot_lat, lon = r.final_hotspot_lon;
    const pos = marca ? marca.getLatLng() : lat != null && lon != null ? [lat, lon] : null;
    if (caja && pos) refs.map.fitBounds(caja.extend(pos).pad(0.4), { maxZoom: 15 });
    else if (caja) refs.map.fitBounds(caja.pad(0.4), { maxZoom: 15 });
    else if (pos) refs.map.setView(pos, 14);
    if (marca) marca.openPopup();
    if (mapaEl) mapaEl.scrollIntoView({ behavior: "smooth", block: "center" });
    return !!(marca || caja || pos);
  }

  const api = { tramo, techo, aplicar, volver, plugin, verEnMapa };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.ZoomSerie = api;
})(typeof window !== "undefined" ? window : this);
