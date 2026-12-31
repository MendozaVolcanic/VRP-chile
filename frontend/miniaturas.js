// S184: panel «Últimas 10 pasadas» de la página del volcán, como el «Latest images» de MIROVA
// (docs/DISENO_MINIATURAS_POR_PASADA.md). POR QUÉ: una pasada con VRP 0 no dice si el volcán estaba tranquilo, si una
// nube lo tapaba o si la escena quedó cortada en el borde de la franja; la miniatura lo deja ver. Sólo muestra: no
// cambia ninguna detección ni ningún número del tablero.
//
// Lee data/miniaturas/<Volcan>/indice.json y los PNG que escribe el NRT (pipeline/miniaturas.py). Cada PNG es el NTI
// de la grilla de MIROVA del volcán en gris (0 a 254, escala fija), con 255 = sin dato. Aquí se pinta: el gris tal
// cual, el sin dato con un tramado (no blanco, para no confundirlo con un foco saturado, como pasa en MIROVA) y los
// píxeles alertados del índice en rojo encima. El borde va con el color de la clase de la pasada.
const Miniaturas = (() => {
  // S220: nombre del sensor con satélite y resolución (frontend/etiqueta_sensor.js); sin el módulo, la clave tal cual.
  function nombreSensor(s) {
    return typeof EtiquetaSensor !== "undefined" ? EtiquetaSensor.nombre(s) : String(s == null ? "" : s);
  }
  const FAMILIAS = [
    { key: "VIIRS375", label: "VIIRS 375" },
    { key: "VIIRS750", label: "VIIRS 750" },
    { key: "MODIS",    label: "MODIS" },
  ];
  // R4FB-104 (auditoría Codex ronda 4, S199): TODOS los motivos con que la vía deja una escena sin medir
  // (diag_codigo_mirova.motivo_vacio, pipeline/mirova_v750_codigo.py). POR QUÉ: antes sólo se reconocían los dos
  // primeros y los otros tres caían a «Sin anomalía», que afirma una medición negativa; una escena sin radiancia, con el
  // cráter sin contraste que comparar o una pasada MODIS sin fondo no dicen nada del volcán. [rótulo corto, explicación].
  // S251: los de escena inválida y fondo no estimado dependen del sensor y de la regla con que se midió: los escribe
  // CraterNoMedido.porQueNoMedida, igual que en la tabla de pasadas. Los de aquí quedan por si ese archivo no cargó.
  const MOTIVOS = {
    escena_invalida: ["escena inválida", "El detector no midió esta escena: la mitad o más de la grilla " +
      "quedó sin dato útil (borde de la franja o del gránulo, o nubes muy frías)."],
    sunglint: ["reflejo solar", "La pasada no se pudo medir: el reflejo del sol sobre la escena la anula (corte de 12° " +
      "del código de MIROVA)."],
    fondo_no_estimado: ["fondo no estimado", "La vía no midió esta pasada MODIS: los píxeles calientes quedaron junto a " +
      "un hueco de datos."],
    crater_no_evaluado: ["cráter no evaluable", "Una parte de la escena se vio, pero en el 7 x 7 del cráter no quedó " +
      "ninguna celda con contraste que comparar (borde de la franja, escaneos sin dato o nube muy fría justo encima) y no hubo " +
      "alertados en ninguna parte: el cráter no se miró. El código de MIROVA deja ese VRP indefinido."],
    sin_radiancia_valida: ["sin radiancia válida", "La grilla del volcán quedó sin ninguna radiancia válida que " +
      "interpolar: no hubo medición."],
    // S199 (F8-107, F3-102, R3F3-102; acta de cierre de la auditoría Codex): pipeline/mirova_v750_codigo.py,
    // MOTIVO_ANGULO_AUSENTE.
    angulo_ausente: ["sin ángulo", "El gránulo no trajo un ángulo válido del sol o del satélite: no se pudo saber si " +
      "era de noche ni cuánto reflejo solar había, y la vía no midió la pasada."],
  };
  const COLA_NO_MEDIDA = " No dice nada de la actividad del volcán: no es «sin anomalía». El 0 MW guardado no es una medición.";
  const SIN_IMAGEN = {
    detector_k: "Sin imagen: esta pasada la leyó el detector K de guardia, que no usa la grilla de MIROVA",
    sin_granulo_en_esta_corrida: "Sin imagen: el gránulo no se pudo volver a bajar",
  };
  const cache = {};
  // S198: misma raíz que el resto del tablero (BASE_PATH de index.html): en Pages es "" y servido desde la raíz del
  // repo es "/", porque la página cuelga de /frontend/ y los datos de /data/.
  const raiz = () => (typeof BASE_PATH === "string" ? BASE_PATH : "");
  let familiaElegida = null;
  // S226 (verificador de #1358): el sondeo de index.html vuelve a montar el panel cada 5 minutos; las casillas marcadas
  // se guardan aquí por volcán y sensor, con la clave de la pasada, y sobreviven mientras la pasada siga en el índice.
  const marcadasGuardadas = {};

  // R4FEF-109 (Codex ronda 4, S199): un índice que no se pudo leer (red, JSON cortado, error del servidor) no se guarda
  // en caché y el panel lo dice; antes quedaba null toda la sesión y el panel desaparecía sin aviso. Un 404 sigue siendo
  // «este volcán no tiene miniaturas» (los 34 de la sombra) y no muestra nada.
  const fallas = {};
  // R4FEF-107, segunda mitad (Codex ronda 4, S200). POR QUÉ: el índice leído bien quedaba en caché toda la sesión; el
  // sondeo de index.html redibuja el panel cuando el NRT trae pasadas nuevas, pero el panel seguía con el índice viejo
  // (la tabla mostraba la pasada nueva y «Últimas 10 pasadas» no) hasta recargar. Una lectura, buena o 404, vale
  // VIGENCIA_MS, la cadencia del sondeo de index.html y de cobertura.js, y después se relee.
  // Prueba: tests/test_miniaturas_relectura_r4fef107.py
  const VIGENCIA_MS = 5 * 60 * 1000;
  const leidoEn = {};
  async function cargarIndice(volcan) {
    if (volcan in cache && Date.now() - leidoEn[volcan] < VIGENCIA_MS) return cache[volcan];
    let idx = null, falla = null;
    try {
      const r = await fetch(`${raiz()}data/miniaturas/${encodeURIComponent(volcan)}/indice.json`, { cache: "no-cache" });
      if (r.ok) idx = await r.json();
      else if (r.status !== 404) falla = "HTTP " + r.status;
    } catch (e) { idx = null; falla = e && e.name === "SyntaxError" ? "JSON ilegible" : "falla de red"; }
    const antes = fallas[volcan];
    if (falla) fallas[volcan] = falla; else delete fallas[volcan];
    if (antes !== fallas[volcan] && typeof window !== "undefined" && typeof window.dispatchEvent === "function" &&
        typeof CustomEvent === "function") window.dispatchEvent(new CustomEvent("vrp-falla-capa"));   // el encabezado lo cuenta
    if (falla) return null;   // no se guarda: se reintenta la próxima vez que se abra el volcán
    cache[volcan] = idx;
    leidoEn[volcan] = Date.now();
    return idx;
  }

  function nodo(tag, cls, texto) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (texto != null) e.textContent = texto;
    return e;
  }

  function colorVar(nombre, defecto) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(nombre).trim();
    return v || defecto;
  }

  // Pinta el PNG en un canvas de n x n celdas: gris, sin dato tramado, alertados en rojo.
  function pintar(canvas, img, entrada) {
    const n = entrada.n || img.naturalWidth;
    canvas.width = n; canvas.height = n;
    const ctx = canvas.getContext("2d");
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(img, 0, 0, n, n);
    const datos = ctx.getImageData(0, 0, n, n);
    const px = datos.data;
    for (let f = 0; f < n; f++) {
      for (let c = 0; c < n; c++) {
        const k = (f * n + c) * 4;
        if (px[k] === 255) {                         // sin dato: tramado diagonal claro
          const t = ((f + c) % 4 < 2) ? 215 : 238;
          px[k] = t; px[k + 1] = t + 6; px[k + 2] = 255;
        }
      }
    }
    for (const [f, c] of entrada.alertadas || []) {
      if (f < 0 || c < 0 || f >= n || c >= n) continue;
      const k = (f * n + c) * 4;
      px[k] = 255; px[k + 1] = 23; px[k + 2] = 68; px[k + 3] = 255;
    }
    ctx.putImageData(datos, 0, 0);
  }

  function minutos(dt) {
    const ms = Date.parse(String(dt).replace(" ", "T") + (String(dt).length <= 16 ? ":00Z" : "Z"));
    return isNaN(ms) ? null : ms / 60000;
  }

  const CNM = () => (typeof CraterNoMedido !== "undefined" ? CraterNoMedido : null);   // frontend/crater_no_medido.js
  const CUMBRE = () => (typeof CumbreTablero !== "undefined" ? CumbreTablero : null);   // frontend/cumbre.js

  function km(x) {   // como cumbre.js: un decimal bajo 10 km, coma decimal
    return (typeof x === "number" && Number.isFinite(x)) ? x.toFixed(x < 10 ? 1 : 0).replace(".", ",") + " km" : null;
  }

  // R4FB-104, R4FB-105, R4FB-106 y R4FB-V202 (auditoría Codex ronda 4, S199): qué dice el pie de la tarjeta. POR QUÉ.
  // La imagen pinta en rojo TODOS los alertados de la pasada, y la potencia que se publica es la del tablero (eqVrp), que
  // con «Solo cráter» vale 0 para una detección lejana. Leer ese 0 como «Sin anomalía» al lado de píxeles rojos le dice
  // al geólogo de turno que no hubo calor (6 de 120 tarjetas al 2026-11-24, VIIRS 375 de Isluga, Láscar, Lastarria y
  // Planchón-Peteroa). Tampoco es «Sin anomalía» una escena que la vía no midió, ni un cráter con la MIR perdida. Se usa
  // la misma lógica que la tabla de «Últimas pasadas» (rotuloPasadaSinPublicar de index.html) y las marcas de
  // crater_no_medido.js, en este orden: escena no medida (motivo_vacio), falta el record del tablero, potencia publicada,
  // cráter no medido, anomalía lejana, anomalía no publicada, sin anomalía. Con opts.recordDe, si el record de la pasada
  // no está (el JSON del volcán no cargó o ya no tiene esa pasada) NO se cae a la potencia del índice: esa es la suma de
  // todos los alertados, sin el filtro de lejanas, y mostraba lejanas como potencia del cráter (R4FB-V202). Sólo display:
  // no cambia ninguna potencia, nivel, clase ni detección.
  // Devuelve {tipo, texto, title, vrp, avisos: [{texto, title}]}; tipo: con | no_medida | sin_dato | cnm | lejana |
  // no_publicada | nada.
  function estado(entrada, opts) {
    const conRecord = typeof opts.recordDe === "function";
    const rec = conRecord ? (opts.recordDe(entrada) || null) : null;
    const diag = rec && rec.diag_codigo_mirova && typeof rec.diag_codigo_mirova === "object" ? rec.diag_codigo_mirova : null;
    const motivo = (diag && diag.motivo_vacio) || entrada.motivo_vacio || null;
    if (motivo) {
      const m = MOTIVOS[motivo], C = CNM(), propio = C && C.porQueNoMedida ? C.porQueNoMedida(motivo, rec || entrada) : null;
      return { tipo: "no_medida", texto: "No medida: " + (m ? m[0] : String(motivo).replace(/_/g, " ")),
               title: (propio || (m ? m[1] : "El detector dejó esta escena sin medir (" + motivo + ").")) + COLA_NO_MEDIDA,
               vrp: 0, avisos: [] };
    }
    const sinDato = { tipo: "sin_dato", texto: "Sin dato del tablero", vrp: 0, avisos: [],
      title: "No se encontró esta pasada en los datos del volcán (no cargaron o ya no la traen), así que no se puede " +
        "decir qué potencia publica el tablero. La imagen y sus píxeles rojos sí son de la pasada; la suma de todos sus " +
        "alertados no se muestra porque incluiría las detecciones lejanas que el tablero no publica con «Solo cráter»." };
    if (conRecord && !rec) return sinDato;
    const vrp = opts.vrpDe ? opts.vrpDe(entrada, rec) : (entrada.vrp_mw || 0);
    if (typeof vrp !== "number" || !Number.isFinite(vrp)) return sinDato;
    const C = CNM();
    const cnm = rec && C ? C.craterNoMedido(rec) : null;
    const fondo = rec && C ? C.fondoNoEstimado(rec) : null;
    const avisoCrater = cnm ? { texto: C.SIMBOLO + " " + C.textoCrater(cnm), title: C.tituloCrater(cnm) } : null;
    const avisoFondo = fondo ? { texto: C.SIMBOLO + " " + C.textoFondo(fondo), title: C.tituloFondo(fondo) } : null;
    if (vrp > 0) {
      return { tipo: "con", texto: `VRP = ${(vrp >= 10 ? vrp.toFixed(1) : vrp < 0.005 ? "<0.01" : vrp.toFixed(2)).replace(".", ",")} MW`, title: "", vrp,
               avisos: [avisoCrater, avisoFondo].filter(Boolean) };
    }
    if (cnm && C.esNoMedido(cnm)) {
      return { tipo: "cnm", texto: "Cráter no medido", title: C.tituloCrater(cnm), vrp: 0,
               avisos: [avisoFondo].filter(Boolean) };
    }
    const fuente = rec || entrada;
    const nAlert = Math.max(fuente.n_anomalous_pixels || 0, (entrada.alertadas || []).length);
    const conCumulo = !!(rec && rec.primary_cluster && (rec.primary_cluster.vrp_mw || 0) > 0);
    const avisos = [avisoCrater, avisoFondo].filter(Boolean);
    if (nAlert > 0 || conCumulo) {
      const dist = km(fuente.final_hotspot_dist_km);
      if (fuente.distance_class === "far") {
        const radio = km(opts.radioKm);
        // La regla «radiante» (D8') pone la pasada lejos aunque también haya alertados en la cumbre; la marca de cumbre.js
        // que ya llevan la tabla y el mapa lo avisa, y aquí también (si no, «lejana» escondería el calor del cráter).
        const Cu = CUMBRE();
        const mcu = rec && Cu ? Cu.calorEnCumbre(rec, opts.radioKm) : null;
        if (mcu) avisos.unshift({ texto: "◉ " + Cu.textoCumbre(mcu), title: Cu.tituloCumbre(mcu, rec, opts.radioKm),
                                  color: Cu.COLOR });
        // S216 (decisión 6; re-verificación de #1251, R2): con la clase medida desde el centro de la grilla de MIROVA,
        // «lejana» va con la distancia desde ese centro y la del cráter queda entre paréntesis, rotulada.
        const pcf = rec && rec.primary_cluster;
        const dCentro = rec && rec.origen_dist_clase === "centro_grilla_x0y0" && pcf ? km(pcf.centroid_dist_km) : null;
        const donde = dCentro
          ? ", con el foco más radiante a " + dCentro + " del centro de la grilla de MIROVA" + (dist ? " (" + dist +
            " del " + (fuente._crater || "cráter") + ")" : "") + ", fuera del radio de la cumbre" + (radio ? " (" + radio + " medidos desde ese centro)" : "")
          : (dist ? ", con el foco más radiante a " + dist + " del " + (fuente._crater || "cráter") : "") + ", fuera del radio del cráter" +
            (radio ? " (" + radio + ")" : "");
        return { tipo: "lejana", texto: "Anomalía lejana" + (dCentro ? ", " + dCentro + " del centro de MIROVA" : (dist ? ", " + dist : "")),
          vrp: 0, avisos,
          title: "La pasada tuvo " + (nAlert === 1 ? "1 píxel alertado" : nAlert + " píxeles alertados") + donde +
            ": son los píxeles rojos de la imagen. Con «Solo cráter» el tablero " +
            "no publica la potencia de las detecciones lejanas; con «Incluir lejanas» cuenta. No es «sin anomalía»." };
      }
      return { tipo: "no_publicada", texto: "Anomalía no publicada", vrp: 0, avisos,
        title: "La pasada tuvo píxeles anómalos, pero ninguno cuenta como detección publicada: lejana (fuera del radio " +
          "del cráter, con «Solo cráter»), descartada por el pipeline o marcada como artefacto térmico. Con «Incluir " +
          "lejanas» las lejanas vuelven a contar." };
    }
    return { tipo: "nada", texto: "Sin anomalía", title: "", vrp: 0, avisos };
  }

  // ── S226: descarga de las miniaturas (PNG) y KMZ de las pasadas marcadas ─────────────────────────────────────────
  // POR QUÉ. MIROVA ofrece el TIF y el KMZ sólo de la última pasada. El turno quiere bajar la escena de cualquiera de
  // las últimas 10 y verla en Google Earth bajo los píxeles alertados, para saber si había nubes o si quedó cortada en
  // el borde de la franja. Sólo display: el PNG es el canvas de la tarjeta, los polígonos y el VRP son los del mapa del
  // volcán (opts.kmzDe, la misma conversión que su botón KMZ) y la escena se ubica con las esquinas de la grilla de
  // MIROVA (frontend/esquinas_grillas.js). Ningún valor publicado cambia. Prueba: tests/test_miniaturas_descarga_s226.py
  const PASO_KM = { VIIRS375: 0.375, VIIRS750: 0.75, MODIS: 1 };
  const descargaDisponible = () => typeof KmzPixeles !== "undefined";
  const clave = (e) => e.datetime_utc + "|" + e.sensor;
  const rotuloVolcan = (volcan, opts) => {
    const v = typeof opts.volcanKmz === "function" ? opts.volcanKmz() : null;
    return { v: v || { name: volcan, label: volcan }, label: (v && (v.label || v.name)) || volcan };
  };

  // VRP_<volcán>_<sensor>_<AAAAMMDD>_<HHMM>.png, con el criterio de KmzPixeles.nombreArchivo (sin tildes ni espacios).
  function nombrePng(label, entrada) {
    return KmzPixeles.nombreArchivo(label, entrada.sensor, entrada.datetime_utc, "png");
  }

  // Lo que va al KMZ por las entradas marcadas: {pasadas: [{record, pixeles, vrpMw, via, ladoKm, escena?, nota}],
  // excluidas: [{entrada, motivo}]}. pngDe(entrada) da los bytes del PNG de la tarjeta (o null si no hay imagen o no
  // cargó). POR QUÉ la nota: una carpeta sin escena o sin polígonos tiene que decir por qué, para que el turno no la lea
  // como «no había nada». S226 (verificador de #1358): una sola frase por caso (escena sí o no, record sí o no, píxeles
  // sí o no) que dice sólo lo que la carpeta trae; una pasada sin escena ni polígonos no aporta nada al KMZ y queda
  // fuera, con su motivo, que el documento y el panel informan.
  function pasadasKmz(entradas, fam, volcan, opts, pngDe) {
    const E = typeof EsquinasGrillas !== "undefined" ? EsquinasGrillas : null;
    const esq = E && E[volcan] && E[volcan][fam];
    const { label } = rotuloVolcan(volcan, opts);
    const pasadas = [], excluidas = [];
    const PANEL = "como en el panel «Últimas 10 pasadas»";
    const SIN_REC = "no se encontró esta pasada en los datos del volcán del tablero, así que la carpeta no lleva " +
                    "polígonos ni VRP";
    for (const e of entradas) {
      const rec = typeof opts.recordDe === "function" ? opts.recordDe(e) : null;
      let p;
      if (rec && typeof opts.kmzDe === "function") p = Object.assign({}, opts.kmzDe(rec));
      else {
        p = { record: { datetime_utc: e.datetime_utc, sensor: e.sensor, granule: e.granule,
                        product_version: e.product_version, anomaly_pixels: [] },
              pixeles: [], vrpMw: null, via: e.via_codigo_mirova === true, ladoKm: PASO_KM[fam] || 1 };
      }
      const nPix = (Array.isArray(p.pixeles) ? p.pixeles : ((p.record && p.record.anomaly_pixels) || []))
        .filter(x => x && Number.isFinite(x.lat) && Number.isFinite(x.lon)).length;
      const png = e.archivo ? pngDe(e) : null;
      // Por qué no hay escena, cuando no la hay.
      const sinEscena = !e.archivo ? (SIN_IMAGEN[e.sin_imagen] || "Sin imagen")
        : !esq ? "Sin las esquinas de la grilla de MIROVA de este volcán, la escena no se pudo ubicar"
        : "La imagen de la pasada no cargó en el navegador";
      const pix = nPix === 1 ? "su 1 píxel alertado" : "sus " + nPix + " píxeles alertados";
      if (png && esq) {
        p.escena = { archivo: "escenas/" + nombrePng(label, e), png, quad: esq.quad };
        p.nota = !rec ? "Escena NTI de la pasada, " + PANEL + "; " + SIN_REC + " (los alertados, si los hubo, se ven en " +
                        "rojo en la escena)."
          : nPix > 0 ? "Escena NTI de la pasada, " + PANEL + ", y encima " + pix + "."
          : "Escena NTI de la pasada, " + PANEL + "; la pasada no tiene píxeles medidos en los datos del tablero " +
            "(sin píxeles alertados).";
      } else if (rec && nPix > 0) {
        p.nota = sinEscena + ": la carpeta lleva sólo " + pix + ", sin la escena.";
      } else {
        excluidas.push({ entrada: e, motivo: sinEscena + (rec ? " y la pasada no tiene píxeles alertados" : "; " +
                         "además, la pasada no se encontró en los datos del volcán del tablero") +
                         ": quedó fuera del KMZ porque no aportaba ni escena ni polígonos." });
        continue;
      }
      pasadas.push(p);
    }
    return { pasadas, excluidas };
  }

  // PNG de la tarjeta tal como se ve (gris, tramado, rojos), agrandado por un factor entero sin suavizar, para que
  // cada celda se vea como un cuadrado nítido al abrirla o al estirarla en Google Earth.
  function pngDeCanvas(cv) {
    const n = cv.width, f = Math.max(1, Math.ceil(512 / n));
    const g = document.createElement("canvas");
    g.width = n * f; g.height = n * f;
    const ctx = g.getContext("2d");
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(cv, 0, 0, n * f, n * f);
    return new Promise((ok, mal) => g.toBlob(b => b ? b.arrayBuffer().then(a => ok(new Uint8Array(a)), mal)
                                                    : mal(new Error("toBlob vacío")), "image/png"));
  }

  function tarjeta(base, entrada, siguiente, opts, ctl) {
    const est = estado(entrada, opts);
    const vrp = est.vrp;
    const nivel = opts.getLevel && vrp > 0 ? opts.getLevel(vrp) : null;
    const t = nodo("figure", "mini-tarjeta" + (vrp > 0 ? " mini-con" : "") +
      (est.tipo === "lejana" || est.tipo === "no_publicada" ? " mini-lejana" : "") +
      (est.tipo === "no_medida" || est.tipo === "sin_dato" || est.tipo === "cnm" ? " mini-no-medida" : ""));
    t.dataset.estado = est.tipo;
    if (nivel && vrp > 0) t.dataset.nivel = nivel.key;
    const fecha = nodo("figcaption", "mini-fecha", opts.fmtHora ? opts.fmtHora(entrada.datetime_utc) : entrada.datetime_utc);
    fecha.title = entrada.datetime_utc + " UTC · " + (entrada.granule || "");
    t.appendChild(fecha);
    const marco = nodo("div", "mini-marco");
    let cv = null;
    if (entrada.archivo) {
      cv = nodo("canvas", "mini-canvas");
      cv.setAttribute("role", "img");
      cv.setAttribute("aria-label", `NTI de la pasada ${entrada.datetime_utc} UTC, ${nombreSensor(entrada.sensor)}`);
      const img = new Image();
      img.onload = () => { pintar(cv, img, entrada); if (ctl) ctl.lienzos.set(clave(entrada), cv); };
      img.onerror = () => { marco.textContent = "No cargó la imagen"; };
      img.src = `${base}/${entrada.archivo}`;
      marco.appendChild(cv);
    } else {
      marco.appendChild(nodo("div", "mini-vacia", SIN_IMAGEN[entrada.sin_imagen] || "Sin imagen"));
    }
    t.appendChild(marco);
    const pie = nodo("div", "mini-pie");
    const l1 = nodo("div", "mini-vrp", est.texto);
    if (est.title) l1.title = est.title;
    pie.appendChild(l1);
    for (const a of est.avisos) {   // R4FB-105: las marcas de crater_no_medido.js, como en la tabla y los gráficos
      const ma = nodo("div", "mini-marca", a.texto);
      ma.title = a.title;
      if (a.color) ma.style.color = a.color;
      pie.appendChild(ma);
    }
    const zen = entrada.sensor_zenith_deg, azi = entrada.sensor_azimuth_deg;
    pie.appendChild(nodo("div", "mini-geo",
      (zen != null ? `cenit ${Math.round(zen)}°` : "cenit ?") + (azi != null ? ` · azimut ${Math.round(azi)}°` : "")));
    // S220: con el módulo, satélite y resolución (antes «NOAA20», sin decir 375 o 750); sin él, el texto corto de antes.
    let l3 = (typeof EtiquetaSensor !== "undefined" ? EtiquetaSensor.nombre(entrada.sensor)
              : String(entrada.sensor || "").replace(/^VIIRS_|^MODIS_/, "").replace(/_750$/, "")) +
             (entrada.product_version === "nrt" ? " · provisorio" : "")   // S239: la palabra de la tabla y las tarjetas;
    // S198: desde que main abrió el día de MODIS (S193) el store trae pasadas diurnas; de día el MIR suma luz solar
    // reflejada y la imagen sale más clara sin que haya calor, así que se dice.
    if (entrada.dayflag === 1) l3 += " · de día";
    if (siguiente && siguiente.sensor === entrada.sensor) {
      const a = minutos(entrada.datetime_utc), b = minutos(siguiente.datetime_utc);
      if (a != null && b != null && Math.abs(a - b) <= 6) {
        l3 += " · mismo paso que la siguiente";
      }
    }
    pie.appendChild(nodo("div", "mini-sat", l3));
    // S226: casilla para el KMZ y, con imagen, «⭳ PNG».
    if (ctl) {
      const fila = nodo("div", "mini-bajar");
      const lab = nodo("label", "mini-marcar-lab");
      const cb = nodo("input", "mini-marcar");
      cb.type = "checkbox";
      cb.title = "Incluir esta pasada en el KMZ de las marcadas";
      cb.checked = ctl.marcadas.has(clave(entrada));
      cb.addEventListener("change", () => {
        if (cb.checked) ctl.marcadas.add(clave(entrada)); else ctl.marcadas.delete(clave(entrada));
        ctl.alCambiar();
      });
      ctl.casillas.push([cb, entrada]);
      lab.appendChild(cb);
      lab.appendChild(nodo("span", null, "KMZ"));
      fila.appendChild(lab);
      if (entrada.archivo) {
        const b = nodo("button", "mini-png", "⭳ PNG");
        b.type = "button";
        b.title = "Bajar la imagen de esta pasada tal como se ve aquí (NTI en gris, tramado = sin dato, rojo = alertado)";
        b.addEventListener("click", () => {
          if (!cv || !cv.width) return;
          pngDeCanvas(cv).then(bytes => KmzPixeles.bajar(bytes, nombrePng(ctl.label(), entrada), "image/png"))
            .catch(e => console.error("VRP Chile: no se pudo armar el PNG de la miniatura", e));
        });
        fila.appendChild(b);
      }
      // S254: el GeoTIFF de ESTA pasada, donde se mira la imagen (antes sólo había botón junto al mapa). Sólo si ya está publicado.
      if (opts.tifVolcan) TifPasada.lista(opts.tifVolcan).then(nombres => {
        const e = TifPasada.estado(opts.tifVolcan, entrada, nombres);
        if (e.tipo !== "archivo") return;
        const a = nodo("a", "mini-png", "⭳ TIF"); a.href = e.href; a.rel = "noopener"; a.title = e.titulo;
        fila.appendChild(a);
      });
      pie.appendChild(fila);
    }
    t.appendChild(pie);
    return t;
  }

  function estilos() {
    if (document.getElementById("mini-estilos")) return;
    const s = document.createElement("style");
    s.id = "mini-estilos";
    s.textContent = `
      .mini-panel { margin: 18px 0; }
      .mini-cab { display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px 14px; margin-bottom: 8px; }
      .mini-cab h3 { margin: 0; font-size: 1rem; }
      .mini-tabs button { background: transparent; border: 1px solid var(--border, #3a4a5c); color: inherit;
        border-radius: 4px; padding: 2px 8px; margin-right: 4px; cursor: pointer; font: inherit; font-size: .85rem; }
      .mini-tabs button[aria-pressed="true"] { background: var(--border, #3a4a5c); }
      .mini-grilla { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; }
      @media (max-width: 760px) { .mini-grilla { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
      .mini-tarjeta { margin: 0; font-size: .78rem; text-align: center; min-width: 0; }
      .mini-fecha { color: var(--muted, #7a8fa6); margin-bottom: 3px; }
      .mini-con .mini-fecha, .mini-con .mini-vrp { color: var(--red, #f44336); font-weight: 600; }
      .mini-marco { border: 3px solid var(--border, #3a4a5c); aspect-ratio: 1 / 1; background: #10161d;
        display: flex; align-items: center; justify-content: center; }
      .mini-tarjeta[data-nivel="vlow"] .mini-marco { border-color: var(--niv-vlow-t, #dbe4ee); }
      .mini-tarjeta[data-nivel="low"] .mini-marco { border-color: var(--niv-low-t, #2ecc40); }
      .mini-tarjeta[data-nivel="mod"] .mini-marco { border-color: var(--niv-mod-t, #ffdc00); }
      .mini-tarjeta[data-nivel="high"] .mini-marco { border-color: var(--niv-high-t, #ff851b); }
      .mini-tarjeta[data-nivel="vhigh"] .mini-marco { border-color: var(--niv-vhigh-t, #ff4136); }
      .mini-canvas { width: 100%; height: 100%; image-rendering: pixelated; display: block; }
      .mini-vacia { color: var(--muted, #7a8fa6); padding: 6px; font-size: .72rem; }
      .mini-pie { margin-top: 3px; line-height: 1.3; }
      .mini-geo, .mini-sat { color: var(--muted, #7a8fa6); }
      .mini-lejana .mini-vrp { color: var(--muted, #7a8fa6); font-weight: 600; }
      .mini-no-medida .mini-vrp { color: var(--muted, #7a8fa6); font-style: italic; }
      .mini-marca { color: #ffab40; font-size: .72rem; }
      .mini-aviso { color: var(--muted, #7a8fa6); font-size: .75rem; margin-top: 8px; }
      .mini-bajar { display: flex; justify-content: center; align-items: center; gap: 6px; margin-top: 3px; }
      .mini-bajar label, .mini-descarga label { cursor: pointer; color: var(--muted, #7a8fa6); }
      .mini-png, .mini-kmz { background: transparent; border: 1px solid var(--border, #3a4a5c); color: inherit;
        border-radius: 4px; padding: 1px 6px; cursor: pointer; font: inherit; font-size: .72rem; }
      .mini-kmz[disabled] { opacity: .5; cursor: default; }
      .mini-descarga { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; margin: 0 0 8px; font-size: .8rem; }
    `;
    document.head.appendChild(s);
  }

  // Monta el panel en `host` (se agrega al final). opts: { sensor: "VIIRS375" | "VIIRS750" | "MODIS" | "COMB",
  // vrpDe(entrada) -> MW como lo cuenta el tablero, getLevel(vrp) -> {cls}, fmtHora(datetime_utc) -> texto }.
  function montar(host, volcan, opts = {}) {
    estilos();
    const panel = nodo("section", "mini-panel");
    panel.id = "mini-panel";
    host.appendChild(panel);
    cargarIndice(volcan).then(idx => {
      if (!idx && fallas[volcan]) {   // R4FEF-109: no se pudo leer; no es «sin pasadas»
        panel.appendChild(nodo("h3", null, "Últimas pasadas"));
        panel.appendChild(nodo("div", "mini-aviso", "No se pudo leer el índice de miniaturas (" + fallas[volcan] + "). " +
          "Se vuelve a intentar al abrir de nuevo el volcán; el resto de la página no se afecta."));
        return;
      }
      if (!idx || !idx.familias) { panel.remove(); return; }   // volcán sin miniaturas todavía: no se muestra nada
      const base = `${raiz()}data/miniaturas/${encodeURIComponent(volcan)}`;
      const conDatos = FAMILIAS.filter(f => (idx.familias[f.key] || []).length);
      if (!conDatos.length) { panel.remove(); return; }
      let fam = FAMILIAS.some(f => f.key === opts.sensor) ? opts.sensor : familiaElegida;
      if (!fam || !conDatos.some(f => f.key === fam)) {
        // «Combinado»: la del sensor de la pasada más nueva, como la cabecera de MIROVA
        fam = conDatos.slice().sort((a, b) =>
          String(idx.familias[b.key][0].datetime_utc).localeCompare(String(idx.familias[a.key][0].datetime_utc)))[0].key;
      }
      const dibujar = () => {
        while (panel.firstChild) panel.removeChild(panel.firstChild);
        const cab = nodo("div", "mini-cab");
        cab.appendChild(nodo("h3", null, `Últimas ${idx.n_ultimas || 10} pasadas`));
        const tabs = nodo("div", "mini-tabs");
        for (const f of conDatos) {
          const b = nodo("button", null, f.label);
          b.type = "button";
          b.setAttribute("aria-pressed", String(f.key === fam));
          b.addEventListener("click", () => { fam = f.key; familiaElegida = f.key; dibujar(); });
          tabs.appendChild(b);
        }
        cab.appendChild(tabs);
        const comoLeer = nodo("small", "mini-nota",
          "Más claro = más caliente · rojo = píxel alertado · tramado = sin dato" + (opts.fmtHora ? " · Horas de Chile" : ""));   // S239
        comoLeer.title = "NTI (índice térmico normalizado) de cada pasada, de la más nueva a la más vieja.";
        cab.appendChild(comoLeer);
        panel.appendChild(cab);
        const lista = idx.familias[fam] || [];
        // S226: casillas y botones de descarga (ver pasadasKmz). Se arman sólo si cargó frontend/kmz_pixeles.js.
        let ctl = null;
        if (descargaDisponible()) {
          const llaveMarcas = volcan + "|" + fam;
          const vigentes = new Set(lista.map(clave));
          const marcadas = new Set([...(marcadasGuardadas[llaveMarcas] || [])].filter(k => vigentes.has(k)));
          marcadasGuardadas[llaveMarcas] = marcadas;
          ctl = { marcadas, casillas: [], lienzos: new Map(), label: () => rotuloVolcan(volcan, opts).label,
                  alCambiar: () => {} };
          const barra = nodo("div", "mini-descarga");
          const labT = nodo("label", "mini-todas-lab");
          const todas = nodo("input", "mini-todas");
          todas.type = "checkbox";
          todas.title = "Marcar o desmarcar todas las pasadas de este sensor";
          labT.appendChild(todas);
          labT.appendChild(nodo("span", null, "todas"));
          barra.appendChild(labT);
          const bk = nodo("button", "mini-kmz", "⭳ KMZ de las marcadas (0)");
          bk.type = "button";
          bk.title = "Bajar para Google Earth las pasadas marcadas: una carpeta por pasada con su hora, la escena NTI " +
            "puesta en el terreno y encima sus píxeles alertados (los del mapa del volcán). Las pasadas sin imagen van sólo " +
            "con sus píxeles, y el KMZ lo dice. Hay sólo las 10 últimas pasadas de cada sensor, las que guarda el tablero.";
          bk.disabled = true;
          let armando = false;   // S226: mientras se arma, el botón queda deshabilitado (sin doble descarga)
          const aviso = nodo("small", "mini-nota mini-excluidas");
          ctl.alCambiar = () => {
            if (armando) return;
            const n = ctl.marcadas.size;
            bk.textContent = "⭳ KMZ de las marcadas (" + n + ")";
            bk.disabled = n === 0;
            todas.checked = n > 0 && n === ctl.casillas.length;
          };
          todas.addEventListener("change", () => {
            for (const [cb, e] of ctl.casillas) {
              cb.checked = todas.checked;
              if (todas.checked) ctl.marcadas.add(clave(e)); else ctl.marcadas.delete(clave(e));
            }
            ctl.alCambiar();
          });
          bk.addEventListener("click", async () => {
            if (armando) return;
            const marcadas = lista.filter(e => ctl.marcadas.has(clave(e)));
            if (!marcadas.length) return;
            armando = true;
            bk.disabled = true;
            bk.textContent = "armando…";
            try {
              const pngs = new Map();
              for (const e of marcadas) {
                const cv = ctl.lienzos.get(clave(e));
                if (cv) { try { pngs.set(clave(e), await pngDeCanvas(cv)); } catch (err) { console.error("VRP Chile: PNG de la miniatura", err); } }
              }
              const { v } = rotuloVolcan(volcan, opts);
              const { pasadas, excluidas } = pasadasKmz(marcadas, fam, volcan, opts, e => pngs.get(clave(e)) || null);
              const fuera = excluidas.map(x => x.entrada.datetime_utc + " UTC (" + nombreSensor(x.entrada.sensor) + "): " + x.motivo);
              aviso.textContent = excluidas.length
                ? (excluidas.length === 1 ? "1 pasada marcada quedó" : excluidas.length + " pasadas marcadas quedaron") +
                  " fuera del KMZ, sin escena ni píxeles que mostrar" + (pasadas.length ? "." : "; no se bajó nada.")
                : "";
              aviso.title = fuera.join("\n");
              if (pasadas.length) {
                const op = { volcan: v, generado: new Date().toISOString().slice(0, 16).replace("T", " ") + " UTC",
                             nota: fuera.length ? "Pasadas marcadas que quedaron fuera: " + fuera.join(" ") : "" };
                KmzPixeles.bajar(KmzPixeles.kmz(pasadas, op),
                  KmzPixeles.nombreArchivo(ctl.label(), "ultimas_pasadas_" + fam, marcadas[0].datetime_utc));
              }
            } catch (err) {
              console.error("VRP Chile: no se pudo armar el KMZ de las miniaturas", err);
            } finally {
              armando = false;
              ctl.alCambiar();
            }
          });
          barra.appendChild(bk);
          barra.appendChild(aviso);
          panel.appendChild(barra);
        }
        const grilla = nodo("div", "mini-grilla");
        lista.forEach((e, i) => grilla.appendChild(tarjeta(base, e, lista[i + 1], opts, ctl)));
        if (ctl) ctl.alCambiar();   // texto y estado del botón con las casillas que vienen del montaje anterior
        panel.appendChild(grilla);
        panel.appendChild(nodo("div", "mini-aviso",
          "Una anomalía puede ser un incendio u otra fuente no volcánica, y una nube puede ocultarla. " +
          // S216 (D-10, verificador de #1254): VIIRS también de día. Texto anterior: «VIIRS: sólo pasadas de noche. MODIS: también de día (...)».
          "De día el sol aclara la imagen aunque no haya calor."));
      };
      dibujar();
    });
    return panel;
  }

  return { montar, cargarIndice, VIGENCIA_MS, fallasIndice: () => Object.assign({}, fallas), _pintar: pintar, _estado: estado,
           _pasadasKmz: pasadasKmz, _nombrePng: nombrePng };
})();
