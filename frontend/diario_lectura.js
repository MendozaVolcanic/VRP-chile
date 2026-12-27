// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: decide el alto del eje y el símbolo de las pasadas de día en la «Revisión por fecha» (diario.html).
//
// POR QUÉ (S242, aprobado por Nicolás el 2026-12-27). La página compara nuestra noche con la de MIROVA, y el calor nocturno de
// casi todos los volcanes está bajo 1 MW. Una sola pasada de día, que puede traer reflejo solar, llega a decenas de MW y con el
// eje a su medida la noche entera quedaba como una línea plana. Ahora el eje lineal lo fija la noche; un sol más alto queda en
// el borde de arriba, como triángulo, con su cifra escrita y completa en el globo. En escala logarítmica cabe todo y no se toca.
// Con muchas pasadas de día (Nevados de Chillán) el sol grande tapaba las barras: pasa a un punto ámbar detrás de ellas.
// Prueba: tests/test_diario_lectura_s242.py

(function (raiz) {
  "use strict";

  const AMBAR = "#ffc400";
  const MUCHOS = 25;   // pasadas de día de una serie desde las que el sol grande tapa las barras

  // Techo redondo sobre la noche (con un cuarto de aire); undefined sin nada de noche: ahí el eje lo pone Chart.js.
  function topeNoche(datasets) {
    let m = 0;
    for (const d of datasets || []) if (!d.mirovaDia) for (const p of d.data) if (p && p.y > m) m = p.y;
    if (!(m > 0)) return undefined;
    const t = m * 1.25, e = Math.pow(10, Math.floor(Math.log10(t)));
    return Number(([1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].find(k => k * e >= t * (1 - 1e-9)) * e).toPrecision(3));
  }

  const valor = p => (p.real != null ? p.real : p.y);

  // Lleva al borde los soles que pasan de `tope` (guarda la cifra en `real`); sin tope los devuelve a su lugar.
  function acotar(datasets, tope) {
    for (const d of datasets || []) if (d.mirovaDia) for (const p of d.data) {
      const v = valor(p);
      if (tope != null && v > tope) { p.real = v; p.y = tope; } else { p.y = v; delete p.real; }
    }
  }

  // Símbolo de las series de día: `solDe(d)` da el estilo de siempre de esa serie. Lleno, nuestro; hueco, de MIROVA.
  function vestir(datasets, solDe) {
    for (const d of datasets || []) {
      if (!d.mirovaDia) continue;
      const chico = d.data.length > MUCHOS, sol = solDe(d);
      const enBorde = c => !!(c && c.raw && c.raw.real != null);
      d.pointStyle = c => (enBorde(c) ? "triangle" : chico ? "circle" : sol(c));
      d.pointRadius = c => (enBorde(c) ? 5 : chico ? 2.3 : 8);
      d.pointHoverRadius = c => (enBorde(c) ? 7 : chico ? 5 : 9);
      d.pointBackgroundColor = c => (enBorde(c) || d.diurnaPropia ? AMBAR : "rgba(0,0,0,0)");
      d.pointBorderColor = AMBAR; d.pointBorderWidth = 1; d.clip = 8;
      if (chico) d.order = 9;   // detrás de barras y triángulos
    }
  }

  function texto(v) { return "☀ " + v.toFixed(v < 10 ? 1 : 0).replace(".", ","); }

  // Cifras de los soles del borde: de mayor a menor, sin encimarse; la que no cabe queda en el globo de su triángulo.
  const plugin = {
    id: "diarioLectura",
    afterDatasetsDraw(c) {
      const a = c.chartArea, ctx = c.ctx, out = [], puestos = [];
      if (!a) return;
      c.data.datasets.forEach((d, i) => {
        if (!d.mirovaDia || !c.isDatasetVisible(i)) return;
        const m = c.getDatasetMeta(i).data;
        d.data.forEach((p, j) => { if (p.real != null && m[j]) out.push([m[j].x, p.real]); });
      });
      if (!out.length) return;
      ctx.save(); ctx.font = "600 10px 'Segoe UI', sans-serif"; ctx.textAlign = "center"; ctx.textBaseline = "top"; ctx.fillStyle = AMBAR;
      for (const [x, v] of out.sort((p, q) => q[1] - p[1])) {
        const px = Math.min(Math.max(x, a.left + 18), a.right - 18);
        if (puestos.some(q => Math.abs(q - px) < 38)) continue;
        puestos.push(px); ctx.fillText(texto(v), px, a.top + 8);
      }
      ctx.restore();
    },
  };

  const api = { MUCHOS, topeNoche, valor, acotar, vestir, texto, plugin };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.DiarioLectura = api;
})(typeof window !== "undefined" ? window : globalThis);
