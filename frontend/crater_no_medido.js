// crater_no_medido.js (S194, hallazgos C1-102 y C1-V202 de la auditoría Codex, ronda 2). Marca de sólo display
// «cráter no medido».
//
// POR QUÉ. A veces el infrarrojo medio (MIR, cerca de 4 µm, la banda que ve el calor) llega sin dato en uno o más
// píxeles sobre el cráter: una línea de barrido perdida o un píxel con calibración fallida en VIIRS (Missing_EV,
// Cal_Fail), o las dos bandas MIR saturadas en MODIS. La vía «código MIROVA» rellena la grilla con los vecinos antes de
// buscar anomalías, y los vecinos son más fríos: si el foco caía en el hueco, la pasada sale «sin anomalía» (foco
// aislado) o con una potencia que es sólo una parte de la real (foco con vecinos tibios: 11,5 MW en vez de 464 en el
// gránulo sintético del verificador, D:\codex-vrp\_salida\ronda2\cierre1_verificacion\instrumentos\b_psf_publica_salida.txt).
// Para el operador, «no se pudo medir el cráter» y «el cráter está frío» son cosas distintas. La vía ya lo anota en el
// record (diag_codigo_mirova, #1060 y #1077, ficha v1.47 y v1.61); hasta aquí el tablero no lo leía.
//
// CRITERIO (el mismo que experiments/_s194_mir_perdido/medir_mir_perdido.py, que exige igualdad record por record):
//   - px_mir_hueco_crater > 0: píxeles a menos de dos celdas de la grilla del cráter con la MIR no finita por una causa
//     que NO es el relleno bow-tie. Es el campo que el pipeline deja para esto («son lo que debe leer el paso B, no el
//     total», mirova_v750_codigo.py, dato_faltante_crater).
//   - crater_sin_posicion: el barrido que cruza el cráter llegó sin latitud ni longitud (la regla «cráter sin dato» de
//     la guardia K).
//   - px_saturados_crater > 0 (sólo VIIRS, que trae el bit): el calor llenó la cuenta máxima del detector. No es «no
//     medido», así que lleva otro texto, y ese texto depende de con qué valor entró la muestra (R15FAC-102, Codex ronda
//     15, con V15-702 del verificador; decisión 1 del acta, S219):
//       * record con px_saturados_al_techo > 0 (VIIRS 375 desde #1279, D38): la muestra entró con el techo del canal,
//         el máximo de su escala de radiancia, el valor con que el SDR de NOAA marca la saturación; reproduce las cifras
//         de MIROVA (qué hace MIROVA con el bit es SIN DATO en D38). No es una medición ni una cota
//         inferior (#1282): el producto de fuego de NASA, independiente, da menos que el techo en Chillán 2026-12-03
//         19:42 y más en la del 2026-12-09. La potencia de esos píxeles puede quedar sobre o bajo el calor real.
//         S223 (parte 7 de #1337, opción 3 aprobada por Nicolás el 2026-12-13): a la vista sólo la cifra publicada con
//         ROTULO_TOPE; el mínimo seguro (la cifra con el valor del archivo), la cifra de MIROVA donde la vista la
//         empareja y los topes de los sensores van al globo (tituloTope).
//       * record sin esa clave: la muestra entró con la radiancia que guarda el archivo, lo que el detector alcanzó a
//         contar, que sí es una cota inferior: la potencia de esos píxeles es un mínimo (Codex F1V-101 y F4-104).
//     MODIS no llega aquí: el lector no trae el bit y px_saturados_crater es None (la B22 saturada cae a la B21 y la
//     doble saturación cuenta como MIR sin dato, «cráter no medido»).
// NO se marca:
//   - el relleno bow-tie de VIIRS (px_bowtie_crater): el borde de cada barrido repite el suelo que ya midió el barrido
//     vecino y VIIRS lo descarta a bordo; no se pierde información (ficha v1.61: los 105 píxeles del 2026-11-20 eran
//     todos relleno). Medido aquí: en los records con las marcas separadas, todo px_mir_invalido_crater > 0 es bow-tie.
//   - px_mir_invalido_crater solo (records procesados entre el 2026-11-20 y el 2026-11-22, antes de #1077): mezcla
//     bow-tie y hueco y no se pueden separar; marcarlos pondría «cráter no medido» en pasadas que casi seguro sí lo
//     midieron.
//   - px_tir_hueco_crater: perder sólo la TIR tiene otro efecto (S191, tir_perdida) y no hay texto verificado para él.
// Los records anteriores a #1060 (2026-11-19) no traen ninguna de estas claves: no se marcan, y eso no dice que el
// cráter se haya medido (SIN DATO). Esta marca no cambia la potencia publicada, ni el nivel, ni la clase, ni la
// frescura: sólo avisa.
//
// UN SOLO LUGAR para las tres vistas (A102), como cumbre.js. Prueba: tests/test_tablero_crater_no_medido_s194.py
(function (raiz) {
  "use strict";

  const COLOR = "#ffab40";
  const SIMBOLO = "⊘";

  function entero(x) { return (typeof x === "number" && Number.isFinite(x) && x > 0) ? Math.round(x) : 0; }
  function plural(n, s, p) { return n + " " + (n === 1 ? s : p); }

  // {nMir, nSat, sinPosicion, alTecho} si el record trae alguna marca de cráter sin medir entero; null si no. alTecho:
  // px_saturados_al_techo es un número mayor que 0 (la vía corrió con el techo de I04 y alguna muestra saturada con
  // valor entró con él). Null o 0 no bastan: la clave sola no dice que una muestra haya entrado con el techo. Ni el
  // techo solo marca: sin saturadas en el cráter no hay nada que avisar.
  function craterNoMedido(r) {
    const d = r && r.diag_codigo_mirova;
    if (!d || typeof d !== "object") return null;
    const nMir = entero(d.px_mir_hueco_crater);
    const nSat = entero(d.px_saturados_crater);
    const sinPosicion = d.crater_sin_posicion === true;
    const alTecho = typeof d.px_saturados_al_techo === "number" && Number.isFinite(d.px_saturados_al_techo) &&
      d.px_saturados_al_techo > 0;
    if (!(nMir || nSat || sinPosicion)) return null;
    const m = { nMir, nSat, sinPosicion, alTecho };
    if (alTecho && Array.isArray(d.reglas_mirova) && d.reglas_mirova.includes("v375_techo_367k")) m.a367 = true;   // S250 (D42)
    const archivo = nSat && alTecho ? cifraArchivo(r) : null;
    if (archivo) m.archivo = archivo;
    const mir = nSat && alTecho ? cifraMirova(r) : null;
    if (mir !== null) m.mirova = mir;
    return m;
  }

  // S223 (parte 7): lo que publicó MIROVA para la misma pasada, sólo si la vista ya la emparejó. POR QUÉ: el globo de una
  // pasada saturada al tope dice que la cifra mostrada reproduce la de MIROVA; con la de MIROVA al lado el operador lo
  // ve. Sólo la página principal empareja la referencia (enrichWithMirovaConfirmation de index.html: la misma pasada a
  // ±120 s, con la regla D-9, la de la columna MIROVA) y deja _mirova_vrp_mw; el mosaico y el diario no, y ahí se omite:
  // no se inventa. Número o null.
  function cifraMirova(r) {
    const v = r && r._mirova_confirmed === true ? r._mirova_vrp_mw : null;
    return typeof v === "number" && Number.isFinite(v) && v > 0 ? v : null;
  }

  // S221 (hallazgo F3-302 de la auditoría S219; campo de #1315, ficha v1.272). La potencia del mismo detector con la
  // radiancia que trae el archivo. Desde S223 (parte 7 de #1337) va sólo al globo, como el mínimo seguro (tituloTope).
  // POR QUÉ: con muestras I04 al techo, la potencia publicada reproduce la cifra de MIROVA pero no es una medición ni una
  // cota (#1282); la del valor del archivo es lo que el sensor alcanzó a contar antes de saturar, que en esos píxeles es un
  // mínimo, así que también puede quedarse corta. En el globo, el operador ve cuánto pesa el techo en la pasada. La
  // vía guarda diag_codigo_mirova.vrp_mw_valor_archivo sólo cuando alguna muestra entró con el techo: 0,0 si con el valor
  // del archivo no alerta, null si esa segunda corrida falló. Devuelve {valor, publicada} sólo si el campo está y difiere
  // de vrp_mw (la misma suma de alertados, D32) tal como se muestran (dos decimales, tres bajo 1 MW): si se leen iguales,
  // las muestras al techo no movieron la cifra y no hay nada que agregar (null). Tampoco en una escena no medida
  // (motivo_vacio), en una pasada lejana (distance_class «far», que el tablero publica en 0 con «sólo cráter») ni con la
  // publicada en 0: ahí «publicada» no sería la cifra que se ve (verificador de este cambio). Sólo display.
  function cifraArchivo(r) {
    const d = r && r.diag_codigo_mirova;
    if (!d || typeof d !== "object" || d.motivo_vacio || r.distance_class === "far") return null;
    const a = d.vrp_mw_valor_archivo;
    const valor = typeof a === "number" && Number.isFinite(a) ? a : null;
    if (a !== null && valor === null) return null;   // sin el campo (undefined) o algo que no escribe la vía
    const p = r.vrp_mw;
    const publicada = typeof p === "number" && Number.isFinite(p) ? p : null;
    if (publicada !== null && !(publicada > 0)) return null;
    if (valor !== null && publicada !== null && mw(valor) === mw(publicada)) return null;
    return { valor, publicada };
  }

  function mw(v) { return (v < 1 ? v.toFixed(3).replace(".", ",") : v.toFixed(2).replace(".", ",")) + " MW"; }

  // S223 (parte 7): el mínimo seguro en pocas palabras, para el globo del minigráfico del mosaico, que junta las pasadas
  // de un día y no lleva el globo entero (tituloTope). Antes (S221) la cifra del archivo iba a la vista junto a la
  // publicada; ahora sólo va en los globos.
  function textoMinimo(c) {
    if (!c) return "";
    return c.valor === null ? "la cifra mínima, con el valor del archivo, no se pudo calcular"
         : c.valor > 0 ? "sólo se sabe que el calor fue al menos " + mw(c.valor) + " (con el valor del archivo, lo que el " +
                         "sensor alcanzó a contar)"
         : "con el valor del archivo, lo que el sensor alcanzó a contar, queda sin alerta";
  }

  // S221: parte un texto en líneas de hasta `ancho` caracteres, entre palabras, para los globos de Chart.js (una línea
  // por elemento del arreglo). POR QUÉ: el globo no hace saltos de línea solo; con las dos cifras el aviso de saturación
  // pasa de 190 caracteres y se cortaba en el borde del gráfico (minigráfico del mosaico, evolución de index), justo
  // donde va la cifra. El texto no cambia: " ".join de las líneas lo devuelve entero.
  function lineasGlobo(texto, ancho) {
    const n = ancho || 48, out = [];
    let linea = "";
    for (const p of String(texto).split(" ")) {
      if (linea && (linea + " " + p).length > n) { out.push(linea); linea = p; }
      else linea = linea ? linea + " " + p : p;
    }
    if (linea) out.push(linea);
    return out;
  }

  // Qué significa la potencia de los píxeles saturados (R15FAC-102). conTecho: alguna pasada entró con el techo;
  // sinTecho: alguna entró con el valor del archivo. Lo usan la tabla, el recuadro y el minigráfico de mosaico, que junta
  // las pasadas de un día.
  // S223 (parte 7, opción 3 aprobada por Nicolás el 2026-12-13): el rótulo visible de una pasada con muestras al tope de
  // escala es uno solo en todas las vistas. Ya dice que el sensor saturó, así que no lleva «MIR saturada en N píxeles»
  // delante; el número de píxeles va al globo.
  // S239 (aprobado por Nicolás el 2026-12-25): más corto; que la cifra usa el tope de escala, como MIROVA, y puede quedar sobre
  // o bajo el calor real lo dice el globo (tituloTope).
  const ROTULO_TOPE = "sensor saturado: la cifra no es una medición";
  const SAT_MINIMO = "la potencia puede ser mayor";
  function consecuenciaSat(conTecho, sinTecho) {
    if (conTecho && sinTecho) return "sensor saturado: la cifra no es una medición en una pasada y es un mínimo en otra";
    return conTecho ? ROTULO_TOPE : (sinTecho ? SAT_MINIMO : "");
  }

  // S223 (parte 7b, aprobada por Nicolás el 2026-12-13): qué es saturar y el tope de cada canal, para el globo del aviso
  // (el modal «Acerca de» de index.html lo dice con más espacio). Cada cifra sale de docs/MIROVA_DIVERGENCES.md: I4, la
  // cuenta saturada del archivo (unos 357 K) y la escala informada por NASA (4,65933), D38; M13, Reported Range 605,77 y
  // sin saturar en los records V750 que traen la marca, D38; MODIS, banda 22 principal y 21 de ganancia baja (unos
  // 500 K) donde la 22 satura, D21, y las dos saturadas dejan el píxel sin dato, D24; el ejemplo de la convención,
  // Chillán 2026-12-09 19:30 con 32,303 MW nuestra y 31,57 de MIROVA, D38. S250 (D42): MIROVA la lleva a la radiancia de 367 K,
  // 4,54325, no al tope de la escala; el record medido así lo dice en reglas_mirova y el globo cambia con él (a367).
  const TOPES = "Saturar es llegar al tope de lo que el detector puede contar, y cada canal tiene el suyo: el I4 de " +
    "VIIRS 375 m guarda la muestra saturada en unos 357 K, bajo el tope de su escala (4,65933 W m-2 sr-1 µm-1), y " +
    "aquí entra con el brillo de un cuerpo a 367 K (4,543) o, en las pasadas sin rehacer, con ese tope; el M13 de VIIRS 750 m tiene una escala informada hasta 605,77 y no saturó en los " +
    "records medidos; en MODIS, donde la banda 22 satura entra la banda 21, de ganancia baja, que llega a unos 500 K, " +
    "y si las dos saturan el píxel queda sin dato. Por eso la cifra de una pasada saturada es una convención: depende " +
    "de cuántas muestras saturan, del ángulo de visión, del fondo y del valor elegido (Nevados de " +
    "Chillán, 2026-12-09 19:30: 32,30 MW con el tope de la escala y 31,57 la de MIROVA).";

  // S223 (parte 7): globo de la pasada con muestras al tope de escala. Primero lo seguro (que saturó, en cuántos píxeles,
  // y el mínimo con el valor del archivo), después qué es la cifra mostrada, lo que publicó MIROVA si la vista lo
  // emparejó y los topes. Los casos del valor del archivo: número > 0, el mínimo; 0,0, sin alerta con él; null, no se
  // pudo calcular; sin el campo (o igual a la publicada, o pasada sin cifra publicada visible: cifraArchivo), sólo que
  // ese valor es el único mínimo seguro.
  function tituloTope(m) {
    const uno = m.nSat === 1, esos = uno ? "ese píxel" : "esos píxeles", a = m.archivo || null;
    const minimo = !a
      ? "El único mínimo seguro es el valor que guarda el archivo, lo que el sensor alcanzó a contar antes de saturar."
      : a.valor === null
        ? "La cifra con el valor que guarda el archivo (lo que el sensor alcanzó a contar antes de saturar, el único " +
          "mínimo seguro) no se pudo calcular para esta pasada."
        : a.valor > 0
          ? "Sólo se sabe que el calor fue al menos " + mw(a.valor) + ": es la cifra con el valor que guarda el archivo, " +
            "lo que el sensor alcanzó a contar antes de saturar, el único mínimo seguro."
          : "Con el valor que guarda el archivo, lo que el sensor alcanzó a contar antes de saturar, la pasada queda sin " +
            "alerta; en " + esos + " ese valor es un mínimo, así que eso no dice que no haya calor.";
    const mostrada = "La cifra mostrada" + (a && a.publicada !== null ? ", " + mw(a.publicada) + "," : "") + " usa en " +
      esos + (m.a367 ? " el brillo de un cuerpo a 367 K en vez del valor del archivo, el que reproduce la cifra de MIROVA: no es "
                     : " el tope de la escala del canal en vez del valor del archivo, que da una cifra cercana a la de MIROVA: no es ") +
      "una medición y puede quedar sobre o bajo el calor real.";
    const mir = m.mirova != null ? " MIROVA publicó " + mw(m.mirova) + " para esta pasada." : "";
    return "El sensor se saturó en " + (uno ? "1 píxel" : m.nSat + " píxeles") + " del cráter: el canal I4 (3,74 µm) " +
      "de VIIRS 375 m llegó a su cuenta máxima y el calor real de " + esos + " quedó sin medir. " + minimo + " " +
      mostrada + mir + " " + TOPES;
  }

  // Texto corto: «cráter no medido: MIR sin dato en 2 píxeles».
  function textoCrater(m) {
    if (!m) return "";
    const partes = [];
    if (m.nMir) partes.push("MIR sin dato en " + plural(m.nMir, "píxel", "píxeles"));
    if (m.sinPosicion) partes.push("barrido sin posición sobre el cráter");
    const t = partes.length ? "cráter no medido: " + partes.join(", ") : "";
    // S223 (parte 7): al tope de escala, el rótulo solo (la cifra del archivo, S221, pasó al globo); sin el tope, el
    // número de píxeles y que la potencia es un mínimo, como siempre.
    const s = !m.nSat ? "" : m.alTecho ? ROTULO_TOPE
      : "MIR saturada en " + plural(m.nSat, "píxel", "píxeles") + " del cráter: " + SAT_MINIMO;
    return [t, s].filter(Boolean).join("; ");
  }

  // Explicación para el operador (title).
  function tituloCrater(m) {
    if (!m) return "";
    const t = [];
    if (m.nMir) t.push((m.nMir === 1 ? "1 píxel sobre el cráter llegó" : m.nMir + " píxeles sobre el cráter llegaron") +
      " sin dato en el infrarrojo medio (MIR, cerca de 4 µm, la banda que ve el calor): en VIIRS, una línea de barrido " +
      "perdida o un píxel con calibración fallida; en MODIS, las dos bandas MIR saturadas. Antes de buscar anomalías la " +
      "grilla se rellena con los vecinos, que son más fríos: si el foco estaba en ese hueco, la pasada sale «sin " +
      "anomalía» o con una potencia que es sólo una parte de la real. No se pudo medir el cráter, que no es lo mismo que " +
      "un cráter frío.");
    if (m.sinPosicion) t.push("El barrido que cruza el cráter llegó sin latitud ni longitud (el píxel con posición más " +
      "cercano quedó en el borde del gránulo o junto a píxeles sin posición): la pasada no vio el cráter entero.");
    const uno = m.nSat === 1, esos = uno ? "ese píxel" : "esos píxeles";
    if (m.nSat && m.alTecho) t.push(tituloTope(m));   // S223 (parte 7)
    else if (m.nSat) t.push("El sensor marcó " + (m.nSat === 1 ? "1 píxel" : m.nSat + " píxeles") + " del cráter como " +
      "saturados en el MIR: el calor superó el tope de la banda y el valor quedó recortado, así que la potencia de " +
      esos + " es un mínimo.");
    t.push("No se marca el relleno bow-tie del borde del barrido de VIIRS, que no pierde dato (ese suelo lo midió el " +
      "barrido vecino). Esta marca no cambia la potencia publicada, ni el nivel, ni la clase: sólo avisa.");
    return t.join(" ");
  }

  // S220 (auditoría S219, F3-301, y verificador de #1301): de una marca, sólo la saturación al techo del sensor, para los
  // avisos nuevos del máximo de día en mosaico y diario. POR QUÉ: esos avisos explican la cifra de la pasada de día que
  // más cambia con el techo; «cráter no medido» ya tiene su propio aviso y su conteo, y repetirlo junto al máximo de día
  // lo mezclaría con otra cosa. Devuelve {nMir: 0, sinPosicion: false, nSat, alTecho: true} (lo que textoCrater y
  // tituloCrater leen) o null si no hay muestras saturadas que entraran con el techo.
  function saturadaAlTecho(m) {
    if (!(m && m.nSat > 0 && m.alTecho)) return null;
    const st = { nMir: 0, sinPosicion: false, nSat: m.nSat, alTecho: true };
    if (m.a367) st.a367 = true;   // S250
    if (m.archivo) st.archivo = m.archivo;   // S221: la cifra con el valor del archivo va con el aviso (S223: en el globo)
    if (m.mirova != null) st.mirova = m.mirova;   // S223: y la de MIROVA, si la vista la emparejó
    return st;
  }

  // La pasada más reciente desde `desdeMs` con la marca que pase el filtro de la vista. {rec, m, t} o null. Una escena
  // que la vía no midió (motivo_vacio) no es pasada (S183) y ya se rotula aparte: no entra. La usan las tarjetas de index
  // y mosaico.
  function ultimaPasadaNoMedida(records, desdeMs, filtro, parseMs) {
    let best = null;
    for (const r of records || []) {
      const t = parseMs(r.datetime_utc);
      if (!(t >= desdeMs)) continue;
      if (r.diag_codigo_mirova && r.diag_codigo_mirova.motivo_vacio) continue;
      if (filtro && !filtro(r)) continue;
      const m = craterNoMedido(r);
      if (!m) continue;
      if (!best || t > best.t) best = { rec: r, m, t };
    }
    return best;
  }

  // S216 (Codex R8FV-110, decisión de Nicolás del 2026-12-09). El aviso de las tarjetas mira también las pasadas de día:
  // el caso de Codex es MODIS de día (las bandas 22 y 21 perdidas en el foco dan 0 MW sin motivo_vacio) y la tarjeta
  // mostraba esa pasada como «última pasada de día» sin aviso. El texto dice el turno para no confundirla con la noche.
  function rotuloPasada(r) { return r && r._diurna === true ? "Pasada de día del " : "Pasada del "; }

  // R3F5-101 (auditoría Codex ronda 3, S198). La marca llegaba a la tabla, el popup, las tarjetas de 48 h y el conteo
  // del diario, pero no a los gráficos: la evolución de index dibujaba la pasada con el cráter no medido como «se midió,
  // nada» (y su recuadro decía «sin anomalía»), el minigráfico de mosaico la contaba como día observado y el gráfico del
  // diario no la mostraba. Pasada la ventana de 48 h, el operador ya no tenía cómo distinguirla de un cráter frío.
  // esNoMedido: la pasada no midió el cráter entero (hueco de MIR o barrido sin posición). La saturación sola no es «no
  // medido» (sí se midió, con el techo del sensor o con un valor que es un mínimo): se avisa con su propio texto.
  function esNoMedido(m) { return !!(m && (m.nMir || m.sinPosicion)); }

  // Marcas para los gráficos por día o por pasada: [{t, sat, noMedido, m}] de los records marcados que pasan el filtro
  // de la vista. Como ultimaPasadaNoMedida, salta la escena que la vía no midió (motivo_vacio): ya se rotula aparte.
  function marcasGrafico(records, filtro, parseMs) {
    const out = [];
    for (const r of records || []) {
      if (r && r.diag_codigo_mirova && r.diag_codigo_mirova.motivo_vacio) continue;
      if (filtro && !filtro(r)) continue;
      const m = craterNoMedido(r);
      if (!m) continue;
      const t = parseMs(r.datetime_utc);
      if (!Number.isFinite(t)) continue;
      out.push({ t, noMedido: esNoMedido(m), sat: m.nSat > 0, m });
    }
    return out.sort((a, b) => a.t - b.t);
  }

  // Plugin de Chart.js que dibuja, arriba del área del gráfico, una raya naranja por marca: llena si la pasada no midió
  // el cráter, hueca si sólo la MIR saturó (potencia con el techo del sensor, o un mínimo sin él). Opciones en options.plugins.craterNoMedido:
  // {marcas: [{x, noMedido, sat}]}, con x en las unidades del eje (Date, milisegundos o el texto del día que usa la
  // vista); se convierte con el parse del propio eje para que la raya caiga donde cae la barra.
  const plugin = {
    id: "craterNoMedido",
    afterDatasetsDraw(chart, args, o) {
      const a = chart.chartArea, x = chart.scales && chart.scales.x;
      if (!a || !x || !o || !o.marcas || !o.marcas.length) return;
      const ctx = chart.ctx; ctx.save();
      ctx.strokeStyle = COLOR; ctx.fillStyle = COLOR; ctx.lineWidth = 1;
      for (const mk of o.marcas) {
        const v = typeof x.parse === "function" ? x.parse(mk.x) : mk.x;
        if (v == null || !Number.isFinite(+v)) continue;
        const px = x.getPixelForValue(+v);
        if (!(px >= a.left && px <= a.right)) continue;
        if (mk.noMedido) ctx.fillRect(px - 1.5, a.top, 3, 7);
        else ctx.strokeRect(px - 1.5, a.top + 0.5, 3, 6);
      }
      ctx.restore();
    },
  };

  // R3F5-V101: un fondo de 0 K es la señal de «fondo no estimado» que dejan algunos records (13 de los Tier A, de
  // 2025-05 a 2026-04), no una medición: la tabla de index lo mostraba como -273,1 °C y la tarjeta habría leído un ΔT de
  // 259 a 279 K como «material caliente expuesto». Devuelve el fondo en kelvin o null si no hay fondo medido. No se
  // inventa un piso físico: sólo se descarta lo que no puede ser una temperatura (no finito, cero o negativo).
  function fondoK(r) {
    const k = r ? r.t_bg_k : null;
    return (typeof k === "number" && Number.isFinite(k) && k > 0) ? k : null;
  }

  // R3F3-V101 (auditoría Codex ronda 3, S199): potencia con alertados sin fondo estimado. La potencia de una pasada suma,
  // sobre los alertados, el exceso de radiancia sobre el fondo, que se interpola desde los vecinos no alertados. Si un
  // alertado queda junto a un hueco de datos, el halo que se saca alrededor de los alertados se come los vecinos útiles y
  // su fondo no se puede estimar; en VIIRS la vía sigue al .m de MIROVA y lo suma con fondo 0: la potencia de ese píxel es
  // su radiancia entera, posiblemente inflada (D36, «Fondo no estimable»; en MODIS, si ninguno tiene fondo, la escena ya
  // es no medida con motivo_vacio «fondo_no_estimado» y no entra aquí). El record lo cuenta en alertados_sin_fondo (desde
  // S192). S251: en MODIS, desde S248 (`fondo` en «vecinas»), al foco se le resta la media de las celdas libres más cercanas, nunca
  // cero, aunque quede junto a un hueco: ahí no hay sobreestimación que avisar y no se marca. Los records anteriores no traen la clave: en ellos L_bk = 0 con alertados dice que NINGUNO tuvo fondo (L_bk
  // suma sólo los fondos que existen, np.nansum en vrp_mirova) y se cuentan todos; si sólo una parte quedó sin fondo, el
  // record viejo no lo dice (SIN DATO, no se marca). Medición y criterio idéntico en
  // experiments/_s199_r3f3_v101/medir_sin_fondo.py. Prueba: tests/test_tablero_fondo_no_estimado_r3f3.py
  // {n, total, inferido} si la potencia suma alertados sin fondo; null si no. total es null si el record no lo trae.
  function fondoNoEstimado(r) {
    const d = r && r.diag_codigo_mirova;
    if (!d || typeof d !== "object" || d.motivo_vacio || d.fondo === "vecinas") return null;
    const total = entero(r.n_anomalous_pixels);
    const conClave = Object.prototype.hasOwnProperty.call(d, "alertados_sin_fondo");
    const n = conClave ? entero(d.alertados_sin_fondo)
            : (r.via_codigo_mirova === true && total > 0 && d.L_bk === 0 ? total : 0);
    return n ? { n, total: total >= n ? total : null, inferido: !conClave } : null;
  }

  // Texto corto: «fondo no estimado en 2 de 5 alertados: la potencia puede estar sobreestimada».
  function textoFondo(f) {
    if (!f) return "";
    return "fondo no estimado en " + (f.total ? f.n + " de " + plural(f.total, "alertado", "alertados")
                                              : plural(f.n, "alertado", "alertados")) +
      ": la potencia puede estar sobreestimada";
  }

  // Explicación para el operador (title).
  function tituloFondo(f) {
    if (!f) return "";
    const uno = f.n === 1;
    return "La potencia de la pasada suma, sobre los píxeles alertados, el exceso de radiancia sobre el fondo, que se " +
      "estima con los vecinos no alertados. " + (uno ? "1 píxel alertado quedó" : f.n + " píxeles alertados quedaron") +
      " junto a un hueco de datos, sin vecinos útiles, y su fondo no se pudo estimar. Como en el código de MIROVA, " +
      (uno ? "ese píxel se suma" : "esos píxeles se suman") + " con fondo cero: entra su radiancia entera, no sólo el " +
      "exceso, así que la potencia publicada puede ser mayor que la real." +
      (f.inferido ? " Record anterior a la marca de fondo: se sabe porque la suma de los fondos de la pasada es cero, lo que " +
        "dice que ningún alertado tuvo fondo." : "") +
      " Esta marca no cambia la potencia publicada, ni el nivel, ni la clase: sólo avisa.";
  }

  // S251 (D49): por qué el detector no midió una escena, en los dos casos en que MODIS cambió de regla. POR QUÉ aquí: lo dicen el panel
  // de miniaturas y la tabla de pasadas, y con dos copias una se queda con la regla vieja. En MODIS MIROVA mide aunque falte
  // más de la mitad de la imagen (se ha visto hasta 54 %), y la vía también desde que el record lleva la marca; en VIIRS los dos
  // siguen dejando esa pasada sin medir. r: el record, o la entrada de la miniatura si el record no se cargó. Null en los demás motivos.
  function porQueNoMedida(motivo, r) {
    const d = (r && r.diag_codigo_mirova) || {}, reglas = Array.isArray(d.reglas_mirova) ? d.reglas_mirova : [];
    const modis = String((r && r.sensor) || "").indexOf("MODIS") === 0;
    const causas = "(borde de la franja o del gránulo, o nubes muy frías)";
    if (motivo === "escena_invalida") {
      if (modis && reglas.includes("modis_sin_corte_media_escena")) return "El detector no midió esta escena: ninguna celda de la grilla quedó con dato útil " + causas + ".";
      return "El detector no midió esta escena: la mitad o más de la grilla quedó sin dato útil " + causas + "; el registro no dice si el cráter tenía dato. " +
        (modis ? "MIROVA sí mide pasadas MODIS así (se ha visto hasta con 54 % vacía)."
               : "MIROVA tampoco la mide.");
    }
    if (motivo === "fondo_no_estimado") {
      if (reglas.includes("modis_fondo_nulo_por_vecinas")) return "El detector no midió esta pasada MODIS: los píxeles calientes quedaron junto a un hueco de datos " +
        "(borde de la franja o del gránulo) y no hubo suelo vecino para restar, así que su potencia sería la radiancia entera del píxel.";
      return "El detector no midió esta pasada MODIS: los píxeles calientes quedaron junto a un hueco de datos (borde de la franja o " +
        "del gránulo), y con la regla que se usó eso basta para no medirla. MIROVA mide algunas de estas pasadas.";
    }
    return null;
  }

  const api = { COLOR, SIMBOLO, craterNoMedido, consecuenciaSat, textoCrater, tituloCrater, ultimaPasadaNoMedida, rotuloPasada, esNoMedido, marcasGrafico,
                saturadaAlTecho, cifraArchivo, cifraMirova, textoMinimo, ROTULO_TOPE, TOPES, lineasGlobo,
                plugin, fondoK, fondoNoEstimado, textoFondo, tituloFondo, porQueNoMedida };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.CraterNoMedido = api;
})(typeof window !== "undefined" ? window : this);
