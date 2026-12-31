// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: muestra, junto a una noche con alerta de cráter, lo que ya calculó el laboratorio NHI
// (swir/laboratorio_nhi.py, data/laboratorio_nhi/<área>/serie.json) en la toma de 20 a 30 m más cercana.
//
// POR QUÉ (S254, aprobado por Nicolás el 2026-12-31). Con píxeles de 375 m a 1 km se sabe que hay calor en la cumbre,
// no dónde. Una toma de Sentinel-2 o Landsat despejada lo ubica en el cráter: con 1 MW o más, mostró píxeles calientes
// en 70 % (Chillán), 84 % (Láscar) y 100 % (Villarrica) de las tomas útiles. No adelanta a VIIRS. En los demás cráteres
// no marca o casi nunca, así que no lleva marca por pasada.
// Guard: tests/test_tablero_alta_resolucion_s254.py

(function (raiz) {
  "use strict";

  const AREAS = { NevadosDeChillan: "chillan_crater", Lascar: "lascar_crater", Villarrica: "villarrica_crater",
    Tupungatito: "tupungatito_crater", Isluga: "isluga_crater", Chaiten: "chaiten_domo", PuyehueCordonCaulle: "caulle_crater" };
  const CON_MARCA = ["NevadosDeChillan", "Lascar", "Villarrica"];
  // Toma que puede responder por una pasada: a 36 h o menos. Un cero sólo vale con la escena y el cráter despejados;
  // un píxel caliente vale igual (se vio a través).
  const VENTANA_H = 36, NUBES_MAX = 30, BRILLO_MAX = 0.5;

  const area = v => AREAS[v] || null;
  const conMarca = v => CON_MARCA.indexOf(v) >= 0;
  const ms = s => Date.parse(String(s).replace(" ", "T").replace(/Z?$/, "Z").replace(/T(\d\d:\d\d)Z$/, "T$1:00Z"));
  const despejada = t => (t.nubes_escena_pct || 0) < NUBES_MAX && (t.frac_area_brillante || 0) < BRILLO_MAX;

  function estado(tomas, pasadaUtc) {
    const t0 = ms(pasadaUtc);
    const cerca = (tomas || []).map(t => ({ toma: t, dif: ms(t.fecha_utc) - t0 }))
      .filter(x => Math.abs(x.dif) <= VENTANA_H * 3600000)
      .sort((a, b) => Math.abs(a.dif) - Math.abs(b.dif));
    if (!cerca.length) return null;
    const calor = cerca.find(x => x.toma.n_total > 0);
    const clara = cerca.find(x => despejada(x.toma));
    const x = calor || clara || cerca[0];
    return { estado: calor ? "visto" : clara ? "no_visto" : "nublado", toma: x.toma, horas: Math.round(x.dif / 3600000) };
  }

  // Una marca por noche (la pasada más nueva de cada fecha UTC con alerta de cumbre): el mismo dato no se repite en cada
  // pasada. `filas` viene de la más nueva a la más vieja.
  function filasAMarcar(filas, cuenta) {
    const dias = new Set(), out = new Set();
    for (const r of filas) {
      const d = r.datetime_utc.slice(0, 10);
      if (dias.has(d) || !cuenta(r)) continue;
      dias.add(d); out.add(r);                         // la fila, no la hora: dos sensores pueden compartirla
    }
    return out;
  }

  function lineaNunca(volcan, tomas) {
    if (!area(volcan) || conMarca(volcan) || !tomas || !tomas.length || tomas.some(t => t.n_total > 0)) return null;
    const desde = tomas.reduce((m, t) => (t.fecha_utc < m ? t.fecha_utc : m), tomas[0].fecha_utc).slice(0, 7);
    return "Imágenes de 20 a 30 m: en este cráter nunca han marcado calor (" + tomas.length + " tomas desde " + desde +
      "). No significa que esté apagado: sólo ven calor muy alto.";
  }

  const TEXTO = { visto: "20 m: calor en el cráter", no_visto: "20 m: sin calor muy alto", nublado: "20 m: nublado" };

  function detalle(e) {
    const t = e.toma, sensor = String(t.plataforma || "").replace("sentinel-", "Sentinel-").replace("landsat-", "Landsat ");
    const cuando = String(t.fecha_utc).replace("T", " ").slice(0, 16) + " UTC (" + Math.abs(e.horas) + " h " + (e.horas < 0 ? "antes" : "después") + ")";
    return sensor + " del " + cuando + (e.estado === "visto" ? ", " + t.n_total + " píxeles calientes en el círculo del cráter" : "") +
      ". Laboratorio NHI, no es MIROVA. «Sin calor muy alto» no descarta calor tibio ni fuera del cráter. Toca para ver la imagen.";
  }

  // ── Desde aquí, sólo navegador ──────────────────────────────────────────────────────────────────────────────────
  const _series = new Map();   // área -> { tomas } | { pidiendo } | { falla }

  // Devuelve las tomas si ya están; si no, las pide una vez y avisa al llegar. Sin serie, la tabla queda como antes.
  function pedir(volcan, base, alListo) {
    const id = area(volcan);
    if (!id) return null;
    const s = _series.get(id);
    if (s) return s.tomas || null;
    _series.set(id, { pidiendo: true });
    fetch(base + "data/laboratorio_nhi/" + id + "/serie.json", { cache: "no-cache" })
      .then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(j => { _series.set(id, { tomas: j.tomas || [] }); alListo(); })
      .catch(e => { _series.set(id, { falla: true }); console.warn("VRP Chile: sin la serie de alta resolución de " + volcan, e); });
    return null;
  }

  function nodo(doc, volcan, base, e) {
    const a = doc.createElement("a");
    a.className = "marca-alta-res";
    a.textContent = TEXTO[e.estado];
    a.title = detalle(e);
    a.href = base + "data/laboratorio_nhi/" + area(volcan) + "/recortes/" + e.toma.id + ".png";
    a.target = "_blank";
    a.rel = "noopener";
    a.style.cssText = "display:block;font-size:0.68rem;font-weight:400;white-space:nowrap;color:" +
      (e.estado === "visto" ? "var(--orange)" : "var(--muted)");
    a.addEventListener("click", ev => ev.stopPropagation());   // la fila ya usa el clic para el mapa
    return a;
  }

  const API = { area, conMarca, estado, filasAMarcar, lineaNunca, detalle, pedir, nodo, VENTANA_H };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else raiz.AltaRes = API;
})(typeof window !== "undefined" ? window : this);
