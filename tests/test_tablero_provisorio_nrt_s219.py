# -*- coding: utf-8 -*-
"""S219 (decisión 4 del bloque S219): marca de sólo display «provisorio (NRT)».

POR QUÉ. El sistema publica primero con el L1B rápido de NASA (NRT, minutos u horas después de la pasada) y
`pipeline/store.py` reemplaza el record cuando llega la versión definitiva (Standard, horas o días después). Al pasar a
Standard el valor puede moverse unos puntos (medido en S218: hasta 8 % por la geolocalización; 25,33 a 24,28 MW en una
alerta de Nevados de Chillán). El geólogo de turno tiene que saber qué dato todavía puede cambiar, sin un botón
NRT/Standard: cada pasada que no tiene su Standard lleva el rótulo, y el title explica qué significa.

CRITERIO (frontend/provisorio_nrt.js). Provisorio = `product_version` es un texto no vacío distinto de "standard". En
origin/main del 2026-12-11 los valores son sólo "nrt" y "standard" y ningún record de data/mirova_equivalent,
data/sombra_34 ni data/historia_34 viene sin el campo (conteo: D:/vrp-trabajo/temporales/s219/provisorio_nrt/
conteo_versiones.txt). Un record sin campo NO se marca: el rótulo afirmaría un origen que el record no dice.

QUÉ FIJA, ejecutando frontend/provisorio_nrt.js y funciones de index.html con node:
(1) esProvisorio marca "nrt" (y un valor desconocido distinto de standard) y no marca "standard", el campo ausente, null
    ni el texto vacío.
(2) Con dos records reales de Nevados de Chillán (MODIS Aqua): el NRT del 2026-11-23 07:40 (25,33 MW) se marca; el
    Standard del 2026-12-10 08:35 (41,035 MW), su control, no.
(3) La marca no escribe en el record (congelado en modo estricto).
(4) Rótulo, title y conteo del diario, con sus textos exactos.
(5) marcaProvisorio de index.html: el rótulo en la pasada NRT; null en la Standard.
(6) Las tres vistas cargan el módulo y lo usan: index en las dos ramas de la tabla de pasadas y en la tarjeta (nocturna
    y diurna), mosaico en la tarjeta, diario en el conteo del período.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cada prueba tiene su caso que no debe marcar; las
mutaciones a mano están en D:/vrp-trabajo/temporales/s219/provisorio_nrt/mutaciones_salida.txt. (2) ¿Y si la carga
muriera? `_node` exige returncode 0 y el módulo se carga con require: si falta el archivo, la prueba cae.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "provisorio_nrt.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _node(cuerpo, datos=None, previo=""):
    js = ("'use strict';\nconst P = require(" + json.dumps(str(MODULO)) + ");\n"
          "const DATOS = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n" + previo + cuerpo)
    r = subprocess.run(["node", "-e", js], input=json.dumps(datos), capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# Records reales de data/mirova_equivalent/NevadosDeChillan.json (origin/main del 2026-12-11), recortados a los campos
# que importan aquí, copiados para no depender del NRT vivo.
CHILLAN_NRT = {"sensor": "MODIS_AQUA", "datetime_utc": "2026-11-23 07:40", "product_version": "nrt",
               "vrp_mw": 25.33, "distance_class": "summit", "via_codigo_mirova": True}
CHILLAN_STD = {"sensor": "MODIS_AQUA", "datetime_utc": "2026-12-10 08:35", "product_version": "standard",
               "granule": "MYD021KM.A2026344.0835.061.2026344191709.hdf", "vrp_mw": 41.035,
               "distance_class": "summit", "via_codigo_mirova": True}


def test_criterio_y_su_control():
    base = {"sensor": "VIIRS_NOAA20_750", "datetime_utc": "2026-12-10 05:06", "vrp_mw": 1.0}
    casos = [
        dict(base, product_version="nrt"),        # marca
        dict(base, product_version="standard"),   # control: el mismo record en Standard
        dict(base, product_version="NRT"),        # mayúsculas: marca
        dict(base, product_version="Standard "),  # Standard con espacio: no marca
        dict(base, product_version="otra"),       # valor desconocido distinto de standard: marca
        dict(base),                               # sin campo: no marca (no hay de qué afirmar el origen)
        dict(base, product_version=None),         # null: no marca
        dict(base, product_version=""),           # vacío: no marca
        None,                                     # sin record
    ]
    o = _node("process.stdout.write(JSON.stringify(DATOS.map(r => P.esProvisorio(r))));", casos)
    assert o == [True, False, True, False, True, False, False, False, False]


def test_records_reales_de_chillan():
    o = _node("process.stdout.write(JSON.stringify(DATOS.map(r => P.esProvisorio(r))));", [CHILLAN_NRT, CHILLAN_STD])
    assert o == [True, False]


def test_no_escribe_en_el_record():
    o = _node("""
const r = Object.freeze(Object.assign({}, DATOS));
const antes = JSON.stringify(r);
P.esProvisorio(r);
process.stdout.write(JSON.stringify([antes === JSON.stringify(r)]));""", CHILLAN_NRT)
    assert o == [True]


def test_textos_para_el_operador():
    o = _node("process.stdout.write(JSON.stringify([P.ROTULO, P.TITULO, P.textoConteo(0), P.textoConteo(1), "
              "P.textoConteo(3), P.tituloConteo(2)]));")
    assert o[0] == "provisorio (NRT)"
    assert "Standard" in o[1] and "puede cambiar" in o[1] and "no cambia" in o[1]
    assert o[2] == ""
    assert o[3] == "1 detección provisoria (NRT)"
    assert o[4] == "3 detecciones provisorias (NRT)"
    assert "Standard" in o[5] and "puede cambiar" in o[5]
    for t in o:
        assert "\u2014" not in t and "\u2013" not in t


def _fuente(src, nombre):
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    if not m:
        raise AssertionError("no encontré " + nombre)
    i = src.index(") {", m.end()) + 2
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def _previo_index():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    return ("const ProvisorioNrt = P;\n"
            "function el(tag, cls) { return {tag, className: cls || '', textContent: '', title: ''}; }\n"
            + _fuente(src, "marcaProvisorio") + "\n")


def test_marca_de_index_en_la_pasada_nrt_y_no_en_su_control():
    o = _node("""
const [a, b] = DATOS.map(r => marcaProvisorio('marca-provisorio', r));
process.stdout.write(JSON.stringify([a && a.textContent, a && a.title === P.TITULO, a && a.className, b]));""",
              [CHILLAN_NRT, CHILLAN_STD], previo=_previo_index())
    assert o[0] == " · provisorio (NRT)" and o[1] is True and o[2] == "marca-provisorio"
    assert o[3] is None


def test_las_tres_vistas_cargan_y_usan_el_modulo():
    for vista in ("index.html", "diario.html", "mosaico.html"):
        src = (FRONT / vista).read_text(encoding="utf-8")
        assert re.search(r'<script src="provisorio_nrt\.js"></script>', src), vista
        assert "ProvisorioNrt." in src, vista
    idx = (FRONT / "index.html").read_text(encoding="utf-8")
    assert idx.count('marcaProvisorio("marca-provisorio", r)') == 2   # las dos ramas de la tabla de pasadas
    assert 'marcaProvisorio("vc-provisorio", det.rec)' in idx         # la tarjeta, detección nocturna
    assert 'marcaProvisorio("vc-provisorio", detDia.rec)' in idx      # la tarjeta, detección diurna
    mos = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    assert "ProvisorioNrt.esProvisorio(latestRec)" in mos
    dia = (FRONT / "diario.html").read_text(encoding="utf-8")
    assert re.search(r"detRecs\.filter\(r => ProvisorioNrt\.esProvisorio\(r\)\)\.length", dia)
    assert "stats.provisorias" in dia
    css = (FRONT / "vista_volcan.css").read_text(encoding="utf-8")
    assert ".marca-provisorio" in css and ".vc-provisorio" in css
    assert ".mc-provisorio" in mos and ".card-stats .provisorio" in dia
