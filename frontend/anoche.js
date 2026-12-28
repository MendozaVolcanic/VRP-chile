// anoche.js (S237, aprobado por Nicolás el 2026-12-24). Línea «Anoche» arriba de index.html y mosaico.html: qué volcanes
// tuvieron calor la última noche, cuáles tapó la nube, cuáles no se pudieron mirar y cuáles se miraron sin ver nada.
//
// POR QUÉ. Quien llega al turno pregunta qué pasó anoche, y la tarjeta responde otra cosa: su última noche con calor en 48 h. El
// 2026-12-24 Nevados de Chillán mostraba 10,21 MW del 23 y las pasadas de esa noche, todas bajo 100 % de nube, no vieron
// nada (auditoría del tablero S235, T3). Una noche sin calor tiene tres causas que no significan lo mismo: el satélite
// miró y no había, la nube tapó el cráter, o no hubo pasada que lo midiera. Sumarlas haría leer calma donde nadie miró.
//
// CÓMO DECIDE. No tiene criterio propio: aplica las funciones de la tarjeta de cada página (última detección y
// rotuloVolcan, que incluye la nube de nubes.js) a las pasadas de esa noche. Esa noche cabe siempre en las 48 h de la
// tarjeta (empezó hace 17 a 41 h), así que si la tarjeta dice «Nublado», «cráter no medido» o «sin datos», aquí nunca
// sale «sin anomalía». Al revés sí puede pasar: la tarjeta mira dos noches y ésta una. Un rótulo que este módulo no
// conoce cuenta como «no se pudo mirar», no como calma.
//
// QUÉ NOCHE. Una noche chilena cae en la fecha UTC de su mañana (periodo.js). Aquí va de las 18 UTC a las 18 UTC, para
// que la pasada de las 21 a 23 UTC del invierno quede con su noche. Se nombra la noche en curso recién desde las 11 UTC:
// las últimas pasadas son cerca de las 08 UTC y LANCE demora unas 3 h; antes de eso la línea sigue con la noche anterior,
// que lleva su fecha escrita.
//
// Sólo display: no cambia ninguna detección, valor, nivel ni color. Prueba: tests/test_linea_anoche_s237.py
(function (raiz) {
  "use strict";

  const H = 3600000, DIA = 24 * H;
  const HORA_CAMBIO = 11;     // UTC: desde esta hora «anoche» es la noche que termina hoy
  const HORA_BORDE = 18;      // UTC: media tarde en Chile, sin pasadas nocturnas todo el año
  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];

  const plural = (n, s, p) => n + " " + (n === 1 ? s : p);
  function ms(f) { return Date.parse(String(f || "").slice(0, 16).replace(" ", "T") + "Z"); }
  function noche(ahoraMs) {
    const d = Math.floor((ahoraMs - HORA_CAMBIO * H) / DIA) * DIA;
    return { fecha: new Date(d).toISOString().slice(0, 10), desde: d - DIA + HORA_BORDE * H, hasta: d + HORA_BORDE * H, fin: d + HORA_CAMBIO * H };
  }
  function rotuloNoche(n) {   // «23 al 24 dic»; con cambio de mes, «31 dic al 1 ene»
    const b = new Date(n.fecha + "T00:00:00Z"), a = new Date(b.getTime() - DIA);
    const mes = x => " " + MESES[x.getUTCMonth()];
    return a.getUTCDate() + (a.getUTCMonth() === b.getUTCMonth() ? "" : mes(a)) + " al " + b.getUTCDate() + mes(b);
  }

  // o: { volcanes, datosDe(v) -> {records, falla, updated} o null si aún no se lee, detDe(v, records) -> {vrp} o null,
  //      rotuloDe(vrp, records, v) -> el rótulo de la tarjeta, cumbreDe(v, records) -> true si la tarjeta avisaría calor en
  //      la cumbre en una pasada lejana, noMidio(record) -> true si no midió el cráter entero, sinNube(v, records) -> true si falta el dato del modelo, ahoraMs }
  function resumir(o) {
    const n = noche(o.ahoraMs);
    const r = { noche: n, total: 0, cargando: 0, detecciones: [], cumbre: [], cubiertos: [], noMirados: [], porProcesar: [], sinAnomalia: [] };
    for (const v of o.volcanes) {
      const d = o.datosDe(v);
      if (!d) { r.cargando++; continue; }
      r.total++;
      const recs = (d.records || []).filter(x => { const t = ms(x.datetime_utc); return x._diurna !== true && t >= n.desde && t < n.hasta; });
      const det = o.detDe(v, recs);
      if (det && det.vrp > 0) { r.detecciones.push({ v, vrp: det.vrp, viejo: !!(d.falla && d.falla.propio) }); continue; }   // viejo, S245 (B-14): de la lectura anterior, porque la nueva falló
      // La potencia de esa pasada quedó en otro lugar, pero hubo píxeles alertados en la cumbre: no es una noche en calma,
      // tampoco si el modelo da nube.
      if (o.cumbreDe && o.cumbreDe(v, recs)) { r.cumbre.push({ v }); continue; }
      // Con el archivo sin leer (aunque se conserve la lectura anterior) no se sabe qué pasó esa noche.
      if (d.falla && d.falla.propio) { r.noMirados.push({ v, motivo: "no se pudo leer su archivo" }); continue; }
      const rotulo = o.rotuloDe(0, recs, v);
      if (/^Sin anomalía/.test(rotulo)) {   // S245: también «Sin anomalía, nube sin dato»
        const k = o.noMidio ? recs.filter(o.noMidio).length : 0;   // otra pasada sí lo midió; ésta pudo perder un foco chico
        r.sinAnomalia.push({ v, sinNube: !!(o.sinNube && o.sinNube(v, recs)), hueco: k, nota: k ? "cráter no medido en " + plural(k, "pasada", "pasadas") : "" });
      }
      else if (/^Nublado/.test(rotulo)) r.cubiertos.push({ v });
      // Sin ninguna pasada y con el archivo escrito antes de que terminara la noche: todavía no le toca (los preliminares
      // se procesan una vez al día, cerca de las 13 UTC). No es lo mismo que haber buscado y no encontrar pasada.
      else if (!recs.length && !(Date.parse(d.updated || "") >= n.fin)) r.porProcesar.push({ v });
      else r.noMirados.push({ v, motivo: rotulo === "Sin datos" ? "sin pasada medida" : rotulo.toLowerCase() });
    }
    r.detecciones.sort((a, b) => b.vrp - a.vrp);
    return r;
  }

  const TITULO = "Última noche terminada, de las 18 a las 18 UTC, sólo pasadas nocturnas; cambia a la noche siguiente a las 11 UTC. " +
    "Mismo criterio que las tarjetas, pero ellas miran 48 h: una tarjeta puede mostrar calor de la noche anterior o de una pasada más nueva. " +
    "«Calor en la cumbre» es una pasada lejana: su potencia quedó ubicada fuera del cráter, pero tuvo píxeles alertados en la cumbre. " +
    "«Cubierto» es la nubosidad de un modelo meteorológico (80 % o más en todas las pasadas de la noche), no una observación del cráter. " +
    "El valor es la mayor detección de la noche. Sin detección no quiere decir que el volcán esté tranquilo. Puede cambiar mientras llegan pasadas atrasadas.";

  function nombres(r, mw) { return r.detecciones.map(x => x.v.display + " " + mw(x.vrp) + (x.v.fuente === "sombra_34" ? " (preliminar)" : "") + (x.viejo ? " (sin actualizar)" : "")).join(", "); }

  // cob: Map nombre -> texto del aviso de cobertura de esa noche (vacío o ausente: nada que decir)
  // filtro: lo que la persona apagó o encendió y cambia la cuenta (sensores, lejanas), o ""
  // aparte (S239, index): los volcanes con detección no se nombran en la frase, porque están en las casillas de abajo
  function frase(r, cob, mw, filtro, aparte) {
    const p = [];
    if (r.cumbre.length) p.push(r.cumbre.length + " con calor en la cumbre, sin potencia publicada");
    if (r.cubiertos.length) p.push(plural(r.cubiertos.length, "cubierto", "cubiertos") + " (nube según modelo)");
    if (r.noMirados.length) p.push(plural(r.noMirados.length, "no se pudo mirar", "no se pudieron mirar"));
    if (r.porProcesar.length) p.push(r.porProcesar.length + " aún sin procesar");
    if (r.sinAnomalia.length) {
      const nube = r.sinAnomalia.filter(x => x.sinNube).length, falta = r.sinAnomalia.filter(x => /sin medir/.test(cob.get(x.v.name) || "")).length;
      const hueco = r.sinAnomalia.filter(x => x.hueco).length;
      const notas = [hueco ? hueco + " con una pasada que no midió el cráter" : "", falta ? falta + " con pasadas sin medir" : "", nube ? nube + " sin dato de nube" : ""].filter(Boolean).join(", ");
      p.push(r.sinAnomalia.length + " sin anomalía" + (notas ? " (" + notas + ")" : ""));
    }
    if (r.cargando) p.push("cargando " + r.cargando + " más");
    const medidos = r.total - r.noMirados.length - r.porProcesar.length;   // con 0, «0 con detección» se leería como calma
    const viejos = r.detecciones.filter(x => x.viejo).length;   // con los nombres en la frase, va junto a cada uno
    return "Anoche (" + rotuloNoche(r.noche) + "): " + (!medidos ? "ningún volcán con pasadas medidas todavía" : r.detecciones.length + " de " + plural(r.total, "volcán", "volcanes") + " con detección" + (aparte && viejos ? " (" + viejos + " sin actualizar)" : "") +
      (r.detecciones.length && !aparte ? ": " + nombres(r, mw) : "")) +
      (p.length ? ". El resto: " + p.join(", ") : "") + "." + (filtro ? " " + filtro : "");
  }
  function listas(r, cob, mw) {   // mw sólo si los nombres van aparte: entonces abren la lista
      // los que no se pudieron mirar, una lista por motivo
    const motivos = [...new Set(r.noMirados.map(x => x.motivo))].map(m => ["No se pudieron mirar, " + m, r.noMirados.filter(x => x.motivo === m)]);
    const con = x => { const c = [x.nota, cob.get(x.v.name)].filter(Boolean).join("; "); return x.v.display + (c ? " (" + c + ")" : ""); };
    return (mw && r.detecciones.length ? ["Con detección: " + nombres(r, mw)] : []).concat([["Calor en la cumbre, sin potencia publicada", r.cumbre], ["Cubiertos, nube según modelo", r.cubiertos], ...motivos, ["Aún sin procesar", r.porProcesar], ["Sin anomalía", r.sinAnomalia]]
      .filter(g => g[1].length).map(g => g[0] + ": " + g[1].map(con).join(", ")));
  }

  function dibujar(host, r, cob, o) {
    const doc = host.ownerDocument || document;
    const hacer = (tag, cls, txt) => { const e = doc.createElement(tag); if (cls) e.className = cls; if (txt) e.textContent = txt; return e; };
    const f = hacer("div", "anoche-frase", frase(r, cob, o.mw, o.filtro, o.nombresAparte)), d = hacer("details", "anoche-detalle"), ls = listas(r, cob, o.nombresAparte ? o.mw : null);
    // S239: el criterio va sólo en el plegado, no también en el globo de la frase
    d.open = host._anocheAbierto === true;   // se redibuja con cada dato nuevo: no cerrarle la lista a quien la está leyendo
    d.addEventListener("toggle", () => { host._anocheAbierto = d.open; });
    d.appendChild(hacer("summary", "", "Ver cuáles"));
    for (const t of ls) d.appendChild(hacer("div", "anoche-lista", t));
    d.appendChild(hacer("div", "anoche-nota", TITULO));
    host.replaceChildren(f, d);
    host.hidden = !r.total;
  }

  // Pinta la línea y, cuando llega data/cobertura (la misma lectura de las tarjetas), agrega las pasadas de esa noche que
  // no se pudieron medir: la tarjeta también las avisa junto a su «Sin anomalía».
  async function pintar(host, o) {
    if (!host) return;
    const turno = host._anocheTurno = (host._anocheTurno || 0) + 1;
    const r = resumir(o), cob = new Map(), C = o.cobertura;
    dibujar(host, r, cob, o);
    if (!C) return;
    const otros = r.cubiertos.concat(r.noMirados, r.porProcesar, r.sinAnomalia).map(x => x.v);
    await Promise.all(otros.map(async v => {
      const c = await C.cargar(v.name);
      if (c.estado !== "ok") { cob.set(v.name, C.TXT_NO_DISPONIBLE); return; }
      // Una búsqueda caída trae sólo el día UTC: cuenta la del día de la noche, no la de la víspera.
      const k = C.conteo(C.pendientes(c.datos, { desdeMs: r.noche.desde, hastaMs: r.noche.fin }).filter(x => x.motivo === "pasadas_no_medidas" || x.fecha === r.noche.fecha));
      if (k.dias || k.pasadas) cob.set(v.name, [k.pasadas ? plural(k.pasadas, "pasada", "pasadas") + " sin medir" : "",
        k.dias ? plural(k.dias, "satélite", "satélites") + " sin medir (NASA no respondió)" : ""].filter(Boolean).join(" y "));
    }));
    if (host._anocheTurno === turno && cob.size) dibujar(host, r, cob, o);
  }

  const AnocheTablero = { noche, rotuloNoche, resumir, frase, listas, pintar };
  if (typeof module !== "undefined" && module.exports) module.exports = AnocheTablero;
  else raiz.AnocheTablero = AnocheTablero;
})(typeof window !== "undefined" ? window : this);
