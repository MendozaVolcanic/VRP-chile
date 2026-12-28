// cese_plataformas.js (S159): aviso al operador del cese de Suomi NPP (NASA, 2026-11-02 13:00 UTC).
// S178: el aviso de texto se quitó por encargo; queda la línea vertical (ver el final del archivo).
//
// POR QUÉ: VIIRS vuela en tres satélites (Suomi NPP, NOAA-20 y NOAA-21) que pasan sobre Chile de noche en un racimo
// de una a dos horas. Desde el cese quedan dos: cada noche hay una mirada menos al volcán, y una anomalía débil que a
// veces se ve y a veces no (nube fina, ángulo de visión, píxel que parte el foco) tiene menos probabilidad de
// publicarse. El pipeline no se entera (cero gránulos se lee como «no hubo pasada»), las series «VIIRS SNPP» salen de
// la leyenda sin mensaje y la tendencia tiene un tercio menos de puntos VIIRS por noche. Sin aviso, eso se lee como un
// cambio del volcán. Este módulo no cambia ningún dato ni el criterio de publicación.
//
// UN SOLO LUGAR, como cambio_detector.js: la fecha vive acá y no copiada en las tres vistas (A102). La misma fecha
// vive en scripts/ceses_esperados.json para la vigilancia por plataforma; tests/test_cese_plataformas_s159.py exige
// que coincidan. Si NASA mueve la fecha, se cambia en los dos.
//
// CUÁNDO SE VE: antes del cese, como aviso previo en futuro (el operador sabe desde ya que la serie va a cambiar y
// por qué; NASA lo anunció con fecha y hora). Desde el cese, en pasado, durante DIAS_AVISO_DESPUES días: la vista
// diaria muestra la tendencia de 90 días, así que pasado ese plazo ninguna serie de esa vista cruza la fecha. La línea
// vertical se queda para siempre, porque sólo aparece cuando la fecha cae dentro del rango que se mira.
//
// ZONA HORARIA: el corte compara milisegundos UTC (Date.now() contra Date.parse de una fecha con Z), y la fecha se
// escribe con getUTC*, así que no depende de la hora local del computador del operador (el proyecto ya tuvo un bug de
// zona horaria en el frontend).
//
// comparacion.html NO lleva este aviso: es una vista de preview («no es el dashboard live»), igual que no lleva
// mirovaEqVrp.
(function (raiz) {
  "use strict";

  const PLATAFORMA = "Suomi NPP";
  const CESE_UTC = "2026-11-02T13:00:00Z";
  const FUENTE_URL = "https://www.earthdata.nasa.gov/data/alerts-outages/reminder-suomi-npp-observations-cease-november-2-2026";
  const DIAS_AVISO_DESPUES = 90;
  // S202: todos los ceses de scripts/ceses_esperados.json, con la misma fecha y fuente (la prueba
  // tests/test_cese_terra_s202.py exige que coincidan). Terra: NASA anunció el fin de sus observaciones el 2026-12-01
  // sin hora; S202 tomó las 00:00, pero ese día Terra observó hasta las 15:50 UTC (CMR) y MIROVA publicó con ella
  // (issue #1173): desde S209, las 16:00 UTC del 1-dic. Desde entonces MODIS sigue sólo con Aqua.
  const CESES = [
    { plataforma: PLATAFORMA, utc: CESE_UTC, fuente: FUENTE_URL },
    { plataforma: "Terra", utc: "2026-12-01T16:00:00Z",
      fuente: "https://www.earthdata.nasa.gov/data/alerts-outages/new-terra-observations-cease-december-1-2026" },
  ];

  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  const COLOR = "#8ec5ff";
  const DIA_MS = 86400000;

  function ms(utc) {
    if (utc == null) return null;
    const t = Date.parse(String(utc));
    return isNaN(t) ? null : t;
  }

  function dia(t) {
    const d = new Date(t);
    return d.getUTCDate() + " " + MESES[d.getUTCMonth()] + " " + d.getUTCFullYear();
  }

  function hora(t) {
    const d = new Date(t);
    return String(d.getUTCHours()).padStart(2, "0") + ":" + String(d.getUTCMinutes()).padStart(2, "0");
  }

  // Texto del aviso para el instante `ahoraMs` (milisegundos UTC), o null si ya pasó el plazo.
  function textoAviso(ahoraMs, ceseUtc) {
    const c = ms(ceseUtc === undefined ? CESE_UTC : ceseUtc);
    if (c == null || ahoraMs == null || isNaN(ahoraMs)) return null;
    if (ahoraMs >= c + DIAS_AVISO_DESPUES * DIA_MS) return null;
    const fecha = dia(c), h = hora(c);
    if (ahoraMs < c) {
      return "Aviso de NASA: el satélite " + PLATAFORMA + " dejará de entregar datos el " + fecha + " a las " + h +
        " UTC. Desde entonces VIIRS (375 m y 750 m) seguirá sólo con NOAA-20 y NOAA-21: habrá una pasada VIIRS menos " +
        "por noche (dos en vez de tres). Las series anteriores no cambian.";
    }
    return "Desde el " + fecha + " a las " + h + " UTC, el satélite " + PLATAFORMA + " dejó de entregar datos " +
      "(aviso de NASA). VIIRS (375 m y 750 m) sigue con NOAA-20 y NOAA-21: hay una pasada VIIRS menos por noche (dos " +
      "en vez de tres), así que una anomalía débil que aparece en una sola pasada tiene menos probabilidad de verse. " +
      "Las series anteriores al " + fecha + " no cambian.";
  }

  // Inserta el aviso después del aviso del detector K si existe, si no después del primer <header> (o al inicio del
  // body). Devuelve el elemento, o null si no corresponde mostrarlo.
  function insertarAviso(doc, ahoraMs) {
    const txt = textoAviso(ahoraMs);
    if (txt == null || !doc || !doc.body) return null;
    const ya = doc.getElementById ? doc.getElementById("aviso-cese-plataformas") : null;
    if (ya) return ya;
    const div = doc.createElement("div");
    div.id = "aviso-cese-plataformas";
    div.setAttribute("role", "note");
    div.style.cssText = "margin:6px 16px;padding:6px 10px;border:1px solid " + COLOR + ";border-radius:4px;" +
      "color:" + COLOR + ";background:rgba(142,197,255,0.08);font-size:0.85rem;line-height:1.4;" +
      "overflow-wrap:anywhere;";
    div.appendChild(doc.createTextNode(txt + " "));
    const a = doc.createElement("a");
    a.href = FUENTE_URL;
    a.target = "_blank";
    a.rel = "noopener";
    a.style.color = COLOR;
    a.appendChild(doc.createTextNode("Aviso de NASA"));
    div.appendChild(a);
    const avisoK = doc.getElementById ? doc.getElementById("aviso-cambio-detector") : null;
    const ancla = (avisoK && avisoK.parentNode) ? avisoK : (doc.querySelector ? doc.querySelector("header") : null);
    if (ancla && ancla.parentNode) ancla.parentNode.insertBefore(div, ancla.nextSibling);
    else doc.body.insertBefore(div, doc.body.firstChild);
    return div;
  }

  // Dónde cae la línea de un cese y su rótulo «sin <plataforma>» en un gráfico: {px, area, txt, cabe, xTexto, yTexto,
  // caja: [x, y, ancho, alto]} o null si el cese no cae en el rango visible de un eje de tiempo. S230: la usan el dibujo y
  // cajasRotulos, para que los rótulos de máxima y última de las tarjetas (tarjeta_grafico.js) no se escriban encima.
  function geometria(chart, utc, plataforma, renglon) {
    const t = ms(utc);
    const x = chart && chart.scales ? chart.scales.x : null;
    if (t == null || !x || x.type !== "time") return null;
    if (t < x.min || t > x.max) return null;
    const px = x.getPixelForValue(t);
    const area = chart.chartArea;
    if (!isFinite(px) || !area) return null;
    const ctx = chart.ctx;
    const letra = letraDe(chart);
    ctx.save();
    ctx.font = letra + "px sans-serif";
    // S229: si el rótulo no cabe a la derecha va a la izquierda de su línea, y cada cese en su renglón. En un gráfico angosto
    // con un año o más, los dos ceses de noviembre y diciembre de 2026 quedan pegados al borde y se escribían encima.
    const txt = "sin " + plataforma, mide = s => (ctx.measureText ? ctx.measureText(s).width : 0), ancho = mide(txt);
    // S248: con letra más grande, si el rótulo del cese anterior llega hasta esta línea, éste baja un renglón.
    const previo = letra !== LETRA && renglon ? CESES[renglon - 1] : null, tp = previo ? ms(previo.utc) : null;
    const choca = tp != null && tp >= x.min && x.getPixelForValue(tp) + 6 + mide("sin " + previo.plataforma) > px;
    ctx.restore();
    const cabe = px + 3 + ancho <= area.right || !(area.right > area.left);
    const xTexto = cabe ? px + 3 : px - 3, yTexto = area.top + 12 + letra + (cabe && !choca ? 0 : (letra + 1) * (renglon || 0));
    // Línea base alfabética: con letra de 10 px el texto ocupa unos 10 px sobre yTexto y 3 bajo ella.
    const caja = [cabe ? xTexto : xTexto - ancho, yTexto - letra, ancho, letra + 3];
    return { px, area, txt, cabe, xTexto, yTexto, caja };
  }

  // S239 (aprobado por Nicolás el 2026-12-25): en las grillas de tarjetas (mosaico, diario) el rótulo «sin Terra» se repetía en
  // cada gráfico. Con options.plugins.cesePlataformas.sinRotulo queda la línea, y la clave de la página dice una vez qué es.
  function sinRotulo(chart) {
    const o = chart && chart.options && chart.options.plugins && chart.options.plugins.cesePlataformas;
    return !!(o && o.sinRotulo);
  }
  // S248: la letra del rótulo la puede fijar la página (las tarjetas del mosaico se leen de lejos); si no, 10 px.
  const LETRA = 10;
  function letraDe(chart) {
    const o = chart && chart.options && chart.options.plugins && chart.options.plugins.cesePlataformas;
    return (o && o.letra) || LETRA;
  }
  // La frase de esa clave, con los satélites y fechas de CESES (no escritos a mano).
  function textoClave() {
    return "línea punteada: desde ahí ya no hay satélite " + CESES.map(c => c.plataforma + " (" + dia(ms(c.utc)) + ")").join(" o ");
  }

  // Dibuja la línea de un cese; true si cayó dentro del rango visible de un eje de tiempo.
  function dibujarLinea(chart, utc, plataforma, renglon) {
    const g = geometria(chart, utc, plataforma, renglon);
    if (!g) return false;
    const { px, area } = g;
    const ctx = chart.ctx;
    ctx.save();
    ctx.strokeStyle = COLOR;
    ctx.lineWidth = 1.5;
    if (ctx.setLineDash) ctx.setLineDash([2, 3]);
    ctx.beginPath();
    ctx.moveTo(px, area.top);
    ctx.lineTo(px, area.bottom);
    ctx.stroke();
    if (ctx.setLineDash) ctx.setLineDash([]);
    ctx.fillStyle = COLOR;
    ctx.font = letraDe(chart) + "px sans-serif";
    ctx.textAlign = g.cabe ? "left" : "right";
    if (!sinRotulo(chart)) ctx.fillText(g.txt, g.xTexto, g.yTexto);
    ctx.restore();
    return true;
  }

  // S230: cajas [x, y, ancho, alto] en píxeles de los rótulos de cese visibles en `chart` (los de CESES, en el orden del
  // plugin), para que otro rótulo las esquive. Sólo display.
  function cajasRotulos(chart, lista) {
    if (sinRotulo(chart)) return [];   // S239: sin rótulo no hay caja que esquivar
    const ceses = lista || CESES;
    const out = [];
    ceses.forEach((c, i) => { const g = geometria(chart, c.utc, c.plataforma, i); if (g) out.push(g.caja); });
    return out;
  }

  // Plugin de Chart.js: línea vertical punteada en la fecha del cese, sólo en ejes de tiempo y dentro del rango visible.
  // `utc` es la fecha de un cese (de PLATAFORMA) o, desde S202, una lista como CESES: una línea por cese.
  function crearPlugin(utc) {
    const lista = Array.isArray(utc) ? utc : [{ plataforma: PLATAFORMA, utc: utc }];
    return {
      id: "cesePlataformas",
      afterDatasetsDraw(chart) {
        let alguna = false;
        lista.forEach((c, i) => { alguna = dibujarLinea(chart, c.utc, c.plataforma, i) || alguna; });
        return alguna;
      },
    };
  }

  const CesePlataformas = { PLATAFORMA, CESE_UTC, FUENTE_URL, CESES, DIAS_AVISO_DESPUES, textoAviso, insertarAviso,
    crearPlugin, cajasRotulos, textoClave };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = CesePlataformas;
  } else {
    raiz.CesePlataformas = CesePlataformas;
    if (raiz.Chart && raiz.Chart.register) raiz.Chart.register(crearPlugin(CESES));
    // POR QUÉ (S178, tarea del 2026-11-10: quitar los tres avisos de texto): ya no se inserta el aviso de texto al cargar; el
    // cese queda marcado sólo por la línea vertical «sin Suomi NPP» en los gráficos, que da la fecha sin ocupar espacio
    // arriba del tablero. insertarAviso y textoAviso siguen exportadas, pero nadie las llama.
    // Prueba: tests/test_cese_plataformas_s159.py::test_camino_del_navegador_registra_el_plugin_y_no_pone_el_aviso.
  }
})(typeof window !== "undefined" ? window : this);
