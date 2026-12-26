// S241. Fecha del último dato de cada vista viva del Laboratorio, leída del archivo que esa misma vista muestra.
// POR QUÉ: una fecha escrita a mano sigue diciendo «al día» cuando la serie se detiene, y el lector toma el silencio por calma.
// Si el archivo no se puede leer, se dice eso, y que no informa nada sobre el volcán. Prueba: tests/test_lab_portada_s241.py
"use strict";
const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
const ms = (s) => { const t = Date.parse(s.length === 10 ? s + "T00:00:00Z" : s); if (!Number.isFinite(t)) throw new Error("fecha ilegible"); return t; };
const fecha = (s) => { ms(s); return `${+s.slice(8, 10)} de ${MESES[+s.slice(5, 7) - 1]} de ${s.slice(0, 4)}`; };
const dias = (s, ahora) => Math.max(0, Math.floor((ahora - ms(s)) / 864e5));
const hace = (s, ahora) => { const d = dias(s, ahora); return d === 0 ? "hace menos de un día" : `hace ${d} ${d === 1 ? "día" : "días"}`; };
const extremos = (pares) => { const o = pares.slice().sort((a, b) => ms(a[1]) - ms(b[1])); if (!o.length) throw new Error("sin datos"); return [o[0], o[o.length - 1]]; };

// Máximo de días sin dato antes de rotular «atrasada». NHI: el de Sentinel-2 en config/laboratorio_nhi.yaml (medido, hueco real
// más 3). Sectores: elegido, no medido; se rehace a diario. La ficha nocturna trae los suyos en serie.json.
const MAX_DIAS = { nhi: 18, sectores: 3 };

// Cada función devuelve { texto, atrasado }. La zona o el volcán más atrasado se nombra: la fecha más nueva sola lo taparía.
function nhi([indice], ahora) {
  const areas = indice.areas, con = areas.filter((a) => a.ultima), [vieja, nueva] = extremos(con.map((a) => [a.nombre.split(" (")[0], a.ultima]));
  let t = `Última toma: ${fecha(nueva[1])}, ${hace(nueva[1], ahora)}. ${areas.length} zonas en ${new Set(areas.map((a) => a.volcan)).size} volcanes.`;
  if (vieja[1].slice(0, 10) !== nueva[1].slice(0, 10)) t += ` La más atrasada: ${vieja[0]}, ${fecha(vieja[1])}.`;
  if (con.length < areas.length) t += ` Sin tomas todavía: ${areas.length - con.length}.`;
  return { texto: t, atrasado: dias(vieja[1], ahora) > MAX_DIAS.nhi };
}
function sectores([serie], ahora) {
  const v = Object.values(serie.volcanes), [vieja, nueva] = extremos(v.map((d) => [d.nombre, Object.keys(d.noches).sort().pop() || ""]));
  let t = `Última noche: ${fecha(nueva[1])}, ${v.length} volcanes.`;
  if (vieja[1] !== nueva[1]) t += ` El más atrasado: ${vieja[0]}, ${fecha(vieja[1])}.`;
  return { texto: t, atrasado: dias(vieja[1], ahora) > MAX_DIAS.sectores };
}
function noche([serie, estado], ahora) {
  const u = extremos(serie.tomas.map((t) => [t.id, t.fecha_utc]))[1][1], r = estado.revisado_utc;
  return { texto: `Última toma: ${fecha(u)}, ${hace(u, ahora)}. ${r ? `Catálogo de USGS revisado el ${fecha(r)}.` : "El catálogo de USGS no se ha podido revisar."}`,
           atrasado: !r || (ahora - ms(r)) / 36e5 > serie.max_horas_sin_revisar || dias(u, ahora) > serie.max_dias_sin_toma };
}

const N = "../data/laboratorio_noche/villarrica/";
const VISTAS = { nhi: [nhi, ["../data/laboratorio_nhi/indice.json"]], sectores: [sectores, ["areas/series.json"]], noche: [noche, [N + "serie.json", N + "estado.json"]] };

async function leer(url) {
  const r = await fetch(url, { cache: "no-cache" });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}
async function pintar(id) {
  const e = document.getElementById("dato-" + id), [f, urls] = VISTAS[id];
  try {
    const { texto, atrasado } = f(await Promise.all(urls.map(leer)), Date.now());
    e.textContent = (atrasado ? "Atrasada. " : "") + texto; e.classList.toggle("atrasado", atrasado);
  } catch (_) {
    e.textContent = "No se pudo leer la fecha del último dato. Eso no dice nada sobre el volcán."; e.classList.add("atrasado");
  }
}
if (typeof module !== "undefined") module.exports = { nhi, sectores, noche, pintar, VISTAS, MAX_DIAS };
else Object.keys(VISTAS).forEach(pintar);
