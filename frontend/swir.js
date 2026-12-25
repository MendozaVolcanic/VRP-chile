// S216 (SWIR-P): lógica y dibujo de la página aparte de la capa SWIR diurna (frontend/swir.html). Sólo display.
//
// POR QUÉ ESTÁ APARTE. Tarea del 2026-12-09: tener en la misma plataforma la capa SWIR de 20 a 30 m
// (Sentinel-2 MSI y Landsat 8/9 OLI) en dos pisos: el piso A replica la capa OLI/MSI de MIROVA (Massimetti et al.
// 2020) y el piso B es experimental (Layana et al. 2020), «No es MIROVA». La vista principal (index, diario,
// mosaico) es la réplica de MIROVA en MW y no lee nada de aquí (guarda en tests/test_swir_pagina_s216.py). Este
// archivo no comparte código con ella: no usa su función de VRP ni ningún cálculo de VRP.
//
// QUÉ LEE. data/swir/<Volcan>/escenas.json (esquema swir-escenas-v1, contrato de S216) y, a pedido, el datos.json
// PUBLICADO del visor hermano de Nevados de Chillán (nunca su carpeta local).
//
// REGLA CENTRAL (A7). «Sin dato» (escena con error, piso_a null, banda del piso B sin fondo o sin radiancia) no es
// «cero». Y un cero con la caja nublada, sin máscara de nube, con dato parcial o con píxeles saturados no descarta
// calor: se dibuja distinto.
// La decisión vive en marcaPisoA y marcaBandaB; el gráfico y las tablas sólo dibujan lo que ellas dicen (lo prueba
// node, sin navegador, sobre las mismas funciones que usa la página).
(function (raiz) {
  "use strict";

  // Los 11 Tier A (radius_km 25 en volcanoes.yaml), de norte a sur. lat/lon es el punto del catálogo de
  // volcanoes.yaml; la prueba compara esta lista con el yaml. El centro de la caja lo pone swir/volcanes.py (el punto
  // del catálogo, salvo Cordón Caulle desde S220: el vent, cráter de 2011) y cada escena lo guarda en caja.centro_*.
  const VOLCANES_SWIR = [
    { nombre: "Isluga", display: "Isluga", lat: -19.15, lon: -68.83 },
    { nombre: "Lascar", display: "Láscar", lat: -23.369, lon: -67.732 },
    { nombre: "Lastarria", display: "Lastarria", lat: -25.168, lon: -68.507 },
    { nombre: "Tupungatito", display: "Tupungatito", lat: -33.4, lon: -69.8 },
    { nombre: "PlanchonPeteroa", display: "Planchón-Peteroa", lat: -35.24, lon: -70.568 },
    { nombre: "NevadosDeChillan", display: "Nevados de Chillán", lat: -36.863, lon: -71.377 },
    { nombre: "Copahue", display: "Copahue", lat: -37.856, lon: -71.183 },
    { nombre: "Llaima", display: "Llaima", lat: -38.692, lon: -71.729 },
    { nombre: "Villarrica", display: "Villarrica", lat: -39.42, lon: -71.93 },
    { nombre: "PuyehueCordonCaulle", display: "Puyehue-Cordón Caulle", lat: -40.59, lon: -72.117 },
    { nombre: "Chaiten", display: "Chaitén", lat: -42.833, lon: -72.646 },
  ];

  const ESQUEMA = "swir-escenas-v1";
  const URL_CHILLAN = "https://mendozavolcanic.github.io/Chillan-Landsat-Termico/";
  const SIN_DATO = "sin dato";
  const COLOR = {
    s2: "#00bcd4", landsat: "#ff7043", sinDato: "#7a8fa6", dudoso: "#7a8fa6",
    alfa: "#00d084", beta: "#f44336", s: "#2196f3", gamma: "#c4a8ff", otra: "#e0e6f0",
    swir1: "#ffc107", swir2: "#e91e63",
  };

  // Vocabulario final de advertencias del piso B (swir/detector_piso_b.py de #1261, cabeza c797263d7, puntos 2, 14 y
  // 16) y qué hace cada una con el número que se muestra. El orden importa: es el de los motivos en el texto.
  // efecto «sin_dato»: no se pudo medir (sin fondo no hay umbral; sin radiancia no hay medida). El detector deja
  //   además los valores en null, y también cuando el piso A marcó pero ningún candidato quedó medible.
  // efecto «cero»: «sin candidatos» es un cero medido: el piso B sólo mide donde el piso A marcó candidatos.
  // efecto «cota_inferior»: la suma es un mínimo y un cero no descarta calor: saturación, candidatos perdidos (fuera
  //   del dato o bajo nube: se mide el resto) o, con el descarte de Planck encendido, píxeles quitados que pueden ser
  //   calor real (el detector lo midió: descartar perdía focos débiles).
  // efecto «dudoso»: un cero no descarta calor (nube en la caja, o sin máscara para saberlo); una suma no cambia.
  // efecto «medida_dudosa»: se midió, pero parte de los píxeles calientes tiene más exceso en SWIR1 que en SWIR2 sin
  //   saturación (posible reflejo; sobre nieve la marca no separa focos reales de reflejo): se dice cuántos.
  // efecto «aviso»: sólo explicación al lado.
  const ADVERTENCIAS_B = {
    sin_candidatos_piso_a: { efecto: "cero", corto: "", texto: "sin píxeles calientes en el piso A" },
    sin_fondo: { efecto: "sin_dato", corto: "", texto: "sin fondo para el umbral: la banda que dice «sin dato» no se pudo medir (no es cero)" },
    sin_radiancia: { efecto: "sin_dato", corto: "", texto: "la escena no trae radiancia: el piso B no se midió (sin dato)" },
    saturado: { efecto: "cota_inferior", corto: "saturado", texto: "algún píxel caliente está saturado: la suma es una cota inferior" },
    candidatos_sin_dato: { efecto: "cota_inferior", corto: "candidatos sin dato", texto: "candidatos del piso A fuera del dato válido: se midió el resto, la suma es un mínimo y un cero no descarta calor (si se perdieron todos, sin dato)" },
    candidatos_bajo_nube: { efecto: "cota_inferior", corto: "candidatos bajo nube", texto: "candidatos del piso A bajo nube, excluidos de la medición: la suma es un mínimo y un cero no descarta calor (si se perdieron todos, sin dato)" },
    descartado_planck: { efecto: "cota_inferior", corto: "descartados por Planck", texto: "se descartaron píxeles con más exceso en SWIR1 que en SWIR2 (posible reflejo); pueden ser calor real, así que la suma es un mínimo" },
    nube: { efecto: "dudoso", corto: "con nube en la caja", texto: "hay nube en la caja: un cero no descarta calor bajo la nube" },
    sin_mascara_nube: { efecto: "dudoso", corto: "sin máscara de nube", texto: "sin máscara de nube: no se sabe si hay nube, y el fondo puede incluirla" },
    reflejo_posible_planck: { efecto: "medida_dudosa", corto: "", texto: "posible reflejo (prueba de Planck: más exceso en SWIR1 que en SWIR2 sin saturación; sobre nieve no separa focos reales de reflejo)" },
    reflejo_posible: { efecto: "aviso", corto: "", texto: "el NIR también sale del fondo: puede ser reflejo y no calor" },
    tir_sin_k1_k2: { efecto: "aviso", corto: "", texto: "faltan K1 y K2 del MTL: sin temperatura ni flujo térmico" },
  };

  // Motivos de la lista de advertencias con alguno de los efectos pedidos, en el orden de ADVERTENCIAS_B.
  function motivosB(adv, efectos) {
    return Object.keys(ADVERTENCIAS_B).filter((k) => adv.includes(k) && efectos.includes(ADVERTENCIAS_B[k].efecto))
      .map((k) => ADVERTENCIAS_B[k].corto);
  }

  // ------------------------------------------------------------------------------------------ lógica pura
  const esLandsat = (e) => /^Landsat/.test((e && e.plataforma) || "");
  const fechaCorta = (s) => String(s || "·").replace("T", " ").replace(/:\d\dZ$/, " UTC");
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const num = (x) => typeof x === "number" && isFinite(x);

  function fmtNum(x) {
    if (!num(x)) return SIN_DATO;
    return String(Number(x.toPrecision(4)));
  }

  // POR QUÉ: una escena que no se pudo leer o procesar no dice nada del volcán; mostrarla como 0 haría creer que
  // se miró y no había calor. Sólo un n_pix_alerta numérico, sin error, es una medición.
  function estadoPisoA(e) {
    if (!e || e.error) return "sin_dato";
    const a = e.piso_a;
    if (!a || !num(a.n_pix_alerta)) return "sin_dato";
    return a.n_pix_alerta === 0 ? "cero" : "alerta";
  }

  // Porcentaje de nube para mostrar. POR QUÉ (R14FAB-104): bajo 0,5 % el redondeo daba «0 %», que se lee como
  // despejado (Láscar, Landsat 2026-12-04: 0,29 % de nube salía «0 %»); con cualquier nube se dice «<1 %».
  function pctNube(f) {
    const pct = Math.round(f * 100);
    return f > 0 && pct < 1 ? "<1 %" : `${pct} %`;
  }

  // Por qué un cero de esta escena no descarta calor, leído de su calidad (null si la caja está despejada, con máscara
  // de nube, con todo el dato válido y sin píxeles saturados). Lo usan los dos pisos: la misma escena no puede dar un cero limpio en uno y
  // dudoso en el otro (re-verificación de #1264, F1).
  function motivoCeroDudoso(e) {
    const c = e && e.calidad;
    if (!c || !num(c.frac_nube_caja)) return "sin máscara de nube";
    // POR QUÉ (R14FAB-104, decisión 3 del acta de la ronda 14): cualquier nube hace dudoso el cero, y el productor
    // publica la fracción redondeada hacia arriba (1 píxel nublado da 0,0001). En Landsat la nube del rótulo incluye
    // el cirro (R14FAB-105).
    if (c.frac_nube_caja > 0) return `nube ${pctNube(c.frac_nube_caja)}`;
    if (num(c.pix_total) && num(c.pix_validos) && c.pix_total > 0 && c.pix_validos < c.pix_total) {
      return `dato en ${Math.round(c.pix_validos / c.pix_total * 100)} % de la caja`;
    }
    // POR QUÉ (R15FAC-115 = F4-401, decisión 2 del acta de la ronda 15): sobre lava muy caliente OLI se sobresatura y
    // la banda llega con un número bajo y el bit de saturación encendido; el piso A no mira ese bit (D-A11) y deja el
    // núcleo sin alerta (La Palma 2021-10-28). Un cero con saturados no descarta calor. `pix_saturados` une NIR, SWIR1
    // y SWIR2 (swir/correr.py, _calidad), las tres bandas que lee el piso A; sin el campo no se inventa el motivo.
    if (num(c.pix_saturados) && c.pix_saturados > 0) {
      return `${c.pix_saturados} ${c.pix_saturados === 1 ? "píxel saturado" : "píxeles saturados"}`;
    }
    return null;
  }

  // Marca de una escena en el piso A: {tipo, valor, texto}. Un cero sólo es «cero» limpio si hay máscara de nube, la
  // caja no tiene nube, todo el dato es válido y no hay saturados; si no, es «cero_dudoso» (no descarta calor), sin
  // umbral inventado: cualquier nube, cualquier píxel sin dato o cualquier saturado basta, y el texto dice cuánto.
  function marcaPisoA(e) {
    const st = estadoPisoA(e);
    if (st === "sin_dato") return { tipo: "sin_dato", valor: null, texto: SIN_DATO };
    const n = e.piso_a.n_pix_alerta;
    if (st === "alerta") return { tipo: "alerta", valor: n, texto: String(n) };
    let motivo = motivoCeroDudoso(e);
    if (motivo && motivo.startsWith("nube ")) motivo = "con nube";   // S239: el porcentaje va en la columna «Nube en la caja» de la misma fila
    return motivo ? { tipo: "cero_dudoso", valor: 0, texto: `0 (${motivo})` } : { tipo: "cero", valor: 0, texto: "0" };
  }

  function textoAlertas(e) {
    return marcaPisoA(e).texto;
  }

  // Marca de una banda del piso B («swir1», «swir2» o «tir»): {tipo, valor, texto}. tipo: «sin_dato» (sin bloque,
  // sin banda o sin fondo, mu null), «no_aplica» (térmico en Sentinel-2), «cero», «cero_dudoso» (cero con nube en la
  // caja) o «medido». El valor es la SUMA de la radiancia térmica de los píxeles calientes (detector_piso_b.py, punto
  // 11), no la radiancia de un píxel.
  function marcaBandaB(e, banda) {
    if (banda === "tir" && e && !esLandsat(e)) return { tipo: "no_aplica", valor: null, texto: "no aplica" };
    const nada = { tipo: "sin_dato", valor: null, texto: SIN_DATO };
    if (!e || e.error || !e.piso_b) return nada;
    const b = e.piso_b[banda];
    const adv = Array.isArray(e.piso_b.advertencias) ? e.piso_b.advertencias : [];
    // POR QUÉ: «no se pudo medir» llega con valores null (#1261) o, en archivos anteriores, con mu null y aviso
    // sin_fondo: sin dato, nunca cero. Sin candidatos, mu puede ser null y el cero es medido.
    if (!b || !num(b.n_pix) || !num(b.radiancia_w_m2_sr_um)) return nada;
    if (adv.includes("sin_fondo") && !num(b.mu)) return nada;
    if (b.n_pix === 0) {
      const motivo = motivosB(adv, ["cota_inferior", "dudoso"])[0] || motivoCeroDudoso(e);
      return motivo ? { tipo: "cero_dudoso", valor: 0, texto: `0 (sin píxeles; ${motivo})` } :
        { tipo: "cero", valor: 0, texto: "0 (sin píxeles)" };
    }
    const v = fmtNum(b.radiancia_w_m2_sr_um);
    const cota = motivosB(adv, ["cota_inferior"]);
    const notas = cota.slice();
    // La marca de Planck es de las bandas SWIR (el térmico no la usa); se dice cuántos píxeles marcó.
    const dudosa = banda !== "tir" && Object.keys(ADVERTENCIAS_B).some((k) => adv.includes(k) && ADVERTENCIAS_B[k].efecto === "medida_dudosa");
    if (dudosa) {
      const nd = e.piso_b.n_pix_dudosos_planck;
      notas.push(num(nd) ? `${nd} píxeles con posible reflejo` : "píxeles con posible reflejo");
    }
    const texto = notas.length ? `${cota.length ? "≥ " : ""}${v} (${notas.join("; ")})` : v;
    return { tipo: dudosa ? "medido_dudoso" : "medido", valor: b.radiancia_w_m2_sr_um, texto };
  }

  function textoRadiancia(e, banda) {
    return marcaBandaB(e, banda).texto;
  }

  // Texto de la columna de advertencias del bloque piso_b; para la marca de Planck agrega cuántos píxeles marcó y
  // cuántos térmicos hubo en cada banda (el detector no publica la unión de las dos).
  // sinNube (S239): la fila ya dice «con nube en la caja» junto a su cero; no se repite al lado.
  function textoAdvertencias(pb, sinNube) {
    const lista = (pb && Array.isArray(pb.advertencias) ? pb.advertencias : []).filter((a) => !(sinNube && a === "nube"));
    if (!lista.length) return "·";
    return lista.map((a) => {
      if (!ADVERTENCIAS_B[a]) return String(a);
      let t = ADVERTENCIAS_B[a].texto;
      if (a === "reflejo_posible_planck" && num(pb.n_pix_dudosos_planck)) {
        const n = (x) => (x && num(x.n_pix) ? x.n_pix : "·");
        t += `: ${pb.n_pix_dudosos_planck} píxeles marcados (SWIR1: ${n(pb.swir1)} y SWIR2: ${n(pb.swir2)} píxeles térmicos)`;
      }
      return t;
    }).join("; ");
  }

  function colorEtiqueta(et) {
    return COLOR[et] && ["alfa", "beta", "s", "gamma"].includes(et) ? COLOR[et] : COLOR.otra;
  }

  function filtrarSensor(escenas, s) {
    return escenas.map((e, i) => ({ e, i })).filter(({ e }) => s === "todos" || (s === "landsat") === esLandsat(e));
  }

  // Campo opcional de nivel superior «prueba»: true SÓLO en ejemplos (tests/fixtures/swir/); enciende el cartel
  // DATOS DE PRUEBA. Los productores reales (swir/registro.py) no lo escriben; sin él, el archivo es real.
  function esDePrueba(doc) {
    return !!doc && doc.prueba === true;
  }

  // Posición de un píxel en km al este y al norte del centro de la caja. Aproximación local (equirectangular): en
  // una caja de 10 km el error es despreciable para un esquema.
  function kmDesdeCentro(lat, lon, caja) {
    const lat0 = caja.centro_lat, lon0 = caja.centro_lon;
    const este = (lon - lon0) * 111.320 * Math.cos(lat0 * Math.PI / 180);
    const norte = (lat - lat0) * 110.574;
    return [este, norte];
  }

  // Qué es la cruz del esquema, leído de la escena y no supuesto. POR QUÉ: desde S220 la caja de Cordón Caulle se
  // centra en el cráter de 2011 (vent de volcanoes.yaml; swir/volcanes_swir.yaml, centro: vent), pero las escenas
  // anteriores siguen con la caja vieja, centrada en el punto del catálogo. Comparar el centro guardado con el del
  // catálogo evita rotular mal cualquiera de las dos.
  function cajaEnCatalogo(caja, volcan) {
    return !caja || !volcan || !num(caja.centro_lat) || !num(caja.centro_lon) ||
      (Math.abs(caja.centro_lat - volcan.lat) < 1e-6 && Math.abs(caja.centro_lon - volcan.lon) < 1e-6);
  }

  function textoCentroCaja(caja, volcan) {
    const enCatalogo = cajaEnCatalogo(caja, volcan);
    const pcc = !!volcan && volcan.nombre === "PuyehueCordonCaulle";
    if (enCatalogo) {
      let t = "La cruz es el centro de la caja, no necesariamente el cráter activo.";
      if (pcc) t = "La cruz es el punto del catálogo del volcán, centro de la caja, no necesariamente el cráter activo." + " En Puyehue-Cordón Caulle ese punto queda a 7,6 km del cráter de 2011 y esta caja (la anterior al cambio de caja) deja afuera el cráter y Las Sopas.";
      return t;
    }
    if (pcc) return "La cruz es el centro de la caja: el cráter de 2011 (vent de volcanoes.yaml), no el punto del catálogo. La caja cubre también los campos geotermales El Azufral y Las Sopas.";
    return "La cruz es el centro propio de la caja (swir/volcanes_swir.yaml), no el punto del catálogo del volcán.";
  }

  // Aviso de serie con dos cajas (verificador de #1309, g1). POR QUÉ: las cuentas de píxeles de la caja vieja de
  // Cordón Caulle (centrada en el punto del catálogo, sin el cráter de 2011 ni Las Sopas) y las de la nueva no se
  // comparan, y el rótulo por escena sólo se ve en el pie del mapa. "" si la serie usa una sola caja (en Cordón Caulle,
  // si ya no queda ninguna escena con la caja vieja).
  function avisoCajas(escenas, volcan) {
    const es = Array.isArray(escenas) ? escenas : [];
    const viejas = es.filter((e) => cajaEnCatalogo(e.caja, volcan));
    const nuevas = es.filter((e) => !cajaEnCatalogo(e.caja, volcan));
    const fecha = (e) => String(e.fecha_utc || "·").slice(0, 10);
    const pcc = !!volcan && volcan.nombre === "PuyehueCordonCaulle";
    if (pcc && viejas.length) {
      return `Esta serie mezcla dos cajas. Las ${viejas.length} escenas entre ${fecha(viejas[0])} y ${fecha(viejas[viejas.length - 1])} ` +
        "usan la caja anterior, centrada en el punto del catálogo, que deja afuera el cráter de 2011 y Las Sopas. Desde el cambio, la caja " +
        "se centra en el cráter de 2011 y cubre también El Azufral y Las Sopas (primera escena con la caja nueva: " +
        `${nuevas.length ? fecha(nuevas[0]) : "todavía ninguna"}). Las cuentas de antes y después no se comparan.`;
    }
    if (viejas.length && nuevas.length) {
      return `Esta serie mezcla dos cajas: ${viejas.length} escenas centradas en el punto del catálogo y ${nuevas.length} ` +
        "con el centro propio de swir/volcanes_swir.yaml. Las cuentas de una y otra caja no se comparan.";
    }
    return "";
  }

  function documentoValido(doc) {
    return !!doc && doc.esquema === ESQUEMA && Array.isArray(doc.escenas);
  }

  // POR QUÉ: «todavía no hay archivo» (404) es normal mientras la capa no corre; una falla de red o del servidor no
  // es lo mismo y no puede leerse como «cero alertas».
  function mensajeCarga(status, display) {
    if (status === 404) {
      return `Sin escenas procesadas todavía para ${display}. La capa SWIR se llena cuando corre su proceso diario.`;
    }
    if (!status) {
      return `No se pudo leer el archivo de escenas de ${display} (sin conexión o archivo bloqueado). Esto no significa cero alertas.`;
    }
    return `No se pudo leer el archivo de escenas de ${display} (HTTP ${status}). Esto no significa cero alertas.`;
  }

  // Resumen honesto del datos.json publicado del visor de Chillán: última pasada y último conteo nocturno de su
  // criterio de lava. No reinterpreta su método.
  function resumenChillan(d) {
    if (!d || !Array.isArray(d.escenas) || !d.escenas.length) return null;
    const esc2 = d.escenas.slice().sort((a, b) => `${a.fecha} ${a.hora}`.localeCompare(`${b.fecha} ${b.hora}`));
    const u = esc2[esc2.length - 1];
    const lc = d.lava_criterio || {};
    const noches = Object.keys(lc.por_noche || {}).sort();
    const fn = noches.length ? noches[noches.length - 1] : null;
    return {
      generado: d.generado || null,
      n_escenas: esc2.length,
      ultima: {
        fecha: u.fecha || null, hora: u.hora || null, satelite: u.satelite || null, tipo: u.tipo || null,
        nivel: u.nivel || null, nube_escena: num(u.nube_escena) ? u.nube_escena : null,
      },
      ultima_noche: fn ? { fecha: fn, celdas: lc.por_noche[fn] } : null,
      umbral_c: num(lc.umbral_c) ? lc.umbral_c : null,
    };
  }

  function htmlResumenChillan(s) {
    if (!s) return "";
    const t = (x) => esc(x === null || x === undefined ? "·" : x);
    const u = s.ultima;
    const partes = [
      `<li>Archivo del visor generado el ${t(s.generado)}; ${t(s.n_escenas)} pasadas publicadas.</li>`,
      `<li>Última pasada: ${t(u.fecha)} ${t(u.hora)} UTC, ${t(u.satelite)}, ` +
        `${u.tipo === "noche" ? "de noche" : (u.tipo === "dia" ? "de día" : "·")}, nivel ${t(u.nivel)}` +
        (u.nube_escena !== null ? `, nubes en la escena completa ${t(fmtNum(u.nube_escena))} %` : "") + ".</li>",
    ];
    if (s.ultima_noche) {
      partes.push(`<li>Última noche en su criterio de lava (${t(s.ultima_noche.fecha)}): ${t(s.ultima_noche.celdas)} celdas de la ventana ` +
        `sobre el umbral${s.umbral_c !== null ? ` de ${t(fmtNum(s.umbral_c))} °C sobre la mediana` : ""}. Una noche nublada también da 0: ` +
        "revisa la ficha de esa noche en el visor.</li>");
    }
    return `<ul>${partes.join("")}</ul>`;
  }

  // ------------------------------------------------------------------------------------------ dibujo (texto puro)
  // Series de los dos gráficos. Cada una dice su marca por escena; svgPalitos no decide nada.
  const SERIE_A = { nombre: "píxeles alertados", marca: marcaPisoA, color: (e) => esLandsat(e) ? COLOR.landsat : COLOR.s2 };
  const SERIES_B = ["swir1", "swir2"].map((b) => ({ nombre: b.toUpperCase(), marca: (e) => marcaBandaB(e, b), color: () => COLOR[b] }));

  // Palitos por escena, como los gráficos de MIROVA: palito si hay valor, círculo hueco sobre la base si es cero
  // limpio, círculo gris punteado si es un cero que no descarta calor, cruz gris bajo la base si no hay dato.
  // items: [{e, i}] con i el índice de la escena en el archivo.
  function svgPalitos(items, series, unidad) {
    const W = 900, H = 240, ml = 56, mr = 14, mt = 12, mb = 46;
    const t = items.map(({ e }) => Date.parse(e.fecha_utc));
    const dia = 86400000;
    let t0 = Math.min(...t) - dia, t1 = Math.max(...t) + dia;
    if (!isFinite(t0)) { t0 = 0; t1 = dia; }
    let vmax = 0;
    for (const s of series) for (const { e } of items) { const m = s.marca(e); if (num(m.valor) && m.valor > vmax) vmax = m.valor; }
    if (vmax <= 0) vmax = 1;
    const X = (x) => ml + (x - t0) / (t1 - t0) * (W - ml - mr);
    const Y = (v) => H - mb - v / vmax * (H - mb - mt);
    const out = [`<svg viewBox="0 0 ${W} ${H}" class="grafico" role="img" aria-label="${esc(unidad)} por escena">`];
    for (const f of [0, 0.5, 1]) {
      const v = vmax * f, y = Y(v);
      out.push(`<line x1="${ml}" x2="${W - mr}" y1="${y}" y2="${y}" class="rejilla"/>`);
      out.push(`<text x="${ml - 6}" y="${y + 4}" class="eje" text-anchor="end">${esc(fmtNum(v))}</text>`);
    }
    const nt = 6;
    for (let k = 0; k <= nt; k++) {
      const tk = t0 + (t1 - t0) * k / nt;
      const anc = k === 0 ? "start" : (k === nt ? "end" : "middle");
      out.push(`<text x="${X(tk)}" y="${H - mb + 30}" class="eje" text-anchor="${anc}">${new Date(tk).toISOString().slice(0, 10)}</text>`);
    }
    out.push(`<text x="14" y="${(H - mb) / 2}" class="eje" transform="rotate(-90 14 ${(H - mb) / 2})" text-anchor="middle">${esc(unidad)}</text>`);
    const desp = series.length > 1 ? 3 : 0;
    items.forEach(({ e, i }, k) => {
      const x = X(t[k]);
      series.forEach((s, j) => {
        const xx = x + (j - (series.length - 1) / 2) * desp * 2;
        const m = s.marca(e);
        const tit = `<title>${esc(fechaCorta(e.fecha_utc))} ${esc(e.plataforma)}: ${esc(s.nombre)} ${esc(m.texto)}</title>`;
        let dib;
        if (m.tipo === "sin_dato") {
          dib = `<path d="M${xx - 4} ${H - mb + 6} l8 8 M${xx + 4} ${H - mb + 6} l-8 8" stroke="${COLOR.sinDato}" stroke-width="1.5"/>`;
        } else if (m.tipo === "cero") {
          dib = `<circle cx="${xx}" cy="${Y(0)}" r="3.5" fill="none" stroke="${s.color(e)}" stroke-width="1.5"/>`;
        } else if (m.tipo === "cero_dudoso") {
          dib = `<circle cx="${xx}" cy="${Y(0)}" r="4" fill="none" stroke="${COLOR.dudoso}" stroke-width="1.5" stroke-dasharray="2 2"/>`;
        } else if (m.tipo === "no_aplica") {
          return;
        } else if (m.tipo === "medido_dudoso") {
          dib = `<line x1="${xx}" x2="${xx}" y1="${Y(0)}" y2="${Y(m.valor)}" stroke="${s.color(e)}" stroke-width="3" stroke-dasharray="4 2"/>`;
        } else {
          dib = `<line x1="${xx}" x2="${xx}" y1="${Y(0)}" y2="${Y(m.valor)}" stroke="${s.color(e)}" stroke-width="3"/>`;
        }
        out.push(`<g class="marca ${m.tipo}" data-i="${i}">${dib}${tit}</g>`);
      });
    });
    out.push(`<line x1="${ml}" x2="${W - mr}" y1="${Y(0)}" y2="${Y(0)}" class="base"/>`);
    out.push("</svg>");
    return out.join("");
  }

  function celda(txt, clase) {
    return `<td class="${clase || ""}">${esc(txt)}</td>`;
  }

  function claseMarca(m) {
    return m.tipo === "sin_dato" ? "sindato num" : (m.tipo === "cero_dudoso" || m.tipo === "medido_dudoso" ? "dudoso num" : "num");
  }

  function textoNube(e) {
    const c = e.calidad;
    if (!c) return "·";
    if (num(c.frac_nube_caja)) return pctNube(c.frac_nube_caja);
    return "sin máscara";
  }

  function textoCobertura(e) {
    const c = e.calidad;
    if (!c || !num(c.pix_total) || !num(c.pix_validos) || c.pix_total <= 0) return "·";
    return `${Math.round(c.pix_validos / c.pix_total * 100)} %`;
  }

  function filasTablaA(items, sel) {
    const filas = items.slice().reverse().map(({ e, i }) => {
      const a = e.piso_a, m = marcaPisoA(e);
      const medida = m.tipo !== "sin_dato";
      return `<tr data-i="${i}" class="fila ${m.tipo}${sel === i ? " seleccionada" : ""}">` +
        celda(fechaCorta(e.fecha_utc)) + celda(`${e.plataforma} ${e.sensor} (${e.pixel_m} m)`) +
        celda(`${e.nivel}${e.categoria ? " " + e.categoria : ""}`) + celda(textoNube(e)) + celda(textoCobertura(e), "num") +
        celda(m.texto, claseMarca(m)) +
        celda(medida && num(a.n_cumulos) ? String(a.n_cumulos) : "·", "num") +
        celda(m.tipo === "alerta" ? fmtNum(a.ti_max) : "·", "num") +
        celda(m.tipo === "alerta" && num(a.dist_crater_km) ? fmtNum(a.dist_crater_km) : "·", "num") +
        celda(e.error ? e.error : "·", e.error ? "error" : "") + "</tr>";
    });
    return "<thead><tr><th>Fecha (UTC)</th><th>Satélite (píxel)</th><th>Nivel</th><th>Nube en la caja</th><th>Dato válido en la caja</th>" +
      "<th>Píxeles alertados</th><th>Cúmulos</th><th>TI máx.</th>" +
      "<th>Distancia al centro de la caja (km)</th><th>Error</th></tr></thead><tbody>" +
      filas.join("") + "</tbody>";
  }

  function filasTablaB(items) {
    const filas = items.slice().reverse().map(({ e }) => {
      const b = e.piso_b, tir = b && b.tir;
      const s1 = marcaBandaB(e, "swir1"), s2 = marcaBandaB(e, "swir2"), mt = marcaBandaB(e, "tir");
      let tTxt = mt.texto;
      if (mt.tipo === "medido") {
        tTxt += `; Tb máx. ${num(tir.tb_max_k) ? fmtNum(tir.tb_max_k) + " K" : SIN_DATO}; ` +
          `flujo ${num(tir.flujo_radiativo_mw) ? fmtNum(tir.flujo_radiativo_mw) + " MW (experimental)" : SIN_DATO}`;
      }
      const adv = e.error ? e.error : textoAdvertencias(b, [s1, s2, mt].some((m) => m.texto.includes(ADVERTENCIAS_B.nube.corto)));
      return "<tr>" + celda(fechaCorta(e.fecha_utc)) + celda(`${e.plataforma} ${e.sensor} (${e.pixel_m} m)`) +
        celda(s1.texto, claseMarca(s1)) + celda(s2.texto, claseMarca(s2)) + celda(tTxt, claseMarca(mt)) +
        celda(adv, e.error ? "error" : "adv") + "</tr>";
    });
    return "<thead><tr><th>Fecha (UTC)</th><th>Satélite (píxel)</th><th>SWIR1: suma (W/m²/sr/µm)</th><th>SWIR2: suma (W/m²/sr/µm)</th>" +
      "<th>Térmico: suma (sólo Landsat; flujo experimental, no es el VRP de MIROVA)</th><th>Error o advertencias</th></tr></thead><tbody>" +
      filas.join("") + "</tbody>";
  }

  // Semiancho de la vista: la caja entera si no hay píxeles; si no, el escalón (0,5, 1, 2 km o la caja) que contiene
  // al píxel más alejado con margen, para que un foco de 100 m no quede en un punto.
  function semianchoVista(e) {
    const caja = e.caja || {};
    const sl = num(caja.semilado_km) ? caja.semilado_km : 5;
    const pix = (e.piso_a && Array.isArray(e.piso_a.pixeles)) ? e.piso_a.pixeles : [];
    if (!pix.length) return sl;
    let lejos = 0;
    for (const p of pix) { const [x, y] = kmDesdeCentro(p[0], p[1], caja); lejos = Math.max(lejos, Math.abs(x), Math.abs(y)); }
    for (const w of [0.5, 1, 2]) if (lejos * 1.3 <= w && w < sl) return w;
    return sl;
  }

  // Esquema de la caja: píxeles alertados (lista «pixeles», a lo más 200 por escena) en km respecto del centro de la
  // caja, coloreados por la prueba más fuerte que cumplieron (alfa, beta, S, gamma; Ec. 1 a 4 de Massimetti 2020).
  function svgMapa(e) {
    const caja = e.caja || {};
    const sl = semianchoVista(e);
    const S = 360, m = 30;
    const P = (km) => m + (km + sl) / (2 * sl) * S;
    const Q = (km) => m + (sl - km) / (2 * sl) * S;
    const out = [`<svg viewBox="0 0 ${S + 2 * m} ${S + 2 * m}" class="mapa" role="img" aria-label="Píxeles alertados en la caja">`];
    out.push(`<rect x="${m}" y="${m}" width="${S}" height="${S}" class="caja"/>`);
    const paso = sl / 5;
    for (let j = -5; j <= 5; j++) {
      const k = j * paso;
      out.push(`<line x1="${P(k)}" x2="${P(k)}" y1="${m}" y2="${m + S}" class="rejilla"/><line y1="${Q(k)}" y2="${Q(k)}" x1="${m}" x2="${m + S}" class="rejilla"/>`);
    }
    out.push(`<text x="${m}" y="${m + S + 18}" class="eje">${-sl} km</text><text x="${m + S}" y="${m + S + 18}" class="eje" text-anchor="end">+${sl} km (este)</text>`);
    out.push(`<text x="${m - 4}" y="${m + 4}" class="eje" text-anchor="end">N</text>`);
    const c = [P(0), Q(0)];
    out.push(`<path d="M${c[0] - 9} ${c[1]} h18 M${c[0]} ${c[1] - 9} v18" stroke="#e0e6f0" stroke-width="1.5"/>`);
    const pix = (e.piso_a && Array.isArray(e.piso_a.pixeles)) ? e.piso_a.pixeles : [];
    const lado = Math.max(4, (e.pixel_m || 20) / 1000 / (2 * sl) * S);
    for (const p of pix) {
      const [este, norte] = kmDesdeCentro(p[0], p[1], caja);
      out.push(`<rect x="${P(este) - lado / 2}" y="${Q(norte) - lado / 2}" width="${lado}" height="${lado}" fill="${colorEtiqueta(p[3])}" fill-opacity="0.85"><title>TI ${esc(fmtNum(p[2]))}, condición ${esc(p[3])}, ${esc(este.toFixed(2))} km E, ${esc(norte.toFixed(2))} km N</title></rect>`);
    }
    out.push("</svg>");
    return out.join("");
  }

  // Año de la frase «Contains modified Copernicus Sentinel data [Year]» (aviso legal de Copernicus): sale de las
  // escenas Sentinel-2 (MSI) del volcán que se ve, no de un año fijo. POR QUÉ: con el año escrito en el HTML, desde
  // 2027 la capa citaría mal sus propias escenas. Landsat no es dato Copernicus y no cuenta. Sin MSI, null: queda el
  // año escrito en el HTML.
  function aniosCopernicus(escenas) {
    const anios = (escenas || [])
      .filter((e) => e && e.sensor === "MSI" && typeof e.fecha_utc === "string" && /^\d{4}/.test(e.fecha_utc))
      .map((e) => Number(e.fecha_utc.slice(0, 4)));
    if (!anios.length) return null;
    const a = Math.min(...anios), b = Math.max(...anios);
    return a === b ? String(a) : `${a}-${b}`;
  }

  // Texto que se escribe en #anio-copernicus: el de las escenas MSI o, si no hay, el año escrito en el HTML. Nunca el
  // del volcán anterior (verificador de #1287: cambiar a un volcán sin MSI, con 404 o sin red dejaba el año previo).
  function textoAnioCopernicus(escenas, anioHtml) {
    return aniosCopernicus(escenas) || anioHtml;
  }

  const API = { VOLCANES_SWIR, ADVERTENCIAS_B, SERIE_A, SERIES_B, estadoPisoA, marcaPisoA, textoAlertas, marcaBandaB,
                textoRadiancia, textoAdvertencias, colorEtiqueta, filtrarSensor, esDePrueba, kmDesdeCentro, textoCentroCaja, avisoCajas,
                documentoValido, mensajeCarga, resumenChillan, htmlResumenChillan, fmtNum, svgPalitos, filasTablaA,
                filasTablaB, svgMapa, textoNube, aniosCopernicus, textoAnioCopernicus };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  raiz.SwirPagina = API;
  if (typeof document === "undefined") return;

  // ------------------------------------------------------------------------------------------ página
  const $ = (id) => document.getElementById(id);
  let estado = { volcan: null, doc: null, sel: null, sensor: "todos" };
  let ANIO_HTML = "";  // año escrito en swir.html, leído en init(); se repone al cambiar de volcán

  function items() {
    return filtrarSensor(estado.doc.escenas, estado.sensor);
  }

  function pintarMapa() {
    const e = estado.doc.escenas[estado.sel];
    const cont = $("mapa-swir"), pie = $("mapa-pie");
    if (!e) {
      cont.innerHTML = "";
      pie.textContent = "Ninguna escena para dibujar.";
      return;
    }
    cont.innerHTML = svgMapa(e);
    const a = e.piso_a, m = marcaPisoA(e);
    const n = a && Array.isArray(a.pixeles) ? a.pixeles.length : 0;
    let txt = `Escena ${fechaCorta(e.fecha_utc)}, ${e.plataforma}. `;
    if (m.tipo === "sin_dato") txt += "Sin dato: la escena no se pudo procesar" + (e.error ? ` (${e.error}).` : ".");
    else if (m.tipo === "cero") txt += "Procesada, cero píxeles alertados, con la caja despejada.";
    else if (m.tipo === "cero_dudoso") txt += `Procesada, cero píxeles alertados, pero ${m.texto.slice(3, -1)}: no descarta calor.`;
    else txt += n === a.n_pix_alerta ? `${n} ${n === 1 ? "píxel alertado" : "píxeles alertados"}.` :
      `${n} de ${a.n_pix_alerta} píxeles alertados dibujados (el archivo guarda a lo más 200, los de mayor TI).`;   // S239: el tope, sólo si faltan
    const w = semianchoVista(e), cajaSl = e.caja && num(e.caja.semilado_km) ? e.caja.semilado_km : 5;
    txt += w < cajaSl ? ` Vista acercada: ${w} km a cada lado del centro (la caja completa es de ${cajaSl} km a cada lado).` :
      ` Vista: la caja completa, ${cajaSl} km a cada lado del centro.`;
    txt += " " + textoCentroCaja(e.caja, estado.volcan);
    pie.textContent = txt;
  }

  function seleccionar(i) {
    estado.sel = i;
    $("tabla-a").innerHTML = filasTablaA(items(), estado.sel);
    pintarMapa();
  }

  function pintarVista() {
    const it = items();
    $("sin-escenas-sensor").hidden = it.length > 0;
    $("vista-escenas").hidden = it.length === 0;
    if (!it.length) return;
    $("grafico-a").innerHTML = svgPalitos(it, [SERIE_A], "Píxeles alertados");
    $("grafico-b").innerHTML = svgPalitos(it, SERIES_B, "Suma de radiancia térmica SWIR (W/m²/sr/µm)");
    if (!it.some(({ i }) => i === estado.sel)) {
      const conAlerta = it.filter(({ e }) => estadoPisoA(e) === "alerta");
      estado.sel = (conAlerta.length ? conAlerta[conAlerta.length - 1] : it[it.length - 1]).i;
    }
    $("tabla-a").innerHTML = filasTablaA(it, estado.sel);
    $("tabla-b").innerHTML = filasTablaB(it);
    pintarMapa();
  }

  function pintarDoc(doc) {
    estado.doc = doc;
    $("aviso-prueba").hidden = !esDePrueba(doc);
    const es = doc.escenas;
    $("anio-copernicus").textContent = textoAnioCopernicus(es, ANIO_HTML);
    const cuenta = { alerta: 0, cero: 0, cero_dudoso: 0, sin_dato: 0 };
    es.forEach((e) => { cuenta[marcaPisoA(e).tipo]++; });
    $("estado-carga").textContent = es.length ?
      `${es.length} escenas, del ${String(es[0].fecha_utc).slice(0, 10)} al ${String(es[es.length - 1].fecha_utc).slice(0, 10)}: ` +
      `${cuenta.alerta} con calor, ${cuenta.cero} despejadas sin calor, ${cuenta.cero_dudoso} dudosas (nube, sin máscara de nube, dato parcial o saturación)` +
      `${cuenta.sin_dato ? `, ${cuenta.sin_dato} sin dato` : ""}. Datos al ${fechaCorta(doc.generado_utc)}.` :
      `${mensajeCarga(404, estado.volcan.display)}`;
    $("contenido").hidden = !es.length;
    if (!es.length) return;
    $("aviso-cajas").textContent = avisoCajas(es, estado.volcan);
    $("aviso-cajas").hidden = !$("aviso-cajas").textContent;
    estado.sel = null;
    pintarVista();
  }

  async function cargar(v) {
    estado = { volcan: v, doc: null, sel: null, sensor: $("sel-sensor").value };
    $("anio-copernicus").textContent = ANIO_HTML;
    $("aviso-prueba").hidden = true;
    $("contenido").hidden = true;
    $("estado-carga").textContent = `Leyendo las escenas de ${v.display}...`;
    let r;
    try {
      r = await fetch(`data/swir/${v.nombre}/escenas.json`, { cache: "no-cache" });
    } catch (err) {
      $("estado-carga").textContent = mensajeCarga(0, v.display);
      return;
    }
    if (estado.volcan !== v) return;
    if (!r.ok) { $("estado-carga").textContent = mensajeCarga(r.status, v.display); return; }
    let doc;
    try { doc = await r.json(); } catch (err) { doc = null; }
    if (estado.volcan !== v) return;
    if (!documentoValido(doc)) {
      $("estado-carga").textContent = `El archivo de escenas de ${v.display} no tiene el esquema ${ESQUEMA}. Esto no significa cero alertas.`;
      return;
    }
    pintarDoc(doc);
  }

  async function cargarChillan() {
    const caja = $("chillan-resumen");
    caja.textContent = "Leyendo el datos.json publicado del visor...";
    try {
      const r = await fetch(URL_CHILLAN + "datos.json", { cache: "no-cache" });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const s = resumenChillan(await r.json());
      if (!s) throw new Error("sin pasadas");
      caja.innerHTML = htmlResumenChillan(s);
    } catch (err) {
      caja.textContent = "No se pudo leer el resumen del visor; usa el enlace.";
    }
  }

  function init() {
    ANIO_HTML = $("anio-copernicus").textContent;
    const selv = $("sel-volcan");
    selv.innerHTML = VOLCANES_SWIR.map((v) => `<option value="${v.nombre}">${esc(v.display)}</option>`).join("");
    const q = new URLSearchParams(location.search).get("volcan");
    const ini = VOLCANES_SWIR.find((v) => v.nombre === q) || VOLCANES_SWIR[1];
    selv.value = ini.nombre;
    selv.addEventListener("change", () => {
      const v = VOLCANES_SWIR.find((x) => x.nombre === selv.value);
      const u = new URL(location.href); u.searchParams.set("volcan", v.nombre); history.replaceState(null, "", u);
      cargar(v);
    });
    $("sel-sensor").addEventListener("change", () => {
      estado.sensor = $("sel-sensor").value;
      if (estado.doc && estado.doc.escenas.length) pintarVista();
    });
    const alClic = (ev) => {
      const g = ev.target.closest("[data-i]");
      if (g && estado.doc) seleccionar(Number(g.getAttribute("data-i")));
    };
    $("grafico-a").addEventListener("click", alClic);
    $("tabla-a").addEventListener("click", alClic);
    let chillanLeido = false;
    $("chillan-detalle").addEventListener("toggle", (ev) => {
      if (ev.target.open && !chillanLeido) { chillanLeido = true; cargarChillan(); }
    });
    cargar(ini);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})(typeof window !== "undefined" ? window : globalThis);
