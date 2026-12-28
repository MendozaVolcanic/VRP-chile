// Archivo con los datos para la base de OVDAS (S247, aprobado por Nicolás el 2026-12-28).
//
// FICHA (Resolución CPLT N°372): módulo de presentación. No detecta, no clasifica ni cambia ningún valor: escribe en CSV,
// pasada por pasada, lo que el tablero ya publica.
//
// POR QUÉ. La base de OVDAS se llena a mano, y copiar a mano pierde pasadas y mezcla sensores. Con un archivo en una
// dirección fija, un programa puede llenarla solo. Cada fila dice cuánto calor midió un sensor en una pasada, a qué
// distancia del cráter, y si ese calor está en la cumbre o lejos: sin eso, un incendio a 15 km se leería como el volcán.
//
// CÓMO, y por qué así. Qué se publica de una pasada lo deciden las funciones de frontend/index.html. Copiarlas aquí abriría
// una segunda regla que se separa sola: se extraen del index.html vigente y se ejecutan tal cual (la técnica de
// marcas_preliminares_predicado.js). `ubicacion` es el estado de todasPasadasEvol, el mismo del gráfico del volcán:
//   cumbre         calor dentro del radio de cumbre: el valor que muestra el tablero.
//   lejana         calor fuera de ese radio: el tablero no lo muestra salvo con «Incluir lejanas».
//   sin_deteccion  la pasada se midió y no hay calor que publicar: vrp_mw 0.
//   sin_medir      la pasada no se pudo medir: vrp_mw VACÍO. Un 0 se leería como volcán tranquilo.
// La clave de una fila es volcan + sensor + satelite + hora_utc. Una pasada vuelve cuando NASA publica su versión
// definitiva: conserva la clave y trae otro actualizado_utc.
//
// Los 11 volcanes con referencia de MIROVA y los preliminares van en archivos separados: a los segundos nadie los ha
// contrastado, y en un mismo archivo se leerían con igual confianza.
//
// Uso: node scripts/build_ovdas_csv.js <carpeta data> <carpeta frontend> <carpeta de salida>
// Salida: 0 bien; 2 si algún volcán no se pudo leer (los demás se escriben igual y estado.json lo nombra); 1 si el
// predicado no pasa sus controles o una función cambió de nombre: no se escribe nada.
// Prueba: tests/test_ovdas_csv_s247.py
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), zlib = require('zlib'), crypto = require('crypto');
const [DAT, FE, OUT] = process.argv.slice(2, 5).map(p => path.resolve(p));
const DIAS_RECIENTE = 60;   // NASA reemplaza lo provisorio en días; 60 deja margen si el programa estuvo detenido
const COLUMNAS = ['volcan', 'sensor', 'satelite', 'hora_utc', 'vrp_mw', 'distancia_km', 'ubicacion', 'turno', 'version', 'aviso', 'actualizado_utc'];
const UBICACION = { crater: 'cumbre', fuera: 'lejana', nada: 'sin_deteccion', no_publicada: 'sin_deteccion',
                    no_medido: 'sin_medir', sin_datos: 'sin_medir', reflejo: 'sin_medir' };
const SATELITE = { TERRA: 'Terra', AQUA: 'Aqua', SNPP: 'Suomi NPP', NOAA20: 'NOAA-20', NOAA21: 'NOAA-21' };

// ── Las reglas del tablero, extraídas de index.html ──
const src = fs.readFileSync(path.join(FE, 'index.html'), 'utf8');
function extraer(nombre) {
  const i = src.search(new RegExp('function\\s+' + nombre + '\\s*\\('));
  if (i < 0) throw new Error('index.html ya no tiene function ' + nombre);
  let d = 0;
  for (let k = src.indexOf(') {', i) + 2; k < src.length; k++) {
    if (src[k] === '{') d++;
    else if (src[k] === '}' && --d === 0) return src.slice(i, k + 1);
  }
  throw new Error('no se encontró el cierre de ' + nombre);
}
function constante(nombre) {
  const m = src.match(new RegExp('const ' + nombre + '\\s*=\\s*([^;]+);'));
  if (!m) throw new Error('index.html ya no tiene const ' + nombre);
  return m[0];
}
const modulo = f => require(path.join(FE, f));
const V = modulo('volcanes.js');
const ctx = vm.createContext({ console, CambioDetector: modulo('cambio_detector.js'), CraterNoMedido: modulo('crater_no_medido.js'),
                               ProvisorioNrt: modulo('provisorio_nrt.js') });
const FUNCS = ['_havKm', 'parseUtcMs', 'sensorGroup', 'mirovaEqVrp', 'mirovaEqVrpCore', 'mirovaEqVrpDisplay', 'f5CoreMagnitude',
  'isValidDetection', 'isThermalArtifact', 'isCirrusArtifact', 'isDiffuseFieldArtifact', 'escenaSinDato', 'esAnclaHonesta',
  'distanciaDePasada', 'origenClaseDePasada', 'distanciaClaseDePasada', 'derivarClaseSombra', 'mirovaSensorBucket',
  'ourSensorBucket', 'enrichWithMirovaConfirmation', 'todasPasadasEvol'];
const CONSTS = ['USE_F5_CORE', 'PATH_D_CAP_MW', 'F5_R_CORE_KM', 'F5_BT_EXT_K', 'RADIO_CUMBRE_SOMBRA_KM', 'ORIGEN_CENTRO_MIROVA',
  'MIROVA_MINIMA_BUCKETS', 'MIROVA_MINIMA_MW', 'MIROVA_PASADA_MS'];
vm.runInContext(CONSTS.map(constante).join('\n') + '\n' + FUNCS.map(extraer).join('\n') +
  '\nthis.T = { todasPasadasEvol, derivarClaseSombra, enrichWithMirovaConfirmation };', ctx);
const T = ctx.T, Diurno = modulo('diurno.js'), Provisorio = ctx.ProvisorioNrt;

// ── Una pasada, una fila ──
const hora = s => (s ? String(s).replace('T', ' ').replace(/Z$/, '').padEnd(19, ':00') : '');
function sensorYSatelite(s) {   // «VIIRS_SNPP» a secas es el de 375 m: escrito así, quien llena la base no lo sabría
  const v750 = s.endsWith('_750'), [familia, sat] = s.replace(/_750$/, '').split('_');
  if (!SATELITE[sat] || !['MODIS', 'VIIRS'].includes(familia)) throw new Error('sensor desconocido: ' + s);
  return [familia === 'MODIS' ? 'MODIS' : v750 ? 'VIIRS750' : 'VIIRS375', SATELITE[sat]];
}
// POR QUÉ `aviso`: con el sensor saturado, con parte del cráter sin medir o sin fondo que restar, la cifra no es una medición
// limpia. El tablero lo marca en esas pasadas (crater_no_medido.js); sin la marca, la base la guardaría como cualquier otra.
function avisoDe(p) {
  const c = p.cnm || {};
  return [c.nSat ? 'saturado' : '', c.nMir || c.sinPosicion ? 'crater_incompleto' : '', p.fne ? 'fondo_no_estimado' : ''].filter(Boolean).join(' ');
}
function filasDe(v, records) {
  const porClave = new Map(records.map(r => [r.datetime_utc + '|' + r.sensor, r]));
  if (porClave.size !== records.length) throw new Error('pasadas repetidas');
  const pasadas = T.todasPasadasEvol(records, v.inner_radius_km);
  if (pasadas.length !== records.length) throw new Error('hay pasadas sin fecha legible');
  return pasadas.map(p => {
    const r = porClave.get(p.dt + '|' + p.sensor), ubicacion = UBICACION[p.estado];
    if (!ubicacion) throw new Error('estado nuevo en el tablero: ' + p.estado);
    const calor = ubicacion === 'cumbre' || ubicacion === 'lejana';
    return [v.name, ...sensorYSatelite(p.sensor), hora(p.dt), calor ? p.y : ubicacion === 'sin_medir' ? '' : 0,
            calor && p.distCrater != null ? p.distCrater : '', ubicacion, p.dia ? 'dia' : 'noche',
            Provisorio.esProvisorio(r) ? 'provisoria' : r.product_version ? 'definitiva' : '',
            ubicacion === 'sin_medir' ? '' : avisoDe(p), hora(r.processed_utc)];
  });
}

// ── Lectura: las mismas fuentes y el mismo orden de pasos que loadVolcano ──
const leer = p => JSON.parse(p.endsWith('.gz') ? zlib.gunzipSync(fs.readFileSync(p)).toString('utf8') : fs.readFileSync(p, 'utf8'));
function recordsDe(ruta, obligatorio) {
  const p = path.join(DAT, ruta);
  if (!obligatorio && !fs.existsSync(p)) return [];
  const r = leer(p).records;
  if (!Array.isArray(r) || (obligatorio && !r.length)) throw new Error(ruta + ' sin pasadas');
  return r;
}
const preliminar = v => v.fuente === 'sombra_34';
function preparar(v, listas) {   // la primera lista manda si una pasada está en dos
  const m = new Map();
  for (const l of listas) for (const r of l) { const k = r.datetime_utc + '|' + r.sensor; if (!m.has(k)) m.set(k, r); }
  const recs = [...m.values()];
  if (preliminar(v)) T.derivarClaseSombra(recs);
  else T.enrichWithMirovaConfirmation(recs, recordsDe('mirova/' + v.name + '.json', false));
  V.medirDesdeCraterActivo(recs, v);
  Diurno.marcar(recs, v.lat, v.lon);
  return recs;
}
function leerVolcan(v) {
  const dir = 'historia_atras/' + v.name, abs = path.join(DAT, dir);
  const atras = fs.existsSync(abs) ? fs.readdirSync(abs).filter(f => f.endsWith('.json.gz')).sort().map(f => recordsDe(dir + '/' + f, true)) : [];
  return preparar(v, (preliminar(v)
    ? [recordsDe('sombra_34/' + v.name + '.json', true), recordsDe('historia_34/' + v.name + '.json', false)]
    : [recordsDe('mirova_equivalent/' + v.name + '.json', true)]).concat(atras));
}

// ── Controles: si el predicado publicara todo, o nada, se vería aquí y no se escribe ningún archivo ──
{
  const pas = (min, km, mw, mas) => Object.assign({ datetime_utc: '2026-12-01 06:' + min, sensor: 'VIIRS_NOAA21', vrp_mw: mw,
    n_anomalous_pixels: mw ? 1 : 0, via_codigo_mirova: true, distance_class: km > 5 ? 'far' : 'summit', final_hotspot_dist_km: km,
    final_hotspot_source: 'codigo_mirova', product_version: 'nrt',
    primary_cluster: mw ? { vrp_mw: mw, centroid_dist_km: km, n_pixels: 1 } : null }, mas);
  const f = filasDe({ name: 'control', inner_radius_km: 5 }, [pas('10', 2, 0.7), pas('20', 20, 0.7), pas('30', null, 0),
    pas('40', null, 0, { diag_codigo_mirova: { motivo_vacio: 'sin_pixeles' } })]).map(x => [x[4], x[5], x[6]].join('|'));
  const esperado = ['0.7|2|cumbre', '0.7|20|lejana', '0||sin_deteccion', '||sin_medir'];
  if (JSON.stringify(f) !== JSON.stringify(esperado)) throw new Error('control del predicado: ' + JSON.stringify(f));
}

// ── Escritura ──
const GRUPOS = { vrp: V.VOLCANOES.filter(v => !preliminar(v)), preliminares: V.VOLCANOES.filter(preliminar) };
if (!GRUPOS.vrp.length || !GRUPOS.preliminares.length) throw new Error('volcanes.js sin alguno de los dos grupos');
fs.mkdirSync(OUT, { recursive: true });
const ahora = new Date(), desde = hora(new Date(ahora - DIAS_RECIENTE * 86400000).toISOString().slice(0, 16));
const estado = { generado_utc: hora(ahora.toISOString().slice(0, 19)), columnas: COLUMNAS, ultima_pasada_utc: {}, archivos: {}, volcanes: {}, sin_dato: [] };
for (const [grupo, volcanes] of Object.entries(GRUPOS)) {
  const partes = { reciente: [], historia: [] };
  estado.ultima_pasada_utc[grupo] = '';
  for (const v of volcanes) {
    try {
      const filas = filasDe(v, leerVolcan(v));
      for (const f of filas) { const l = f.join(',') + '\n'; partes.historia.push(l); if (f[3] >= desde) partes.reciente.push(l); }
      const ultima = filas[filas.length - 1][3];
      if (ultima > estado.ultima_pasada_utc[grupo]) estado.ultima_pasada_utc[grupo] = ultima;
      estado.volcanes[v.name] = { nombre: v.display, preliminar: preliminar(v), primera_pasada_utc: filas[0][3], ultima_pasada_utc: ultima,
        radio_cumbre_km: v.inner_radius_km, distancia_desde: v.crater_activo ? v.crater_activo.nombre : preliminar(v) ? 'punto del catálogo' : 'cráter',
        distancia_lat: (v.crater_activo || {}).lat ?? v.vent_lat ?? v.lat, distancia_lon: (v.crater_activo || {}).lon ?? v.vent_lon ?? v.lon };
    } catch (e) {
      console.error('  ' + v.name + ': no se pudo leer (' + e.message + ')');
      estado.sin_dato.push(v.name);
    }
  }
  for (const [parte, lineas] of Object.entries(partes)) {
    const b = Buffer.from(COLUMNAS.join(',') + '\n' + lineas.join(''), 'utf8'), nombre = grupo + '_' + parte + '.csv';
    fs.writeFileSync(path.join(OUT, nombre), b);
    estado.archivos[nombre] = { filas: lineas.length, bytes: b.length, sha256: crypto.createHash('sha256').update(b).digest('hex') };
  }
}
fs.writeFileSync(path.join(OUT, 'estado.json'), JSON.stringify(estado, null, 1));
fs.copyFileSync(path.join(__dirname, 'ovdas_leeme.txt'), path.join(OUT, 'LEEME.txt'));
console.log('ovdas: ' + Object.keys(estado.volcanes).length + ' de ' + V.VOLCANOES.length + ' volcanes; ' +
  Object.entries(estado.archivos).map(([n, a]) => n + ' ' + a.filas + ' filas ' + (a.bytes / 1e6).toFixed(1) + ' MB').join('; '));
process.exitCode = estado.sin_dato.length ? 2 : 0;
