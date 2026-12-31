// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: rotula y ordena lo que ya dibuja el gráfico de evolución de la página del volcán (index.html).
//
// POR QUÉ (S242, aprobado por Nicolás el 2026-12-27). El calor de un volcán chileno casi siempre está bajo 10 MW y con el
// eje hasta 100.000 MW la variación de una noche a otra quedaba aplastada al pie; en un año los palitos de cientos de
// pasadas y los soles se tapaban entre ellos; y las rayas de «se midió y no había calor» y «no se pudo medir», que son las
// que dicen si un hueco es calma o falta de dato, iban pegadas al techo sin nombre. Este módulo pone:
//   - los rótulos de la máxima y la última detección de la noche (con la flecha de las tarjetas del mosaico);
//   - cuánto se atenúan los palitos y los soles según el largo de la ventana (nada en 1 mes);
//   - el lugar y la clave de las dos filas de pasadas, bajo las fechas y junto a la franja de nubes.
// Prueba: tests/test_evol_lectura_s242.py

(function (raiz) {
  "use strict";

  // Px bajo el eje de fechas: la franja de nubes (nubes.js) usa los 10 de más abajo; encima van las dos filas de pasadas.
  const FILAS = [{ rotulo: "no midió", desdeAbajo: 22 }, { rotulo: "sin calor", desdeAbajo: 34 }];   // el índice es EVOL_FILA_MARCA
  const ALTO_FILA = 8, MARGEN_ABAJO = 42;
  const MARGEN_NIVELES = 62;   // px a la derecha, donde van los nombres de nivel sin chocar con los datos

  // Cómo se dibuja una ventana de `dias`: opacidad del palito, radio del punto y si el sol va como punto chico. POR QUÉ: en
  // un mes caben el palito y el sol de cada pasada, como en MIROVA; en un año son más de mil y uno tapa a los otros.
  function estilo(dias) {
    return dias > 200 ? { palito: 0.16, radio: 2.2, solChico: true } : dias > 45 ? { palito: 0.4, radio: 2.6, solChico: true }
      : { palito: 1, radio: 2.8, solChico: false };
  }

  // Rótulos: [{p, texto, color}]. `pts` son las pasadas dibujadas ({t, y, dia, enCrater, cnm}); o = {incluirLejanas, maxCaja
  // (el número de la caja «VRP máximo»), tCaja (la hora de la última con calor que ya dice el recuadro), fecha(ms), aviso,
  // censurado(v)}. POR QUÉ «de noche»: las de día pueden llevar reflejo solar y a veces son más altas; sin decirlo, la flecha
  // parecería equivocada. La cifra no se repite si ya está escrita en la página; los avisos de lectura sí van.
  function rotulos(TG, pts, o) {
    const deNoche = (pts || []).filter(p => !p.dia && p.y > 0 && (p.enCrater || o.incluirLejanas)).map(p => ({ t: p.t, v: p.y, p }));
    const m = TG.maximaYUltima(deNoche);
    if (!m) return [];
    const mw = v => v.toFixed(2);
    const cifra = (q, yaEsta) => (yaEsta ? "" : " " + (q.v < 0.005 ? "<0,01" : mw(q.v).replace(".", ",")) + " MW") + (o.censurado && o.censurado(q.v) ? " (tope)" : "") +
      (q.p.cnm && o.aviso ? " " + o.aviso : "");
    const enCaja = o.maxCaja > 0 && mw(o.maxCaja) === mw(m.max.v), enRecuadro = m.ult.t === o.tCaja;
    if (m.max === m.ult) return [{ p: m.max, texto: "MÁX. Y ÚLTIMA DE NOCHE" + cifra(m.max, enCaja || enRecuadro), color: "#58a6ff" }];
    return [{ p: m.max, texto: "MÁX. DE NOCHE" + cifra(m.max, enCaja) + " · " + o.fecha(m.max.t), color: "#58a6ff" },
            { p: m.ult, texto: "ÚLTIMA DE NOCHE" + cifra(m.ult, enRecuadro), color: "#f0883e" }];
  }

  const plugin = {
    id: "evolLectura",
    afterDatasetsDraw(c, args, o) {
      const TG = raiz.TarjetaGrafico, a = c.chartArea, x = c.scales && c.scales.x, y = c.scales && c.scales.y;
      if (!TG || !o || !o.fecha || !a || !x || !y) return;
      // Los puntos se leen de las series encendidas: una apagada en la leyenda no lleva flecha. No van en las opciones, porque
      // Chart.js las envuelve y un punto envuelto ya no es igual al de la serie (así la flecha no aparecía en la página).
      const juntos = new Set();
      c.data.datasets.forEach((d, i) => { if (c.isDatasetVisible(i)) for (const q of d.data) if (q.p && q.p.t >= x.min && q.p.t <= x.max) juntos.add(q.p); });
      const pts = [...juntos];
      const ceses = raiz.CesePlataformas && raiz.CesePlataformas.cajasRotulos ? raiz.CesePlataformas.cajasRotulos(c) : [];
      const ahora = o.ahoraMs != null ? [[x.getPixelForValue(o.ahoraMs) - 38, a.top, 38, 14]] : [];
      // «Ampliar» tapa la caja y el recuadro donde está escrita la cifra: ahí el rótulo la dice.
      const sola = c.canvas && c.canvas.closest && c.canvas.closest(".vg-ampliado");
      TG.dibujarRotulos(c, rotulos(TG, pts, sola ? Object.assign({}, o, { maxCaja: 0, tCaja: null }) : o).map(r => (c.$zoomPrevio ? Object.assign({}, r, { texto: r.texto.replace(" DE NOCHE", " DE NOCHE DEL TRAMO") }) : r)), pts.map(p => [x.getPixelForValue(p.t), y.getPixelForValue(p.y)]), ceses.concat(ahora));
    },
  };

  // Clave de las dos filas, a la vista bajo el gráfico. `color` es EVOL_COLOR_MARCA de index.html.
  function clave(doc, color) {
    const d = doc.createElement("div"); d.className = "evol-pasadas";
    const txt = t => { const s = doc.createElement("span"); s.textContent = t; d.appendChild(s); };
    const muestra = (k, t) => { const s = doc.createElement("span"), i = doc.createElement("i"); i.style.background = color[k]; s.appendChild(i); s.appendChild(doc.createTextNode(t)); d.appendChild(s); };
    txt("Una raya por pasada. Sin calor:"); muestra("nada", "se midió y no había"); muestra("no_publicada", "calor no publicado");
    txt("No midió:"); muestra("sin_datos", "sin datos"); muestra("reflejo", "reflejo solar"); muestra("no_medido", "cráter no medido");
    d.title = "Un hueco sin palitos puede ser calma (raya gris), una pasada que no pudo medir (raya de color en «no midió») o una noche nublada (franja de nubes).";
    return d;
  }

  const api = { FILAS, ALTO_FILA, MARGEN_ABAJO, MARGEN_NIVELES, estilo, rotulos, plugin, clave };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.EvolLectura = api;
})(typeof window !== "undefined" ? window : globalThis);
