# -*- coding: utf-8 -*-
"""S230: evaluación de la auditoría por volcán preliminar, mostrada bajo el rótulo «Preliminar».

QUÉ FIJA: (1) todo volcán preliminar de frontend/volcanes.js (VOLCANOES, fuente sombra_34) tiene evaluación (los no
listados caen en «aislada»); (2) Irruputuncu y Guallatiri son los únicos con calor volcánico respaldado; (3) ningún
volcán con MIROVA tiene evaluación; (4) toda clave de la tabla es un volcán preliminar (un nombre mal escrito caería en
«aislada» sin aviso); (5) los textos no tienen guiones largos ni la palabra retirada; (6) index.html y mosaico.html
cargan el módulo y lo muestran. Sólo display: no cambia ningún valor publicado.
"""
import json
import re
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"


def _node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _todas():
    return _node(
        "const E = require(" + json.dumps(str(FRONT / "evaluacion_preliminares.js")) + ");"
        "const {VOLCANOES} = require(" + json.dumps(str(FRONT / "volcanes.js")) + ");"
        "process.stdout.write(JSON.stringify(VOLCANOES.map(v => [v.name, v.fuente || null, E.evaluacionDe(v)])));")


def test_todo_preliminar_tiene_evaluacion_y_los_once_no():
    filas = _todas()
    assert sum(1 for _, f, _ in filas if f == "sombra_34") >= 40
    for nombre, fuente, ev in filas:
        if fuente == "sombra_34":
            assert ev and ev["clase"] in ("volcanico", "agua", "incendio_lejano", "fuente_dudosa", "aislada"), nombre
            assert ev["corto"] and ev["largo"], nombre
        else:
            assert ev is None, nombre


def test_solo_irruputuncu_y_guallatiri_respaldados():
    respaldados = sorted(n for n, f, ev in _todas() if ev and ev["clase"] == "volcanico")
    assert respaldados == ["Guallatiri", "Irruputuncu"]


def test_toda_clave_es_un_preliminar():
    claves = _node("process.stdout.write(JSON.stringify(Object.keys(require("
                   + json.dumps(str(FRONT / "evaluacion_preliminares.js")) + ").CLASE)));")
    preliminares = {n for n, f, _ in _todas() if f == "sombra_34"}
    assert set(claves) <= preliminares, set(claves) - preliminares


def test_textos_limpios():
    src = (FRONT / "evaluacion_preliminares.js").read_text(encoding="utf-8")
    assert "\u2014" not in src and "\u2013" not in src
    assert not re.search(r"\bpico\b", src, re.I)


def test_las_paginas_cargan_el_modulo_y_lo_muestran():
    idx = (FRONT / "index.html").read_text(encoding="utf-8")
    mos = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    for s in (idx, mos):
        assert '<script src="evaluacion_preliminares.js"></script>' in s
        assert "EvaluacionPreliminares.evaluacionDe(" in s
    assert "vc-evaluacion" in idx and "mc-evaluacion" in mos
    # el globo del mapa general también lo dice
    i = idx.index("function globoPreliminar(v)")
    j = idx.index("function ", i + 10)   # la función siguiente, misma línea o no
    assert "evaluacionDe" in idx[i:j]
