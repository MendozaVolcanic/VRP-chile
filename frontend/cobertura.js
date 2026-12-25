// cobertura.js (S199, hallazgo F6-112 de la auditoría externa con Codex, ronda 2). Marca de sólo display «no medida».
//
// POR QUÉ. Cuando el catálogo de NASA (CMR) no responde, o una pasada no se puede bajar o leer, el sistema no escribe
// ningún record de esa pasada. En los datos, una pasada que no se midió y una noche en que el satélite no pasó se veían
// igual (no hay fila), y el tablero las mostraba como «sin anomalía». Para el operador, una caída de NASA se leía como
// un volcán tranquilo. Desde S199 el NRT y el barrido semanal de huecos (y desde S214 la sombra de los preliminares,
// con cobertura-sombra-34.yml) escriben data/cobertura/<volcán>.json
// (scripts/cobertura_publicada.py) con lo que no pudieron medir en los últimos 30 días, por día UTC y plataforma:
//   - busqueda_fallida: la búsqueda en el catálogo no respondió. No se sabe si hubo pasada: puede haber una anomalía
//     que no se vio.
//   - pasadas_no_medidas: la búsqueda respondió, pero una o más pasadas no se pudieron bajar, procesar o geolocalizar.
// Lo que una corrida posterior sí midió ya no está en el archivo. Este módulo lo lee y lo dice en las tres vistas.
//
// NO dice nada de la actividad del volcán, no cambia ninguna potencia, nivel, clase ni frescura: sólo avisa que esa
// parte del período no se miró.
//
// R4FEF-106 (auditoría externa con Codex, ronda 4, S199). POR QUÉ: si el archivo no se podía leer (falta, falla de red,
// JSON cortado), el aviso quedaba vacío y oculto, igual que cuando todo se midió, y esa falla quedaba en caché toda la
// sesión; una lectura buena también, así que un hueco nuevo de NASA nunca aparecía en una página abierta por horas, que
// es como se usa en turno. Ahora: (1) si el archivo no se puede leer, el aviso dice «cobertura no disponible» (no se
// sabe si hubo pasadas sin medir) y la falla no se guarda, se reintenta en la consulta siguiente; (2) una lectura buena
// vale VIGENCIA_MS, la cadencia con que index.html vuelve a consultar los datos (5 min), y después se relee; (3)
// `repintar()` vuelve a pintar los avisos que siguen en la página, para el sondeo de index.html que no redibuja si no
// cambió ningún volcán. Todo volcán que las vistas llaman tiene su archivo: los del NRT desde S199 y los preliminares de
// la sombra desde S214 (F-805, .github/workflows/cobertura-sombra-34.yml), así que un 404 también es «no se pudo leer».
//
// UN SOLO LUGAR para las tres vistas (A102), como crater_no_medido.js. Pruebas: tests/test_cobertura_publicada_s199.py y
// tests/test_tablero_falla_de_carga_r4fef.py
(function (raiz) {
  "use strict";

  const COLOR = "#ce93d8";
  const SIMBOLO = "⊗";
  const DIA_MS = 86400000;
  const NOMBRES = {
    MODIS_TERRA: "MODIS Terra", MODIS_AQUA: "MODIS Aqua",
    VIIRS_SNPP: "VIIRS 375 Suomi NPP", VIIRS_NOAA20: "VIIRS 375 NOAA-20", VIIRS_NOAA21: "VIIRS 375 NOAA-21",
    VIIRS_SNPP_750: "VIIRS 750 Suomi NPP", VIIRS_NOAA20_750: "VIIRS 750 NOAA-20", VIIRS_NOAA21_750: "VIIRS 750 NOAA-21",
  };
  const ETAPAS = { descarga: "no se pudo bajar", procesamiento: "se bajó y falló al procesarse",
                   geolocalizacion: "llegó sin su archivo de posición" };
  const VIGENCIA_MS = 5 * 60 * 1000;   // R4FEF-106: igual al sondeo de index.html (setInterval de 5 min)
  const cache = {};                     // volcán -> {p: promesa, t: hora de la lectura buena}
  let pintados = [];                    // [{host, volcan, opciones}] para repintar()

  function nombrePlataforma(p) { return NOMBRES[p] || String(p || "plataforma sin dato"); }
  function msDia(f) { return Date.parse(f + "T00:00:00Z"); }
  function msMinuto(m) { return Date.parse(String(m).replace(" ", "T").slice(0, 16) + ":00Z"); }
  function plural(n, s, p) { return n + " " + (n === 1 ? s : p); }

  // Carga data/cobertura/<volcán>.json. Devuelve {estado: "ok", datos} o {estado: "error", motivo}. La falla no queda en
  // caché (se reintenta en la llamada siguiente) y la lectura buena vale VIGENCIA_MS (R4FEF-106).
  async function cargar(volcan, base) {
    const b = typeof base === "string" ? base : (typeof BASE_PATH === "string" ? BASE_PATH : "");
    const c = cache[volcan];
    if (c && (c.t == null || Date.now() - c.t < VIGENCIA_MS)) return c.p;   // t == null: lectura en curso
    const entrada = { p: null, t: null };
    entrada.p = (async () => {
      try {
        const r = await fetch(b + "data/cobertura/" + encodeURIComponent(volcan) + ".json", { cache: "no-cache" });
        if (!r.ok) return { estado: "error", motivo: "HTTP " + r.status };
        const d = await r.json();
        return d && Array.isArray(d.no_medidas) ? { estado: "ok", datos: d } : { estado: "error", motivo: "archivo sin la lista no_medidas" };
      } catch (e) { return { estado: "error", motivo: e && e.name === "SyntaxError" ? "JSON ilegible" : "falla de red" }; }
    })().then(res => {
      if (res.estado === "ok") entrada.t = Date.now();
      else if (cache[volcan] === entrada) delete cache[volcan];
      const antes = fallas[volcan];
      if (res.estado === "ok") delete fallas[volcan]; else fallas[volcan] = res.motivo;
      if (antes !== fallas[volcan]) avisarCambio();
      return res;
    });
    cache[volcan] = entrada;
    return entrada.p;
  }

  // Volcanes cuya última lectura de cobertura falló, para el encabezado de la página (no puede decir «Sistema
  // Operativo» si faltó un archivo). Cada cambio se avisa con el evento "vrp-falla-capa" de window.
  const fallas = {};
  function avisarCambio() {
    if (typeof raiz.dispatchEvent === "function" && typeof CustomEvent === "function") raiz.dispatchEvent(new CustomEvent("vrp-falla-capa"));
  }

  // Lo no medido que toca [desdeMs, hastaMs] (extremos incluidos) y cuya plataforma pasa `filtro(plataforma)`. Un día
  // entero (búsqueda fallida) toca el intervalo si alguna parte del día cae dentro; una pasada, si su minuto cae dentro.
  // Más reciente primero.
  function pendientes(datos, opciones) {
    const o = opciones || {};
    const t0 = o.desdeMs != null ? o.desdeMs : -Infinity;
    const t1 = o.hastaMs != null ? o.hastaMs : Infinity;
    const filtro = typeof o.filtro === "function" ? o.filtro : () => true;
    const out = [];
    for (const it of (datos && datos.no_medidas) || []) {
      if (!it || !it.fecha || !filtro(it.plataforma)) continue;
      if (it.motivo === "pasadas_no_medidas") {
        const pas = (it.pasadas || []).filter(p => {
          if (!p.minuto) { const a = msDia(it.fecha); return a + DIA_MS - 1 >= t0 && a <= t1; }
          const t = msMinuto(p.minuto); return t >= t0 && t <= t1;
        });
        if (pas.length) out.push(Object.assign({}, it, { pasadas: pas }));
      } else {
        const a = msDia(it.fecha);
        if (a + DIA_MS - 1 >= t0 && a <= t1) out.push(it);
      }
    }
    return out.sort((x, y) => (x.fecha < y.fecha ? 1 : x.fecha > y.fecha ? -1 : 0));
  }

  // {dias, pasadas}: días-plataforma con la búsqueda caída y pasadas conocidas que no se midieron.
  function conteo(items) {
    let dias = 0, pasadas = 0;
    for (const it of items || []) {
      if (it.motivo === "pasadas_no_medidas") pasadas += (it.pasadas || []).length || 1;
      else dias += 1;
    }
    return { dias, pasadas };
  }

  // Texto corto: «sin medir: 3 días-satélite (NASA no respondió) y 1 pasada».
  function textoCorto(items) {
    const c = conteo(items);
    if (!c.dias && !c.pasadas) return "";
    const partes = [];
    if (c.dias) partes.push(plural(c.dias, "día-satélite", "días-satélite") + " sin búsqueda (NASA no respondió)");
    if (c.pasadas) partes.push(plural(c.pasadas, "pasada", "pasadas") + " sin medir");
    return "no medido: " + partes.join(" y ");
  }

  // Una línea por día-plataforma: «24 nov · MODIS Aqua: la búsqueda en NASA no respondió».
  function lineaItem(it) {
    const f = it.fecha;
    const quien = nombrePlataforma(it.plataforma);
    if (it.motivo !== "pasadas_no_medidas") {
      return f + " · " + quien + ": la búsqueda en el catálogo de NASA no respondió; no se sabe si hubo pasada";
    }
    const pas = (it.pasadas || []).map(p => (p.minuto ? p.minuto.slice(11, 16) + " UTC" : "hora sin dato") + " " +
      (ETAPAS[p.etapa] || "no se midió"));
    return f + " · " + quien + ": " + (pas.length ? pas.join("; ") : "pasada no medida");
  }

  // Cómo se recupera lo no medido. S214 (F-805): los preliminares no tienen el NRT; su sombra corre una vez al día con
  // una ventana de 8 días (scripts/ventana_sombra.py) y, desde #1215 (S214, decisión 8 del acta S213), el job `sombra`
  // de barrido-huecos.yml los barre los domingos, de 9 a 30 días atrás. S216 (R12FZ-107): el texto decía que no
  // tenían barrido, un plazo de recuperación falso. Prueba: tests/test_cobertura_preliminares_s214.py.
  const REINTENTO_NRT = "El NRT vuelve a intentar cada hora durante 8 días y el barrido de los domingos, hasta 30 días " +
    "atrás; lo que se mida desaparece de aquí.";
  const REINTENTO_SOMBRA = "La sombra de los preliminares vuelve a intentar una vez al día durante 8 días y el barrido " +
    "de los domingos, de 9 a 30 días atrás; lo que se mida desaparece de aquí.";

  // Explicación para el operador (title). `reintento`: el texto de cómo se recupera (por defecto, el del NRT).
  function titulo(items, reintento) {
    const t = ["Partes del período que el sistema no pudo medir (no son noches tranquilas):"];
    for (const it of (items || []).slice(0, 12)) t.push("· " + lineaItem(it));
    if ((items || []).length > 12) t.push("· y " + ((items || []).length - 12) + " más (en la página del volcán)");
    t.push("Cuando la búsqueda falla no se sabe si el satélite pasó, y una pasada que no se bajó o no se pudo leer no " +
      "deja fila: en ambos casos la falta de anomalía no está confirmada. " + (reintento || REINTENTO_NRT) + " Sólo " +
      "avisa: no cambia ninguna potencia, nivel ni clase.");
    return t.join("\n");
  }

  // R4FEF-106: texto y explicación cuando el archivo no se pudo leer. No afirma nada de las pasadas: no se sabe.
  const TXT_NO_DISPONIBLE = "cobertura no disponible";
  function tituloNoDisponible(motivo) {
    return "No se pudo leer el registro de pasadas no medidas de este volcán (" + (motivo || "motivo sin dato") + "). " +
      "No se sabe si hubo pasadas que el sistema no pudo medir: que no aparezca ninguna no confirma que todo se midió. " +
      "Se vuelve a intentar en la próxima consulta (el tablero consulta cada 5 min). Sólo avisa: no cambia ninguna " +
      "potencia, nivel ni clase.";
  }

  // Pinta en `host` (un elemento vacío ya puesto en la página) el aviso del volcán para [desdeMs, hastaMs]; con
  // `ventanaMs`, el intervalo es [ahora - ventanaMs, ahora] al momento de pintar (así repintar() no lo deja atrás).
  // `modo`: "corto" (una línea con title) o "lista" (encabezado y una línea por día-plataforma). Si no hay nada que
  // decir, el host queda vacío y oculto; si el archivo no se pudo leer, dice «cobertura no disponible». Devuelve la
  // promesa de los items (para pruebas).
  async function pintar(host, volcan, opciones) {
    const o = opciones || {};
    if (!host) return [];
    pintados = pintados.filter(x => x.host !== host && x.host.isConnected !== false);
    pintados.push({ host, volcan, opciones: o });
    host.style.display = "none";
    const r = await cargar(volcan, o.base);
    while (host.firstChild) host.removeChild(host.firstChild);
    host.textContent = "";
    host.title = "";
    if (r.estado !== "ok") {
      host.style.display = "";
      host.style.color = COLOR;
      host.style.cursor = "help";
      host.title = tituloNoDisponible(r.motivo);
      if (o.modo === "lista") {
        const h = document.createElement("div");
        h.className = "cobertura-hdr";
        h.textContent = SIMBOLO + " " + TXT_NO_DISPONIBLE + ": no se pudo leer qué pasadas quedaron sin medir (" + (r.motivo || "motivo sin dato") + ")";
        h.title = host.title;
        host.appendChild(h);
      } else {
        host.textContent = (o.antes || "") + SIMBOLO + " " + TXT_NO_DISPONIBLE + (o.despues || "");
      }
      return [];
    }
    const items = pendientes(r.datos, o.ventanaMs != null ? Object.assign({}, o, { desdeMs: Date.now() - o.ventanaMs, hastaMs: Date.now() }) : o);
    if (!items.length) return items;
    host.style.display = "";
    host.style.color = COLOR;
    if (o.modo === "lista") {
      const h = document.createElement("div");
      h.className = "cobertura-hdr";
      h.textContent = SIMBOLO + " " + (o.prefijo || "No medido en el período") + ": " + textoCorto(items).replace(/^no medido: /, "");
      h.title = titulo(items, o.reintento);
      host.appendChild(h);
      const ul = document.createElement("ul");
      ul.className = "cobertura-lista";
      for (const it of items) {
        const li = document.createElement("li");
        li.textContent = lineaItem(it);
        ul.appendChild(li);
      }
      host.appendChild(ul);
      const p = document.createElement("div");
      p.className = "cobertura-nota";
      p.textContent = "No son noches «sin anomalía»: el sistema no pudo mirar. Se reintenta solo; lo que se mida sale de " +
        "esta lista. Sólo avisa: no cambia ninguna potencia, nivel ni clase.";
      host.appendChild(p);
    } else {
      host.textContent = (o.antes || "") + SIMBOLO + " " + (o.prefijo ? o.prefijo + " " : "") + (o.prefijo ? textoCorto(items).replace(/^no medido: (\d+ pasadas? sin medir)$/, "$1") : textoCorto(items)) + (o.despues || "");
      host.title = titulo(items, o.reintento);
      host.style.cursor = "help";
    }
    return items;
  }

  // ── S215: aviso por sensor «sin pasadas nocturnas» (acta de la auditoría S213, decisión 3: A-301 y C-501) ──────────
  //
  // POR QUÉ. Los Tier A se vigilan de noche con MODIS (desde el cese de Terra, sólo Aqua) y con VIIRS (NOAA-20 y
  // NOAA-21). El 4, 5 y 6-dic-2026 no llegó ninguna pasada nocturna de Aqua a ninguno de los 11 (la de tarde sí) y el
  // tablero siguió en «Sistema Operativo»: la frescura mira la última pasada nocturna de cualquier sensor, y VIIRS llegaba
  // cada noche. Una anomalía débil que a veces sólo ve MODIS (foco sub-píxel, A77) tenía una mirada menos por noche y el
  // turno no se enteraba. Ni `no_medidas` lo decía: la búsqueda en NASA respondió bien, sólo que sin la pasada.
  //
  // EL DATO. `sin_pasada_nocturna` de data/cobertura/<volcán>.json (scripts/cobertura_publicada.py, S214, VC-03):
  // {fecha: [plataformas]} de los días-plataforma CERRADOS (buscados enteros: después del fin del día UTC más las 3 h de
  // latencia de LANCE) sin ningún record de esa plataforma con `solar_zenith_deg` > 90. Es por plataforma, sólo de días
  // cerrados (el día en curso nunca está) y se recalcula en cada corrida del NRT.
  //
  // LA REGLA. Por volcán, se juzga cada plataforma que cerró el último día cerrado del volcán (una que dejó de cerrar
  // días, por cese o por búsqueda caída, no se juzga: lo segundo ya lo dice `no_medidas`) y que no cesó según
  // cese_plataformas.js (Terra desde el 1-dic 16:00 UTC, Suomi NPP desde el 2-nov). Falta su noche si ese último día está
  // en `sin_pasada_nocturna` y ningún record suyo nocturno (mismo corte: cenit > 90) es de ese día o posterior: así el
  // aviso se apaga solo apenas llega una pasada nocturna, aunque su día no haya cerrado. El aviso de una plataforma sale
  // cuando le falta la noche a MÁS DE LA MITAD de los volcanes juzgados. Umbral medido (A115) en los 30 días de
  // data/cobertura de origin/main 17c6b1897: las noches legítimas sin pasada (volcán en el borde de la franja de Aqua)
  // marcaron 1 o 2 de 11 (6 casos) y la caída de Aqua 11 de 11 (3 noches)
  // (medición de S215; su salida no está en el repo). Se agrupa por sensor: «MODIS: sin
  // pasadas nocturnas desde ...» si faltan todas sus plataformas activas; si falta una, se nombra y se dice cuál sigue.
  //
  // NO es el aviso de cese que se quitó en S178 (#984, encargo: los textos fijos de la vía, del detector K y
  // del cese de Suomi NPP). Éste sale de los datos, sólo mientras falta la noche, y no se muestra para un cese anunciado.
  // Sólo display: no cambia ninguna potencia, nivel, clase ni frescura. Prueba: tests/test_aviso_sin_noche_s215.py.
  const SENSORES = [["MODIS", ["MODIS_AQUA", "MODIS_TERRA"]],
                    ["VIIRS 375", ["VIIRS_SNPP", "VIIRS_NOAA20", "VIIRS_NOAA21"]],
                    ["VIIRS 750", ["VIIRS_SNPP_750", "VIIRS_NOAA20_750", "VIIRS_NOAA21_750"]]];
  const SATELITE = { MODIS_AQUA: "Aqua", MODIS_TERRA: "Terra", VIIRS_SNPP: "Suomi NPP", VIIRS_SNPP_750: "Suomi NPP",
                     VIIRS_NOAA20: "NOAA-20", VIIRS_NOAA20_750: "NOAA-20", VIIRS_NOAA21: "NOAA-21", VIIRS_NOAA21_750: "NOAA-21" };
  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  function fechaCorta(t) { const d = new Date(t); return d.getUTCDate() + " " + MESES[d.getUTCMonth()]; }
  function horaUtc(t) { const d = new Date(t); return String(d.getUTCHours()).padStart(2, "0") + ":" + String(d.getUTCMinutes()).padStart(2, "0") + " UTC"; }
  function nocturno(r) { const v = r ? Number(r.solar_zenith_deg) : NaN; return r != null && r.solar_zenith_deg != null && isFinite(v) && v > 90; }
  function cesada(p, ahoraMs, ceses) {
    return (ceses || []).some(c => c && c.plataforma === SATELITE[p] && Date.parse(c.utc) <= ahoraMs);
  }

  // S217 (decisión 9 del bloque S216, aprobada por Nicolás el 2026-12-10): el juicio de UN volcán, en un solo lugar
  // para el aviso por sensor (sinNoche) y para la línea de su tarjeta (sinNocheVolcan). `cob`: su data/cobertura; `records`:
  // los que carga la vista. Devuelve null si el archivo no trae el dato, o {juzgadas: [plataformas juzgadas], faltan:
  // [{plataforma, ultimaMs (última pasada nocturna conocida, o null), inicio (primer día cerrado de la racha sin noche)}]}.
  function faltaNocheVolcan(cob, records, ahora, ceses) {
    const sin = cob && cob.sin_pasada_nocturna, cer = cob && cob.dias_cerrados;
    if (!sin || typeof sin !== "object" || Array.isArray(sin) || !cer || typeof cer !== "object") return null;
    const fechas = Object.keys(cer).filter(f => Array.isArray(cer[f]) && cer[f].length).sort();
    if (!fechas.length) return null;
    const ultimo = fechas[fechas.length - 1];
    const juzgadas = [], faltan = [];
    for (const p of cer[ultimo]) {
      if (!SATELITE[p] || cesada(p, ahora, ceses)) continue;
      juzgadas.push(p);
      if (!(sin[ultimo] || []).includes(p)) continue;
      let ultimaMs = null, despues = false;
      for (const r of records || []) {
        if (!r || r.sensor !== p || !nocturno(r)) continue;
        const f = String(r.datetime_utc || "");
        if (f.slice(0, 10) >= ultimo) { despues = true; break; }
        const t = msMinuto(f);
        if (isFinite(t) && (ultimaMs == null || t > ultimaMs)) ultimaMs = t;
      }
      if (despues) continue;
      let inicio = ultimo;           // primer día de la racha de días cerrados sin noche que termina en el último
      for (let i = fechas.length - 2; i >= 0 && (cer[fechas[i]] || []).includes(p) && (sin[fechas[i]] || []).includes(p); i--) inicio = fechas[i];
      faltan.push({ plataforma: p, ultimaMs, inicio });
    }
    return { juzgadas, faltan };
  }

  // entradas: [{volcan, nombre, cobertura (data/cobertura/<volcán>.json o null si no se leyó), records}]; opciones:
  // {ahoraMs, ceses}. Devuelve un aviso por sensor: {sensor, plataformas (las que faltan), siguen, afectados, juzgados,
  // desdeMs (última pasada nocturna más reciente entre los afectados, o null), desdeDia (primer día cerrado sin noche, si
  // no hay pasada conocida), volcanes: [{nombre, plataforma, ultimaMs}]}.
  function sinNoche(entradas, opciones) {
    const o = opciones || {};
    const ahora = o.ahoraMs != null ? o.ahoraMs : Date.now();
    const porPlat = {};    // plataforma -> {juzgados, afectados: [{nombre, ultimaMs, inicio}]}
    for (const e of entradas || []) {
      const f = e ? faltaNocheVolcan(e.cobertura, e.records, ahora, o.ceses) : null;
      if (!f) continue;
      for (const p of f.juzgadas) (porPlat[p] || (porPlat[p] = { juzgados: 0, afectados: [] })).juzgados += 1;
      for (const a of f.faltan) porPlat[a.plataforma].afectados.push(Object.assign({ nombre: e.nombre || e.volcan }, a));
    }
    // Mínimo de volcanes juzgados (verificador del PR #1222): una plataforma se juzga sólo si se pudo juzgar en MÁS DE
    // LA MITAD de los volcanes pedidos (6 de los 11 Tier A). POR QUÉ: con una falla de red que deja leer 1 archivo de 11,
    // «1 de 1 volcanes Tier A» es verdadero pero el turno lo lee como «todos»; y con la mitad o menos de los archivos no
    // se puede afirmar que la mayoría de los Tier A perdió la noche. Es la misma vara que la de afectados: así un aviso
    // dice siempre que le falta la noche a más de la mitad de lo leído, y lo leído es más de la mitad de los pedidos.
    // Calla cuando faltan archivos: en index.html eso ya lo dice el encabezado («Archivos sin leer», R4FEF-109) y en
    // las tres vistas la tarjeta del volcán dice «cobertura no disponible». Prueba: test_minimo_de_volcanes_juzgados.
    const pedidos = (entradas || []).filter(e => e).length;
    const out = [];
    for (const [sensor, plats] of SENSORES) {
      const activas = plats.filter(p => porPlat[p] && porPlat[p].juzgados * 2 > pedidos);
      const faltan = activas.filter(p => porPlat[p].afectados.length * 2 > porPlat[p].juzgados);
      if (!faltan.length) continue;
      const vols = [].concat(...faltan.map(p => porPlat[p].afectados));
      const conocidas = vols.map(v => v.ultimaMs).filter(t => t != null);
      out.push({ sensor, plataformas: faltan, siguen: activas.filter(p => !faltan.includes(p)),
                 afectados: Math.max(...faltan.map(p => porPlat[p].afectados.length)),
                 juzgados: Math.max(...faltan.map(p => porPlat[p].juzgados)),
                 desdeMs: conocidas.length ? Math.max(...conocidas) : null,
                 desdeDia: vols.map(v => v.inicio).sort().pop() || null, volcanes: vols });
    }
    return out;
  }

  // «MODIS: sin pasadas nocturnas desde 3 dic 07:25 UTC (11 de 11 volcanes Tier A)».
  function textoSinNoche(a) {
    const todas = !a.siguen.length;
    const desde = a.desdeMs != null ? fechaCorta(a.desdeMs) + " " + horaUtc(a.desdeMs)
                                    : "el " + fechaCorta(msDia(a.desdeDia));
    const sat = [...new Set(a.plataformas.map(p => SATELITE[p]))].join(" y ");
    const sigue = [...new Set(a.siguen.map(p => SATELITE[p]))].join(" y ");
    return a.sensor + ": sin pasadas nocturnas " + (todas ? "" : "de " + sat + " ") + "desde " + desde + " (" +
      (todas ? "" : "sigue " + sigue + "; ") + a.afectados + " de " + a.juzgados + " volcanes Tier A)";
  }

  function tituloSinNoche(a) {
    const t = ["Ninguna pasada nocturna de " + a.plataformas.map(nombrePlataforma).join(" ni ") + " en los días ya " +
      "cerrados (buscados enteros en NASA) ni después, en " + a.afectados + " de " + a.juzgados + " volcanes Tier A:"];
    for (const v of a.volcanes.slice(0, 12)) {
      t.push("· " + v.nombre + ": última pasada nocturna " + (v.ultimaMs != null ? fechaCorta(v.ultimaMs) + " " +
        horaUtc(v.ultimaMs) : "sin dato en los datos cargados") + " (" + SATELITE[v.plataforma] + ")");
    }
    t.push("No es un volcán tranquilo: esa mirada de noche falta (NASA no publicó la pasada o el satélite no la tomó; " +
      "la causa no se sabe desde aquí). Se apaga solo cuando vuelve una pasada nocturna. Una noche suelta sin pasada en " +
      "uno o dos volcanes (borde de la franja del satélite) no lo enciende: hace falta más de la mitad. Un cese " +
      "anunciado (Terra, Suomi NPP) no se avisa aquí. Sólo avisa: no cambia ninguna potencia, nivel ni clase.");
    return t.join("\n");
  }

  // ── S217: la misma falta, en la tarjeta de cada volcán (decisión 9 del bloque S216) ─────────────────────────────────
  //
  // POR QUÉ. El aviso de arriba sólo sale si a MÁS DE LA MITAD de los Tier A le falta la noche de una plataforma, para no
  // encenderse con la noche suelta de borde de franja (1 o 2 de 11). Pero ese volcán sí perdió su mirada nocturna y su
  // tarjeta no lo decía: un foco débil que esa noche sólo habría visto MODIS (A77) queda sin mirar y el turno lo lee
  // como volcán tranquilo. Ahora la tarjeta lo dice: «⊗ MODIS Aqua: sin pasada nocturna desde hace 48 h». Mismo juicio
  // que el aviso global (faltaNocheVolcan): una plataforma cesada o que dejó de cerrar días no se juzga, y se apaga solo
  // apenas llega una pasada nocturna. La antigüedad va como «hace N h», igual que la frescura de la tarjeta: no depende
  // de la zona horaria (la hora exacta, en UTC, va en el texto de ayuda). Sólo display: no cambia potencia, nivel ni
  // clase. Prueba: tests/test_tablero_detalles_s217.py.
  function sinNocheVolcan(cob, records, opciones) {
    const o = opciones || {};
    const f = faltaNocheVolcan(cob, records, o.ahoraMs != null ? o.ahoraMs : Date.now(), o.ceses);
    return f ? f.faltan : [];
  }

  function haceTexto(ms, ahora) {
    const h = Math.max(0, (ahora - ms) / 3600000);
    return h < 1 ? Math.round(h * 60) + " min" : h < 48 ? Math.round(h) + " h" : Math.round(h / 24) + " d";
  }

  // «MODIS Aqua: sin pasada nocturna desde hace 48 h» (varias plataformas, separadas por « · »).
  function textoSinNocheVolcan(faltan, ahoraMs) {
    const ahora = ahoraMs != null ? ahoraMs : Date.now();
    return (faltan || []).map(f => nombrePlataforma(f.plataforma) + ": sin pasada nocturna " +
      (f.ultimaMs != null ? "desde hace " + haceTexto(f.ultimaMs, ahora) : "en los datos cargados")).join(" · ");
  }

  function tituloSinNocheVolcan(faltan) {
    const t = [];
    for (const f of faltan || []) {
      t.push(nombrePlataforma(f.plataforma) + ": ninguna pasada nocturna en los días cerrados desde el " +
        fechaCorta(msDia(f.inicio)) + " (día UTC, buscado entero en NASA) ni después. Última pasada nocturna: " +
        (f.ultimaMs != null ? fechaCorta(f.ultimaMs) + " " + horaUtc(f.ultimaMs) : "ninguna en los datos cargados") + ".");
    }
    t.push("Esa mirada de noche falta para este volcán. Si es una noche suelta, lo normal es el borde de la franja del " +
      "satélite; si le falta a la mayoría de los Tier A, el aviso bajo el encabezado lo dice. Se apaga solo cuando llega " +
      "una pasada nocturna. Un cese anunciado (Terra, Suomi NPP) no se avisa. Sólo avisa: no cambia ninguna potencia, " +
      "nivel ni clase.");
    return t.join("\n");
  }

  // Pinta en `host` (elemento vacío de la tarjeta) la línea del volcán. `opciones.records`: los records del volcán, o
  // una función que los devuelve al pintar (así repintar() usa los del sondeo más reciente); `antes`/`despues` como en
  // pintar(). Sin falta, o si el archivo no se pudo leer (eso ya lo dice la línea de pintar()), el host queda oculto.
  let pintadosNoche = [];               // [{host, volcan, opciones}] para repintar()
  async function pintarSinNocheVolcan(host, volcan, opciones) {
    const o = opciones || {};
    if (!host) return [];
    pintadosNoche = pintadosNoche.filter(x => x.host !== host && x.host.isConnected !== false);
    pintadosNoche.push({ host, volcan, opciones: o });
    host.style.display = "none";
    const r = await cargar(volcan, o.base);
    const recs = typeof o.records === "function" ? o.records() : o.records;
    const ahora = o.ahoraMs != null ? o.ahoraMs : Date.now();
    const ceses = o.ceses || (typeof raiz.CesePlataformas !== "undefined" ? raiz.CesePlataformas.CESES : []);
    const faltan = r.estado === "ok" ? sinNocheVolcan(r.datos, recs || [], { ahoraMs: ahora, ceses }) : [];
    host.textContent = "";
    host.title = "";
    if (!faltan.length) return faltan;
    host.style.display = "";
    host.style.color = COLOR;
    host.style.cursor = "help";
    host.textContent = (o.antes || "") + SIMBOLO + " " + textoSinNocheVolcan(faltan, ahora) + (o.despues || "");
    host.title = tituloSinNocheVolcan(faltan);
    return faltan;
  }

  // Pinta (o apaga) la línea #aviso-sin-noche bajo el <header> de `doc`. `fuente()` devuelve [{volcan, nombre,
  // records}] en el momento de pintar (los records del sondeo más reciente); la cobertura se lee con cargar() (misma
  // caché que las tarjetas). repintar() la vuelve a llamar. Devuelve los avisos (para pruebas).
  let sinNocheFuente = null;
  async function pintarSinNoche(doc, fuente, opciones) {
    if (!doc || typeof fuente !== "function") return [];
    sinNocheFuente = { doc, fuente, opciones: opciones || {} };
    const o = opciones || {};
    const vols = fuente() || [];
    const cobs = await Promise.all(vols.map(v => cargar(v.volcan, o.base)));
    const entradas = vols.map((v, i) => Object.assign({}, v, { cobertura: cobs[i].estado === "ok" ? cobs[i].datos : null }));
    const ceses = o.ceses || (typeof raiz.CesePlataformas !== "undefined" ? raiz.CesePlataformas.CESES : []);
    const avisos = sinNoche(entradas, { ahoraMs: o.ahoraMs, ceses });
    let div = doc.getElementById ? doc.getElementById("aviso-sin-noche") : null;
    if (!avisos.length) { if (div) { div.style.display = "none"; div.textContent = ""; div.title = ""; } return avisos; }
    if (!div) {
      div = doc.createElement("div");
      div.id = "aviso-sin-noche";
      div.setAttribute("role", "note");
      div.style.cssText = "margin:6px 16px;padding:4px 10px;border:1px solid " + COLOR + ";border-radius:4px;color:" + COLOR +
        ";background:rgba(206,147,216,0.08);font-size:0.82rem;line-height:1.4;overflow-wrap:anywhere;cursor:help;";
      const ancla = doc.querySelector ? doc.querySelector("header") : null;
      if (ancla && ancla.parentNode) ancla.parentNode.insertBefore(div, ancla.nextSibling);
      else if (doc.body) doc.body.insertBefore(div, doc.body.firstChild);
    }
    div.style.display = "";
    div.textContent = avisos.map(a => SIMBOLO + " " + textoSinNoche(a)).join(" · ");
    div.title = avisos.map(tituloSinNoche).join("\n\n");
    return avisos;
  }

  // R4FEF-106: vuelve a pintar los avisos que siguen en la página (relee los archivos cuya lectura venció). Para el
  // sondeo de index.html cuando ningún volcán cambió y no se redibujan las tarjetas. S215: también vuelve a juzgar el
  // aviso por sensor con los records del momento (sinNocheFuente). S217: y la línea nocturna de cada tarjeta.
  function repintar() {
    pintados = pintados.filter(x => x.host.isConnected !== false);
    const p = pintados.slice().map(x => pintar(x.host, x.volcan, x.opciones));
    pintadosNoche = pintadosNoche.filter(x => x.host.isConnected !== false);   // S217: la línea nocturna de cada tarjeta
    for (const x of pintadosNoche.slice()) p.push(pintarSinNocheVolcan(x.host, x.volcan, x.opciones));
    if (sinNocheFuente) p.push(pintarSinNoche(sinNocheFuente.doc, sinNocheFuente.fuente, sinNocheFuente.opciones));
    return Promise.all(p);
  }

  const api = { COLOR, SIMBOLO, VIGENCIA_MS, TXT_NO_DISPONIBLE, REINTENTO_NRT, REINTENTO_SOMBRA, cargar, pendientes, conteo, textoCorto, lineaItem, titulo,
                pintar, repintar, nombrePlataforma, fallas: () => Object.assign({}, fallas),
                sinNoche, textoSinNoche, tituloSinNoche, pintarSinNoche,
                faltaNocheVolcan, sinNocheVolcan, textoSinNocheVolcan, tituloSinNocheVolcan, pintarSinNocheVolcan };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.CoberturaTablero = api;
})(typeof window !== "undefined" ? window : this);
