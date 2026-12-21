# -*- coding: utf-8 -*-
"""S231: clase de cada preliminar desde data/marcas_preliminares.json, marcas por detección y aviso fijo de Longaví.

POR QUÉ. La evaluación de S230 era una foto (tabla fija en frontend/evaluacion_preliminares.js). El guion
scripts/build_marcas_preliminares.py la recalcula en cada despliegue con los mismos criterios, así que la tarjeta toma la
clase de ahí y cae a la tabla fija si el archivo no carga. Por detección, el globo del punto dice además si cae sobre agua,
si es un píxel del borde del barrido o si es VIIRS 750 sin respaldo de la banda de 375 m. En Nevado de Longaví las
lejanas de verano son incendios forestales, lo que el guion no puede ver: la tarjeta lo dice siempre. Aprobado por
Nicolás el 2026-12-21. Sólo display: la barra «Últimas detecciones» (S225) no cambia.

QUÉ FIJA: (1) evaluacionDe usa la clase del JSON si es conocida y la tabla fija si no; (2) «sin_publicadas» tiene texto
propio; (3) marcasDeteccion da las cuatro marcas sólo con la clave exacta y nunca en los 11; (4) avisoFijoDe sólo en
Longaví; (5) index y mosaico pasan las marcas, repintan al llegar y muestran el aviso; los globos usan htmlMarcas;
(6) textos limpios.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MOD = FRONT / "evaluacion_preliminares.js"
IDX = (FRONT / "index.html").read_text(encoding="utf-8")
MOS = (FRONT / "mosaico.html").read_text(encoding="utf-8")
requiere_node = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")

J = {"calculado_utc": "2026-12-21 02:50",
     "volcanes": {"MochoChoshuenco": {"clase": "aislada"}, "Taapaca": {"clase": "sin_publicadas"},
                  "Antuco": {"clase": "clase_que_no_existe"}, "Lascar": {"clase": "volcanico"}},
     "detecciones": {
         "Antuco|2026-12-19 05:42|VIIRS_NOAA21_750": {"agua": True, "borde": True, "sin_replica": True, "v750_sin_banda_i": True},
         "Antuco|2026-12-18 05:42|VIIRS_NOAA21": {"agua": False, "borde": False, "sin_replica": False, "v750_sin_banda_i": None},
         "Lascar|2026-12-19 05:42|VIIRS_NOAA21": {"agua": True, "borde": True, "sin_replica": True, "v750_sin_banda_i": True}}}


def _node(cuerpo):
    js = "const E = require(" + json.dumps(str(MOD)) + "); const J = " + json.dumps(J) + ";" + cuerpo
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _fuente(src, nombre):
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    assert m, "no encontré " + nombre
    i = src.index(") {", m.end()) + 2
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


@requiere_node
def test_clase_del_json_y_caida_a_la_tabla_fija():
    out = _node(
        "const P = n => ({name: n, fuente: 'sombra_34'});"
        "const f = (v, K) => { const e = E.evaluacionDe(v, K); return e && [e.clase, e.corto, /2026-12-21 02:50/.test(e.largo)]; };"
        "process.stdout.write(JSON.stringify([f(P('MochoChoshuenco'), J), f(P('MochoChoshuenco'), null), f(P('Taapaca'), J),"
        " f(P('Antuco'), J), f(P('Callaqui'), J), f({name: 'Lascar'}, J)]));")
    assert out[0] == ["aislada", "Detecciones sueltas", True]          # recalculada
    assert out[1] == ["fuente_dudosa", "Fuente repetida, sin confirmar", False]   # sin archivo: la foto de S230
    assert out[2][0] == "sin_publicadas" and out[2][1] == "Sin detecciones publicadas" and out[2][2]
    assert out[3][0] == "aislada" and out[3][2] is False               # clase desconocida: tabla fija
    assert out[4][0] == "fuente_dudosa" and out[4][2] is False         # volcán ausente del JSON: tabla fija
    assert out[5] is None                                              # los 11, nunca


@requiere_node
def test_marcas_por_deteccion():
    out = _node(
        "const A = {name: 'Antuco', fuente: 'sombra_34'};"
        "const m = (v, t, s) => E.marcasDeteccion(J, v, {datetime_utc: t, sensor: s}).map(x => x.clave);"
        "process.stdout.write(JSON.stringify([m(A, '2026-12-19 05:42', 'VIIRS_NOAA21_750'), m(A, '2026-12-18 05:42', 'VIIRS_NOAA21'),"
        " m(A, '2026-12-20 05:42', 'VIIRS_NOAA21'), m({name: 'Lascar'}, '2026-12-19 05:42', 'VIIRS_NOAA21'),"
        " E.marcasDeteccion(null, A, {datetime_utc: '2026-12-19 05:42', sensor: 'VIIRS_NOAA21_750'}).length,"
        " E.htmlMarcas(J, A, {datetime_utc: '2026-12-19 05:42', sensor: 'VIIRS_NOAA21_750'}).length > 0,"
        " E.htmlMarcas(J, A, {datetime_utc: '2026-12-18 05:42', sensor: 'VIIRS_NOAA21'})]));")
    assert out[0] == ["agua", "borde", "sin_replica", "v750_sin_banda_i"]
    assert out[1] == [] and out[2] == [] and out[3] == [] and out[4] == 0
    assert out[5] is True and out[6] == ""


@requiere_node
def test_aviso_fijo_solo_en_longavi():
    out = _node("process.stdout.write(JSON.stringify(['NevadoDeLongavi', 'Antuco', 'Lascar'].map(n => {"
                " const a = E.avisoFijoDe({name: n, fuente: n === 'Lascar' ? undefined : 'sombra_34'}); return a && a.corto; })));")
    assert out[0] and "incendio" in out[0].lower() and out[1] is None and out[2] is None


def test_paginas_pasan_las_marcas_repintan_y_avisan():
    for s in (IDX, MOS):
        assert "EvaluacionPreliminares.evaluacionDe(v, EvaluacionPreliminares.marcas)" in s
        assert "EvaluacionPreliminares.avisoFijoDe(v)" in s
    assert re.search(r'cargarMarcas\(BASE_PATH \+ "data/marcas_preliminares\.json"\)[^\n]*?buildCards\(\)', IDX)
    assert re.search(r'cargarMarcas\(BASE_PATH \+ "data/marcas_preliminares\.json"\)[^\n]*?renderMosaico\(\)', MOS)
    assert _fuente(IDX, "updateHotspotLayer").count("EvaluacionPreliminares.htmlMarcas(") == 1
    assert _fuente(IDX, "renderDetail").count("EvaluacionPreliminares.htmlMarcas(") == 1
    orden = _fuente(IDX, "ultimasDeteccionesBarra")
    assert "marcas" not in orden.lower(), "el orden de S225 no depende de las marcas"


def test_textos_limpios():
    src = MOD.read_text(encoding="utf-8")
    assert "\u2014" not in src and "\u2013" not in src
    assert not re.search(r"\bpico\b", src, re.I)
