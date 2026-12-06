// M09. La exportacion «CSV del periodo» (exportCSV de index.html) trae vrp_mw crudo y ninguna columna de lo publicado.
// Mide cuantos records tienen vrp_mw > 0 y el tablero NO los publica (predicado de index.html por node), y cuantos
// publicados tienen un valor publicado distinto de vrp_mw (mas de 1 %). Pregunta 1: si el CSV coincidiera con lo publicado,
// ambos conteos darian 0. Pregunta 2: imprime los records leidos. Control positivo: los publicados (>0) deben ser > 0.
// Uso: node m09_csv_vs_publicado.js <dir_frontend> <json> <nombre> <inner> <desde>
const fs = require('fs'), vm = require('vm'), path = require('path');
const [dirF, jp, nombre, innerStr, desde] = process.argv.slice(2); const inner = parseFloat(innerStr);
const src = fs.readFileSync(path.join(dirF, 'index.html'), 'utf8');
function extraer(n) { const i = src.indexOf('function ' + n + '('); let j = src.indexOf('{', i), d = 0;
  for (let k = j; k < src.length; k++) { if (src[k] === '{') d++; else if (src[k] === '}') { d--; if (d === 0) return src.slice(i, k + 1); } } }
function constante(n) { return src.match(new RegExp('const ' + n + String.raw`\s*=\s*([^;]+);`))[0]; }
const CD = require(path.join(dirF, 'cambio_detector.js'));
let code = ['USE_F5_CORE','F5_R_CORE_KM','F5_BT_EXT_K'].map(constante).join('\n') + '\n';
for (const f of ['_havKm','mirovaEqVrp','f5CoreMagnitude','mirovaEqVrpCore','mirovaEqVrpDisplay','isCirrusArtifact','isDiffuseFieldArtifact','isThermalArtifact','isValidDetection','isSummitDetection']) code += extraer(f) + '\n';
const ctx = { CambioDetector: CD }; vm.createContext(ctx); vm.runInContext(code, ctx);
const d = JSON.parse(fs.readFileSync(jp, 'utf8'));
let n = 0, crudoNoPub = 0, pub = 0, pubDistinto = 0, ej = [];
for (const r of d.records) {
  if (r.datetime_utc < desde) continue; n++;
  const p = ctx.isSummitDetection(r) && ctx.isValidDetection(r) && !ctx.isThermalArtifact(r, inner) ? ctx.mirovaEqVrpDisplay(r, inner, false) : 0;
  const v = r.vrp_mw ?? 0;
  if (p > 0) { pub++; if (Math.abs(p - v) > 0.01 * p) pubDistinto++; }
  else if (v > 0) { crudoNoPub++; if (ej.length < 3) ej.push([r.datetime_utc, r.sensor, v, r.distance_class]); }
}
console.log(JSON.stringify({ volcan: nombre, leidos: n, publicados: pub, vrp_mw_positivo_no_publicado: crudoNoPub, publicado_distinto_de_vrp_mw: pubDistinto, ej }));
