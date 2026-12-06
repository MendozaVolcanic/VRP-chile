// M08. Pasadas publicadas por el tablero en la version NRT que la version Standard posterior dejo sin publicar (o al reves).
// Compara el MISMO (datetime_utc, sensor) en un JSON viejo (commit X) y en la base, con el predicado de index.html ejecutado
// por node (como banco_paridad). Pregunta 1: si el Standard borrara alertas, el conteo «nrt publica -> standard no» lo ve.
// Pregunta 2: imprime cuantos pares comparo y cuantos cambiaron de version; 0 pares = instrumento muerto.
// Control positivo: el mismo archivo contra si mismo debe dar 0 cambios y todos los pares iguales (se corre aparte en m08_correr.sh).
// Uso: node m08_standard_da_vuelta.js <dir_frontend> <json_viejo> <json_nuevo> <nombre> <inner> <desde> <hasta>
const fs = require('fs'), vm = require('vm'), path = require('path');
const [dirF, viejo, nuevo, nombre, innerStr, desde, hasta] = process.argv.slice(2);
const inner = parseFloat(innerStr);
const src = fs.readFileSync(path.join(dirF, 'index.html'), 'utf8');
function extraer(n) { const i = src.indexOf('function ' + n + '('); let j = src.indexOf('{', i), d = 0;
  for (let k = j; k < src.length; k++) { if (src[k] === '{') d++; else if (src[k] === '}') { d--; if (d === 0) return src.slice(i, k + 1); } } }
function constante(n) { const m = src.match(new RegExp('const ' + n + String.raw`\s*=\s*([^;]+);`)); return m[0]; }
const CD = require(path.join(dirF, 'cambio_detector.js'));
let code = ['USE_F5_CORE','F5_R_CORE_KM','F5_BT_EXT_K'].map(constante).join('\n') + '\n';
for (const f of ['_havKm','mirovaEqVrp','f5CoreMagnitude','mirovaEqVrpCore','mirovaEqVrpDisplay','isCirrusArtifact','isDiffuseFieldArtifact',
  'isThermalArtifact','isValidDetection','isSummitDetection']) code += extraer(f) + '\n';
const ctx = { CambioDetector: CD }; vm.createContext(ctx); vm.runInContext(code, ctx);
const pub = r => ctx.isSummitDetection(r) && ctx.isValidDetection(r) && !ctx.isThermalArtifact(r, inner) ? ctx.mirovaEqVrpDisplay(r, inner, false) : 0;
function idx(p) { const d = JSON.parse(fs.readFileSync(p, 'utf8')); const m = new Map();
  for (const r of (d.records || d)) { if (r.datetime_utc < desde || r.datetime_utc >= hasta) continue; m.set(r.datetime_utc + '|' + r.sensor, r); } return m; }
const A = idx(viejo), B = idx(nuevo);
let pares = 0, cambioVersion = 0, apagadas = [], encendidas = [], cambioValor = 0, soloViejo = 0;
for (const [k, a] of A) {
  const b = B.get(k); if (!b) { soloViejo++; continue; }
  pares++;
  if (a.product_version !== b.product_version) cambioVersion++;
  const pa = pub(a), pb = pub(b);
  if (pa > 0 && !(pb > 0)) apagadas.push([k, a.product_version, b.product_version, +pa.toFixed(3), b.distance_class, b.primary_cluster ? b.primary_cluster.vrp_mw : null]);
  else if (!(pa > 0) && pb > 0) encendidas.push([k, a.product_version, b.product_version, +pb.toFixed(3)]);
  else if (pa > 0 && Math.abs(pa - pb) / pa > 0.2) cambioValor++;
}
console.log(JSON.stringify({ volcan: nombre, pares, solo_en_viejo: soloViejo, cambio_version: cambioVersion,
  publicada_nrt_apagada: apagadas.length, apagadas, no_publicada_encendida: encendidas.length, encendidas, valor_cambia_mas_20pct: cambioValor }));
