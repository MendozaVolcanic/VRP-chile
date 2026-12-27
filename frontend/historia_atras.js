// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: baja, sólo cuando alguien lo pide, un año anterior de un volcán y lo entrega para dibujarlo.
//
// POR QUÉ (S242, retroceder la historia un año por vuelta: aprobado por Nicolás el 2026-12-27). Una noche con calor se
// entiende mirando cómo ha sido ese volcán antes, con sus erupciones y sus años de calma, y lo publicado empieza el
// 2025-02-15. Los años anteriores están en data/historia_atras/<V>/<año>.json.gz (scripts/armar_historia_atras.py),
// fuera de Pages por el techo de 1 GB, y se leen desde el repo como la historia de los preliminares.
// CÓMO, y por qué así:
// - Nada se baja al abrir la página. Cada clic trae el año anterior al primero cargado. El primero trae dos archivos,
//   2025 (del 1 de enero al 14 de febrero) y 2024: con uno solo quedaría un mes y medio en blanco en medio del gráfico.
// - Los records NO entran a allData. La tarjeta, «lo normal para este volcán», los avisos y el CSV de toda la serie leen
//   allData, y no pueden decir otra cosa según si alguien apretó este botón. Aquí los leen sólo el gráfico y lo que
//   depende de un período elegido que llegue hasta esos años.
// - Todo o nada por clic: si falla un archivo no se agrega ninguno y se puede reintentar.
// Prueba: tests/test_tablero_historia_atras_s242.py

(function (raiz) {
  "use strict";

  const BASE = "https://raw.githubusercontent.com/MendozaVolcanic/VRP-chile/main/data/historia_atras/";
  const CORTE = "2025-02-15";       // primer día publicado (el mismo CORTE de scripts/armar_historia_atras.py)
  const ANIO_CORTE = Number(CORTE.slice(0, 4));
  const PLAZO_MS = 60000;           // hasta las cabeceras, como leerJSON de index.html; la bajada sigue sin plazo
  const MAX_VOLCANES = 2;           // un año son 1.000 a 4.000 records completos: se guardan los de los últimos 2 volcanes
  const DIA_MS = 86400000;
  const HUECO_DIAS = 2.5;           // dos noches seguidas sin ninguna pasada: con un solo satélite hay una casi cada noche. S244: el
  // 31-jul y el 1-ago de 2024 (2,86 días entre pasadas; archivos dañados en NASA) no se marcaban con 3 y parecían calma
  const NOMBRES = { TERRA: "Terra", AQUA: "Aqua", SNPP: "Suomi NPP", NOAA20: "NOAA-20", NOAA21: "NOAA-21" };

  const clave = r => (r.datetime_utc || r.dt) + "|" + r.sensor;
  const satelite = s => String(s || "").replace("_750", "").split("_").slice(1).join("_");
  const esViirs = s => s !== "TERRA" && s !== "AQUA";

  // Une por (fecha, sensor) lo de años anteriores con lo ya cargado, en orden de fecha; en un choque gana lo ya cargado.
  // Sirve para records y para las pasadas resumidas del gráfico (que llaman `dt` a la fecha).
  function unir(atras, actuales) {
    const hay = new Set((actuales || []).map(clave)), f = r => r.datetime_utc || r.dt;
    return (atras || []).filter(r => !hay.has(clave(r))).concat(actuales || [])
      .sort((a, b) => (f(a) < f(b) ? -1 : f(a) > f(b) ? 1 : 0));
  }

  // Tramos sin ninguna pasada, [desdeMs, hastaMs], entre la primera y la última. `pasadas` viene en orden, con `t`.
  function huecos(pasadas) {
    const out = [];
    for (let i = 1; i < (pasadas || []).length; i++) {
      if (pasadas[i].t - pasadas[i - 1].t > HUECO_DIAS * DIA_MS) out.push([pasadas[i - 1].t, pasadas[i].t]);
    }
    return out;
  }

  // S245 POR QUÉ: la franja de esas noches es angosta y sin nombre no se entendía. La clave la nombra con sus fechas, que no
  // están escritas en ninguna otra parte. Son los días UTC enteros entre la última pasada de antes y la primera de después.
  const COLOR_HUECO = "rgba(179,157,219,0.55)";   // lila: ningún sensor, nivel ni marca de pasada lo usa
  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  function textoHuecos(hs) {
    const dia = ms => { const d = new Date(ms); return { t: d.getUTCDate() + " " + MESES[d.getUTCMonth()], a: " " + d.getUTCFullYear() }; };
    return (hs || []).map(([t0, t1]) => {
      const n0 = Math.floor(t0 / DIA_MS) + 1, n1 = Math.floor(t1 / DIA_MS) - 1, a = dia(n0 * DIA_MS), b = dia(n1 * DIA_MS);
      return n1 <= n0 ? a.t + a.a : a.t + (a.a === b.a ? "" : a.a) + (n1 === n0 + 1 ? " y " : " a ") + b.t + b.a;
    }).join("; ");
  }
  // Agrega la franja a la clave de las pasadas; se ve sólo en la ventana de los años anteriores (vista_volcan.css).
  function claveHuecos(clave, hs) {
    if (!clave || !hs.length) return;
    const s = document.createElement("span"), i = document.createElement("i");
    s.className = "ha-solo-atras"; i.style.background = COLOR_HUECO;
    s.append(i, "noches sin datos de ninguna pasada: " + textoHuecos(hs)); clave.appendChild(s);
  }

  // Los satélites con pasadas en los últimos 10 días que hay del volcán: los de «hoy».
  function satelitesDeHoy(records) {
    let ult = "";
    for (const r of records || []) if (r && r.datetime_utc > ult) ult = r.datetime_utc;
    if (!ult) return [];
    const desde = new Date(Date.parse(ult.slice(0, 10) + "T00:00:00Z") - 10 * DIA_MS).toISOString().slice(0, 10);
    return [...new Set(records.filter(r => r && r.datetime_utc >= desde).map(r => satelite(r.sensor)))];
  }

  const lista = xs => xs.join(", ").replace(/, ([^,]*)$/, " y $1");
  const ORDEN = Object.keys(NOMBRES);
  const nombrar = sats => lista(sats.slice().sort((a, b) => ORDEN.indexOf(a) - ORDEN.indexOf(b)).map(s => NOMBRES[s] || s));

  // POR QUÉ se cuentan aparte los VIIRS: ven el calor débil que MODIS no alcanza, así que tres satélites con un solo VIIRS
  // miran menos que tres con dos, aunque el número sea el mismo. Sale de los datos: los satélites de cada archivo contra los
  // que hoy pasan por el volcán. null si ningún año cargado tuvo menos.
  function textoSatelites(anios, hoy) {
    const v = s => s.filter(esViirs).length, tramos = [];
    let menosViirs = false;
    if (!(hoy || []).length) return null;
    for (const a of (anios || []).slice().sort((x, y) => x.anio - y.anio)) {
      const s = a.satelites || [];
      if (!s.length || (s.length >= hoy.length && v(s) >= v(hoy))) continue;
      if (v(s) < v(hoy)) menosViirs = true;
      const nombres = nombrar(s), u = tramos[tramos.length - 1];
      if (u && u.nombres === nombres && u.hasta === a.anio - 1) u.hasta = a.anio;
      else tramos.push({ desde: a.anio, hasta: a.anio, nombres });
    }
    if (!tramos.length) return null;
    return (menosViirs ? "Menos VIIRS, los que ven el calor débil, que hoy (" : "Menos satélites que hoy (") + nombrar(hoy) + "): " +
      tramos.map(t => (t.desde === t.hasta ? t.desde : t.desde + " a " + t.hasta) + ", sólo " + t.nombres).join("; ") +
      ". Una noche en blanco ahí dice menos.";
  }

  const _h = new Map();   // volcán -> { anios: [{anio, satelites, records, pasadas}], desde, estado, falla }
  const de = n => _h.get(n) || { anios: [], desde: null, estado: null, falla: null };

  // Qué años trae el próximo clic.
  function siguientes(n) { const d = de(n).desde; return d == null ? [ANIO_CORTE, ANIO_CORTE - 1] : [d - 1]; }

  async function abrir(r) {
    const b = new Uint8Array(await r.arrayBuffer());
    if (b[0] !== 0x1f || b[1] !== 0x8b) return JSON.parse(new TextDecoder().decode(b));   // un intermediario ya lo descomprimió
    return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).json();
  }
  async function bajar(n, anio) {   // { datos } | { noHay: true }; lanza Error con el motivo si no se pudo
    const c = typeof AbortController === "undefined" ? null : new AbortController();
    const reloj = c ? setTimeout(() => c.abort(), PLAZO_MS) : null;
    let r;
    try { r = await fetch(BASE + n + "/" + anio + ".json.gz", c ? { signal: c.signal } : undefined); }
    catch (e) { throw new Error(e && e.name === "AbortError" ? "sin respuesta en 60 s" : "falla de red"); }
    finally { clearTimeout(reloj); }
    if (r.status === 404) return { noHay: true };
    if (!r.ok) throw new Error("HTTP " + r.status);
    let datos;
    try { datos = await abrir(r); } catch (e) { throw new Error("la bajada se cortó o el archivo está dañado"); }
    if (!datos || datos.volcano !== n || datos.anio !== anio || !Array.isArray(datos.records)) throw new Error("el archivo no es de ese volcán y año");
    return { datos };
  }

  // o = { preparar(records), resumir(records) -> pasadas del gráfico, alCambiar(estado) }: `preparar` deja los records como
  // loadVolcano deja los demás. Devuelve la promesa del clic (para las pruebas).
  function pedir(v, o) {
    const n = v.name, h = Object.assign({}, de(n));
    if (h.estado === "bajando" || h.estado === "fin") return Promise.resolve();
    const avisar = () => { if (o.alCambiar) o.alCambiar(h.estado); };
    _h.delete(n); _h.set(n, h);     // el último usado queda al final
    for (const otro of [..._h.keys()].slice(0, -MAX_VOLCANES)) if (_h.get(otro).estado !== "bajando") _h.delete(otro);
    h.falla = null;
    if (typeof DecompressionStream === "undefined") {
      h.estado = "fallo"; h.falla = "este navegador no sabe abrir archivos comprimidos, hace falta una versión más nueva";
      avisar(); return Promise.resolve();
    }
    const anios = siguientes(n);
    h.estado = "bajando"; avisar();
    return Promise.all(anios.map(a => bajar(n, a))).then(rs => {
      const nuevos = rs.map((r, i) => r.datos && { anio: anios[i], satelites: r.datos.satelites || [],
        records: r.datos.records.filter(x => x && x.datetime_utc < CORTE) }).filter(Boolean);
      for (const a of nuevos) {
        for (const r of a.records) r._atras = true;
        o.preparar(a.records); a.pasadas = o.resumir(a.records);
      }
      h.anios = h.anios.concat(nuevos);
      if (nuevos.length) h.desde = Math.min(...nuevos.map(a => a.anio));
      h.estado = rs[rs.length - 1].noHay ? "fin" : "lista";   // el año más antiguo pedido no existe: no hay más atrás
    }).catch(e => { h.estado = "fallo"; h.falla = String(e && e.message || e); }).then(avisar);
  }

  // La ventana del gráfico que llega hasta el 1 de enero del año más antiguo cargado; null si no hay ninguno.
  function ventana(n, ahoraMs) {
    const d = de(n).desde;
    return d == null ? null : { dias: (ahoraMs - Date.UTC(d, 0, 1)) / DIA_MS, rotulo: "Desde " + d };
  }

  function textoEstado(n) {
    const h = de(n);
    if (h.estado === "fallo") return "No se pudo bajar " + lista(siguientes(n).slice().reverse()) + ": " + h.falla + ". Puedes reintentar.";
    // «Publicados»: el satélite pasó también antes; lo que falta es que esos años se procesen, y se van sumando.
    return h.estado === "fin" ? "Por ahora no hay datos publicados anteriores a " + (h.desde == null ? "febrero de 2025" : h.desde) + "." : null;
  }

  // El botón va junto a las ventanas del gráfico, y las notas, bajo la cabecera del panel. o = lo de pedir() y
  // { recordsHoy, enPeriodo: el período elegido llega a estos años }.
  function montar(sec, v, o) {
    const sel = sec && sec.querySelector && sec.querySelector(".vg-ventanas");
    if (!sel) return;
    const h = de(v.name), sig = siguientes(v.name);
    if (h.estado !== "fin") {
      const b = document.createElement("button");
      b.type = "button"; b.className = "chart-tab ha-boton"; b.disabled = h.estado === "bajando";
      b.textContent = b.disabled ? "Bajando " + sig[sig.length - 1] + "…" : "← Ver un año antes";
      b.title = "Agrega " + sig[sig.length - 1] + " al gráfico de este volcán";
      b.addEventListener("click", () => {
        pedir(v, o);
        if (de(v.name).estado === "bajando") { b.disabled = true; b.textContent = "Bajando " + sig[sig.length - 1] + "…"; }   // sin redibujar la página
      });
      sel.insertBefore(b, sel.children[0] || null);
    }
    const nota = (cls, txt) => {
      if (!txt) return;
      const n = document.createElement("div"); n.className = "ha-nota " + cls; n.textContent = txt; sec.insertBefore(n, sec.children[1] || null);
    };
    // Lo que habla de los años bajados se ve sólo donde se ven esos años (vista_volcan.css).
    const soloAtras = "ha-solo-atras" + (o.enPeriodo ? " ha-en-periodo" : "");
    nota(soloAtras, textoSatelites(h.anios, satelitesDeHoy(o.recordsHoy)));
    nota(h.estado === "fallo" ? "ha-falla" : h.anios.length ? soloAtras : "", textoEstado(v.name));
  }

  const api = { BASE, CORTE, COLOR_HUECO, unir, huecos, textoHuecos, claveHuecos, satelitesDeHoy, textoSatelites, pedir, ventana, siguientes, textoEstado, montar,
    records: n => de(n).anios.flatMap(a => a.records),
    pasadas: n => de(n).anios.flatMap(a => a.pasadas),
    estado: n => de(n).estado };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.HistoriaAtras = api;
})(typeof window !== "undefined" ? window : this);
