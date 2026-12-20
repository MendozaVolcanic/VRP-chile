// S230: predicado LITERAL del tablero sobre los volcanes preliminares, para scripts/build_marcas_preliminares.py.
//
// POR QUÉ. «Publicada» es lo que el tablero dibuja con la vista por defecto «Solo cráter», y eso lo deciden funciones de
// frontend/index.html (mirovaEqVrpDisplay, derivarClaseSombra y las que llaman) más agua.js y diurno.js. Copiarlas a
// Python abriría una segunda versión que se separa sola. Aquí se extraen del index.html vigente y se ejecutan tal cual.
// Copia adaptada de la auditoría S230 (C:\vrp-trabajo\temporales\s230\auditoria_42\scripts\a01_predicado_literal.js,
// fuera del repo); cambia sólo la salida (JSON para Python en vez de CSV) y que el frontend se pasa como argumento.
//
// Uso: node marcas_preliminares_predicado.js <carpeta data> <carpeta frontend> <salida.json>
// Escribe {"preliminares": [{name, lat, lon}], "filas": [...]}: una fila por detección publicada en «Solo cráter».
// LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Si el predicado publicara todo o nada, ¿se vería? Sí: los controles C+ y C-
// abortan (un record a 20 km tiene que dar 0 con «Solo cráter» y 0,7 con «Incluir lejanas»; a 2 km, 0,7). (2) Si una
// función cambió de nombre, extraer() lanza error y el guion de Python sale con código distinto de 0.
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const DAT = path.resolve(process.argv[2]), FE = path.resolve(process.argv[3]), OUT = path.resolve(process.argv[4]);
const src = fs.readFileSync(path.join(FE, 'index.html'), 'utf8');
function extraer(nombre) {
  const i = src.search(new RegExp('function\\s+' + nombre + '\\s*\\('));
  if (i < 0) throw new Error('no encontre function ' + nombre);
  let j = src.indexOf('{', i), d = 0;
  for (let k = j; k < src.length; k++) {
    if (src[k] === '{') d++;
    else if (src[k] === '}') { d--; if (d === 0) return src.slice(i, k + 1); }
  }
  throw new Error('no cerro ' + nombre);
}
function constante(nombre) {
  const m = src.match(new RegExp('const ' + nombre + '\\s*=\\s*([^;]+);'));
  if (!m) throw new Error('no encontre const ' + nombre);
  return m[0];
}
const CambioDetector = require(path.join(FE, 'cambio_detector.js'));   // lo usan funciones extraídas
const DiurnoTablero = require(path.join(FE, 'diurno.js'));
const AguaTablero = require(path.join(FE, 'agua.js'));
const sensorVisible = { MODIS: true, VIIRS375: true, VIIRS750: true };   // valor por defecto del tablero
const FUNCS = ['_havKm', 'mirovaEqVrp', 'mirovaEqVrpCore', 'mirovaEqVrpDisplay', 'f5CoreMagnitude', 'isSummitDetection',
  'isValidDetection', 'sensorGroup', 'isSensorVisible', 'isThermalArtifact', 'isCirrusArtifact', 'isDiffuseFieldArtifact',
  'derivarClaseSombra', 'distanciaKmSombra', 'pixelEnCumbreSombra', 'escenaSinDato'];
const CONSTS = ['USE_F5_CORE', 'PATH_D_CAP_MW', 'F5_R_CORE_KM', 'F5_BT_EXT_K', 'RADIO_CUMBRE_SOMBRA_KM'];
eval(CONSTS.map(constante).join('\n') + '\n' + FUNCS.map(extraer).join('\n') +
  '\nglobalThis.__f = {mirovaEqVrpDisplay, derivarClaseSombra, escenaSinDato};');
const F = globalThis.__f;
void CambioDetector; void sensorVisible;

// Preliminares: la regla de frontend/volcanes.js (fuente === 'sombra_34').
const ctx = {}; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(FE, 'volcanes.js'), 'utf8') + '\nthis.__V = VOLCANOES;', ctx);
const PREL = ctx.__V.filter(v => v.fuente === 'sombra_34');
if (!PREL.length) throw new Error('volcanes.js sin preliminares');

{ // controles C+ y C-
  const lejano = { datetime_utc: '2026-12-01 06:24', sensor: 'VIIRS_NOAA21', vrp_mw: 0.7, via_codigo_mirova: true,
    distance_class: null, primary_cluster: { vrp_mw: 0.7, centroid_dist_km: 20, centroid_lat: 0, centroid_lon: 0, n_pixels: 1 } };
  const cerca = JSON.parse(JSON.stringify(lejano)); cerca.primary_cluster.centroid_dist_km = 2;
  F.derivarClaseSombra([lejano, cerca]);
  const a = F.mirovaEqVrpDisplay(lejano, 5, false), b = F.mirovaEqVrpDisplay(lejano, 5, true), c = F.mirovaEqVrpDisplay(cerca, 5, false);
  if (!(a === 0 && b === 0.7 && c === 0.7)) throw new Error('control del predicado fallo: ' + [a, b, c]);
}

function cargar(dir, nombre) {
  const p = path.join(DAT, dir, nombre + '.json');
  if (!fs.existsSync(p)) return [];
  return JSON.parse(fs.readFileSync(p, 'utf8')).records || [];
}
const clave = r => r.datetime_utc + '|' + r.sensor;
const filas = [];
for (const v of PREL) {
  const h = cargar('historia_34', v.name), s = cargar('sombra_34', v.name);
  const enS = new Set(s.map(clave));   // Historia34.unir: gana la sombra
  const recs = h.filter(r => !enS.has(clave(r))).concat(s)
    .sort((a, b) => a.datetime_utc < b.datetime_utc ? -1 : a.datetime_utc > b.datetime_utc ? 1 : 0);
  F.derivarClaseSombra(recs);
  DiurnoTablero.marcar(recs, v.lat, v.lon);
  const capaP = path.join(FE, 'agua', v.name + '.geojson');
  const capa = fs.existsSync(capaP) ? JSON.parse(fs.readFileSync(capaP, 'utf8')) : null;
  const innerKm = v.inner_radius_km ?? 10;
  for (const r of recs) {
    const pc = r.primary_cluster || {};
    if (!((pc.vrp_mw ?? 0) > 0 || (r.vrp_mw ?? 0) > 0)) continue;
    const pub = F.mirovaEqVrpDisplay(r, innerKm, false);
    if (!(pub > 0)) continue;
    const px = (r.anomaly_pixels || []).filter(p => p && Number.isFinite(p.lat));
    let mx = null; for (const p of px) if (!mx || (Number.isFinite(p.bt_k) && p.bt_k > (mx.bt_k ?? -1))) mx = p;
    const ag = capa ? AguaTablero.aguaDePasada(r, capa) : null;
    const fam = r.sensor.startsWith('MODIS') ? 'MODIS' : (r.sensor.endsWith('_750') ? 'V750' : 'V375');
    const t = Date.parse(r.datetime_utc.replace(' ', 'T') + 'Z');
    filas.push({ volcan: v.name, datetime_utc: r.datetime_utc, sensor: r.sensor, familia: fam,
      noche: new Date(t - 12 * 3600000).toISOString().slice(0, 10), diurna: r._diurna === true,
      lat_v: v.lat, lon_v: v.lon,
      lat: mx ? mx.lat : r.final_hotspot_lat, lon: mx ? mx.lon : r.final_hotspot_lon,
      cenit: r.sensor_zenith_deg ?? null, n_pix: px.length, pub_crater: pub,
      agua_frac: ag ? ag.fraccion : null, sobre_agua: ag ? (ag.sobreAgua ? 1 : 0) : 0 });
  }
}
fs.writeFileSync(OUT, JSON.stringify({ preliminares: PREL.map(v => ({ name: v.name, lat: v.lat, lon: v.lon })), filas }));
console.log('preliminares=' + PREL.length + ' publicadas=' + filas.length);
