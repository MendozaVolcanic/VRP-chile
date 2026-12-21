# -*- coding: utf-8 -*-
"""S230 (fase 2): marca «sin réplica» en la barra «Últimas detecciones» y en el globo del punto del mapa general.

POR QUÉ. De las 36 detecciones publicadas de 1 MW o más en los preliminares, sólo una se repite en otra pasada de la
misma noche. Un foco real dura horas; un artefacto, una pasada. La marca la calcula al desplegar
scripts/build_marcas_preliminares.py (data/marcas_preliminares.json, clave «volcán|datetime_utc|sensor»); el tablero sólo
la lee, para que haya un solo criterio. Si el archivo no carga, no se marca nada. Sólo display: el orden de la barra
(S225, tests/test_barra_ultimas_detecciones_s225.py), los valores y el nivel no cambian.

QUÉ FIJA: (1) sinReplica sólo con la clave exacta y sin_replica === true, nunca en los 11; (2) cargarMarcas da null si
falla, sin lanzar; (3) buildAlertSummary pinta la marca sin tocar ultimasDeteccionesBarra; (4) el globo del punto la
lleva; (5) la carga pide el archivo una vez y repinta barra y puntos; (6) textos limpios.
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
requiere_node = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")


def _node(js):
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
def test_sin_replica_solo_con_la_clave_exacta():
    J = {"detecciones": {
        "Antuco|2026-12-19T05:42:00|VIIRS_NOAA21": {"sin_replica": True},
        "Antuco|2026-12-18T05:42:00|VIIRS_NOAA21": {"sin_replica": False},
        "Lascar|2026-12-19T05:42:00|VIIRS_NOAA21": {"sin_replica": True}}}
    casos = [
        ["Antuco", "2026-12-19T05:42:00", "VIIRS_NOAA21", "sombra_34"],   # marca
        ["Antuco", "2026-12-18T05:42:00", "VIIRS_NOAA21", "sombra_34"],   # se repitió
        ["Antuco", "2026-12-19T05:42:00", "VIIRS_NOAA20", "sombra_34"],   # otro sensor: clave ausente
        ["Antuco", "2026-12-20T05:42:00", "VIIRS_NOAA21", "sombra_34"],   # más nueva que el despliegue
        ["Lascar", "2026-12-19T05:42:00", "VIIRS_NOAA21", None],          # los 11 nunca
    ]
    out = _node("const E = require(" + json.dumps(str(MOD)) + "); const J = " + json.dumps(J) + ";"
                "const C = " + json.dumps(casos) + ";"
                "process.stdout.write(JSON.stringify(C.map(([n, t, s, f]) => E.sinReplica(J, {name: n, fuente: f || undefined}, {datetime_utc: t, sensor: s}))"
                ".concat([E.sinReplica(null, {name: 'Antuco', fuente: 'sombra_34'}, {datetime_utc: 'x', sensor: 'y'})])));")
    assert out == [True, False, False, False, False, False]


@requiere_node
def test_cargar_marcas_falla_en_silencio():
    js = ("const E = require(" + json.dumps(str(MOD)) + ");"
          "global.fetch = () => Promise.reject(new Error('red'));"
          "E.cargarMarcas('x').then(J => { global.fetch = () => Promise.resolve({ok: false, status: 404});"
          "  return E.cargarMarcas('y').then(K => process.stdout.write(JSON.stringify([J, K]))); });")
    assert _node(js) == [None, None]


@requiere_node
def test_cargar_marcas_pide_una_vez():
    js = ("const E = require(" + json.dumps(str(MOD)) + "); let n = 0;"
          "global.fetch = () => { n++; return Promise.resolve({ok: true, json: () => Promise.resolve({detecciones: {}})}); };"
          "Promise.all([E.cargarMarcas('u'), E.cargarMarcas('u')]).then(([a, b]) => process.stdout.write(JSON.stringify([n, !!a, a === b])));")
    assert _node(js) == [1, True, True]


def test_barra_pinta_la_marca_sin_tocar_el_orden():
    barra = _fuente(IDX, "buildAlertSummary")
    assert re.search(r"\bEP\.sinReplica\(EP\.marcas, v, det\)", barra) and "ab-sin-replica" in barra
    orden = _fuente(IDX, "ultimasDeteccionesBarra")
    assert "Replica" not in orden and "replica" not in orden, "el orden de S225 no debe depender de la marca"


def test_globo_del_punto_lleva_la_marca():
    capa = _fuente(IDX, "updateHotspotLayer")
    # S231: el globo pinta todas las marcas con htmlMarcas, que incluye «sin réplica» (prueba en test_preliminares_fase3_s231.py)
    assert "EvaluacionPreliminares.htmlMarcas(" in capa


def test_la_carga_pide_el_archivo_y_repinta():
    assert re.search(r'EvaluacionPreliminares\.cargarMarcas\(BASE_PATH \+ "data/marcas_preliminares\.json"\)', IDX)
    m = re.search(r'cargarMarcas\(BASE_PATH[^\n]*?\.then\([^\n]*?buildAlertSummary\(\)[^\n]*?updateHotspotLayer\(\)', IDX, re.S)
    assert m, "al llegar las marcas hay que repintar la barra y los puntos"


def test_textos_limpios():
    src = MOD.read_text(encoding="utf-8")
    assert "\u2014" not in src and "\u2013" not in src
    assert not re.search(r"\bpico\b", src, re.I)
