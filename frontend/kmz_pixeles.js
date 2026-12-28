// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: arma un KMZ con los píxeles que el mapa del volcán ya dibuja (capa «Píxeles medidos»).
//
// POR QUÉ (tarea del 2026-12-02, S209: KMZ descargable de los píxeles de las anomalías).
// El turno de OVDAS quiere ver en Google Earth, sobre la topografía, qué terreno cubrió cada píxel que alertó: un flujo,
// una fumarola, un lago tibio, un incendio en la ladera. MIROVA publica un KMZ por volcán; el nuestro lleva un polígono
// por píxel alertado de cada pasada, con su hora, sensor, temperatura de brillo, distancia al cráter y el VRP de la
// pasada que muestra el tablero.
//
// QUÉ ES UN PÍXEL AQUÍ. La vía «código MIROVA» no mide en la geometría de barrido del satélite: interpola cada gránulo a
// la grilla UTM fija de MIROVA del volcán (pipeline/grillas_mirova.yaml; celdas de 1000 m en MODIS, 750 m en VIIRS 750
// y 375 m en VIIRS 375) y guarda en `anomaly_pixels` el centro de cada celda alertada. La celda es un cuadrado de la
// grilla UTM, y la grilla UTM está girada respecto del norte geográfico por la convergencia de meridianos (1 a 2 grados
// en Chile, más lejos del meridiano central de la zona): sin ese giro una esquina de 1 km se corre unos 15 m. Aquí el
// cuadrado se arma con esa convergencia, el factor de escala de UTM y los radios del elipsoide WGS84; reproduce a menos
// de 0,5 m las esquinas que da pyproj (tests/test_tablero_kmz_pixeles_s209.py). En los records del detector anterior
// (K, sin la vía), el píxel es el de barrido: se dibuja el tamaño nominal en el nadir, sin girar, y el KMZ lo dice.
//
// LO QUE EL RECORD NO TRAE: el VRP de cada píxel. El VRP de una pasada es la suma sobre los alertados; el KMZ da esa
// suma (la que muestra el tablero) en cada polígono, y el VRP del píxel sólo si algún record lo trae (`vrp_mw`).
//
// S226 (descarga de las últimas pasadas desde el panel de miniaturas). POR QUÉ: MIROVA ofrece el TIF y el KMZ sólo de
// la última pasada; el turno quiere ver bajo los píxeles alertados si había nubes o si la escena quedó cortada. Cada
// pasada puede traer `escena` ({archivo, png, quad}): el PNG de la miniatura va dentro del KMZ y se pone en el terreno
// con un GroundOverlay (gx:LatLonQuad) desde las cuatro esquinas de la grilla de MIROVA (frontend/esquinas_grillas.js),
// en la carpeta de la pasada, antes que sus polígonos y semitransparente. `nota` va en la descripción de la carpeta
// (por ejemplo, «sin imagen» o «sin record del tablero»). gx:LatLonQuad estira la imagen entre las esquinas en
// lat/lon; dentro de 51 km eso se aparta de la grilla UTM en metros, mucho menos que una celda de 375 m.

(function (raiz) {
  "use strict";

  const A_WGS84 = 6378137.0, E2_WGS84 = 6.69437999014e-3, K0_UTM = 0.9996;
  const RAD = Math.PI / 180;

  // Zona UTM estándar por longitud. La grilla de cada volcán usa la zona de su punto de referencia (prueba en los 45);
  // se pide con la longitud del volcán, no la del píxel, porque una grilla puede cruzar el borde de zona (-72°).
  function zonaUtm(lon) { return Math.floor((lon + 180) / 6) + 1; }
  function meridianoCentral(zona) { return zona * 6 - 183; }

  // Convergencia de meridianos (radianes): ángulo entre el norte de la grilla UTM y el norte geográfico.
  function convergenciaRad(lat, lon, lon0) {
    return Math.atan(Math.tan((lon - lon0) * RAD) * Math.sin(lat * RAD));
  }

  // Anillo cerrado [[lon, lat] x 5] del cuadrado de lado `ladoM` centrado en (lat, lon). Con `girar`, los lados siguen la
  // grilla UTM de meridiano central lon0 (celda de la vía); sin él, norte-sur y este-oeste (píxel nominal).
  function esquinasCelda(lat, lon, ladoM, lon0, girar) {
    const h = ladoM / 2;
    const s2 = Math.sin(lat * RAD) ** 2;
    const m = A_WGS84 * (1 - E2_WGS84) / Math.pow(1 - E2_WGS84 * s2, 1.5);   // radio meridiano
    const n = A_WGS84 / Math.sqrt(1 - E2_WGS84 * s2);                         // radio del primer vertical
    const cosLat = Math.cos(lat * RAD);
    let g = 0, k = 1;
    if (girar) {
      g = convergenciaRad(lat, lon, lon0);
      const dl = (lon - lon0) * RAD * cosLat;
      k = K0_UTM * (1 + dl * dl / 2);   // metros de grilla por metro verdadero
    }
    const cg = Math.cos(g), sg = Math.sin(g);
    const anillo = [[-h, -h], [h, -h], [h, h], [-h, h]].map(([gx, gy]) => {
      // El norte de la grilla queda girado en +g respecto del geográfico (signo fijado contra pyproj en la prueba).
      const e = (gx * cg + gy * sg) / k, nn = (-gx * sg + gy * cg) / k;
      return [lon + (e / (n * cosLat)) / RAD, lat + (nn / m) / RAD];
    });
    anillo.push(anillo[0]);
    return anillo;
  }

  // Color por temperatura de brillo: los mismos cortes y colores que colorPorBT de index.html (escala de lectura, no
  // un umbral del detector). KML escribe aabbggrr; relleno con la opacidad de la capa del mapa (0,55).
  const CLASES_BT = [
    { id: "bt-bajo-300", hasta: 300, rgb: "fff176", texto: "bajo 27 °C" },
    { id: "bt-bajo-330", hasta: 330, rgb: "ffb74d", texto: "27 a 57 °C" },
    { id: "bt-bajo-360", hasta: 360, rgb: "ff7043", texto: "57 a 87 °C" },
    { id: "bt-sobre-360", hasta: Infinity, rgb: "d50000", texto: "sobre 87 °C" },
  ];
  const CLASE_SIN_BT = { id: "bt-sin-dato", rgb: "9e9e9e", texto: "sin dato" };
  function claseBt(btK) {
    if (!Number.isFinite(btK)) return CLASE_SIN_BT;
    return CLASES_BT.find(c => btK < c.hasta);
  }
  function colorKml(rgb, alfa) { return alfa + rgb.slice(4, 6) + rgb.slice(2, 4) + rgb.slice(0, 2); }

  function xml(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&apos;");
  }
  const num = (v, d) => Number.isFinite(v) ? v.toFixed(d) : "";

  // S220: nombre del sensor con satélite y resolución (frontend/etiqueta_sensor.js); sin el módulo, la clave tal cual.
  function nombreSensor(s) {
    return typeof EtiquetaSensor !== "undefined" ? EtiquetaSensor.nombre(s) : String(s == null ? "" : s);
  }
  function satelite(sensor) {
    const s = String(sensor || "").toUpperCase();
    if (s.includes("TERRA")) return "Terra";
    if (s.includes("AQUA")) return "Aqua";
    if (s.includes("NOAA20")) return "NOAA-20";
    if (s.includes("NOAA21")) return "NOAA-21";
    if (s.includes("SNPP")) return "Suomi NPP";
    return "";
  }
  function instrumento(sensor, ladoKm) {
    if (String(sensor || "").toUpperCase().includes("MODIS")) return "MODIS (1 km)";
    return ladoKm >= 0.7 ? "VIIRS banda M (750 m)" : "VIIRS banda I (375 m)";
  }
  function cuandoKml(datetimeUtc) {   // "2026-12-02 08:25" -> "2026-12-02T08:25:00Z"
    const t = String(datetimeUtc || "").trim().replace(" ", "T");
    return /T\d\d:\d\d$/.test(t) ? t + ":00Z" : (/T\d\d:\d\d:\d\d$/.test(t) ? t + "Z" : t);
  }

  // pasadas: [{record, vrpMw (el VRP que muestra el tablero), via (celda de la grilla de MIROVA), ladoKm}]
  // opciones: {volcan: {name, label, lat, lon}, generado: texto con la hora en que se bajó}
  function kml(pasadas, opciones) {
    const v = (opciones && opciones.volcan) || {};
    const nombreV = String(v.label || v.name || "volcán").replace(/[–—]/g, "-");   // sin guiones medios ni largos
    const lon0 = meridianoCentral(zonaUtm(Number(v.lon)));
    // S246: el punto desde el que mide px.dist_km: el cráter activo si el volcán lo trae (volcanes.js), si no el vent del pipeline.
    const vent = v.crater_activo ? { lat: v.crater_activo.lat, lon: v.crater_activo.lon } : { lat: v.vent_lat, lon: v.vent_lon };
    const crater = v.crater_activo ? v.crater_activo.nombre : "cráter de referencia";
    const out = [];
    out.push('<?xml version="1.0" encoding="UTF-8"?>');
    out.push('<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2">');
    out.push("<Document>");
    out.push("<name>" + xml("VRP Chile, " + nombreV + ", píxeles alertados") + "</name>");
    out.push("<description>" + xml(
      "Un polígono por píxel alertado de cada pasada, los mismos que dibuja la capa «Píxeles medidos» del tablero de VRP " +
      "Chile. Cada píxel del detector es una celda de la grilla UTM fija de MIROVA del volcán (1000 m MODIS, " +
      "750 m VIIRS banda M, 375 m VIIRS banda I). El VRP es el de la pasada que muestra el tablero (en la vía, la suma de " +
      "sus píxeles alertados); el registro " +
      "no guarda el VRP de cada píxel. La distancia de cada píxel se mide desde el " + crater + " (" + (v.crater_activo ? "" : "el vent del " +
      "volcán, ") + "marcado), que puede no coincidir con el centro del volcán en el tablero. Color: temperatura de brillo " +
      "en el infrarrojo medio. Generado " + ((opciones && opciones.generado) || "") + "." +
      // S226: lo que el armador del KMZ quiera avisar (por ejemplo, pasadas marcadas que quedaron fuera).
      ((opciones && opciones.nota) ? " " + opciones.nota : "")) + "</description>");
    for (const c of CLASES_BT.concat([CLASE_SIN_BT])) {
      out.push('<Style id="' + c.id + '"><LineStyle><color>ffffffff</color><width>1</width></LineStyle>' +
               "<PolyStyle><color>" + colorKml(c.rgb, "8c") + "</color></PolyStyle></Style>");
    }
    out.push('<Style id="crater"><IconStyle><scale>1.1</scale><Icon><href>' +
             "http://maps.google.com/mapfiles/kml/shapes/volcano.png</href></Icon></IconStyle></Style>");
    // POR QUÉ dos puntos: el pipeline mide dist_km desde el vent de volcanoes.yaml (mirova_v750_codigo.calcular_vrp_granulo,
    // posicion_de con vent_lat/vent_lon), que en Puyehue-Cordón Caulle queda a 7,6 km del centro que usa el tablero. Sin
    // marcar el vent, un píxel «a 0,8 km» se vería a 8 km del ícono. Sin vent propio, el centro es también el de la distancia.
    const punto = (nombre, descr, lat, lon) => out.push('<Placemark><name>' + xml(nombre) + "</name><styleUrl>#crater</styleUrl>" +
      "<description>" + xml(descr) + "</description><Point><coordinates>" + lon + "," + lat + ",0</coordinates></Point></Placemark>");
    const hayCentro = Number.isFinite(Number(v.lat)) && Number.isFinite(Number(v.lon));
    const hayVent = Number.isFinite(Number(vent.lat)) && Number.isFinite(Number(vent.lon)) &&
      (!hayCentro || Math.abs(Number(vent.lat) - Number(v.lat)) > 1e-4 || Math.abs(Number(vent.lon) - Number(v.lon)) > 1e-4);
    if (hayCentro) {
      punto(nombreV, hayVent ? "Centro del volcán en el tablero. La distancia de los píxeles NO se mide desde aquí, sino desde el " + crater + "."
                             : "Centro del volcán en el tablero; la distancia de los píxeles se mide desde el cráter de referencia, que es este punto.",
            Number(v.lat), Number(v.lon));
    }
    if (hayVent) {
      punto(nombreV + ", " + crater, "Punto desde el que se mide la distancia de cada píxel" + (v.crater_activo ? "." : " (vent del volcán en el pipeline)."),
            Number(vent.lat), Number(vent.lon));
    }
    for (const p of pasadas || []) {
      const r = p.record || {};
      const valido = x => x && Number.isFinite(x.lat) && Number.isFinite(x.lon);
      const todos = (r.anomaly_pixels || []).filter(valido);
      // Los que dibuja la capa (con su tope de píxeles por pasada); el total de la pasada se informa aparte.
      const pix = Array.isArray(p.pixeles) ? p.pixeles.filter(valido) : todos;
      const nTotal = todos.length;
      const ladoKm = Number.isFinite(p.ladoKm) ? p.ladoKm : 1;
      const ladoM = Math.round(ladoKm * 1000);
      const via = !!p.via;
      const sat = satelite(r.sensor);
      const vrp = Number.isFinite(p.vrpMw) ? p.vrpMw : r.vrp_mw;
      // S226: sin VRP del tablero (pasada que no está en sus datos) se dice, en vez de dejar « MW» vacío.
      const tituloPasada = (r.datetime_utc || "") + " UTC, " + instrumento(r.sensor, ladoKm) + (sat ? ", " + sat : "") +
        ", " + (Number.isFinite(vrp) ? num(vrp, 3) + " MW" : "VRP sin dato del tablero") + ", " + nTotal + " píxel" + (nTotal === 1 ? "" : "es") +
        (pix.length < nTotal ? " (se incluyen " + pix.length + ")" : "");
      out.push("<Folder><name>" + xml(tituloPasada) + "</name>");
      if (p.nota) out.push("<description>" + xml(p.nota) + "</description>");
      out.push("<TimeStamp><when>" + xml(cuandoKml(r.datetime_utc)) + "</when></TimeStamp>");
      // S226: la escena va primero y con drawOrder 0, para quedar debajo de los polígonos; color = blanco con alfa 0xb3
      // (70 % opaca), para ver el terreno a través de ella.
      const esc = p.escena;
      if (esc && esc.archivo && Array.isArray(esc.quad) && esc.quad.length === 4) {
        out.push("<GroundOverlay><name>" + xml("Escena NTI, " + (r.datetime_utc || "") + " UTC") + "</name>" +
                 "<description>" + xml("NTI de la pasada en la grilla UTM fija de MIROVA del volcán, tal como la muestra el " +
                 "panel «Últimas 10 pasadas»: frío oscuro, caliente claro, rojo = píxel alertado, tramado = sin dato.") +
                 "</description><TimeStamp><when>" + xml(cuandoKml(r.datetime_utc)) + "</when></TimeStamp>" +
                 "<color>b3ffffff</color><drawOrder>0</drawOrder><Icon><href>" + xml(esc.archivo) + "</href></Icon>" +
                 "<gx:LatLonQuad><coordinates>" + esc.quad.map(([lo, la]) => Number(lo).toFixed(7) + "," + Number(la).toFixed(7)).join(" ") +
                 "</coordinates></gx:LatLonQuad></GroundOverlay>");
      }
      pix.forEach((px, i) => {
        const cl = claseBt(px.bt_k);
        const anillo = esquinasCelda(px.lat, px.lon, ladoM, lon0, via);
        const datos = [
          ["volcan", nombreV],
          ["fecha_utc", r.datetime_utc],
          ["sensor", r.sensor],
          ["satelite", sat],
          ["vrp_pasada_mw", num(vrp, 3)],
          ["vrp_registro_mw", num(r.vrp_mw, 3)],
          ["n_pixeles_pasada", String(nTotal)],
          ["vrp_pixel_mw", num(px.vrp_mw, 3)],
          ["bt_k", num(px.bt_k, 2)],
          ["bt_c", num(Number.isFinite(px.bt_k) ? px.bt_k - 273.15 : NaN, 1)],
          ["fondo_k", Number.isFinite(r.t_bg_k) && r.t_bg_k > 0 ? num(r.t_bg_k, 2) : ""],   // 0 o nulo: «sin fondo», como fondoMedidoK
          ["pasada_de_dia", r._diurna === true ? "sí" : "no"],
          ["dist_crater_km", num(px.dist_km, 2)],
          ["lat_centro", num(px.lat, 5)],
          ["lon_centro", num(px.lon, 5)],
          ["lado_celda_m", String(ladoM)],
          ["celda", via ? "grilla UTM fija de MIROVA" : "píxel de barrido, tamaño nominal en el nadir"],
          ["version_producto", r.product_version],
          ["granulo", r.granule],
          ["detector", via ? "vía código MIROVA" : "detector anterior (K)"],
        ];
        const descr = "Píxel alertado " + (i + 1) + " de " + nTotal + ". " + (r.datetime_utc || "") + " UTC, " +
          nombreSensor(r.sensor) + ". Temperatura de brillo " + (Number.isFinite(px.bt_k) ? num(px.bt_k - 273.15, 1) + " °C" : "sin dato") +
          ", a " + (Number.isFinite(px.dist_km) ? num(px.dist_km, 2) + " km" : "distancia sin dato") +
          " del " + crater + "." + (r._diurna === true ? " Pasada de día: puede incluir reflejo solar." : "") +
          " VRP de la pasada en el tablero: " + num(vrp, 3) + " MW; la pasada tiene " + nTotal +
          " píxel" + (nTotal === 1 ? "" : "es") + " alertado" + (nTotal === 1 ? "" : "s") + "." +
          (via ? "" : " Detector anterior (K): cuadro de tamaño nominal, no la celda real.");
        out.push("<Placemark><name>" + xml((Number.isFinite(px.bt_k) ? num(px.bt_k - 273.15, 1) + " °C" : "sin BT") +
                 ", " + num(px.dist_km, 2) + " km") + "</name>");
        out.push("<description>" + xml(descr) + "</description>");
        out.push("<TimeStamp><when>" + xml(cuandoKml(r.datetime_utc)) + "</when></TimeStamp>");
        out.push("<styleUrl>#" + cl.id + "</styleUrl>");
        out.push("<ExtendedData>" + datos.map(([k, val]) => '<Data name="' + k + '"><value>' + xml(val) +
                 "</value></Data>").join("") + "</ExtendedData>");
        out.push("<Polygon><tessellate>1</tessellate><outerBoundaryIs><LinearRing><coordinates>" +
                 anillo.map(([lo, la]) => lo.toFixed(7) + "," + la.toFixed(7) + ",0").join(" ") +
                 "</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>");
      });
      out.push("</Folder>");
    }
    out.push("</Document>");
    out.push("</kml>");
    return out.join("\n");
  }

  // ── KMZ: un zip sin compresión (método 0) con doc.kml, que Google Earth abre igual que uno comprimido ──────────────
  let tablaCrc = null;
  function crc32(bytes) {
    if (!tablaCrc) {
      tablaCrc = new Uint32Array(256);
      for (let i = 0; i < 256; i++) {
        let c = i;
        for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1;
        tablaCrc[i] = c >>> 0;
      }
    }
    let c = 0xFFFFFFFF;
    for (let i = 0; i < bytes.length; i++) c = tablaCrc[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
    return (c ^ 0xFFFFFFFF) >>> 0;
  }

  function utf8(texto) {
    if (typeof TextEncoder !== "undefined") return new TextEncoder().encode(texto);
    return Uint8Array.from(Buffer.from(texto, "utf8"));
  }

  // S226: zip de varios archivos (doc.kml más los PNG de las escenas). POR QUÉ uno propio y no una biblioteca: el
  // tablero no tiene dependencias externas y el formato sin compresión es corto; el PNG ya viene comprimido.
  // archivos: [[nombre, Uint8Array], ...] en el orden en que van al zip.
  function zipArchivos(archivos) {
    const partes = [], centrales = [];
    let desplazamiento = 0;
    for (const [nombre, datos] of archivos) {
      const nom = utf8(nombre), crc = crc32(datos), n = datos.length;
      const local = new Uint8Array(30 + nom.length), central = new Uint8Array(46 + nom.length);
      const dl = new DataView(local.buffer), dc = new DataView(central.buffer);
      // cabecera local: versión 2.0, bit 11 (nombre en UTF-8), método 0, fecha DOS 1980-01-01
      dl.setUint32(0, 0x04034b50, true); dl.setUint16(4, 20, true); dl.setUint16(6, 0x0800, true); dl.setUint16(8, 0, true);
      dl.setUint16(10, 0, true); dl.setUint16(12, 0x21, true); dl.setUint32(14, crc, true); dl.setUint32(18, n, true);
      dl.setUint32(22, n, true); dl.setUint16(26, nom.length, true); dl.setUint16(28, 0, true); local.set(nom, 30);
      dc.setUint32(0, 0x02014b50, true); dc.setUint16(4, 20, true); dc.setUint16(6, 20, true); dc.setUint16(8, 0x0800, true);
      dc.setUint16(10, 0, true); dc.setUint16(12, 0, true); dc.setUint16(14, 0x21, true); dc.setUint32(16, crc, true);
      dc.setUint32(20, n, true); dc.setUint32(24, n, true); dc.setUint16(28, nom.length, true); dc.setUint16(30, 0, true);
      dc.setUint16(32, 0, true); dc.setUint16(34, 0, true); dc.setUint16(36, 0, true); dc.setUint32(38, 0, true);
      dc.setUint32(42, desplazamiento, true); central.set(nom, 46);
      partes.push(local, datos); centrales.push(central);
      desplazamiento += local.length + n;
    }
    const largoCentral = centrales.reduce((t, c) => t + c.length, 0);
    const fin = new Uint8Array(22), df = new DataView(fin.buffer);
    df.setUint32(0, 0x06054b50, true); df.setUint16(4, 0, true); df.setUint16(6, 0, true);
    df.setUint16(8, archivos.length, true); df.setUint16(10, archivos.length, true);
    df.setUint32(12, largoCentral, true); df.setUint32(16, desplazamiento, true); df.setUint16(20, 0, true);
    const zip = new Uint8Array(desplazamiento + largoCentral + fin.length);
    let i = 0;
    for (const t of partes.concat(centrales, [fin])) { zip.set(t, i); i += t.length; }
    return zip;
  }

  function zipUnArchivo(nombre, datos) { return zipArchivos([[nombre, datos]]); }

  // S226: con escenas, el zip lleva también sus PNG (un nombre repetido entra una sola vez).
  function kmz(pasadas, opciones) {
    const archivos = [["doc.kml", utf8(kml(pasadas, opciones))]], vistos = new Set(["doc.kml"]);
    for (const p of pasadas || []) {
      const e = p && p.escena;
      if (e && e.archivo && e.png && !vistos.has(e.archivo)) { vistos.add(e.archivo); archivos.push([e.archivo, e.png]); }
    }
    return zipArchivos(archivos);
  }

  // VRP_<volcán>_<alcance>_<AAAAMMDD>_<HHMM>.kmz, sin tildes ni espacios (mismo criterio que descargas.js). S226: la
  // extensión es un parámetro, para que el PNG de las miniaturas use el mismo nombre.
  function nombreArchivo(volcan, alcance, fechaUtc, extension) {
    const limpio = s => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/[^A-Za-z0-9-]+/g, "_").replace(/^_+|_+$/g, "");
    const m = String(fechaUtc || "").match(/(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/);
    const sello = m ? m[1] + m[2] + m[3] + "_" + m[4] + m[5] : limpio(fechaUtc);
    return ["VRP", limpio(volcan), limpio(alcance), sello].filter(Boolean).join("_") + "." + (extension || "kmz");
  }

  // ── Desde aquí, sólo navegador ──────────────────────────────────────────────────────────────────────────────────
  function bajar(bytes, nombre, tipo) {
    const blob = new Blob([bytes], { type: tipo || "application/vnd.google-earth.kmz" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = nombre;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }

  const api = { zonaUtm, meridianoCentral, convergenciaRad, esquinasCelda, claseBt, kml, crc32, zipUnArchivo, zipArchivos,
                kmz, nombreArchivo, utf8 };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.KmzPixeles = Object.assign(api, { bajar });
})(typeof window !== "undefined" ? window : this);
