# -*- coding: utf-8 -*-
"""S221: el mosaico muestra los 53 volcanes activos, no sólo los 11 del NRT, con la lista de index.html.

POR QUÉ. El mosaico es la vista de un vistazo de todo el sistema, pero traía los 11 volcanes del NRT de 2 h escritos a
mano y decía «11 volcanes Tier A»; los 42 que procesa una vez al día la sombra (data/sombra_34, misma vía «código
MIROVA», sin MIROVA con qué comparar) sólo se veían en index.html. Una segunda lista a mano, además, se desfasa de la de
index (ya pasó: la de index creció de 34 a 42 preliminares). Ahora la lista vive en un solo lugar, frontend/volcanes.js,
que leen index.html y mosaico.html; los 42 van en una sección propia con el mismo rótulo de serie preliminar que usa
index, y se puede pedir ver sólo los 11 (selector o ?volcanes=11 en la URL), que es la vista que ya se usaba para
capturar. Sólo display: ningún valor, nivel ni detección cambia.

QUÉ FIJA:
(1) volcanes.js: VOLCANOES son los 53 activos de volcanoes.yaml (11 con MIROVA y 42 de la sombra), en orden norte a
    sur, y Olca-Paruma y Putana quedan fuera; index.html ya no declara la lista y carga el módulo antes de usarla.
(2) mosaico.html no tiene lista a mano: la toma de VOLCANOES; sin ?volcanes=11 muestra los 53 (los 11 primero, después
    los 42 norte a sur) y con él, sólo los 11.
(3) La sombra se lee de la misma dirección que en index.html y sin referencia de MIROVA; los 11, como siempre.
(4) El rótulo de serie preliminar es el de index.html; la frescura de la sombra tolera 40 h, como en index.html.
(5) Los textos del mosaico no dicen «11 volcanes Tier A» escrito a mano y las cuentas salen de la lista.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main fallan (1) a (5): no hay
volcanes.js y el mosaico trae su lista. (2) ¿Y si la carga muriera? `_node` exige returncode 0 y cada función se extrae
del texto real: si no está, la prueba cae.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MOS = (FRONT / "mosaico.html").read_text(encoding="utf-8")
IDX = (FRONT / "index.html").read_text(encoding="utf-8")

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="las vistas se prueban con node")


def _fuente(src, nombre):
    m = re.search(r"\n(?:async )?function " + re.escape(nombre) + r"\(", src)
    if not m:
        raise AssertionError("no encontré " + nombre)
    i = src.index("{", m.end())
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start() + 1:j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def _linea(src, inicio):
    m = re.search(r"^" + re.escape(inicio) + r"[^\n]*", src, re.M)
    if not m:
        raise AssertionError("no encontré " + inicio)
    return m.group(0)


def _node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _requerir_volcanes():
    return "const {VOLCANOES_ALL, VOLCANOES} = require(" + json.dumps(str(FRONT / "volcanes.js")) + ");\n"


def test_volcanes_js_son_los_53_activos_del_yaml():
    o = _node(_requerir_volcanes() + """process.stdout.write(JSON.stringify({
  todos: VOLCANOES_ALL.length, act: VOLCANOES.map(v => [v.name, v.lat, !!v.hasMirova, v.fuente || null, v.inner_radius_km])}));""")
    yml = [v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]
           if v.get("active", True)]
    act = o["act"]
    assert len(act) == len(yml) == 53
    assert {a[0] for a in act} == {v["name"] for v in yml}
    assert {a[0] for a in act if a[2]} == {v["name"] for v in yml if v.get("mirova_monitored")}
    assert sum(1 for a in act if a[2]) == 11 and sum(1 for a in act if a[3] == "sombra_34") == 42
    assert all(a[3] == "sombra_34" for a in act if not a[2])
    assert [a[1] for a in act] == sorted((a[1] for a in act), reverse=True)        # norte a sur
    assert "OlcaParuma" not in {a[0] for a in act} and "Putana" not in {a[0] for a in act}
    # los 11 con el radio de cumbre de volcanoes.yaml (el mosaico los usaba escritos a mano)
    radios = {v["name"]: v["inner_radius_km"] for v in yml if v.get("mirova_monitored")}
    assert {a[0]: a[4] for a in act if a[2]} == radios


def test_index_carga_la_lista_del_modulo_y_no_la_declara():
    assert "const VOLCANOES_ALL = [" not in IDX and "\nconst VOLCANOES = " not in IDX
    m = re.search(r'<script src="volcanes\.js"></script>', IDX)
    assert m, "index.html no carga volcanes.js"
    assert m.start() < IDX.index("<script>\n")                     # antes del script principal que usa VOLCANOES


def test_mosaico_sin_lista_a_mano():
    assert re.search(r'<script src="volcanes\.js"></script>', MOS)
    assert not re.search(r'\{\s*name:\s*"Isluga"', MOS), "el mosaico sigue con una lista escrita a mano"
    assert "const TIER_A = VOLCANOES.filter(" in MOS and "const PRELIMINARES = VOLCANOES.filter(" in MOS


def _previo_mosaico(query):
    return (_requerir_volcanes()
            + "const window = {location: {search: " + json.dumps(query) + "}};\n"
            + _linea(MOS, "const TIER_A = VOLCANOES.filter(") + "\n"
            + _linea(MOS, "const PRELIMINARES = VOLCANOES.filter(") + "\n"
            + _fuente(MOS, "soloLosOnce") + "\n" + _fuente(MOS, "volcanesVisibles") + "\n")


def test_por_defecto_los_53_y_con_volcanes_11_solo_los_11():
    js = "process.stdout.write(JSON.stringify(volcanesVisibles().map(v => [v.name, v.fuente || null, v.lat])));"
    todos = _node(_previo_mosaico("") + js)
    once = _node(_previo_mosaico("?volcanes=11") + js)
    otro = _node(_previo_mosaico("?dias=90&volcanes=11") + js)
    assert len(todos) == 53 and len(once) == 11 and len(otro) == 11
    assert all(f is None for _, f, _ in todos[:11]) and all(f == "sombra_34" for _, f, _ in todos[11:])
    assert [x[2] for x in todos[11:]] == sorted((x[2] for x in todos[11:]), reverse=True)
    assert [x[0] for x in once] == [x[0] for x in todos[:11]]
    assert once[0][0] == "Isluga" and once[-1][0] == "Chaiten"


def test_la_sombra_se_lee_como_en_index_y_sin_mirova():
    base_idx = _linea(IDX, "const SOMBRA_34_BASE = ")
    assert _linea(MOS, "const SOMBRA_34_BASE = ") == base_idx
    o = _node(_requerir_volcanes() + base_idx + "\n" + """
const pedidos = [];
const allData = {};
const BASE_PATH = '', PLAZO_RESPUESTA_MS = 1, PLAZO_HISTORIA_MS = 2, FALLA_PLAZO = 'plazo', PERIODO = null;
const Periodo = {necesitaHistoria: () => false};
const window = {};
async function leerJSON(url) { pedidos.push(url); return {datos: {records: [], updated: null}, falla: null}; }
""" + _fuente(MOS, "esPreliminar") + "\n" + _fuente(MOS, "loadVolcano") + """
(async () => {
  await loadVolcano(VOLCANOES.find(v => v.name === 'Osorno'));
  const a = pedidos.splice(0);
  await loadVolcano(VOLCANOES.find(v => v.name === 'Villarrica'));
  process.stdout.write(JSON.stringify({sombra: a, once: pedidos}));
})();""")
    assert o["sombra"] == ["https://raw.githubusercontent.com/MendozaVolcanic/VRP-chile/main/data/sombra_34/Osorno.json"]
    assert "data/mirova_equivalent/Villarrica_recent.json" in o["once"] and "data/mirova/Villarrica.json" in o["once"]


def test_rotulo_preliminar_y_frescura_de_la_sombra():
    assert _linea(MOS, "const ROTULO_PRELIMINAR = ").split(";")[0] == _linea(IDX, "const ROTULO_PRELIMINAR = ").split(";")[0]
    o = _node("const Date0 = Date.parse('2026-12-12T12:00:00Z'); Date.now = () => Date0;\n"
              "function parseUtcMs(s) { return Date.parse(s.replace(' ', 'T') + ':00Z'); }\n"
              + _fuente(MOS, "monitoringFreshness") + """
const r = [{datetime_utc: '2026-12-10 23:00'}];   // 37 h antes
process.stdout.write(JSON.stringify({once: monitoringFreshness(r).cls, sombra: monitoringFreshness(r, 40).cls}));""")
    assert o == {"once": "mon-lagging", "sombra": "mon-fresh"}
    assert "monitoringFreshness(records, esPreliminar(v) ? 40 : 30)" in MOS


def test_textos_sin_once_a_mano():
    for t in ("11 volcanes Tier A", "Mosaico panorámico Tier A"):
        assert t not in MOS, t
    assert "<title>VRP Chile: Mosaico panorámico</title>" in MOS
    assert 'id="volcanes-sel"' in MOS
    assert "\u2014" not in _fuente(MOS, "volcanesVisibles") and "\u2014" not in _fuente(MOS, "textoCabeceraMosaico")
    o = _node(_previo_mosaico("") + _fuente(MOS, "textoCabeceraMosaico") + """
const t = textoCabeceraMosaico(false), u = textoCabeceraMosaico(true);
process.stdout.write(JSON.stringify({t, u}));""")
    # S225: la cabecera ya no desglosa «11 con MIROVA y 42 preliminares» (los preliminares van marcados en su sección)
    # S239: ni la cuenta ni el orden, que están escritos en los dos selectores de al lado
    assert o["t"] == o["u"] == "Mosaico", o


# ── Verificador del PR (S221): la tarjeta de un preliminar, los avisos sólo con los 11, refresco y secciones ─────────
# San Pedro, data/sombra_34/SanPedro.json de origin/main, 2026-12-12 06:12 UTC VIIRS_NOAA21: la sombra no trae
# distance_class; el cúmulo está a 2,655 km (dentro de los 5 km de la cumbre de la sombra) y publica 1,426 MW en
# index.html. Sin derivar la clase, el mosaico la mostraba «sin anomalía». Aquí con la hora corrida a 6 h antes del
# reloj del arnés (2026-11-25 07:00 UTC), para que caiga en la ventana de 48 h; sigue siendo de noche en San Pedro.
SAN_PEDRO = {
    "sensor": "VIIRS_NOAA21", "triggered_test1": False, "vrp_vent_mw": 0.0, "via_codigo_mirova": True,
    "n_anomalous_pixels": 2, "vrp_mw": 1.426, "t_max_k": 300.08, "distance_class": None,
    "anomaly_pixels": [{"lat": -21.86859, "lon": -68.4034, "dist_km": 2.74, "bt_k": 292.94, "fila": 60, "col": 63},
                       {"lat": -21.86858, "lon": -68.39977, "dist_km": 2.58, "bt_k": 300.08, "fila": 60, "col": 64}],
    "t_bg_k": 268.66,
    "primary_cluster": {"vrp_mw": 1.426, "n_pixels": 2, "centroid_lat": -21.86859, "centroid_lon": -68.40158,
                        "centroid_dist_km": 2.655, "single_pixel_mode": False},
    "hotspot_lat": -21.86858, "hotspot_lon": -68.39977, "hotspot_dist_km": 2.577, "final_hotspot_lat": -21.86859,
    "final_hotspot_lon": -68.40158, "final_hotspot_dist_km": 2.655, "final_hotspot_source": "codigo_mirova",
    "sensor_zenith_deg": 45.57, "sensor_azimuth_deg": -82.8, "solar_zenith_deg": 128.28, "solar_azimuth_deg": 148.79,
    "granule": "VJ202IMG_NRT.A2026346.0612.021.2026346075607.nc", "product_version": "nrt",
    "datetime_utc": "2026-11-25 01:00"}


def test_derivar_clase_sombra_es_la_de_index():
    assert _fuente(MOS, "derivarClaseSombra") == _fuente(IDX, "derivarClaseSombra")
    radio = lambda s: re.search(r"^const RADIO_CUMBRE_SOMBRA_KM = (\d+(?:\.\d+)?);", s, re.M).group(1)
    assert radio(MOS) == radio(IDX)
    assert "if (sombra) derivarClaseSombra(allData[v.name].records);" in MOS


def _arnes(casos, datos_extra=None):
    import importlib.util
    spec = importlib.util.spec_from_file_location("arnes_r4fef", RAIZ / "tests" / "test_tablero_falla_de_carga_r4fef.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    # cuántas lecturas pidió a la sombra (con ?volcanes=11 no debe pedir ninguna)
    js = m.HARNESS.replace("const out = { rechazo, termino,",
                           "const out = { nSombra: estado.peticiones.filter(u => /sombra_34\\//.test(u)).length, "
                           "secOculta: P.doc.getElementById('seccion-preliminares').hidden, rechazo, termino,", 1)
    assert "nSombra" in js
    if datos_extra:
        # la sombra de un volcán con records propios (el arnés sirve siempre una pasada sin calor)
        js = js.replace("function cuerpo(u, estado) {", "function cuerpo(u, estado) {\n  for (const [pat, d] of "
                        "Object.entries(IN.extra || {})) if (new RegExp(pat).test(u)) return JSON.stringify(d);", 1)
        assert "IN.extra" in js
    datos = {"front": str(FRONT), "ahora": "2026-11-25T07:00:00Z", "casos": casos, "extra": datos_extra or {}}
    r = subprocess.run(["node", "-e", js], input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8",
                       timeout=600)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_las_secciones_y_el_valor_de_un_preliminar():
    # la sombra de San Pedro, más nueva que los 11 (06:59 contra 06:00): la cabecera debe seguir con la de los 11
    extra = {r"sombra_34/SanPedro\.json": {"updated": "2026-11-25T06:59:00Z", "records": [SAN_PEDRO]}}
    o = _arnes({
        "todos": dict(pagina="mosaico.html", grid="mosaico", mirar=["Llaima"]),
        "seccion": dict(pagina="mosaico.html", grid="mosaico-34", mirar=["San Pedro", "Taapaca"]),
        "once": dict(pagina="mosaico.html", grid="mosaico", mirar=["Llaima"], search="?volcanes=11"),
        "once34": dict(pagina="mosaico.html", grid="mosaico-34", mirar=[], search="?volcanes=11"),
    }, extra)
    for k in ("todos", "seccion", "once", "once34"):
        assert o[k]["rechazo"] is None and not o[k]["errores"], (k, o[k]["rechazo"], o[k]["errores"])
    assert o["todos"]["tarjetas"] == 11 and o["seccion"]["tarjetas"] == 42       # los 11 arriba, los 42 en su sección
    assert o["once"]["tarjetas"] == 11 and o["once34"]["tarjetas"] == 0          # ?volcanes=11: sin la sección
    assert o["todos"]["nSombra"] == 42 and o["once"]["nSombra"] == 0             # ni baja la sombra si no se ve
    assert o["once"]["secOculta"] is True and o["todos"]["secOculta"] is False   # ni muestra el título de la sección
    sp = o["seccion"]["porVolcan"]["San Pedro"]
    assert "1,4" in sp and "Sin anomalía" not in sp, sp                          # la tarjeta publica el cúmulo de la cumbre
    assert "Preliminar" in sp and "paridad" not in sp                            # S239: el resto, en el globo
    assert 'title: ROTULO_PRELIMINAR + ". " + TXT_PRELIMINAR' in _fuente(MOS, "renderMosaico")
    assert "Sin anomalía" in o["seccion"]["porVolcan"]["Taapaca"]                # control: el arnés sin calor
    # S253: con el dato de los 11 al día (1 h) la cabecera no escribe la fecha; que sigue mirando sólo a los 11 lo fija
    # test_avisos_y_refresco_solo_con_los_11.
    assert "Dato al" not in o["todos"]["cabecera"], o["todos"]["cabecera"]


def test_avisos_y_refresco_solo_con_los_11():
    # el aviso «sin noche» y el banner de MIROVA atrasado siguen leyendo TIER_A; el refresco relee los 42 cada 6 h
    assert "CoberturaTablero.pintarSinNoche(document, () => TIER_A.map(" in MOS
    assert "const stamps = TIER_A.map(v => allData[v.name])" in MOS
    o = _node(_previo_mosaico("") + _linea(MOS, "let _prelimLeidosMs = ") + "\n" + _linea(MOS, "const REFRESCO_PRELIMINARES_MS = ")
              + "\n" + _fuente(MOS, "volcanesARefrescar") + """
const h = 3600 * 1000, t0 = 100 * h;
const a = volcanesARefrescar(t0).length, b = volcanesARefrescar(t0 + 15 * 60 * 1000).length,
      c = volcanesARefrescar(t0 + 6 * h).length;
process.stdout.write(JSON.stringify([a, b, c]));""")
    assert o == [53, 11, 53]
    once = _node(_previo_mosaico("?volcanes=11") + _linea(MOS, "let _prelimLeidosMs = ") + "\n"
                 + _linea(MOS, "const REFRESCO_PRELIMINARES_MS = ") + "\n" + _fuente(MOS, "volcanesARefrescar")
                 + "\nprocess.stdout.write(JSON.stringify(volcanesARefrescar(1e12).length));")
    assert once == 11
