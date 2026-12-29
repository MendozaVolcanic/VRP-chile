// FICHA (Resolución CPLT N°372): dibujo e interacción de series.html. No detecta ni cambia ningún valor: qué se muestra y
// con qué estado lo decide series.js. POR QUÉ aparte: series.js son funciones puras que se prueban en node; aquí va sólo
// lo que necesita un navegador. Todos los paneles usan los mismos márgenes, así una fecha cae en la misma vertical.
(function () {
  "use strict";
  const S = window.SeriesVolcan, { DIA } = S;
  const RAIZ = window.location.pathname.includes("/frontend/") ? "/" : "";
  const SOMBRA = "https://raw.githubusercontent.com/MendozaVolcanic/VRP-chile/main/data/sombra_34/";   // la sombra no va en el sitio
  const DIAS_INICIO = 180, IZQ = 50, DER = 12, ALTO = 104, ALTO_BANDA = 9, ALTO_EJE = 18, ARRIBA = 6;
  const PRIMER_DIA = "2012-01-01";   // antes no hay ninguna serie; además, al teclear un año pasa por 0002, 0020 y 0202
  const $ = id => document.getElementById(id);
  const crear = (tag, clase, texto) => { const e = document.createElement(tag); if (clase) e.className = clase; if (texto != null) e.textContent = texto; return e; };
  const est = { v: null, periodo: { dias: DIAS_INICIO }, log: true, ocultos: new Set(), t0: 0, t1: 1, sel: null, fija: false,
                defs: [], datos: {}, fallas: {}, notas: {}, nodos: {}, turno: 0, areas: [], pedidos: {}, faltaIndice: null, leyendo: {}, crater: false, sinArmar: false };

  // ── Lectura de archivos: cada uno una vez, y sólo si un panel a la vista lo necesita ──────────────────────
  async function leer(url) {
    // Sin cabeceras en 60 s, o con la bajada a medias a los 3 minutos, es una falla: nunca «Leyendo…» para siempre.
    const c = new AbortController(), reloj = setTimeout(() => c.abort(), 60000), total = setTimeout(() => c.abort(), 180000);
    try {
      let r;
      try { r = await fetch(url, { cache: "no-cache", signal: c.signal }); }
      catch (e) { throw new Error(e.name === "AbortError" ? "sin respuesta en 60 s" : "falla de red"); }
      finally { clearTimeout(reloj); }
      if (!r.ok) throw new Error("HTTP " + r.status);
      try { return await r.json(); } catch (e) { throw new Error(e.name === "AbortError" ? "la bajada no terminó" : "archivo ilegible"); }
    } finally { clearTimeout(total); }
  }
  // Un archivo que afina la banda y todavía no llega se dice arriba (est.leyendo) hasta que llegue, falle o pase el plazo.
  function esperar(turno, clave, promesa, seg) {
    est.leyendo[clave] = true;
    let reloj;
    return Promise.race([promesa, new Promise(ok => { reloj = setTimeout(() => ok(null), seg * 1000); })]).then(x => {
      clearTimeout(reloj); if (turno === est.turno) delete est.leyendo[clave]; return x;
    });
  }
  const visibles = () => est.defs.filter(d => !est.ocultos.has(d.id));
  function guardar(turno, defs, f) {
    if (turno !== est.turno) return;   // llegó tarde: ya se está mirando otro volcán
    for (const d of defs) try { est.datos[d.id] = f(d); delete est.fallas[d.id]; } catch (e) { console.error(e); est.fallas[d.id] = "datos con forma inesperada"; }
    ajustar();
  }
  const fallo = (turno, defs, archivo) => e => { if (turno !== est.turno) return; for (const d of defs) est.fallas[d.id] = archivo + ": " + e.message; pintar(); };

  async function cargarVrp(turno, v) {
    const defs = est.defs.filter(d => d.datos === "vrp");
    const archivo = "data/serie/" + v.name + ".json";
    let doc;
    const pSombra = v.hasMirova ? null : leer(SOMBRA + v.name + ".json").catch(() => null);
    try { doc = await leer(RAIZ + archivo); } catch (e) { return fallo(turno, defs, archivo)(e); }
    if (turno !== est.turno) return;
    let recs = doc.records || [];
    const preparar = () => { if (!v.hasMirova) VrpPublicado.derivarClaseSombra(recs); else PasadaPartida.ocultar(recs); DiurnoTablero.marcar(recs, v.lat, v.lon); };
    preparar();
    const m = { radio: v.inner_radius_km, esDia: f => DiurnoTablero.esDiurna(f, v.lat, v.lon), vrp: r => VrpPublicado.eqVrpDisplay(r, v.inner_radius_km), familia: TarjetaGrafico.familia, crater: CraterNoMedido, nombre: EtiquetaSensor.nombre };
    let faltas = [];
    // Mientras no llegan las nubes ese panel no se toca: sigue «Leyendo…» o con su falla a la vista.
    const armar = rearmarVrp = () => guardar(turno, defs.filter(d => d.id !== "nubes" || est.nube), d => {
      if (d.id === "temp") return S.panelTemperatura(recs, m);
      if (d.id === "nubes") return S.panelNubes(NubesTablero.noches(est.nube.serie, recs.map(r => ({ t: S.msUtc(r.datetime_utc), dia: r._diurna }))));
      const p = S.panelVrp(recs, d.fam, m, faltas);
      p.dias = S.conNubes(p.dias, est.nube ? est.nube.en : () => null, NubesTablero.UMBRAL_CUBIERTO);
      return p;
    });
    armar();
    // Como la tarjeta del mosaico: la serie del despliegue más la sombra recién leída; en un choque gana la sombra. Llega
    // de otro servidor y puede tardar: mientras tanto se ve la del despliegue.
    if (pSombra) esperar(turno, "lo más reciente de este volcán", pSombra, 60).then(s => {
      if (turno !== est.turno) return;
      if (!s || !Array.isArray(s.records)) { est.notas.sombra = "No se pudo leer lo más reciente de este volcán: puede faltar la última pasada."; return pintar(); }
      recs = TarjetaGrafico.unir(recs, s.records); preparar(); armar();
    });
    esperar(turno, "las pasadas que no se midieron", CoberturaTablero.cargar(v.name, RAIZ), 60).then(c => {
      if (turno !== est.turno) return;
      if (c && c.estado === "ok") faltas = c.datos.no_medidas; else est.notas.cobertura = "No se pudo leer qué pasadas quedaron sin medir (" + (c ? c.motivo : "sin respuesta en 60 s") + "): algunas pueden aparecer como «sin pasada guardada».";
      armar();
    });
  }
  let rearmarVrp = () => {}, rearmarMirova = () => {};
  // Aparte de los records: también la usa la banda de MIROVA con nuestros paneles ocultos.
  function cargarNubes(turno, v) {
    esperar(turno, "las nubes", NubesTablero.cargarAnio({ name: v.name, lat: v.lat, lon: v.lon }), 60).then(serie => {
      if (turno !== est.turno) return;
      if (!serie) {
        est.notas.nube = "Sin datos de nubes: no se distingue una noche cubierta de una despejada.";
        est.fallas.nubes = "Open-Meteo no respondió"; return pintar();
      }
      est.nube = { serie, en: t => NubesTablero.nubeEn(serie, t) };
      rearmarVrp(); rearmarMirova(turno);
    });
  }
  function cargarMirova(turno, v) {
    const defs = est.defs.filter(d => d.datos === "mirova"), archivo = "data/mirova/" + v.name + ".json";
    return leer(RAIZ + archivo).then(doc => {
      rearmarMirova = t => guardar(t, defs, d => {
        const p = S.panelMirova(doc, d.origen, f => DiurnoTablero.esDiurna(f, v.lat, v.lon));
        p.dias = S.conNubes(p.dias, est.nube ? est.nube.en : () => null, NubesTablero.UMBRAL_CUBIERTO); return p;
      });
      rearmarMirova(turno);
    }).catch(fallo(turno, defs, archivo));
  }
  function cargarNhi(turno, d) {
    const archivo = "data/laboratorio_nhi/" + d.area + "/serie.json";
    return leer(RAIZ + archivo).then(s => guardar(turno, [d], () => S.panelNhi(s, NHIX.pasosSinPunto(s, Date.now())))).catch(fallo(turno, [d], archivo));
  }
  function cargarNoche(turno, d) {
    const archivo = "data/laboratorio_noche/villarrica/serie.json";
    return leer(RAIZ + archivo).then(s => guardar(turno, [d], () => S.panelNoche(s))).catch(fallo(turno, [d], archivo));
  }
  function pedir() {
    const t = est.turno, v = est.v, una = (clave, f) => { if (!est.pedidos[clave]) { est.pedidos[clave] = true; f(); } };
    for (const d of visibles()) {
      if (d.datos === "vrp" || d.id === "mtabla") una("nubes", () => cargarNubes(t, v));
      if (d.datos === "vrp") una("vrp", () => cargarVrp(t, v));
      else if (d.datos === "mirova") una("mirova", () => cargarMirova(t, v));
      else if (d.datos === "nhi") una(d.id, () => cargarNhi(t, d));
      else una(d.id, () => cargarNoche(t, d));
    }
  }

  // ── Período ───────────────────────────────────────────────────────────────────────────────────────────
  function primeraFecha() {
    const l = visibles().map(d => est.datos[d.id]).filter(p => p && p.desde !== null).map(p => p.desde);
    return l.length ? Math.min(...l) : Date.now() - 365 * DIA;
  }
  // Con «Todo», el comienzo depende de lo que ya llegó: se recalcula con cada archivo mientras no se haya hecho zoom.
  function ajustar() {
    if (est.periodo) {
      const fin = S.diaDe(Date.now()) + DIA;
      if (Periodo.esRango(est.periodo)) { est.t0 = S.msUtc(est.periodo.desde + "T00:00"); est.t1 = S.msUtc(est.periodo.hasta + "T00:00") + DIA; }
      else { est.t1 = fin; est.t0 = est.periodo.dias ? fin - est.periodo.dias * DIA : primeraFecha(); }
    }
    pintar();
  }
  function fijarPeriodo(p) { est.periodo = p; ajustar(); escribirUrl(); }
  function zoom(t0, t1) {
    const hoy = S.diaDe(Date.now()) + DIA, largo = Math.max(7 * DIA, Math.min(t1 - t0, 12 * 366 * DIA));
    t1 = Math.min(S.diaDe(t0) + Math.ceil(largo / DIA) * DIA, hoy); t0 = t1 - Math.ceil(largo / DIA) * DIA;
    fijarPeriodo({ desde: iso(t0), hasta: iso(t1 - DIA) });
  }
  const iso = t => new Date(t).toISOString().slice(0, 10);
  function acercar(k) { const c = est.sel !== null && est.sel >= est.t0 && est.sel <= est.t1 ? est.sel : (est.t0 + est.t1) / 2, l = (est.t1 - est.t0) * k; zoom(c - l / 2, c + l / 2); }
  function correr(s) { const l = est.t1 - est.t0; zoom(est.t0 + s * l / 2, est.t1 + s * l / 2); }

  function escribirUrl() {
    const q = new URLSearchParams(Periodo.aURL(est.periodo, location.search, DIAS_INICIO));
    q.set("volcano", est.v.name);
    if (est.ocultos.size) q.set("ocultos", [...est.ocultos].join(",")); else q.delete("ocultos");
    if (est.crater) q.set("vista", "crater"); else q.delete("vista");
    if (est.log) q.delete("escala"); else q.set("escala", "lineal");
    try { history.replaceState(null, "", location.pathname + "?" + q); } catch (e) { /* sin history la página funciona igual */ }
  }

  // ── Dibujo ────────────────────────────────────────────────────────────────────────────────────────────
  const estiloDe = s => S.SENSOR[s] || { S2: S.S2, L: S.LANDSAT, luz: S.LUZ }[s];
  const X = (t, w) => IZQ + (t - est.t0) / (est.t1 - est.t0) * (w - IZQ - DER);
  function marca(c, forma, x, y, r) {
    c.beginPath();
    if (forma === "rect") c.rect(x - r * .88, y - r * .88, r * 1.76, r * 1.76);
    else if (forma === "triangle") { c.moveTo(x, y - r * 1.15); c.lineTo(x + r * 1.1, y + r * .85); c.lineTo(x - r * 1.1, y + r * .85); c.closePath(); }
    else c.arc(x, y, r, 0, 2 * Math.PI);
  }
  function dibujar(def, nodo, valoresMw) {
    const p = est.datos[def.id], pts = p ? S.puntosEnVista(p, est.t0, est.t1) : [];
    // Un período sin puntos no necesita ejes: queda la banda, que dice si se miró. Así cinco áreas quietas caben en pantalla.
    const quieto = !!p && !pts.length && def.eje !== "pct", alto = quieto ? 22 : ALTO;
    const cv = nodo.lienzo, w = nodo.caja.clientWidth, banda = def.banda ? ALTO_BANDA + 5 : 0, h = alto + banda + ALTO_EJE, k = window.devicePixelRatio || 1;
    if (!w) return;
    cv.width = Math.round(w * k); cv.height = Math.round(h * k); cv.style.height = h + "px";
    const c = cv.getContext("2d"); c.scale(k, k); c.font = "11px 'Segoe UI', system-ui, sans-serif";
    const base = alto - 4, der = w - DER;
    c.strokeStyle = "#24395a"; c.fillStyle = "#93a6ba"; c.lineWidth = 1;
    for (const m of S.marcasX(est.t0, est.t1, der - IZQ)) {
      const x = Math.round(X(m.t, w)) + .5; c.beginPath(); c.moveTo(x, ARRIBA); c.lineTo(x, base); c.stroke();
      const a = c.measureText(m.texto).width / 2; c.textAlign = "center"; c.textBaseline = "alphabetic";
      c.fillText(m.texto, Math.min(Math.max(x, IZQ + a - 8), der - a + 8), h - 5);
    }
    if (!p) return;
    const e = S.ejeY(def, pts, valoresMw, est.log, TarjetaGrafico);
    const f = e.log ? Math.log10 : (v => v), y = v => base - (f(Math.max(v, e.min)) - f(e.min)) / (f(e.max) - f(e.min)) * (base - ARRIBA - 5);
    c.textAlign = "right"; c.textBaseline = "middle";
    let previo = Infinity;
    for (const v of quieto ? [] : e.marcas) {
      const py = Math.round(y(v)) + .5; c.beginPath(); c.moveTo(IZQ, py); c.lineTo(der, py); c.stroke();
      if (previo - py >= 13) { c.fillText(String(v).replace(".", ","), IZQ - 6, py); previo = py; }
    }
    // Antes de que empiece la serie: rayado y su fecha. Un vacío sin explicación se leería como calma.
    if (p.desde !== null && p.desde > est.t0) {
      const x1 = Math.min(X(p.desde, w), der);
      c.save(); c.beginPath(); c.rect(IZQ, ARRIBA, x1 - IZQ, h - ALTO_EJE - ARRIBA); c.clip(); c.strokeStyle = "rgba(120,140,165,.22)";
      for (let x = IZQ - h; x < x1; x += 9) { c.beginPath(); c.moveTo(x, h); c.lineTo(x + h, 0); c.stroke(); }
      c.restore();
      const txt = (def.inicio || "la serie empieza el") + " " + S.fecha(p.desde), a = c.measureText(txt).width;
      if (a + 14 < x1 - IZQ) { c.fillStyle = "#16213e"; c.fillRect((IZQ + x1 - a) / 2 - 5, alto / 2 - 10, a + 10, 20); c.fillStyle = "#b8c7d8"; c.textAlign = "center"; c.fillText(txt, (IZQ + x1) / 2, alto / 2); }
    }
    if (quieto) {
      const x0 = p.desde === null ? IZQ : Math.max(IZQ, X(p.desde, w)), txt = S.textoQuieto(def, p, est.t0, est.t1);
      if (der - x0 > c.measureText(txt).width + 10) { c.fillStyle = "#b8c7d8"; c.textAlign = "left"; c.fillText(txt, x0 + 5, alto / 2); }
    }
    const ancho = (der - IZQ) * DIA / (est.t1 - est.t0), r = pts.length > 350 ? 2.2 : pts.length > 120 ? 3 : 4;
    c.save(); c.beginPath(); c.rect(IZQ - 5, 0, der - IZQ + 10, h); c.clip();
    if (def.eje === "pct") for (const q of pts) {
      c.fillStyle = NubesTablero.COLOR[q.clase]; const x = X(S.diaDe(q.t), w), an = Math.max(1, ancho - (ancho > 4 ? 1 : 0)); c.fillRect(x, y(q.v), an, Math.max(1, base - y(q.v)));
    } else for (const q of pts) {
      const s = estiloDe(q.s), x = X(q.t, w), py = y(q.v);
      const piso = def.eje === "temp" ? (q.v0 == null ? null : y(q.v0)) : e.log ? null : base;   // en log no hay cero: sin palito
      if (piso !== null) { c.globalAlpha = .45; c.strokeStyle = s.color; c.beginPath(); c.moveTo(x, piso); c.lineTo(x, py); c.stroke(); c.globalAlpha = 1; }
      marca(c, s.forma, x, py, r); c.fillStyle = q.sinDist ? "#16213e" : s.color; c.fill(); c.strokeStyle = q.aviso ? CraterNoMedido.COLOR : q.sinDist ? s.color : "#16213e"; c.lineWidth = r > 2.5 ? 1.2 : .6; c.stroke(); c.lineWidth = 1;
    }
    if (def.banda) {
      const y0 = alto + 2, por = new Map();
      for (const x of p.dias) {
        const a = X(x.d, w), b = X(x.d + DIA, w); if (b <= IZQ || a >= der) continue;
        const px = ancho < 2 ? Math.round(a) : a, o = por.get(px);
        if (!o || S.PRIORIDAD.indexOf(x.e) < S.PRIORIDAD.indexOf(o)) por.set(px, x.e);
      }
      for (const [px, es] of por) dibujarEstado(c, es, px, y0, ancho < 2 ? 1 : ancho - (ancho > 4 ? 1 : .3), def);
    }
    c.restore();
  }
  function dibujarEstado(c, es, x, y0, an, def) {
    const col = es === "calor" ? (def ? estiloDe(def.sensores[0]).color : "#e91e63") : S.ESTADOS[es].color;
    c.fillStyle = c.strokeStyle = col;
    if (es === "sin_pasada") c.fillRect(x, y0 + ALTO_BANDA - 1.5, an, 1.5);
    else if (es === "nada" || es === "sin_nube" || es === "parcial") c.fillRect(x, y0 + ALTO_BANDA / 2, an, ALTO_BANDA / 2);
    else if (es === "lejos") c.fillRect(x, y0, an, ALTO_BANDA / 2);
    else if (es === "fallo" && an >= 5) { c.lineWidth = 1.4; c.strokeRect(x + .7, y0 + .7, an - 1.4, ALTO_BANDA - 1.4); c.beginPath(); c.moveTo(x + 1, y0 + ALTO_BANDA - 1); c.lineTo(x + an - 1, y0 + 1); c.stroke(); c.lineWidth = 1; }
    else if (es === "fallo") { c.fillRect(x, y0, an, 3); c.fillRect(x, y0 + ALTO_BANDA - 3, an, 3); }   // angosta: hueca al medio, para no parecer calor
    else c.fillRect(x, y0, an, ALTO_BANDA);
  }

  let pendiente = false;
  function pintar() { if (!pendiente) { pendiente = true; (document.hidden ? f => setTimeout(f, 0) : requestAnimationFrame)(() => { pendiente = false; pintarYa(); }); } }
  function pintarYa() {
    if (!est.v) return;
    const mw = visibles().filter(d => d.eje === "mw" && est.datos[d.id]).flatMap(d => S.puntosEnVista(est.datos[d.id], est.t0, est.t1).map(p => p.v));
    for (const d of visibles()) {
      const n = est.nodos[d.id]; if (!n) continue;
      const p = est.datos[d.id], f = est.fallas[d.id];
      n.aviso.textContent = f ? "No se pudo leer. " + f + ". No es calma: no se sabe." : p ? "" : "Leyendo…";
      n.aviso.className = "aviso-panel" + (f ? " falla" : "");
      dibujar(d, n, mw);
      n.meta.textContent = d.fuente + (p && p.ultima !== null ? " · " + (d.ultimo || "último dato") + " " + S.fecha(p.ultima) + (d.eje === "pct" ? "" : ", " + new Date(p.ultima).toISOString().slice(11, 16) + " UTC") : "");
      const nv = p ? S.puntosEnVista(p, est.t0, est.t1).length : 0;
      n.lienzo.setAttribute("aria-label", d.titulo + ", " + d.unidad + ": " + nv + " puntos entre " + S.fecha(est.t0) + " y " + S.fecha(est.t1 - DIA) + ". Los valores están en la tabla del final.");
    }
    pintarCursor(); pintarBarra(); if ($("tabla").open) pintarTabla();
  }
  function pintarCursor() {
    const d = est.sel;
    $("fecha").textContent = d === null ? "Pasa el puntero o toca un gráfico para leer una fecha" : S.fecha(d) + (est.fija ? " (fija)" : "");
    $("soltar").hidden = d === null || !est.fija;
    for (const f of visibles()) {
      const n = est.nodos[f.id], p = est.datos[f.id]; if (!n) continue;
      const w = n.caja.clientWidth, x = d === null ? -1 : X(d + DIA / 2, w), dentro = d !== null && x >= IZQ && x <= w - DER;
      n.cursor.style.display = dentro ? "" : "none"; n.cursor.style.left = x + "px";
      if (d === null || !p) { n.valor.textContent = ""; n.detalle.textContent = ""; continue; }
      const l = S.lectura(f, p, d);
      n.valor.textContent = l.valor; n.detalle.textContent = l.detalle; n.valor.className = "valor" + (l.e === "calor" || l.e === "pct" ? " hay" : l.e === "fallo" ? " falta" : "");
    }
  }
  function pintarBarra() {
    const p = est.periodo, rango = Periodo.esRango(p);
    for (const b of document.querySelectorAll("[data-dias]")) b.setAttribute("aria-pressed", String(!rango && +b.dataset.dias === p.dias));
    // El campo que se está escribiendo no se toca: cambiarlo a media fecha la destruye.
    for (const [id, t] of [["desde", est.t0], ["hasta", est.t1 - DIA]]) if (document.activeElement !== $(id)) $(id).value = iso(t);
    $("escala").textContent = est.log ? "VRP: escala logarítmica" : "VRP: escala lineal";
    // La leyenda muestra sólo los estados que hay a la vista.
    const hay = new Set(visibles().filter(d => d.banda && est.datos[d.id]).flatMap(d => est.datos[d.id].dias.filter(x => x.d >= est.t0 - DIA && x.d < est.t1).map(x => x.e)));
    for (const c of document.querySelectorAll("[data-estado]")) c.parentNode.hidden = !hay.has(c.dataset.estado);
    $("clave-aviso").hidden = !visibles().some(d => est.datos[d.id] && S.puntosEnVista(est.datos[d.id], est.t0, est.t1).some(p => p.aviso));
    const total = est.defs.length, n = visibles().length;
    $("cuantos").textContent = "Paneles (" + n + " de " + total + ")";
    const faltan = Object.keys(est.leyendo);
    $("notas").textContent = Object.values(est.notas).concat(faltan.length ? ["Leyendo " + faltan.join(", ") + ": la banda todavía puede cambiar."] : []).join(" ");
  }

  // ── Armado de la página para un volcán ────────────────────────────────────────────────────────────────
  function leyendaSensores(def) {
    const l = crear("span", "claves"); if (def.sensores.length < 2) return l;
    for (const s of def.sensores) {
      const i = document.createElement("canvas"), e = estiloDe(s), k = 2; i.width = i.height = 12 * k; i.className = "clave";
      const c = i.getContext("2d"); c.scale(k, k); c.fillStyle = e.color; marca(c, e.forma, 6, 6, 4); c.fill();
      const g = crear("span"); g.append(i, e.nombre); l.append(g);
    }
    return l;
  }
  function armarPanel(def) {
    const sec = crear("section", "panel" + (def.lab ? " lab" : "")), cab = crear("div", "cab"), izq = crear("div", "izq"), h = crear("h2", null, def.titulo);
    const n = { valor: crear("span", "valor"), detalle: crear("span", "detalle"), meta: crear("span", "meta"), aviso: crear("div", "aviso-panel"), caja: crear("div", "caja"), lienzo: document.createElement("canvas"), cursor: crear("div", "cursor"), rango: crear("div", "rango") };
    h.append(crear("small", null, " " + def.unidad));
    if (def.lab) { const b = crear("span", "etiqueta", "Laboratorio, no operacional"); b.title = "Serie en prueba: no es el VRP publicado ni una alerta."; h.append(b); }
    izq.append(h, n.meta, leyendaSensores(def));
    if (def.enlace) { const a = crear("a", "ver", "ver imágenes"); a.href = def.enlace; izq.append(a); }
    const lec = crear("div", "lectura"); lec.append(n.valor, n.detalle);
    cab.append(izq, lec); n.lienzo.setAttribute("role", "img"); n.cursor.style.display = n.rango.style.display = "none";
    n.caja.append(n.lienzo, n.rango, n.cursor); sec.append(cab, n.aviso, n.caja);
    if (def.nota) sec.append(crear("p", "nota", def.nota));
    conectar(n.caja); n.sec = sec; est.nodos[def.id] = n; return sec;
  }
  function armarPaneles() {
    est.nodos = {}; $("paneles").replaceChildren(...visibles().map(armarPanel));
    pedir(); ajustar();
  }
  function armarLista() {
    $("lista-paneles").replaceChildren(...est.defs.map(d => {
      const l = crear("label"), i = document.createElement("input"); i.type = "checkbox"; i.checked = !est.ocultos.has(d.id);
      i.addEventListener("change", () => { if (i.checked) est.ocultos.delete(d.id); else est.ocultos.add(d.id); armarPaneles(); escribirUrl(); });
      l.append(i, d.titulo + (d.lab ? " (laboratorio)" : "")); return l;
    }));
  }
  function abrirVolcan(nombre) {
    const pedido = VOLCANOES.find(x => x.name === nombre), v = pedido || VOLCANOES.find(x => x.name === "Lascar");
    est.turno++; est.v = v; est.nube = null; est.datos = {}; est.fallas = {}; est.notas = {}; est.pedidos = {}; est.leyendo = {}; rearmarVrp = rearmarMirova = () => {};
    if (nombre && !pedido) est.notas.volcan = "El volcán pedido en la dirección (" + nombre + ") no está en la lista: se muestra Láscar.";
    if (est.faltaIndice) est.notas.nhi = "No se pudo leer la lista de áreas NHI (" + est.faltaIndice + "): si este volcán tiene NHI, aquí no aparece.";
    const c = S.catalogo(v, est.areas); est.defs = c.paneles.map(d => Object.assign(d, { banda: !["temp", "mocr", "nubes"].includes(d.id) }));
    const faltan = est.faltaIndice ? c.faltan.filter(x => !x.startsWith("NHI")) : c.faltan;
    $("volcan").value = v.name; document.title = "VRP Chile: todas las series de " + v.display; $("nombre").textContent = v.display;
    $("principal").href = "index.html?volcano=" + encodeURIComponent(v.name);
    $("faltan").replaceChildren(...faltan.map(t => crear("li", null, t)));
    armarLista(); est.sinArmar = true; pintarVista(); escribirUrl();
  }

  // ── Pestaña «Cráter por fecha» ────────────────────────────────────────────────────────────────────────
  // S239 POR QUÉ: la serie dice cuánto; el recorte muestra la forma y el tamaño del foco, y juntos dejan ver si un aumento es
  // un lago de lava que crece o un respiradero nuevo. Es el mismo visor del Laboratorio, incrustado: una sola fuente de los
  // conteos. Cada pestaña carga lo suyo al abrirse, y los gráficos se arman sólo a la vista (oculto, un lienzo mide 0).
  function pintarVista() {
    const c = est.crater, area = est.areas.find(a => a.volcan === est.v.name), marco = $("crater-visor"), falta = $("crater-falta");
    $("contenido").className = c ? "en-crater" : ""; $("crater").hidden = !c;
    $("tab-series").setAttribute("aria-pressed", String(!c)); $("tab-crater").setAttribute("aria-pressed", String(c));
    if (!c) { if (est.sinArmar) { est.sinArmar = false; armarPaneles(); } else pintar(); return; }
    marco.hidden = !area; falta.hidden = !!area;
    if (area) {
      const url = "experimental/nhi.html?incrustado=1&area=" + encodeURIComponent(area.id);
      // POR QUÉ replace y no src: cambiar src agrega un paso al historial, y con «Atrás» el marco volvía al volcán anterior bajo
      // el título del nuevo.
      if (marco.dataset.area !== area.id) { marco.dataset.area = area.id; if (marco.contentWindow) marco.contentWindow.location.replace(url); else marco.src = url; }
      $("crater-completa").href = "experimental/nhi.html?area=" + encodeURIComponent(area.id);
      return;
    }
    $("crater-completa").href = "experimental/nhi.html";
    if (est.faltaIndice) { falta.textContent = "No se pudo leer la lista de cráteres con recortes (" + est.faltaIndice + "). Recarga para volver a intentar."; return; }
    const con = VOLCANOES.filter(v => est.areas.some(a => a.volcan === v.name));
    falta.replaceChildren(est.v.display + " todavía no tiene recortes del cráter. Los tienen: ", ...con.flatMap((v, i) => {
      const a = crear("a", null, v.display); a.href = "series.html?vista=crater&volcano=" + encodeURIComponent(v.name); return i ? [", ", a] : [a]; }), ".");
  }
  function verCrater(si) { est.crater = si; pintarVista(); escribirUrl(); }

  // ── Cursor, zoom y teclado ────────────────────────────────────────────────────────────────────────────
  const diaEn = (caja, ev) => { const b = caja.getBoundingClientRect(), x = Math.min(Math.max(ev.clientX - b.left, IZQ), b.width - DER); return Math.min(S.diaDe(est.t0 + (x - IZQ) / (b.width - IZQ - DER) * (est.t1 - est.t0)), est.t1 - DIA); };
  function elegir(d, fija) { est.sel = d; est.fija = fija; pintarCursor(); }
  function mover(n) { const d = est.sel === null ? est.t1 - DIA : est.sel + n * DIA; elegir(Math.min(Math.max(d, S.diaDe(est.t0)), est.t1 - DIA), true); }
  function conectar(caja) {
    let desde = null, x0 = 0;
    const rangos = f => { for (const n of Object.values(est.nodos)) f(n.rango.style); };
    caja.addEventListener("pointerdown", e => {
      if (e.button) return;
      if (e.pointerType === "touch") return elegir(diaEn(caja, e), true);
      desde = diaEn(caja, e); x0 = e.clientX; caja.setPointerCapture(e.pointerId);
    });
    caja.addEventListener("pointermove", e => {
      const d = diaEn(caja, e);
      if (e.pointerType === "touch") return elegir(d, true);
      if (desde === null) { if (!est.fija) elegir(d, false); return; }
      if (Math.abs(e.clientX - x0) < 5) return;
      const w = caja.clientWidth, a = X(Math.min(desde, d), w), b = X(Math.max(desde, d) + DIA, w);
      rangos(s => { s.display = ""; s.left = a + "px"; s.width = b - a + "px"; });
    });
    caja.addEventListener("pointerup", e => {
      if (desde === null) return;
      const d = diaEn(caja, e), arrastre = Math.abs(e.clientX - x0) >= 5, a = Math.min(desde, d), b = Math.max(desde, d) + DIA;
      desde = null; rangos(s => { s.display = "none"; });
      if (arrastre) zoom(a, b); else elegir(d, !(est.fija && est.sel === d));
    });
    caja.addEventListener("pointercancel", () => { desde = null; rangos(s => { s.display = "none"; }); });
    caja.addEventListener("pointerleave", () => { if (!est.fija && desde === null) elegir(null, false); });
  }

  // ── Tabla y descarga ──────────────────────────────────────────────────────────────────────────────────
  const filas = () => S.filasTabla(visibles(), est.datos, est.t0, est.t1 - 1, est.fallas);
  const titulos = () => ["fecha UTC"].concat(visibles().map(d => d.titulo + " (" + d.unidad + ")" + (d.lab ? " [laboratorio, no operacional]" : "")));
  function pintarTabla() {
    const f = filas(), t = document.createElement("table"), fila = (l, tag) => { const r = document.createElement("tr"); for (const x of l) r.append(crear(tag, null, x)); return r; };
    const cab = document.createElement("thead"), cuerpo = document.createElement("tbody"); cab.append(fila(titulos(), "th")); for (const x of f.slice(0, 120)) cuerpo.append(fila(x, "td"));
    t.append(cab, cuerpo); $("tabla-caja").replaceChildren(t);
    $("tabla-nota").textContent = f.length > 120 ? "Se muestran las 120 fechas más nuevas de " + f.length + ". El CSV las trae todas." : f.length + " fechas.";
  }
  function bajarCsv() {
    const txt = "\ufeff" + [titulos()].concat(filas()).map(l => l.map(x => '"' + String(x).replace(/"/g, '""') + '"').join(";")).join("\r\n");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([txt], { type: "text/csv;charset=utf-8" }));
    a.download = "series_" + est.v.name + "_" + iso(est.t0) + "_" + iso(est.t1 - DIA) + ".csv"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  async function iniciar() {
    const q = new URLSearchParams(location.search), sel = $("volcan");
    for (const [rotulo, l] of [["Con referencia de MIROVA", VOLCANOES.filter(v => v.hasMirova)], ["Preliminares", VOLCANOES.filter(v => !v.hasMirova)]]) {
      const g = document.createElement("optgroup"); g.label = rotulo; for (const v of l) { const o = crear("option", null, v.display); o.value = v.name; g.append(o); } sel.append(g);
    }
    est.periodo = Periodo.desdeURL(location.search, DIAS_INICIO);
    if (Periodo.esRango(est.periodo) && est.periodo.desde < PRIMER_DIA) est.periodo = { dias: DIAS_INICIO }; est.log = q.get("escala") !== "lineal"; est.crater = q.get("vista") === "crater";
    est.ocultos = new Set((q.get("ocultos") || "").split(",").filter(Boolean));
    for (const c of document.querySelectorAll("[data-estado]")) { const k = 2; c.width = 16 * k; c.height = ALTO_BANDA * k; const x = c.getContext("2d"); x.scale(k, k); dibujarEstado(x, c.dataset.estado, 0, 0, 16, null); }
    sel.addEventListener("change", () => abrirVolcan(sel.value));
    $("tab-series").addEventListener("click", () => verCrater(false)); $("tab-crater").addEventListener("click", () => verCrater(true));
    $("crater-completa").addEventListener("click", () => {   // con varias áreas, la que se está mirando en el marco
      const w = $("crater-visor").contentWindow, a = !$("crater-visor").hidden && w && new URLSearchParams(w.location.search).get("area");
      if (a) $("crater-completa").href = "experimental/nhi.html?area=" + encodeURIComponent(a);
    });
    for (const b of document.querySelectorAll("[data-dias]")) b.addEventListener("click", () => fijarPeriodo({ dias: +b.dataset.dias }));
    const rango = () => { const a = Periodo.fechaValida($("desde").value), b = Periodo.fechaValida($("hasta").value); if (a && b && a >= PRIMER_DIA && a <= b) fijarPeriodo({ desde: a, hasta: b }); };
    $("desde").addEventListener("change", rango); $("hasta").addEventListener("change", rango);
    for (const id of ["desde", "hasta"]) $(id).addEventListener("blur", () => setTimeout(pintarBarra, 0));   // al salir, el campo vuelve a lo que se ve
    $("mas").addEventListener("click", () => acercar(.5)); $("menos").addEventListener("click", () => acercar(2));
    $("antes").addEventListener("click", () => correr(-1)); $("despues").addEventListener("click", () => correr(1));
    $("dia-antes").addEventListener("click", () => mover(-1)); $("dia-despues").addEventListener("click", () => mover(1));
    $("soltar").addEventListener("click", () => elegir(null, false));
    $("escala").addEventListener("click", () => { est.log = !est.log; pintar(); escribirUrl(); });
    $("tabla").addEventListener("toggle", () => { if ($("tabla").open) pintarTabla(); }); $("csv").addEventListener("click", bajarCsv);
    document.addEventListener("keydown", e => {
      if (est.crater || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName) || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "ArrowLeft") mover(-1); else if (e.key === "ArrowRight") mover(1); else if (e.key === "Escape") elegir(null, false); else return;
      e.preventDefault();
    });
    window.addEventListener("resize", pintar); document.addEventListener("visibilitychange", pintar);
    try { est.areas = (await leer(RAIZ + "data/laboratorio_nhi/indice.json")).areas || []; } catch (e) { est.faltaIndice = e.message; }
    abrirVolcan(q.get("volcano"));
  }
  window.SeriesVista = true;   // series.html comprueba que el módulo llegó
  iniciar();
})();
