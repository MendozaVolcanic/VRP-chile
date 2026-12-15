# -*- coding: utf-8 -*-
"""S226: el gráfico de la página del volcán muestra sólo lo de VRP Chile; la comparación con MIROVA en el tiempo vive en
comparacion.html (aprobado por Nicolás el 2026-12-14).

POR QUÉ. El panel «Evolución de la potencia radiada (VRP)» de index.html mezclaba nuestras pasadas con las series de
referencia de MIROVA («MIROVA MODIS (ref.)», «MIROVA VIIRS 750m (ref.)», «MIROVA VIIRS 375m (ref.)» y «MIROVA pasada
diurna (ref.)»), y el gráfico del período tenía además la pestaña «Comparar con MIROVA». El turno lee ese gráfico para
saber qué hace el volcán; la comparación con MIROVA es otra pregunta y queda en un solo lugar, con su selector de volcán
y sensor, y un enlace desde la página del volcán que lleva el volcán y el sensor en la URL.

QUÉ FIJA:
(1) index.html: ni la evolución (datosEvol, datasetsEvol, armarEvolucion) ni el gráfico del período (renderDetail) arman
    series de MIROVA, y la pestaña «Comparar con MIROVA» ya no existe. Las métricas contra MIROVA (computeMetrics,
    corroboración, aviso de referencias escasas) siguen: no son el gráfico.
(2) index.html: el enlace «Comparar con MIROVA →» lleva a comparacion.html con ?volcano= y &sensor= (sólo los 11 con
    MIROVA; los preliminares no tienen con qué compararse).
(3) comparacion.html carga Chart.js y frontend/comparacion_tiempo.js, y tiene el gráfico con selector de volcán y sensor.
(4) comparacion_tiempo.js (node): los datasets juntan nuestras noches publicadas y las alertas de MIROVA con los mismos
    rótulos y colores que tenía la página del volcán; respetan sensor, volcán, referencia y ventana; lee volcán y sensor
    de la URL; las bandas de clase son las de index.html (LEVELS, EVOL_EXTREMO_MW y EVOL_COLOR_LINEA).
(5) Los campos que lee el módulo existen en la salida de scripts/comparacion_via_k.py.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Antes del cambio (1), (2) y (3) caen (había series de
MIROVA, no había enlace ni módulo); (4) compara contra valores esperados con controles que cambian una sola cosa. (2) ¿Y
si la extracción muriera? `_fuente` lanza si no encuentra la función y `_node` exige returncode 0.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_tablero_evolucion_como_mirova_s184 import _const, _fuente  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
INDEX = FRONT / "index.html"
COMPARACION = FRONT / "comparacion.html"
MODULO = FRONT / "comparacion_tiempo.js"

necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _src():
    return INDEX.read_text(encoding="utf-8")


def _node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


# ── (1) La página del volcán no dibuja MIROVA ────────────────────────────────────────────────────────────────────────

def test_evolucion_sin_series_de_mirova():
    src = _src()
    for nombre in ["datosEvol", "datasetsEvol", "armarEvolucion"]:
        cuerpo = _fuente(src, nombre)
        for prohibido in ["mirovaRecords", "mirovaDiaOcr", "(ref.)", "puntosMirovaEvol", "mirovaDiaDataset", "mirovaNoche"]:
            assert prohibido not in cuerpo, (nombre, prohibido)
    # control: la evolución sigue armando nuestras series
    assert "for (const s of EVOL_SERIES)" in _fuente(src, "datasetsEvol")


def test_grafico_del_periodo_sin_series_de_mirova_ni_pestana():
    rd = _fuente(_src(), "renderDetail")
    for prohibido in ['label:"MIROVA', "label: \"MIROVA", "toMirovaDaily(", "toMirovaDiaPoints(", "mirovaDiaDataset(",
                      "buildComparisonData", '"Comparar con MIROVA"]', "sensorVisible.MIROVA"]:
        assert prohibido not in rd, prohibido
    assert 'const tabNames = ["VRP lineal", "VRP log", "Distancia", "VRE acumulada"];' in rd
    # nuestras barras siguen
    assert 'label:"MODIS", data:toDailyMax(modis, eqVrp)' in rd


def test_las_metricas_contra_mirova_siguen():
    rd = _fuente(_src(), "renderDetail")
    assert "computeMetrics(filtered, mFiltered, innerKm, includeFarDistance, d.mirovaPasadas)" in rd
    assert "corroboracionMirova(" in _src()


def test_leyenda_de_sensores_sin_mirova():
    sensores = _const(_src(), "SENSORS")
    assert '"MIROVA"' not in sensores and '"MODIS"' in sensores


# ── (2) El enlace a la comparación ───────────────────────────────────────────────────────────────────────────────────

def test_enlace_comparar_con_mirova():
    rd = _fuente(_src(), "renderDetail")
    texto = 'comparar.textContent = "Comparar con MIROVA →";'
    assert texto in rd
    assert re.search(r'"comparacion\.html\?volcano=" \+ encodeURIComponent\(v\.name\)', rd), "volcán en la URL"
    assert '"&sensor=" + detailSensor' in rd, "sensor en la URL"
    assert "if (v.hasMirova)" in rd[rd.index(texto) - 400:rd.index(texto)]   # los preliminares no tienen con qué compararse


# ── (3) comparacion.html ─────────────────────────────────────────────────────────────────────────────────────────────

def test_comparacion_tiene_el_grafico_por_volcan():
    html = COMPARACION.read_text(encoding="utf-8")
    assert 'src="comparacion_tiempo.js"' in html
    assert "chart.js@4.4.0" in html and "chartjs-adapter-date-fns" in html
    for id_ in ['id="ct-vol"', 'id="ct-sens"', 'id="ct-ref"', 'id="ct-vent"', 'id="ct-grafico"', 'id="vk-tiempo"']:
        assert id_ in html, id_
    assert "\u2014" not in html and "\u2013" not in html


# ── (4) El módulo ───────────────────────────────────────────────────────────────────────────────────────────────────

CAMPOS = ["vol", "sat", "b", "noche", "lab_tabla", "lab_comb", "prot_tabla", "prot_comb", "vrp_mirova",
          "via_pub", "via_vrp", "via_dc", "via_dmc", "k_pub", "k_vrp", "k_dc", "k_dmc", "k_fuente"]


def _fila(vol="Lascar", sat="MODIS_AQUA", b="MODIS", noche="2026-11-20", lab_t="pos", lab_c="pos", vm=2.0,
          vp=1, vv=1.5):
    return [vol, sat, b, noche, lab_t, lab_c, 0, 0, vm, vp, vv, "summit", 0.5, 1, 1.4, "summit", 0.5, "guardia"]


@necesita_node
def test_datasets_con_los_rotulos_de_la_pagina_del_volcan():
    noches = {"campos": CAMPOS, "filas": [
        _fila(),                                                             # MODIS: los dos
        _fila(b="VIIRS375", sat="VIIRS_NOAA20", vm=0.3, vv=0.2),             # 375: los dos
        _fila(b="VIIRS750", sat="VIIRS_NOAA21", lab_t=None, lab_c="pos", vm=0.8, vp=0),   # sólo OCR; la vía calla
        _fila(vol="Villarrica"),                                             # otro volcán
        _fila(noche="2025-01-01"),                                           # fuera de la ventana
        _fila(lab_t="neg", lab_c="neg", vm=None, noche="2026-11-21"),        # MIROVA no vio nada, la vía sí
    ]}
    js = "const M = require(" + json.dumps(str(MODULO)) + ");\n" + "const N = " + json.dumps(noches) + ";\n" + """
const AHORA = Date.parse("2026-12-14T12:00:00Z");
const f = ds => ds.map(d => [d.label, d.data.map(p => p.y), d.borderColor]);
const o = (x) => Object.assign({ vol: "Lascar", sensor: "COMB", ref: "tabla", dias: 30, ahoraMs: AHORA }, x);
const filas = M.filas(N);
console.log(JSON.stringify({
  comb: f(M.datasets(filas, o({}))),
  comb_ocr: f(M.datasets(filas, o({ ref: "combinado" }))),
  modis: f(M.datasets(filas, o({ sensor: "MODIS" }))),
  todo: f(M.datasets(filas, o({ dias: null, sensor: "MODIS" }))),
  x: M.datasets(filas, o({ sensor: "MODIS" }))[0].data[0].x,
}));
"""
    r = _node(js)
    assert r["comb"] == [["MODIS", [1.5, 1.5], "#ff8c00"], ["VIIRS 375m", [0.2], "#e91e63"],
                         ["MIROVA MODIS (ref.)", [2.0], "#ff8c00"], ["MIROVA VIIRS 375m (ref.)", [0.3], "#e91e63"]], r["comb"]
    # con el OCR entra la alerta de 750 que la tabla no tenía (control: cambia sólo la referencia)
    assert ["MIROVA VIIRS 750m (ref.)", [0.8], "#00bcd4"] in r["comb_ocr"]
    assert [d[0] for d in r["modis"]] == ["MODIS", "MIROVA MODIS (ref.)"]
    assert r["todo"][0][1] == [1.5, 1.5, 1.5], r["todo"]      # sin ventana entra la noche de 2025
    assert r["x"] == 1795176000000                            # 2026-11-20 12:00 UTC, como la franja noche a noche


@necesita_node
def test_parametros_de_la_url():
    js = "const M = require(" + json.dumps(str(MODULO)) + ");\n" + """
console.log(JSON.stringify([M.desdeUrl("?volcano=NevadosDeChillan&sensor=VIIRS375"), M.desdeUrl("?volcano=Lascar"),
  M.desdeUrl("?volcano=NoExiste&sensor=XX"), M.desdeUrl("")]));
"""
    r = _node(js)
    assert r[0] == {"vol": "NevadosDeChillan", "sens": "VIIRS375"}
    assert r[1] == {"vol": "Lascar", "sens": "COMB"}
    assert r[2] == {"vol": None, "sens": "COMB"} and r[3] == {"vol": None, "sens": "COMB"}


@necesita_node
def test_bandas_de_clase_iguales_a_las_de_index():
    src = _src()
    js_index = "\n".join([_const(src, "LEVELS"), _const(src, "EVOL_EXTREMO_MW"), _const(src, "EVOL_COLOR_LINEA"),
                          _fuente(src, "clasesEscalaEvol"), _fuente(src, "clasesGraficoEvol")])
    js = js_index + "\nconst M = require(" + json.dumps(str(MODULO)) + ");\n" + """
const fin = x => (x === Infinity ? "inf" : x);
const norm = l => l.map(c => [c.desde, fin(c.hasta), c.rotulo, c.color]);
console.log(JSON.stringify([norm(clasesGraficoEvol(LEVELS)), norm(M.CLASES)]));
"""
    idx, mod = _node(js)
    assert idx == mod, (idx, mod)


# ── (5) Los campos existen en la salida del script ───────────────────────────────────────────────────────────────────

def test_campos_del_modulo_en_el_script():
    script = (RAIZ / "scripts" / "comparacion_via_k.py").read_text(encoding="utf-8")
    modulo = MODULO.read_text(encoding="utf-8")
    usados = set(re.findall(r"\bn\.([a-z_]+)\b", modulo))
    assert usados, "el módulo no lee ningún campo (¿cambió la convención n.campo?)"
    for c in usados:
        assert '"%s"' % c in script.split("CAMPOS_NOCHE = ", 1)[1].split("]", 1)[0], c


# ── (6) Revisión del verificador de #1359 ────────────────────────────────────────────────────────────────────────────
# POR QUÉ. El JSON de comparación cubre noches desde el 2026-03-01: «Todo» y «Último año» no pueden dar a entender más.
# El texto de la sección prometía lo mismo que el gráfico del volcán, y es otra cosa: una marca por noche y satélite (el
# máximo de la noche), sólo de noche, sin distinguir el OCR en el símbolo. Una combinación sin datos (Copahue con MODIS)
# dejaba un gráfico vacío sin explicación.

@necesita_node
def test_inicio_de_las_noches_ventanas_y_eje():
    noches = {"campos": CAMPOS, "filas": [_fila(noche="2026-03-01"), _fila(noche="2026-11-20")]}
    js = "const M = require(" + json.dumps(str(MODULO)) + ");\n" + "const N = " + json.dumps(noches) + ";\n" + """
const AHORA = Date.parse("2026-12-14T12:00:00Z");
const ini = M.inicioNoches(M.filas(N));
console.log(JSON.stringify({ ini, vacio: M.inicioNoches([]),
  rot: [M.rotuloVentana(0, ini), M.rotuloVentana(365, ini), M.rotuloVentana(30, ini)],
  x: [M.ejeXMin(365, AHORA, ini), M.ejeXMin(30, AHORA, ini), M.ejeXMin(0, AHORA, ini)] }));
"""
    r = _node(js)
    assert r["ini"] == "2026-03-01" and r["vacio"] is None
    assert r["rot"] == ["Todo (noches desde el 2026-03-01)", "Último año (noches desde el 2026-03-01)", "Último mes"], r["rot"]
    t0 = 1772323200000                                   # 2026-03-01 00:00 UTC
    assert r["x"][0] == t0 and r["x"][2] == t0, r["x"]   # el eje no empieza antes de los datos
    assert r["x"][1] == 1794657600000, r["x"]            # último mes: 30 días antes de ahora (los datos lo cubren)


@necesita_node
def test_aviso_sin_datos_y_nota():
    js = "const M = require(" + json.dumps(str(MODULO)) + ");\n" + """
console.log(JSON.stringify([M.nota([], "2026-03-01"),
  M.nota([{ data: [1, 2] }, { mirova: true, data: [1] }], "2026-03-01")]));
"""
    vacio, lleno = _node(js)
    assert vacio.startswith("Sin noches con dato para este volcán y sensor en la ventana"), vacio
    assert "2026-03-01" in vacio
    assert lleno.startswith("2 noches-satélite con publicación nuestra y 1 con alerta de MIROVA"), lleno
    assert "noches desde el 2026-03-01" in lleno


def test_texto_de_la_seccion_honesto_y_aviso_cableado():
    html = COMPARACION.read_text(encoding="utf-8")
    sec = html[html.index('<section id="vk-tiempo">'):html.index("</section>", html.index('<section id="vk-tiempo">'))]
    assert "Lo que antes se veía" not in sec
    for frase in ["una marca por noche y satélite", "el máximo de la noche", "sólo de noche", "selector de referencia",
                  "desde marzo de 2026"]:
        assert frase in sec, frase
    mod = MODULO.read_text(encoding="utf-8")
    assert 'caja.style.display = ds.length ? "" : "none";' in mod   # sin datos: aviso en vez de un gráfico vacío
