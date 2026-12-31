// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: dibuja los ejes, las franjas de nivel y los rótulos del gráfico de las tarjetas del mosaico.
//
// POR QUÉ (S229, maqueta aprobada por Nicolás el 2026-12-16). La tarjeta mostraba los puntos sin ejes: se veía la forma
// de la actividad, no cuánta potencia ni qué día. El tablero Mirova-v1, que el turno ya usa, trae ejes, escala lineal o
// logarítmica, una forma por sensor, franjas de nivel y los rótulos de la máxima y de la última. Este módulo da eso a las
// tarjetas, con dos diferencias a propósito:
//   - el color y la forma del punto dicen el sensor, como en la página del volcán (S243; antes el color era la distancia);
//   - las franjas usan los colores de nivel del tablero, que desde S243 son los de MIROVA (aprobado por Nicolás el 2026-12-27).
// En logarítmica todas las tarjetas comparten el eje (0,005 a 150 MW), así se comparan de un vistazo; sólo se estira si
// un volcán se sale. El cero no existe en esa escala: una pasada sin calor no lleva punto en ninguna de las dos.
// Prueba: tests/test_tarjeta_grafico_s229.py

(function (raiz) {
  "use strict";

  const DIA_MS = 86400000;
  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  // Mismos cortes que LEVELS de las vistas (la prueba exige que coincidan); el color, el de la etiqueta de cada nivel.
  const NIVELES = [
    { desde: 0, hasta: 1, clave: "vlow", rotulo: "Muy bajo", rgb: "219,228,238" },
    { desde: 1, hasta: 10, clave: "low", rotulo: "Bajo", rgb: "46,204,64" },
    { desde: 10, hasta: 100, clave: "mod", rotulo: "Moderado", rgb: "255,220,0" },
    { desde: 100, hasta: 1000, clave: "high", rotulo: "Alto", rgb: "255,133,27" },
    { desde: 1000, hasta: Infinity, clave: "vhigh", rotulo: "Muy alto", rgb: "255,65,54" },
  ];
  const FAMILIAS = ["VIIRS 375", "VIIRS 750", "MODIS"];
  const FORMA = { "VIIRS 375": "rect", "VIIRS 750": "circle", "MODIS": "triangle" };
  const COLOR = { "VIIRS 375": "#e91e63", "VIIRS 750": "#00bcd4", "MODIS": "#ff8c00" };   // los de EVOL_SERIES de index.html
  const LOG_MIN = 0.005, LOG_MAX = 150;

  function familia(sensor) {
    const s = String(sensor || "");
    return s.startsWith("MODIS") ? "MODIS" : s.includes("750") ? "VIIRS 750" : "VIIRS 375";
  }

  function familiaDe(pasada) { return familia(pasada && pasada.rec && pasada.rec.sensor); }

  // Paso redondo (1, 2 o 5 por una potencia de diez) que reparte `max` en unas `n` marcas.
  function paso(max, n) {
    const e = max / n, p = Math.pow(10, Math.floor(Math.log10(e)));
    for (const k of [1, 2, 5, 10]) if (k * p >= e * (1 - 1e-9)) return k * p;
    return 10 * p;
  }

  // Eje Y: {min, max, marcas}. En lineal deja un tercio de aire sobre la máxima, donde van los rótulos.
  function ejeY(valores, log) {
    const v = (valores || []).filter(x => x > 0);
    const maxV = v.length ? Math.max(...v) : 0;
    if (log) {
      const min = v.length ? Math.min(LOG_MIN, Math.min(...v) * 0.8) : LOG_MIN, max = Math.max(LOG_MAX, maxV * 1.5);
      const marcas = [];
      for (let e = Math.ceil(Math.log10(min) - 1e-9); Math.pow(10, e) <= max; e++) marcas.push(Number(Math.pow(10, e).toPrecision(1)));
      return { min, max, marcas };
    }
    const tope = Math.max(maxV * 1.35, 0.2), s = paso(tope, 4), n = Math.ceil(tope / s - 1e-9);
    return { min: 0, max: Number((n * s).toPrecision(6)), marcas: Array.from({ length: n + 1 }, (_, i) => Number((i * s).toPrecision(6))) };
  }

  // Eje X: marcas repartidas entre t0 y t1, con el día de Chile; sobre 200 días, mes y año. S242: `marcas` son los instantes
  // de Periodo.marcasEje, para que cada fecha quede sobre una línea de la rejilla; el mes se lee doce horas después porque la
  // línea va a las 00:00 UTC del día 1, que en Chile es todavía el mes anterior.
  function ejeX(t0, t1, n, marcas) {
    const largo = t1 - t0 > 200 * DIA_MS;
    const f = new Intl.DateTimeFormat("es-CL", { timeZone: "America/Santiago", day: "numeric", month: "numeric", year: "numeric" });
    return (marcas || Array.from({ length: n + 1 }, (_, i) => t0 + (t1 - t0) * i / n)).map(t => {
      const p = f.formatToParts(new Date(marcas && largo ? t + DIA_MS / 2 : t)), g = k => +p.find(x => x.type === k).value;
      return { value: t, label: largo ? MESES[g("month") - 1] + " " + String(g("year")).slice(2) : g("day") + " " + MESES[g("month") - 1] };
    });
  }

  // La máxima (la más nueva si empatan) y la última de las pasadas a la vista. S235: con dos sensores en el mismo minuto,
  // la última es la más fuerte, como el número de la tarjeta (latestVRP); antes el rótulo podía decir otra cifra.
  function maximaYUltima(pasadas) {
    if (!pasadas || !pasadas.length) return null;
    let max = pasadas[0], ult = pasadas[0];
    for (const p of pasadas) { if (p.v >= max.v) max = p; if (p.t > ult.t || (p.t === ult.t && p.v >= ult.v)) ult = p; }
    return { max, ult };
  }

  // S239 (aprobado por Nicolás el 2026-12-25): `numero` = {t, v} de la detección del número grande de la tarjeta. POR QUÉ: si
  // la última del gráfico es esa misma, sus MW ya están arriba en grande y el rótulo sólo agrega la distancia; si es más vieja
  // que las 48 h de la tarjeta (o hay sensores apagados), los MW son el dato y se escriben. En la vista ampliada no hay número
  // grande: no se pasa `numero` y van siempre.
  function rotulos(pasadas, fmt, numero) {
    const m = maximaYUltima(pasadas);
    if (!m) return [];
    const km = p => (p.dist == null ? "" : " · " + p.dist.toFixed(1).replace(".", ",") + " km" + (p.desde ? " " + p.desde : ""));   // S243: desde dónde se mide
    const txt = p => fmt(p.v) + " MW" + km(p);
    const arriba = !!numero && numero.t === m.ult.t && numero.v === m.ult.v;
    const txtUlt = titulo => (arriba ? titulo + km(m.ult) : titulo + ": " + txt(m.ult));
    if (m.max === m.ult) return [{ p: m.max, texto: txtUlt("MÁX. Y ÚLTIMA"), color: "#58a6ff" }];
    return [{ p: m.max, texto: "MÁX.: " + txt(m.max), color: "#58a6ff" }, { p: m.ult, texto: txtUlt("ÚLTIMA"), color: "#f0883e" }];
  }

  // Historia más lo reciente, por (hora, sensor); en un choque gana lo reciente, que es la lectura más nueva.
  function unir(historia, reciente) {
    const r = reciente || [], clave = x => x.datetime_utc + "|" + x.sensor, hay = new Set(r.map(clave));
    return (historia || []).filter(x => x && !hay.has(clave(x))).concat(r);
  }

  // Filas del CSV de una tarjeta: las pasadas nocturnas con calor que muestra el gráfico, una por fila.
  function filasCsv(pasadas, volcan, serie, nombreSensor) {
    const nicanor = (pasadas || []).some(p => p.rec && p.rec._crater);   // S246: esa distancia no es la del archivo guardado; la columna dice desde dónde mide
    return [["volcan", "serie", "fecha_utc", "sensor", "vrp_mw", nicanor ? "dist_crater_nicanor_km" : "distancia_km"]].concat((pasadas || []).map(p =>
      [volcan, serie, new Date(p.t).toISOString().slice(0, 16).replace("T", " "), nombreSensor(p.rec && p.rec.sensor), p.v, p.dist == null ? "" : p.dist]));
  }

  // Elige dónde va la caja de un rótulo: cerca de su punto, dentro del gráfico, sin pisar otra caja y tapando lo menos
  // posible. Devuelve [x, y] o null. `puntos` y `cajas` en píxeles; `a` es el área del gráfico.
  function lugarRotulo(px, py, w, h, a, puntos, cajas) {
    const acota = x => Math.min(Math.max(x, a.left + 2), a.right - w - 2);
    let mejor = null;
    for (const dy of [-30, 30, -50, 50, -72, 72]) for (const dx of [0, -w * 0.65, w * 0.65, -w * 1.2, w * 1.2]) {
      const X = acota(acota(px - w / 2) + dx), Y = py + dy - h / 2;
      if (Y < a.top + 2 || Y + h > a.bottom - 2) continue;
      if (cajas.some(b => X < b[0] + b[2] + 3 && X + w + 3 > b[0] && Y < b[1] + b[3] + 3 && Y + h + 3 > b[1])) continue;
      const tapa = puntos.filter(k => k[0] > X - 4 && k[0] < X + w + 4 && k[1] > Y - 4 && k[1] < Y + h + 4).length;
      const costo = tapa * 10 + Math.abs(dy) / 10 + Math.abs(dx) / 12 + (Y < a.top + 28 ? 6 : 0);   // arriba van «sin Terra» y las marcas del cráter
      if (!mejor || costo < mejor[0]) mejor = [costo, X, Y];
    }
    return mejor ? [mejor[1], mejor[2]] : null;
  }

  // Dibuja `lista` ({p: {t, v}, texto, color}) como cajas con flecha, sin pisar `ocupadas0` ([x, y, ancho, alto]) y tapando
  // lo menos posible de `puntos`. S242: función aparte, la usa también la evolución de la página del volcán (evol_lectura.js).
  function dibujarRotulos(c, lista, puntos, ocupadas0) {
    const a = c.chartArea, x = c.scales.x, y = c.scales.y, ctx = c.ctx; ctx.save();
    const pl = ((c.options || {}).plugins || {}).tarjetaGrafico || {};   // S246: la letra la fija el mosaico; las otras vistas, como antes
    const alto = a.bottom - a.top < 150 ? 10 : pl.letra || 11, h = alto + 7;
    ctx.font = "600 " + alto + "px 'Segoe UI', sans-serif"; ctx.textBaseline = "middle"; ctx.textAlign = "left";
    // Ubica todos los rótulos partiendo de las cajas ocupadas `base`; devuelve [{r, px, py, w, X, Y}] de los que caben.
    const ubicar = (base, orden = lista) => {
      const ocupadas = base.slice(), res = [];
      for (const r of orden) {
        const px = x.getPixelForValue(r.p.t), py = y.getPixelForValue(r.p.v), w = ctx.measureText(r.texto).width + 10;
        const lugar = lugarRotulo(px, py, w, h, a, puntos, ocupadas);
        if (!lugar) continue;
        ocupadas.push([lugar[0], lugar[1], w, h]); res.push({ r, px, py, w, X: lugar[0], Y: lugar[1] });
      }
      return res;
    };
    // S230 (verificador de #1375): si esquivando el cese cabe un rótulo menos (tarjeta baja), se ubican como antes:
    // un rótulo que roza «sin Terra» es mejor que una máxima sin rótulo.
    let ubicados = ubicar(ocupadas0);
    if (ocupadas0.length) { const sinCese = ubicar([]); if (sinCese.length > ubicados.length) ubicados = sinCese; }
    // S248 (sólo el mosaico): en un gráfico bajo, la caja que va primero puede dejar sin lugar a la otra, o la otra queda sobre
    // su punto. Se prueba también en el orden inverso y se deja el que muestra más rótulos y tapa menos puntos rotulados.
    if (pl.letra && lista.length > 1) {
      const falta = u => 10 * (lista.length - u.length) + lista.filter(r => { const px = x.getPixelForValue(r.p.t), py = y.getPixelForValue(r.p.v);
        return u.some(b => px > b.X && px < b.X + b.w && py > b.Y && py < b.Y + h); }).length;
      if (falta(ubicados)) for (const base of [ocupadas0, []]) { const otro = ubicar(base, lista.slice().reverse()); if (falta(otro) < falta(ubicados)) ubicados = otro; }
    }
    // S248: en el mosaico van primero las flechas y encima las cajas, para que una flecha larga no tache el texto de la otra.
    const partes = pl.letra ? ["flecha", "caja"] : ["todo"];
    for (const parte of partes) for (const { r, px, py, w, X, Y } of ubicados) {
      if (parte !== "caja") {
        const bx = Math.min(Math.max(px, X + 6), X + w - 6), by = Y > py ? Y : Y + h;
        const an = Math.atan2(py - by, px - bx), ex = px - 6 * Math.cos(an), ey = py - 6 * Math.sin(an);
        ctx.strokeStyle = ctx.fillStyle = "#fff"; ctx.lineWidth = 1.2;
        ctx.beginPath(); ctx.moveTo(bx, by); ctx.lineTo(ex, ey); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(ex, ey); ctx.lineTo(ex - 6 * Math.cos(an - 0.5), ey - 6 * Math.sin(an - 0.5));
        ctx.lineTo(ex - 6 * Math.cos(an + 0.5), ey - 6 * Math.sin(an + 0.5)); ctx.fill();
      }
      if (parte === "flecha") continue;
      ctx.lineWidth = 1.2; ctx.fillStyle = "rgba(8,14,28,0.9)"; ctx.strokeStyle = r.color;
      ctx.fillRect(X, Y, w, h); ctx.strokeRect(X, Y, w, h);
      ctx.fillStyle = "#fff"; ctx.fillText(r.texto, X + 5, Y + h / 2 + 0.5);
    }
    ctx.restore();
  }

  // Plugin de Chart.js; opciones en options.plugins.tarjetaGrafico: {pasadas, fmt, vacio, numero}.
  const plugin = {
    id: "tarjetaGrafico",
    beforeDatasetsDraw(c, args, o) {
      const a = c.chartArea, y = c.scales && c.scales.y;
      if (!a || !y || !o || !o.pasadas) return;
      const ctx = c.ctx; ctx.save();
      for (const n of NIVELES) {
        // «Muy bajo» va sin franja, como en la página del volcán (S243): en blanco apagaba los puntos de casi todas las tarjetas.
        if (n.desde === 0 || n.desde >= y.max || n.hasta <= y.min) continue;
        const arriba = y.getPixelForValue(Math.min(n.hasta, y.max)), abajo = y.getPixelForValue(Math.max(n.desde, y.min));
        ctx.fillStyle = "rgba(" + n.rgb + ",0.12)"; ctx.fillRect(a.left, arriba, a.right - a.left, abajo - arriba);
      }
      ctx.restore();
    },
    afterDatasetsDraw(c, args, o) {
      const a = c.chartArea, x = c.scales && c.scales.x, y = c.scales && c.scales.y;
      if (!a || !x || !y || !o || !o.pasadas) return;
      const ctx = c.ctx; ctx.save();
      if (!o.pasadas.length) {
        if (o.vacio) {
          ctx.fillStyle = "#b8c7d8"; ctx.font = ((o.letra || 11) + 1) + "px 'Segoe UI', sans-serif"; ctx.textAlign = "center";
          ctx.fillText(o.vacio, (a.left + a.right) / 2, (a.top + a.bottom) / 2);
        }
        ctx.restore(); return;
      }
      // S230: los rótulos «sin Terra» y «sin Suomi NPP» (cese_plataformas.js) entran como cajas ya ocupadas, para que la
      // máxima o la última no se escriban encima; antes sólo pagaban un costo por ir arriba y a veces lo rozaban.
      const raizG = typeof window !== "undefined" ? window : globalThis;
      const ceses = raizG.CesePlataformas && raizG.CesePlataformas.cajasRotulos ? raizG.CesePlataformas.cajasRotulos(c) : [];
      const lista = rotulos(o.pasadas, o.fmt || (v => v > 0 && v < 0.005 ? "<0,01" : v.toFixed(2).replace(".", ",")), o.numero)
        .map(r => (o.tramo ? Object.assign({}, r, { texto: r.texto.replace(/^(MÁX\. Y ÚLTIMA|MÁX\.|ÚLTIMA)/, "$1 DEL TRAMO") }) : r));   // S254: con zoom (zoom_serie.js) son las del tramo
      // S248: los puntos rotulados pesan más que el resto: la caja de la última no debe tapar el punto de la máxima, ni al revés.
      const pts = o.pasadas.concat(...lista.map(r => Array(5).fill(r.p)));
      dibujarRotulos(c, lista, pts.map(p => [x.getPixelForValue(p.t), y.getPixelForValue(p.v)]), ceses);
      ctx.restore();
    },
  };

  // Símbolo de la leyenda, con la misma forma y color del gráfico.
  function iconoForma(fam) {
    const s = { "VIIRS 375": '<rect x="1" y="1" width="8" height="8"/>', "VIIRS 750": '<circle cx="5" cy="5" r="4"/>',
                "MODIS": '<path d="M5 0.5L10 9.5H0z"/>' }[fam] || "";
    return '<svg width="10" height="10" viewBox="0 0 10 10" fill="' + (COLOR[fam] || "currentColor") + '" aria-hidden="true">' + s + "</svg>";
  }

  const TarjetaGrafico = { NIVELES, FAMILIAS, FORMA, COLOR, familia, familiaDe, ejeY, ejeX, maximaYUltima, rotulos, unir, filasCsv, lugarRotulo, dibujarRotulos, plugin, iconoForma };
  if (typeof module !== "undefined" && module.exports) module.exports = TarjetaGrafico;
  else raiz.TarjetaGrafico = TarjetaGrafico;
})(typeof window !== "undefined" ? window : this);
