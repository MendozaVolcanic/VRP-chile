// M07. Lista de pasadas que publica el tablero (predicado de index.html ejecutado por node, igual que banco_paridad)
// desde una fecha, con la marca «MIROVA publico en esta pasada» calculada con enrichWithMirovaConfirmation de index.html
// sobre data/mirova/<v>.json. Uso: node m07_publicadas.js <dir_frontend> <json_volcan> <json_mirova> <nombre> <inner> <desde>
const fs = require('fs'), vm = require('vm'), path = require('path');
const [dirF, jsonPath, mirPath, nombre, innerStr, desde] = process.argv.slice(2);
const inner = parseFloat(innerStr);
const src = fs.readFileSync(path.join(dirF, 'index.html'), 'utf8');
function extraer(n) { const i = src.indexOf('function ' + n + '('); if (i < 0) throw new Error(n); let j = src.indexOf('{', i), d = 0;
  for (let k = j; k < src.length; k++) { if (src[k] === '{') d++; else if (src[k] === '}') { d--; if (d === 0) return src.slice(i, k + 1); } } }
function constante(n) { const m = src.match(new RegExp('const ' + n + String.raw`\s*=\s*([^;]+);`)); if (!m) throw new Error(n); return m[0]; }
const CD = require(path.join(dirF, 'cambio_detector.js'));
let code = ['USE_F5_CORE','F5_R_CORE_KM','F5_BT_EXT_K','MIROVA_PASADA_MS','MIROVA_MINIMA_MW','MIROVA_MINIMA_BUCKETS'].map(constante).join('\n') + '\n';
for (const f of ['_havKm','mirovaEqVrp','f5CoreMagnitude','mirovaEqVrpCore','mirovaEqVrpDisplay','isCirrusArtifact','isDiffuseFieldArtifact',
  'isThermalArtifact','isValidDetection','isSummitDetection','parseUtcMs','enrichWithMirovaConfirmation','ourSensorBucket','mirovaSensorBucket','sensorGroup']) code += extraer(f) + '\n';
const ctx = { CambioDetector: CD, console }; vm.createContext(ctx); vm.runInContext(code, ctx);
const d = JSON.parse(fs.readFileSync(jsonPath, 'utf8')); const recs = d.records || d;
const m = JSON.parse(fs.readFileSync(mirPath, 'utf8')); const mr = m.records || m.data || m;
ctx.enrichWithMirovaConfirmation(recs, mr);
const out = [];
for (const r of recs) {
  if (r.datetime_utc < desde) continue;
  const pub = ctx.isSummitDetection(r) && ctx.isValidDetection(r) && !ctx.isThermalArtifact(r, inner) ? ctx.mirovaEqVrpDisplay(r, inner, false) : 0;
  if (pub > 0) out.push([r.datetime_utc, r.sensor, +pub.toFixed(3), r._mirova_confirmed ? 1 : 0, r._diurna === true ? 1 : 0]);
}
console.log(JSON.stringify({ volcan: nombre, n_mirova_filas: mr.length, publicadas: out }));
