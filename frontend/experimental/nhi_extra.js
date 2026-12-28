// S234. Funciones puras del visor del laboratorio NHI, separadas para probarlas en node
// (tests/test_lab_nhi_tablero_s231.py). Sólo muestran: no calculan detecciones.
"use strict";
(function (raiz) {
  // Área pedida por la dirección: ?area=<id> manda; si no, ?volcan=<nombre de volcanoes.yaml> elige la primera de ese volcán.
  function areaPedida(busqueda, areas) {
    const p = new URLSearchParams(busqueda), id = p.get("area"), v = p.get("volcan");
    if (id && areas.some((a) => a.id === id)) return id;
    const a = v ? areas.find((x) => x.volcan === v) : null;
    return a ? a.id : null;
  }

  // Volcán pedido que no tiene área: el visor lo dice en vez de mostrar otro volcán en silencio.
  function volcanSinArea(busqueda, areas) {
    const v = new URLSearchParams(busqueda).get("volcan");
    return v && !areas.some((a) => a.volcan === v) ? v : null;
  }

  // Cuántos días tiene la última toma del área (de indice.json): deja ver si la serie está al día.
  function textoFrescura(area, ahoraMs) {
    if (!area.ultima) return "sin tomas todavía";
    const dias = Math.max(0, Math.floor((ahoraMs - Date.parse(area.ultima)) / 864e5));
    return `última toma hace ${dias} ${dias === 1 ? "día" : "días"}`;
  }

  // Conteos que se muestran de una toma: los de la variante encendida si la toma la tiene; si no, los de v1.5.
  function conteos(t, vid) { return (vid && t.variantes && t.variantes[vid]) || t; }

  // S239 POR QUÉ: con cientos de recortes no se ve de un vistazo cómo cambió el foco. Uno por mes deja leer la forma y el
  // tamaño en el tiempo. Se elige la toma con más superficie caliente del mes (una nube tapa el foco, no lo agranda), y entre
  // iguales la menos tapada. Va en área y no en píxeles: uno de Landsat cubre 2,25 de Sentinel-2; es el máximo del mes, no su promedio, y la página lo dice. Van de la más antigua a la más nueva.
  // S245 (ronda 19 de Codex, B-08) POR QUÉ los huecos: un mes en que el satélite pasó y no se pudo medir desaparecía, como si no
  // hubiera pasado. Las pasadas sin medir se muestran sólo en los meses que no tienen ninguna toma.
  function unaPorMes(tomas, huecos) {
    const mes = new Map(), area = (t) => t.n_total * (t.pixel_m || 20) ** 2, tapada = (t) => (t.frac_area_brillante != null ? t.frac_area_brillante : (t.nubes_escena_pct || 0) / 100);
    for (const t of tomas) {
      const k = t.fecha_utc.slice(0, 7), m = mes.get(k);
      if (!m || area(t) > area(m) || (area(t) === area(m) && tapada(t) < tapada(m))) mes.set(k, t);
    }
    const dia = (v) => v.fecha_utc || v.fecha;
    return [...mes.values(), ...(huecos || []).filter((h) => !mes.has(h.fecha.slice(0, 7)))].sort((a, b) => (dia(a) < dia(b) ? -1 : 1));
  }

  // S245 (ronda 19 de Codex, B-08 y V19-B2-701). Mosaico vacío: «Sin tomas» sólo si no hubo ninguna; una toma leída sin píxeles
  // NHI y una pasada que no se pudo medir son otra cosa.
  function textoVacio(leidas, sinMedir) {
    if (leidas === 1) return "La única toma leída en este período no tiene píxeles NHI.";
    if (leidas) return `Ninguna de las ${leidas} tomas leídas en este período tiene píxeles NHI.`;
    return sinMedir ? "El satélite pasó, pero ninguna toma de este período se pudo medir." : "Sin tomas en este período.";
  }

  // El recorte de la variante existe sólo si se ve distinto del de v1.5 (campo png).
  function sufijoRecorte(t, vid) { return vid && t.variantes && t.variantes[vid] && t.variantes[vid].png ? `__${vid}` : ""; }

  // S237. Pasadas del satélite que no dejaron punto en la serie, con su causa en palabras corrientes. POR QUÉ: un día vacío
  // se podía leer como calma cuando en realidad no se midió. Una por pasada (fecha y satélite); si varias versiones de la
  // misma pasada tienen causa, manda la que no se pudo leer (puede recuperarse). Una versión repetida de una pasada que sí
  // está en la serie no es un hueco. Las series anteriores a S237 no traen tomas_descartadas: lo que figura en ids_vistos
  // sin su pasada en la serie se muestra diciendo que la causa no se guardaba.
  const DIAS_SIN_REINTENTO = 3, DIAS_VENTANA = { s2: 15, landsat: 30 };    // los de swir/frescura_nhi.py
  function pasoDeId(id) {
    const p = id.split("_"), s2 = p[0].startsWith("S2"), f = s2 ? p[2] : p[3];
    const letra = p[0].slice(1), num = Number(p[0].slice(2));
    return { fecha: `${f.slice(0, 4)}-${f.slice(4, 6)}-${f.slice(6, 8)}`, landsat: !s2,
             clavePlataforma: s2 ? `sentinel-${letra.toLowerCase()}` : `landsat-${num}`, plataforma: s2 ? `Sentinel-${letra}` : `Landsat ${num}` };
  }

  function causaFalla(error) {
    const e = String(error || "");
    if (e.includes("banda vacía")) return "el archivo llegó incompleto";
    if (e.includes("USGS no entregó")) return "USGS no entregó todos los archivos de la toma";
    const http = Number((/(?:HTTP|HTTPError|response code:?) ?(?:Error )?(\d{3})\b/.exec(e) || [])[1]);   // urllib, M2M y rasterio
    if (http === 404) return "el archivo no está en el servidor";
    if (http === 401 || http === 403) return "el servidor no autorizó la descarga";
    if (http >= 429 || /timed? ?out|timeout|connect|urlopen|URLError|getaddrinfo|resolve/i.test(e)) return "falló la conexión con el servidor";
    return "error de lectura";
  }

  // Se sigue intentando si falló hace poco y la toma está dentro de los días que revisa la corrida diaria.
  function textoFallida(id, f, ahoraMs) {
    const p = pasoDeId(id), hace = (s) => (ahoraMs - Date.parse(s)) / 864e5;
    const sigue = hace(f.ultima_utc) <= DIAS_SIN_REINTENTO && hace(p.fecha) <= DIAS_VENTANA[p.landsat ? "landsat" : "s2"];
    return `la toma no se pudo leer (${causaFalla(f.error)}); ${sigue ? "se vuelve a intentar cada día" : "ya no se intenta de nuevo sola"}`;
  }

  function textoDescartada(d) {
    if (d.causa === "area_incompleta") return `la escena no trae datos en toda el área${d.pct_area_con_dato != null ? ` (sólo en el ${Number(d.pct_area_con_dato)} %)` : ""}`;
    if (d.causa === "fuera_de_ventana") return "el área quedó fuera de lo que se leyó de la escena";
    return "la toma no se leyó para esta área: se dio por repetida";
  }

  function pasosSinPunto(serie, ahoraMs) {
    const ya = new Set((serie.tomas || []).map((x) => x.fecha_utc.slice(0, 10) + x.plataforma)), huecos = new Map();
    const poner = (id, texto) => {
      const p = pasoDeId(id), clave = p.fecha + p.clavePlataforma;
      if (ya.has(clave) || huecos.has(clave)) return;
      // De una toma no leída sólo se conoce el día: la marca va a mediodía UTC.
      huecos.set(clave, { clave, fecha: p.fecha, plataforma: p.plataforma, landsat: p.landsat, x: Date.parse(p.fecha + "T12:00:00Z"), texto });
    };
    for (const [id, f] of Object.entries(serie.tomas_fallidas || {})) poner(id, textoFallida(id, f, ahoraMs));
    // La repetida va al final: si otra versión de la misma pasada se leyó y no sirvió, manda la causa de ésa.
    const repetida = ([, d]) => Number(d.causa === "repetida");
    for (const [id, d] of Object.entries(serie.tomas_descartadas || {}).sort((a, b) => repetida(a) - repetida(b))) poner(id, textoDescartada(d));
    for (const id of serie.ids_vistos || []) poner(id, "la toma se revisó y no quedó en la serie; antes del 24-dic-2026 no se guardaba la causa");
    return [...huecos.values()].sort((a, b) => a.x - b.x);
  }

  const api = { areaPedida, volcanSinArea, textoFrescura, conteos, unaPorMes, textoVacio, sufijoRecorte, pasosSinPunto, DIAS_SIN_REINTENTO, DIAS_VENTANA };
  if (typeof module !== "undefined") module.exports = api; else raiz.NHIX = api;
})(typeof window !== "undefined" ? window : globalThis);
