# -*- coding: utf-8 -*-
"""S205 (tarea del 2026-11-29: opción para descargar): botones de descarga CSV de las tablas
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


@necesita_node
def test_el_boton_baja_las_celdas_que_se_ven():
    """R7FT-105 (auditoría Codex, ronda 7): nada ejecutaba filasDeTabla, la que lee la tabla, y se podía cambiar el
    valor de las celdas del CSV con todas las pruebas en verde. Aquí se monta una tabla mínima en la página, se aprieta
    su botón y se compara el archivo entero: el valor, la celda de dos renglones, la que ocupa dos columnas (no corre a
    las de su derecha) y la fila oculta (no se baja)."""
    js = r"""
const celda = (tag, innerText, colSpan) => ({ tagName: tag, innerText, colSpan: colSpan || 1 });
const fila = (cs, oculta) => ({ children: cs, offsetParent: oculta ? null : {}, getClientRects: () => (oculta ? [] : [1]) });
const filas = [fila([celda("TH", "FECHA UTC"), celda("TH", "SENSOR"), celda("TH", "VRP (MW)"), celda("TH", "DIST")]),
  fila([celda("TD", "2026-11-29 05:18"), celda("TD", "VIIRS\n 375  m"), celda("TD", "18.639"), celda("TD", "0,4 km")]),
  fila([celda("TD", "2026-11-28 05:36"), celda("TD", "sin dato", 2), celda("TD", "1.2")]),
  fila([celda("TD", "2026-11-27 05:54"), celda("TD", "oculta"), celda("TD", "99"), celda("TD", "9")], true)];
const puestos = [], clics = [], archivos = [];
const nodo = () => ({ style: {}, hijos: [], appendChild(c) { this.hijos.push(c); }, addEventListener(t, f) { if (t === "click") clics.push(f); },
                      click() { archivos.push(this.download); }, remove() {} });
const tabla = { dataset: { descarga: "noches" }, rows: filas, previousElementSibling: null, closest: () => null,
  querySelectorAll: s => (s === "tr" ? filas : []), parentNode: { insertBefore: n => puestos.push(n) } };
globalThis.document = { readyState: "complete", body: nodo(), createElement: nodo, querySelector: () => null,
  querySelectorAll: s => (s === "table[data-descarga]" ? [tabla] : []) };
globalThis.window = globalThis;
let blob = null; URL.createObjectURL = b => { blob = b; return "blob:x"; }; URL.revokeObjectURL = () => {};
new Function("module", require("fs").readFileSync(MODULO, "utf8"))(undefined);
clics[0]();
blob.arrayBuffer().then(b => console.log(JSON.stringify({ txt: Buffer.from(b).toString("utf8"), botones: clics.length, puestos: puestos.length, archivos })));
"""
    o = _node("const MODULO = " + json.dumps(str(MODULO)) + ";\n" + js)
    assert o["botones"] == 1 and o["puestos"] == 1
    assert len(o["archivos"]) == 1 and re.fullmatch(r"VRP_noches_\d{4}-\d\d-\d\d\.csv", o["archivos"][0])
    assert o["txt"] == ("\ufeffFECHA UTC,SENSOR,VRP (MW),DIST\r\n2026-11-29 05:18,VIIRS | 375 m,18.639,\"0,4 km\"\r\n"
                        "2026-11-28 05:36,sin dato,,1.2\r\n")
