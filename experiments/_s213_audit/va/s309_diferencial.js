// s309_diferencial.js (VA). Diferencial de los predicados de publicacion: index.html (e956bd923) contra diario.html (e956bd923),
// ejecutando el codigo REAL de cada pagina con node (regla A97), sobre los records de data/mirova_equivalent/ en e956bd923.
// P1: si las copias divergieran en datos reales, ¿se veria? Si: por cada record se compara (a) "publica" y (b) el valor mostrado;
//     los casos sinteticos de control (abajo) prueban que el instrumento ve las divergencias conocidas por lectura del codigo.
// P2: si el instrumento estuviera muerto (p. ej. extrajo la misma funcion dos veces), los controles sinteticos darian 0 diferencias: se declara.
// Denominador: records de los 11 Tier A (los de diario.html) y, aparte, los otros archivos de mirova_equivalent.
const fs = require('fs'), path = require('path'), cp = require('child_process');
const REPO = 'C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile';
const SNAP = 'D:/vrp-trabajo/temporales/s213-audit/main/frontend/';
function extraerDe(src, nombre) {
  const i = src.indexOf('function ' + nombre + '(');
  if (i < 0) throw new Error('no encontre function ' + nombre);
  let j = src.indexOf('{', i), d = 0;
  for (let k = j; k < src.length; k++) { if (src[k] === '{') d++; else if (src[k] === '}') { d--; if (d === 0) return src.slice(i, k + 1); } }
  throw new Error('no cerro ' + nombre);
}
function constanteDe(src, nombre) { const m = src.match(new RegExp('const ' + nombre + ' *= *([^;]+);')); if (!m) throw new Error('const ' + nombre); return m[0]; }
function bloqueConst(src, nombre) { // const X = { ... }; multilinea
  const i = src.indexOf('const ' + nombre + ' ='); const j = src.indexOf('};', i); return src.slice(i, j + 2); }
function cargarPagina(archivo, nombres, constantes, extra) {
  const src = fs.readFileSync(SNAP + archivo, 'utf8');
  let CambioDetector; try { CambioDetector = require(SNAP + 'cambio_detector.js'); } catch (e) {}
  const codigo = (extra || '') + '\n' + constantes.map(c => constanteDe(src, c)).join('\n') + '\n' + nombres.map(n => extraerDe(src, n)).join('\n');
  return { src, codigo, CambioDetector };
}
// ---- index.html
const idx = cargarPagina('index.html',
  ['_havKm','mirovaEqVrp','f5CoreMagnitude','mirovaEqVrpCore','mirovaEqVrpDisplay','isCirrusArtifact','isDiffuseFieldArtifact','isThermalArtifact','isValidDetection','isSummitDetection'],
  ['F5_R_CORE_KM','F5_BT_EXT_K'], 'let USE_F5_CORE = true;');
const fIdx = new Function('CambioDetector', idx.codigo + '\nreturn {summit: isSummitDetection, valid: isValidDetection, art: isThermalArtifact, disp: mirovaEqVrpDisplay};')(idx.CambioDetector);
// ---- diario.html
const dsrc = fs.readFileSync(SNAP + 'diario.html', 'utf8');
const dia = cargarPagina('diario.html',
  ['_havKm','mirovaEqVrp','f5CoreMagnitude','mirovaEqVrpCore','isCirrusArtifact','isDiffuseFieldArtifact','isThermalArtifact','isValidDetection','eqVrpDisplay'],
  ['F5_R_CORE_KM','F5_BT_EXT_K'], 'let USE_F5_CORE = true; let includeFarDistance = false;\n' + bloqueConst(dsrc, 'INNER_RADIUS_KM'));
const fDia = new Function('CambioDetector', dia.codigo + '\nreturn {disp: eqVrpDisplay};')(dia.CambioDetector);
const INNER = {Lascar:5,Lastarria:3,Tupungatito:7,Villarrica:5,PuyehueCordonCaulle:20,Copahue:4,NevadosDeChillan:5,Llaima:5,Chaiten:5,PlanchonPeteroa:3,Isluga:5};
function compara(r, nombre) {
  const inner = INNER[nombre] ?? 5;
  const pubIdx = fIdx.summit(r) && fIdx.valid(r) && !fIdx.art(r, inner) && fIdx.disp(r, inner, false) > 0;
  const vIdx = (fIdx.valid(r) && !fIdx.art(r, inner)) ? fIdx.disp(r, inner, false) : 0;
  const vDia = fDia.disp(r, nombre);
  return { pubIdx: !!pubIdx, pubDia: vDia > 0, vIdx, vDia };
}
// ---- controles sinteticos (deben diferir: divergencias leidas en el codigo)
const ctl = [
  ['C1 sin cumulo, vrp 60000 sin marca (tope)', {vrp_mw: 60000, primary_cluster: null, distance_class: 'summit', triggered_test1: false}],
  ['C2 sin cumulo, far, vrp 2', {vrp_mw: 2, primary_cluster: null, distance_class: 'far', triggered_test1: false}],
  ['C3 descartado con cumulo, summit', {vrp_mw: 0, discarded_reason: 'x', distance_class: 'summit', triggered_test1: false, primary_cluster: {vrp_mw: 0.5, centroid_dist_km: 1, n_pixels: 2}}],
  ['C4 con cumulo summit normal (debe coincidir)', {vrp_mw: 0.4, distance_class: 'summit', t_max_k: 290, sensor: 'MODIS_AQUA', primary_cluster: {vrp_mw: 0.4, centroid_dist_km: 1, n_pixels: 2}}],
  ['C5 sin cumulo, sin distance_class, vrp_vent 0, vrp 1', {vrp_mw: 1, primary_cluster: null, vrp_vent_mw: 0}],
];
const salida = { controles: ctl.map(([n, r]) => [n, compara(r, 'Copahue')]) };
// ---- datos reales
function leer(v) { return JSON.parse(cp.execFileSync('git', ['-C', REPO, 'show', 'e956bd923:data/mirova_equivalent/' + v + '.json'], {maxBuffer: 600e6}).toString('utf8')).records; }
const lista = cp.execFileSync('git', ['-C', REPO, 'ls-tree', '--name-only', 'e956bd923', 'data/mirova_equivalent/']).toString().trim().split('\n').map(p => path.basename(p, '.json'));
const grupos = { tierA: { n: 0, difPub: 0, difVal: 0, ejemplos: [], sinCumuloConVrp: 0, sinCumulo: 0 }, otros: { n: 0, difPub: 0, difVal: 0, ejemplos: [], sinCumuloConVrp: 0, sinCumulo: 0 } };
const nombresTierA = Object.keys(INNER);
for (const v of lista) {
  const g = nombresTierA.includes(v) ? grupos.tierA : grupos.otros;
  let recs; try { recs = leer(v); } catch (e) { salida['error_' + v] = String(e).slice(0, 100); continue; }
  for (const r of recs) {
    g.n++;
    if (!r.primary_cluster) { g.sinCumulo++; if ((r.vrp_mw ?? 0) > 0) g.sinCumuloConVrp++; }
    const c = compara(r, v);
    if (c.pubIdx !== c.pubDia) { g.difPub++; if (g.ejemplos.length < 5) g.ejemplos.push([v, r.datetime_utc, r.sensor, c]); }
    if (Math.abs(c.vIdx - c.vDia) > 1e-9) { g.difVal++; if (g.ejemplos.length < 5) g.ejemplos.push(['valor', v, r.datetime_utc, r.sensor, c]); }
  }
}
salida.grupos = grupos; salida.archivos = lista.length;
console.log(JSON.stringify(salida, null, 1));
