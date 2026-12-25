// tif_pasada.js (S240). El GeoTIFF de la pasada que muestra el mapa del volcán, junto al KMZ. Aprobado por Nicolás el 2026-12-25.
//
// POR QUÉ. El KMZ trae sólo los píxeles alertados. Para medir el calor alrededor del cráter en QGIS hace falta la escena
// entera (infrarrojo medio, térmico, NTI y máscara de alertas), y ésa la publica aparte el repositorio vrp-chile-geotiff,
// un archivo por pasada. Ese repositorio recoge cada varias horas y guarda 45 días, así que un enlace armado sin mirar
// podría no abrir: primero se lee la lista de archivos del volcán y sólo se enlaza lo que existe. La lista se pide una
// vez cada 10 minutos por volcán, porque GitHub acepta 60 consultas por hora desde una misma red. Si no responde en 15 s, no se
// afirma que el archivo falte: se enlaza la página donde están todos. Sólo display. Prueba: tests/test_tablero_tif_pasada_s240.py
(function (raiz) {
  "use strict";
  const REPO = "MendozaVolcanic/vrp-chile-geotiff", WEB = "https://github.com/" + REPO + "/releases/", VIGENCIA_MS = 600000, PLAZO_MS = 15000;
  const listas = new Map();

  // <Volcan>_<AAAAMMDD>_<HHMM>_<SENSOR>.tif, en UTC: el nombre que escribe pipeline/grillas_pasada.py.
  function nombre(volcan, r) {
    const m = String((r && r.datetime_utc) || "").match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/);
    return m && r.sensor ? volcan + "_" + m[1] + m[2] + m[3] + "_" + m[4] + m[5] + "_" + r.sensor + ".tif" : null;
  }

  // Set con los TIF publicados del volcán, o null si la lista no se pudo leer (una falla no se guarda: se reintenta).
  function lista(volcan, pedir) {
    const previa = listas.get(volcan);
    if (previa && Date.now() - previa.t < VIGENCIA_MS) return previa.p;
    const p = Promise.resolve().then(() => (pedir || fetch)("https://api.github.com/repos/" + REPO + "/releases/tags/" + volcan, { signal: AbortSignal.timeout(PLAZO_MS) }))
      .then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(j => new Set(j.assets.map(a => a.name).filter(n => n.endsWith(".tif"))))
      .catch(() => { listas.delete(volcan); return null; });
    listas.set(volcan, { t: Date.now(), p });
    return p;
  }

  function estado(volcan, r, nombres) {
    const n = nombre(volcan, r);
    if (!n) return { tipo: "falta", titulo: "No hay una pasada en el mapa." };
    if (!nombres) return { tipo: "pagina", href: WEB + "tag/" + volcan, titulo: "No se pudo leer la lista de archivos. Abre la página con todos los GeoTIFF del volcán; el de esta pasada se llama " + n + "." };
    if (nombres.has(n)) return { tipo: "archivo", href: WEB + "download/" + volcan + "/" + n,
      titulo: "Bajar para QGIS la escena de esta pasada: unos 50 x 50 km con la radiancia infrarroja, el NTI y los píxeles alertados. Si la escena no se pudo medir, el archivo viene sin datos." };
    const dia = x => x.split("_")[1], primero = [...nombres].map(dia).sort()[0];
    return { tipo: "falta", titulo: primero && dia(n) < primero
      ? "Sin GeoTIFF: se guardan los de los últimos 45 días, y el más antiguo de este volcán es del " + primero.replace(/(\d{4})(\d\d)(\d\d)/, "$3-$2-$1") + "."
      : "Esta pasada no tiene GeoTIFF publicado. Los de las pasadas nuevas aparecen algunas horas después." };
  }

  // Deja en `host` un solo botón y devuelve la función que lo pone al día con la pasada que muestra el mapa.
  function montar(host, volcan, pedir) {
    let turno = 0;
    const pintar = (e) => {
      const b = document.createElement(e.href ? "a" : "button");
      b.className = "btn-kmz"; b.title = e.titulo;
      b.textContent = e.tipo === "pagina" ? "⭳ GeoTIFF del volcán" : "⭳ TIF de esta pasada";
      if (e.href) { b.href = e.href; b.rel = "noopener"; if (e.tipo === "pagina") b.target = "_blank"; }
      else { b.type = "button"; b.disabled = true; }
      host.replaceChildren(b);
    };
    return async function mostrar(r) {
      const mio = ++turno;
      pintar(r ? { tipo: "falta", titulo: "Buscando el GeoTIFF de esta pasada." } : estado(volcan, null, null));
      if (!r) return;
      const nombres = await lista(volcan, pedir);
      if (mio === turno) pintar(estado(volcan, r, nombres));   // si ya se tocó otra pasada, esta respuesta no vale
    };
  }

  const api = { nombre, lista, estado, montar };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.TifPasada = api;
})(typeof window !== "undefined" ? window : this);
