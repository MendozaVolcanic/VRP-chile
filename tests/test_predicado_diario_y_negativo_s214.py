# -*- coding: utf-8 -*-
"""S214 (auditoría integral S213, hallazgos A-309 y G-910, CONFIRMADOS por los verificadores VA y VG): las tres copias de
`mirovaEqVrp` (index.html, diario.html, mosaico.html) dan el mismo valor, y ese valor nunca es negativo.

QUÉ PASABA. (A-309) La copia de diario.html miraba `distance_class` antes de preguntar si el record tenía cúmulo y, sin
cúmulo, devolvía `r.vrp_mw` sin el tope de 50.000 MW y sin leer `vrp_mir_mw`; index.html y mosaico.html hacen lo
contrario. Con los datos de hoy no se notaba (0 de 76.078 records de los 11 difieren, experiments/_s213_audit/va/
s309_diferencial_salida.txt), pero un record viejo sin cúmulo sobre el tope, o uno lejano sin cúmulo, salía distinto en
la vista diaria. (G-910) Ninguna copia recortaba abajo: Nevados de Chillán MODIS_TERRA 2025-11-18 03:00 guarda
`primary_cluster.vrp_mw` = -0,032 MW y las tres lo devolvían tal cual (experiments/_s213_audit/vg/g910_salida.txt). No
se publicaba (los consumidores que cuentan exigen > 0), pero entraba con signo negativo en el máximo diario y en la VRE
acumulada del gráfico. Una potencia radiada negativa no tiene sentido físico: es un cúmulo cuyo fondo supera a la
señal, o sea sin exceso, y vale 0 (como `vrp_mw` del mismo record, D36).

QUÉ FIJA, ejecutando con node el código real de cada página:
(1) Sobre una batería de casos (con y sin cúmulo, lejano, fuera del radio, sobre el tope con y sin marca, sólo
    `vrp_mir_mw`, negativo con y sin cúmulo), `mirovaEqVrp` y `mirovaEqVrpCore` dan lo mismo en las tres páginas, con
    el valor esperado de cada caso.
(2) El record real de Chillán da 0 en las tres páginas.
(3) La vista diaria cuenta lo mismo que las cifras del período del detalle de index.html (`eqVrp` de renderDetail:
    artefacto térmico fuera y `mirovaEqVrpDisplay`, filtrado por `isValidDetection`). Por qué no se le agregó
    `isSummitDetection` a diario.html, como proponía el hallazgo: esa condición la usa la TARJETA de index (última
    detección de 48 h); las cifras del período del detalle (Detecciones, Max, gráfico), que son lo que la vista diaria
    resume, no la usan. Agregarla habría separado a diario del detalle de index en los casos (3) marcados abajo.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main (ada54e638) caen (1) en diario
(orden, tope, vrp_mir_mw) y en las tres (negativo), y (2). Las mutaciones van en la descripción del PR. (2) ¿Y si la
extracción muriera? `extraer` lanza si no encuentra una función y node sale con error; el caso normal de 30 MW exige 30
en las tres (control positivo: el instrumento lee valores, no ceros).
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
VISTAS = ["index.html", "diario.html", "mosaico.html"]

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")

_JS = r"""
const fs = require('fs'), path = require('path');
const IN = JSON.parse(fs.readFileSync(0, 'utf8'));
function extraer(src, nombre) {
  const i = src.search(new RegExp('function\\s+' + nombre + '\\s*\\('));
  if (i < 0) throw new Error('no encontre function ' + nombre);
  let j = src.indexOf('{', i), d = 0;
  for (let k = j; k < src.length; k++) {
    if (src[k] === '{') d++;
    else if (src[k] === '}') { d--; if (d === 0) return src.slice(i, k + 1); }
  }
  throw new Error('no cerro ' + nombre);
}
function constante(src, nombre) {
  const m = src.match(new RegExp('const ' + nombre + '\\s*=\\s*([^;]+);'));
  if (!m) throw new Error('no encontre const ' + nombre);
  return m[0];
}
const CambioDetector = require(path.join(IN.front, 'cambio_detector.js'));
const out = {};
for (const vista of IN.vistas) {
  const src = fs.readFileSync(path.join(IN.front, vista), 'utf8');
  const diario = vista === 'diario.html';
  const consts = ['F5_R_CORE_KM', 'F5_BT_EXT_K'].concat(diario ? ['INNER_RADIUS_KM'] : []);
  const fns = ['_havKm', 'mirovaEqVrp', 'f5CoreMagnitude', 'mirovaEqVrpCore', 'isCirrusArtifact', 'isDiffuseFieldArtifact',
               'isThermalArtifact', 'isValidDetection'].concat(vista === 'index.html' ? ['mirovaEqVrpDisplay'] : ['eqVrpDisplay']);
  const codigo = 'let includeFarDistance = false; const USE_F5_CORE = true;\n' + consts.map(c => constante(src, c)).join('\n') +
    '\n' + fns.map(n => extraer(src, n)).join('\n') + '\nreturn {mirovaEqVrp, mirovaEqVrpCore, isThermalArtifact, isValidDetection, ' +
    (vista === 'index.html' ? 'mirovaEqVrpDisplay' : 'eqVrpDisplay') + '};';
  const F = new Function('CambioDetector', codigo)(CambioDetector);
  const arg = diario ? IN.volcan : IN.inner;
  out[vista] = IN.casos.map(r => {
    const det = F.mirovaEqVrp(r, arg, false), core = F.mirovaEqVrpCore(r, arg, false);
    // Cifras del período: diario.eqVrpDisplay; index, el eqVrp de renderDetail filtrado por isValidDetection; mosaico,
    // su eqVrpDisplay (ya saca el artefacto) con el mismo filtro.
    const periodo = diario ? F.eqVrpDisplay(r, arg)
      : !F.isValidDetection(r) ? 0
      : vista === 'index.html' ? (F.isThermalArtifact(r, arg) ? 0 : F.mirovaEqVrpDisplay(r, arg, false))
      : F.eqVrpDisplay(r, arg);
    return [det, core, periodo];
  });
}
process.stdout.write(JSON.stringify(out));
"""


def _correr(casos, volcan="NevadosDeChillan", inner=5):
    datos = {"front": str(FRONT), "vistas": VISTAS, "casos": casos, "volcan": volcan, "inner": inner}
    r = subprocess.run(["node", "-e", _JS], input=json.dumps(datos), capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout)


def _pc(vrp, dist=1.0):
    return {"vrp_mw": vrp, "centroid_dist_km": dist, "n_pixels": 2, "centroid_lat": -36.86, "centroid_lon": -71.38}


# (nombre, record, valor esperado de mirovaEqVrp). Sensor MODIS para que el núcleo F5' no actúe (sólo VIIRS 375 K).
CASOS = [
    ("normal_30mw", {"sensor": "MODIS_AQUA", "vrp_mw": 30.0, "distance_class": "summit", "t_max_k": 330.0,
                     "primary_cluster": _pc(30.0)}, 30.0),
    ("cumulo_lejano", {"sensor": "MODIS_AQUA", "vrp_mw": 2.0, "distance_class": "far", "t_max_k": 330.0,
                       "primary_cluster": _pc(2.0, dist=12.0)}, 0.0),
    ("cumulo_fuera_del_radio", {"sensor": "MODIS_AQUA", "vrp_mw": 2.0, "distance_class": "summit", "t_max_k": 330.0,
                                "primary_cluster": _pc(2.0, dist=8.0)}, 0.0),
    ("cumulo_negativo", {"sensor": "MODIS_TERRA", "vrp_mw": 0, "distance_class": "summit", "t_max_k": 300.0,
                         "primary_cluster": _pc(-0.032)}, 0.0),
    ("cumulo_sobre_tope_sin_marca", {"sensor": "MODIS_AQUA", "vrp_mw": 60000.0, "distance_class": "summit",
                                     "t_max_k": 480.0, "primary_cluster": _pc(60000.0)}, 0.0),
    # Sin cúmulo (records anteriores a S27): index y mosaico no miran distance_class en este camino.
    ("sin_cumulo_tope_sin_marca", {"sensor": "MODIS_AQUA", "vrp_mw": 60000.0, "distance_class": "summit",
                                   "primary_cluster": None}, 0.0),
    ("sin_cumulo_tope_con_marca", {"sensor": "MODIS_AQUA", "vrp_mw": 60000.0, "distance_class": "summit",
                                   "primary_cluster": None, "vrp_exceeds_sanity_cap": True}, 60000.0),
    ("sin_cumulo_lejano", {"sensor": "MODIS_AQUA", "vrp_mw": 2.0, "distance_class": "far", "primary_cluster": None}, 2.0),
    ("sin_cumulo_solo_vrp_mir", {"sensor": "MODIS_AQUA", "vrp_mw": None, "vrp_mir_mw": 3.0,
                                 "primary_cluster": None}, 3.0),
    ("sin_cumulo_negativo", {"sensor": "MODIS_AQUA", "vrp_mw": -0.5, "primary_cluster": None}, 0.0),
]


@pytest.fixture(scope="module")
def res():
    return _correr([c[1] for c in CASOS])


@pytest.mark.parametrize("i", range(len(CASOS)), ids=[c[0] for c in CASOS])
def test_las_tres_copias_dan_lo_mismo(res, i):
    nombre, _r, esperado = CASOS[i]
    got = {v: res[v][i] for v in VISTAS}
    for v in VISTAS:
        det, core, _per = got[v]
        assert det == pytest.approx(esperado), (nombre, v, got)
        assert core == pytest.approx(esperado), (nombre, v, got)


def test_ninguna_copia_devuelve_negativo(res):
    for v in VISTAS:
        for (nombre, _r, _e), fila in zip(CASOS, res[v]):
            assert min(fila) >= 0, (v, nombre, fila)


@pytest.mark.parametrize("i", range(len(CASOS)), ids=[c[0] for c in CASOS])
def test_diario_cuenta_lo_mismo_que_el_detalle_de_index(res, i):
    """La cifra del período de diario (eqVrpDisplay) es la del detalle de index para el mismo record."""
    assert res["diario.html"][i][2] == pytest.approx(res["index.html"][i][2]), (CASOS[i][0], res["diario.html"][i],
                                                                               res["index.html"][i])


def test_record_real_de_chillan_negativo_da_cero():
    d = json.loads((RAIZ / "data" / "mirova_equivalent" / "NevadosDeChillan.json").read_text(encoding="utf-8"))
    recs = [r for r in d["records"] if r.get("datetime_utc", "").startswith("2025-11-18 03:00")
            and r.get("sensor") == "MODIS_TERRA"]
    assert len(recs) == 1, len(recs)
    r = recs[0]
    assert r["primary_cluster"]["vrp_mw"] < 0, r["primary_cluster"]["vrp_mw"]   # control: el dato sigue negativo
    out = _correr([r])
    for v in VISTAS:
        assert out[v][0] == [0, 0, 0], (v, out[v][0])
