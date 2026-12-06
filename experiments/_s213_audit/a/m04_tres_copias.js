// M04. Paridad de las tres copias del predicado de publicacion (index, diario, mosaico) sobre los records publicados.
// Pregunta 1: si una copia divergiera, el conteo de records con valor distinto lo ve (control positivo abajo: se duplica
// a proposito la magnitud del cumulo en una copia de mosaico y debe dar > 0, igual al numero de publicados). Un primer
// control (quitar la validacion de centroide) dio 0: ningun record summit tiene centroide fuera del radio, asi que no servia. Pregunta 2: imprime cuantos records leyo y cuantos publica cada copia; 0 leidos o
// 0 publicados en las tres = instrumento muerto.
// Uso: node m04_tres_copias.js <dir_frontend> <json_volcan> <nombre> <innerKm>
const fs = require('fs'), vm = require('vm'), path = require('path');
const [dirF, jsonPath, nombre, innerStr] = process.argv.slice(2);
const inner = parseFloat(innerStr);
function extraer(src, n) {
  const i = src.indexOf('function ' + n + '(');
  if (i < 0) return null;
  let j = src.indexOf('{', i), d = 0;
  for (let k = j; k < src.length; k++) { if (src[k] === '{') d++; else if (src[k] === '}') { d--; if (d === 0) return src.slice(i, k + 1); } }
  throw new Error('no cerro ' + n);
}
function constante(src, n) { const m = src.match(new RegExp('const ' + n + String.raw`\s*=\s*([^;]+);`)); return m ? m[0] : ''; }
const CD = require(path.join(dirF, 'cambio_detector.js'));
function contexto(file, extra, alterar) {
  let src = fs.readFileSync(path.join(dirF, file), 'utf8');
  if (alterar) src = alterar(src);
  const fns = ['_havKm','mirovaEqVrp','f5CoreMagnitude','mirovaEqVrpCore','mirovaEqVrpDisplay','isCirrusArtifact',
    'isDiffuseFieldArtifact','isThermalArtifact','isValidDetection','isSummitDetection','eqVrpDisplay'];
  let code = ['USE_F5_CORE','F5_R_CORE_KM','F5_BT_EXT_K','INNER_RADIUS_KM'].map(c => constante(src, c)).join('\n') + '\n' + extra + '\n';
  const presentes = [];
  for (const f of fns) { const t = extraer(src, f); if (t) { code += t + '\n'; presentes.push(f); } }
  const ctx = { CambioDetector: CD, console };
  vm.createContext(ctx); vm.runInContext(code, ctx);
  return { ctx, presentes };
}
const I = contexto('index.html', '');
const D = contexto('diario.html', 'let includeFarDistance = false;');
const M = contexto('mosaico.html', '');
const Malt = contexto('mosaico.html', '', s => s.replace('const vmw = pc.vrp_mw ?? 0;', 'const vmw = (pc.vrp_mw ?? 0) * 2;'));
const datos = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));
const recs = Array.isArray(datos) ? datos : datos.records;
// index: lo que publica (predicado de banco_paridad); diario: eqVrpDisplay(r, nombre) (grafico y conteos); mosaico: summit+valid+eqVrpDisplay
const pubI = r => { const c = I.ctx; return (c.isSummitDetection(r) && c.isValidDetection(r) && !c.isThermalArtifact(r, inner)) ? c.mirovaEqVrpDisplay(r, inner, false) : 0; };
const pubD = r => D.ctx.eqVrpDisplay(r, nombre);
const pubM = (X) => r => { const c = X.ctx; return (c.isSummitDetection(r) && c.isValidDetection(r)) ? c.eqVrpDisplay(r, inner) : 0; };
let n = 0, nI = 0, nD = 0, nM = 0, difID = [], difIM = [], difCtrl = 0;
for (const r of recs) {
  if (r && r.diag_codigo_mirova && r.diag_codigo_mirova.motivo_vacio) { /* escena sin datos: igual se evalua */ }
  n++;
  const a = pubI(r), b = pubD(r), m = pubM(M)(r), ma = pubM(Malt)(r);
  if (a > 0) nI++; if (b > 0) nD++; if (m > 0) nM++;
  if (Math.abs(a - b) > 1e-9) difID.push([r.datetime_utc, r.sensor, a, b, r.distance_class, r.vrp_mw, r.discarded_reason || null, r.primary_cluster ? r.primary_cluster.centroid_dist_km : null]);
  if (Math.abs(a - m) > 1e-9) difIM.push([r.datetime_utc, r.sensor, a, m]);
  if (Math.abs(m - ma) > 1e-9) difCtrl++;
}
console.log(JSON.stringify({ volcan: nombre, inner, leidos: n, publica_index: nI, publica_diario: nD, publica_mosaico: nM,
  dif_index_diario: difID.length, dif_index_mosaico: difIM.length, control_positivo_mosaico_alterado: difCtrl,
  funciones: { index: I.presentes, diario: D.presentes, mosaico: M.presentes },
  ejemplos_ID: difID.slice(-8), ejemplos_IM: difIM.slice(-5) }));
