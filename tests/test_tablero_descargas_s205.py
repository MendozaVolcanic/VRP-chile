# -*- coding: utf-8 -*-
"""S205 (pedido de Nicolás, 2026-11-29: «hoy no hay opción para descargar»): botones de descarga CSV de las tablas
del tablero, tal como se ven, más el acceso al CSV técnico que ya existía y al JSON del volcán.

POR QUÉ. Quien revisa anomalías quiere llevarse la tabla que está leyendo a una planilla. Lo único que había eran dos
botones al pie de «Últimas pasadas» con 32 columnas del pipeline. frontend/descargas.js baja el texto de las celdas
visibles: no recalcula nada, así que el CSV no puede decir otra cosa que la pantalla. Sólo display: ningún valor
publicado cambia.

QUÉ FIJA, ejecutando frontend/descargas.js en node:
(1) campoCsv pone entre comillas lo que lleva coma, comillas o salto (los decimales con coma de comparacion.html) y
    deja igual lo demás (control: un número con punto no se toca).
(2) textoCelda junta en una línea los renglones de una celda (« | ») y no deja espacios sobrantes.
(3) filasACsv arma filas con CRLF; nombreArchivo quita tildes y espacios.
(4) El módulo se carga en la línea de los otros módulos de display de index.html (citas archivo:línea del guard G8:
    index.html no cambia su número de líneas) y comparacion.html marca sus tres tablas.
(5) El módulo no lee campos de los records (vrp_mw y compañía): sólo texto de la pantalla.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cada prueba tiene su control (un valor que no debe
cambiar). (2) ¿Y si la carga muriera? `_node` exige returncode 0 y el módulo se carga con require.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "descargas.js"

necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _node(cuerpo):
    js = "const D = require(" + json.dumps(str(MODULO)) + ");\n" + cuerpo
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@necesita_node
def test_campo_csv_comillas_solo_cuando_hace_falta():
    out = _node('console.log(JSON.stringify([D.campoCsv("14,87 MW"), D.campoCsv(\'dijo "hola"\'), '
                'D.campoCsv("a\\nb"), D.campoCsv("18.639"), D.campoCsv(null), D.campoCsv(0)]))')
    assert out == ['"14,87 MW"', '"dijo ""hola"""', '"a\nb"', "18.639", "", "0"]


@necesita_node
def test_texto_celda_una_linea():
    out = _node('console.log(JSON.stringify([D.textoCelda("Dentro\\n  MIR saturada  en 1 píxel \\n"), '
                'D.textoCelda("  36° "), D.textoCelda(undefined)]))')
    assert out == ["Dentro | MIR saturada en 1 píxel", "36°", ""]


@necesita_node
def test_filas_y_nombre():
    out = _node('console.log(JSON.stringify([D.filasACsv([["FECHA UTC","VRP (MW)"],["2026-11-29 05:18","18.639"]]), '
                'D.nombreArchivo(["Nevados de Chillán", "pasadas"], "2026-11-29"), '
                'D.nombreArchivo([null, "detecciones_NRT"], "2026-11-29")]))')
    assert out[0] == "FECHA UTC,VRP (MW)\r\n2026-11-29 05:18,18.639\r\n"
    assert out[1] == "VRP_Nevados_de_Chillan_pasadas_2026-11-29.csv"
    assert out[2] == "VRP_detecciones_NRT_2026-11-29.csv"


def test_carga_en_la_linea_de_los_modulos_de_display():
    lineas = (FRONT / "index.html").read_text(encoding="utf-8").splitlines()
    con = [i for i, l in enumerate(lineas, 1) if 'src="descargas.js"' in l]
    con_cobertura = [i for i, l in enumerate(lineas, 1) if 'src="cobertura.js"' in l]
    assert con == con_cobertura, "descargas.js debe cargarse en la misma línea que cobertura.js (guard G8)"


def test_comparacion_marca_sus_tablas():
    html = (FRONT / "comparacion.html").read_text(encoding="utf-8")
    assert 'src="descargas.js"' in html
    marcadas = set(re.findall(r'<table[^>]*id="(vk-[a-z]+)"[^>]*data-descarga="', html))
    assert marcadas == {"vk-dia", "vk-grid", "vk-disc"}


def test_solo_texto_de_pantalla():
    js = MODULO.read_text(encoding="utf-8")
    for campo in ("vrp_mw", "primary_cluster", "datetime_utc", "eqVrp", "mirovaEqVrp"):
        assert campo not in js, f"descargas.js no debe leer {campo}: baja lo que muestra la tabla"
