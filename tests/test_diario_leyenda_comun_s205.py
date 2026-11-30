# -*- coding: utf-8 -*-
"""S205 (orden del tablero aprobado por Nicolás, 2026-11-29): una sola leyenda para los 11 gráficos de diario.html.

POR QUÉ. Cada gráfico de la vista diaria traía su leyenda de Chart.js (hasta 8 series), repetida 11 veces; en pantalla
chica ocupaba varios renglones y empujaba el gráfico hacia abajo. Ahora hay una leyenda común arriba de la grilla,
armada con las series de los gráficos (frontend/leyenda_comun.js), y la de cada gráfico se apaga; el ampliado la
conserva. Sólo presentación: ningún dato ni valor publicado cambia.

QUÉ FIJA, ejecutando el módulo y las funciones de la página en node (nunca portadas):
(1) La leyenda común es la UNIÓN de las series de todos los gráficos, en el orden de buildDatasets; una serie que
    sólo tiene un gráfico, o un rótulo desconocido, no se pierde (control: un rótulo repetido en un gráfico cuenta 1).
(2) El cuadrito copia el estilo que Chart.js lee del dataset (relleno, borde, línea discontinua).
(3) Un clic oculta la serie en TODOS los gráficos y en el ampliado, y otro clic la vuelve a mostrar.
(4) chartConfig apaga la leyenda de cada gráfico, la deja en el ampliado y la devuelve si el módulo no cargó.
(5) El orden de la leyenda usa los mismos rótulos que buildDatasets, incluido el sol de diurno.js.
(6) El módulo se carga en la línea de los otros módulos de display (citas archivo:línea del guard G8) y la leyenda
    fija vieja de cuatro ítems ya no está.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cada prueba tiene su control y la mutación de S205
(aplicar sólo al primer gráfico; leyenda encendida en la grilla) las hace caer. (2) ¿Y si la carga muriera? `_node`
exige returncode 0 y JSON en la salida.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "leyenda_comun.js"
DIARIO = FRONT / "diario.html"
DIURNO = FRONT / "diurno.js"

necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")

DOM_FALSO = r"""
function nodo(tag) {
  return { tag, children: [], style: {}, attrs: {}, handlers: {}, className: "", textContent: "", title: "", type: "",
    get firstChild() { return this.children[0] || null; },
    appendChild(c) { this.children.push(c); return c; },
    removeChild(c) { this.children.splice(this.children.indexOf(c), 1); return c; },
    setAttribute(k, v) { this.attrs[k] = v; },
    addEventListener(ev, f) { this.handlers[ev] = f; } };
}
const documentoFalso = { createElement: nodo, _cont: nodo("div"), getElementById(id) { return id === "leyenda-comun" ? this._cont : null; } };
function graficoFalso(labels) {
  return { data: { datasets: labels.map(l => (typeof l === "string" ? { label: l } : l)) }, vis: {}, updates: 0,
    setDatasetVisibility(i, v) { this.vis[i] = v; }, update() { this.updates++; } };
}
function leer(cont) {
  return cont.children.map(b => ({ txt: b.children[1].textContent, pressed: b.attrs["aria-pressed"], cls: b.className,
    title: b.title, fondo: b.children[0].style.background, borde: b.children[0].style.border }));
}
"""


def _node(cuerpo):
    js = "const M = require(" + json.dumps(str(MODULO)) + ");\n" + DOM_FALSO + cuerpo
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


def _fuente(src, nombre):
    """Texto completo de `function nombre(...) {...}`."""
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    assert m, "no encontré la función " + nombre
    i = src.index("{", m.end())
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def _linea(src, prefijo):
    (l,) = [x for x in src.splitlines() if x.startswith(prefijo)]
    return l


def _codigo_diario():
    """Las piezas de diario.html que arman la leyenda común, tal como se publican."""
    src = DIARIO.read_text(encoding="utf-8")
    i = src.index("const ORDEN_LEYENDA")
    orden = src[i:src.index("]);", i) + 3]
    return "\n".join([
        _linea(src, "const SENSOR_LABEL ="), _linea(src, "const MIROVA_SENSOR_LABEL ="),
        _linea(src, "const MIROVA_DIA_LABEL ="), orden, "let ocultasLeyenda = new Set();",
        _fuente(src, "refrescarLeyendaComun"), _fuente(src, "alternarLeyendaComun"), _fuente(src, "chartConfig"),
    ])


def _pagina(cuerpo, con_modulo=True):
    """Ejecuta las funciones de diario con gráficos y documento falsos. `LeyendaComun` es el módulo real."""
    pre = ("const DiurnoTablero = require(" + json.dumps(str(DIURNO)) + ");\n"
           "var LeyendaComun = " + ("M" if con_modulo else "undefined") + ";\n"
           "const document = documentoFalso; const charts = {}; let modalChart = null; let currentScale = 'linear';\n")
    return _node(pre + _codigo_diario() + "\n" + cuerpo)


@necesita_node
def test_union_de_las_series_en_el_orden_pedido():
    out = _node(r"""
const orden = ["MODIS (1 km)", "VIIRS 750m", "MIROVA MODIS (ref.)", "☀ MIROVA pasada diurna (ref.)"];
const e = M.entradas([
  [{label: "VIIRS 750m"}, {label: "MIROVA MODIS (ref.)"}, {label: "VIIRS 750m"}],
  [{label: "MODIS (1 km)"}, {label: "sin Suomi NPP"}, {label: "☀ MIROVA pasada diurna (ref.)"}],
  [{label: "MODIS (1 km)"}, {}, {label: ""}, null],
], orden);
console.log(JSON.stringify(e.map(x => [x.label, x.n])));""")
    assert out == [["MODIS (1 km)", 2], ["VIIRS 750m", 1], ["MIROVA MODIS (ref.)", 1],
                   ["☀ MIROVA pasada diurna (ref.)", 1], ["sin Suomi NPP", 1]]


@necesita_node
def test_estilo_como_el_de_chart_js():
    out = _node(r"""
console.log(JSON.stringify([
  M.estilo({ backgroundColor: "#ff8c00cc", borderColor: "#ff8c00", borderWidth: 1 }),
  M.estilo({ backgroundColor: "transparent", borderColor: "#00bcd4", borderWidth: 2, borderDash: [5, 3] }),
  M.estilo({ backgroundColor: "#ffc400", borderColor: "#ffc400" }),
  M.estilo({ backgroundColor: (ctx) => "x", borderColor: "#e91e63" }),
]));""")
    assert out[0] == {"fondo": "#ff8c00cc", "borde": "#ff8c00", "ancho": 1, "discontinua": False}
    assert out[1] == {"fondo": "transparent", "borde": "#00bcd4", "ancho": 2, "discontinua": True}
    assert out[2] == {"fondo": "#ffc400", "borde": "#ffc400", "ancho": 1, "discontinua": False}
    assert out[3]["fondo"] == "transparent" and out[3]["borde"] == "#e91e63", "un color función no se pinta"


@necesita_node
def test_alternar_y_aplicar():
    out = _node(r"""
const a = new Set(["X"]);
const b = M.alternar(a, "Y"), c = M.alternar(b, "X");
const g = graficoFalso(["X", "Y", "Z", "Y"]);
const ok = M.aplicar(g, c);
console.log(JSON.stringify([[...a], [...b].sort(), [...c], g.vis, g.updates, ok, M.aplicar(null, c), M.aplicar({}, c)]));""")
    assert out[0] == ["X"], "alternar no muta el conjunto de entrada"
    assert out[1] == ["X", "Y"] and out[2] == ["Y"]
    assert out[3] == {"0": True, "1": False, "2": True, "3": False}, "se oculta cada dataset con ese rótulo"
    assert out[4] == 1 and out[5] is True and out[6] is False and out[7] is False


@necesita_node
def test_pintar_botones_y_clic():
    out = _node(r"""
const cont = documentoFalso._cont; const clics = [];
const lista = M.entradas([[{ label: "MODIS (1 km)", backgroundColor: "#ff8c00cc", borderColor: "#ff8c00", borderWidth: 1 },
                           { label: "MIROVA MODIS (ref.)", backgroundColor: "transparent", borderColor: "#ff8c00", borderWidth: 2, borderDash: [5, 3] }]], []);
M.pintar(cont, lista, new Set(["MIROVA MODIS (ref.)"]), 11, l => clics.push(l), documentoFalso);
M.pintar(cont, lista, new Set(["MIROVA MODIS (ref.)"]), 11, l => clics.push(l), documentoFalso);   // repintar no duplica
cont.children[0].handlers.click();
console.log(JSON.stringify([leer(cont), clics]));""")
    filas, clics = out
    assert [f["txt"] for f in filas] == ["MODIS (1 km)", "MIROVA MODIS (ref.)"]
    assert filas[0]["pressed"] == "false" and "legend-oculta" not in filas[0]["cls"]
    assert filas[1]["pressed"] == "true" and "legend-oculta" in filas[1]["cls"]
    assert filas[0]["fondo"] == "#ff8c00cc" and filas[0]["borde"] == "1px solid #ff8c00"
    assert filas[1]["borde"] == "2px dashed #ff8c00"
    assert "1 de 11" in filas[0]["title"]
    assert clics == ["MODIS (1 km)"]


@necesita_node
def test_diario_un_clic_oculta_en_todos_los_graficos_y_en_el_ampliado():
    out = _pagina(r"""
charts.Lascar = graficoFalso(["MODIS (1 km)", "VIIRS 375m", "MIROVA MODIS (ref.)"]);
charts.Villarrica = graficoFalso(["VIIRS 375m", "MODIS (1 km)", "☀ MIROVA pasada diurna (ref.)"]);
charts.Isluga = null;   // tarjeta sin gráfico (sin datos)
modalChart = graficoFalso(["MODIS (1 km)", "VIIRS 375m"]);
refrescarLeyendaComun();
const antes = leer(documentoFalso._cont).map(f => f.txt);
documentoFalso._cont.children.find(b => b.children[1].textContent === "MODIS (1 km)").handlers.click();
const oculto = JSON.parse(JSON.stringify([charts.Lascar.vis, charts.Villarrica.vis, modalChart.vis, leer(documentoFalso._cont).map(f => f.pressed)]));
documentoFalso._cont.children.find(b => b.children[1].textContent === "MODIS (1 km)").handlers.click();
const visible = [charts.Lascar.vis, charts.Villarrica.vis, modalChart.vis];
console.log(JSON.stringify([antes, oculto, visible, leer(documentoFalso._cont)[0].title]));""")
    antes, oculto, visible, titulo = out
    assert antes == ["MODIS (1 km)", "VIIRS 375m", "MIROVA MODIS (ref.)", "☀ MIROVA pasada diurna (ref.)"], \
        "unión en el orden de buildDatasets; el sol de un solo volcán no se pierde"
    assert oculto[0] == {"0": False, "1": True, "2": True}
    assert oculto[1] == {"0": True, "1": False, "2": True}
    assert oculto[2] == {"0": False, "1": True}, "el ampliado sigue la misma selección"
    assert oculto[3] == ["true", "false", "false", "false"]
    assert visible == [{"0": True, "1": True, "2": True}, {"0": True, "1": True, "2": True}, {"0": True, "1": True}]
    assert "2 de 2" in titulo, "cuenta sólo los gráficos dibujados"


@necesita_node
def test_chart_config_leyenda_solo_en_el_ampliado():
    out = _pagina(r"""
console.log(JSON.stringify([chartConfig([], []).options.plugins.legend.display,
                            chartConfig([], [], true).options.plugins.legend.display]));""")
    assert out == [False, True]
    sin = _pagina(r"""console.log(JSON.stringify(chartConfig([], []).options.plugins.legend.display));""",
                  con_modulo=False)
    assert sin is True, "si leyenda_comun.js no cargó, cada gráfico vuelve a mostrar su leyenda"


@necesita_node
def test_orden_usa_los_rotulos_de_build_datasets():
    out = _pagina(r"""console.log(JSON.stringify([ORDEN_LEYENDA, DiurnoTablero.dataset([]).label]));""")
    orden, sol_propio = out
    assert orden == ["MODIS (1 km)", "VIIRS 750m", "VIIRS 375m", "MIROVA MODIS (ref.)", "MIROVA VIIRS 750m (ref.)",
                     "MIROVA VIIRS 375m (ref.)", "☀ MIROVA pasada diurna (ref.)", sol_propio]
    cuerpo = _fuente(DIARIO.read_text(encoding="utf-8"), "buildDatasets")
    assert "label: SENSOR_LABEL[b]" in cuerpo and "label: `MIROVA ${MIROVA_SENSOR_LABEL[b]} (ref.)`" in cuerpo
    assert "label: MIROVA_DIA_LABEL" in cuerpo and "DiurnoTablero.dataset(diaPropios)" in cuerpo


def test_html_carga_el_modulo_y_quita_la_leyenda_fija():
    src = DIARIO.read_text(encoding="utf-8")
    lineas = src.splitlines()
    con = [i for i, l in enumerate(lineas, 1) if 'src="leyenda_comun.js"' in l]
    con_cobertura = [i for i, l in enumerate(lineas, 1) if 'src="cobertura.js"' in l]
    assert con and con == con_cobertura, "leyenda_comun.js va en la línea de cobertura.js (guard G8)"
    assert src.count('id="leyenda-comun"') == 1
    assert "▲ MIROVA NRT (línea discontinua" not in src, "la leyenda fija vieja se reemplazó por la común"
    render = _fuente(src, "renderCard")
    assert "LeyendaComun.aplicar(charts[volc.name], ocultasLeyenda)" in render and "refrescarLeyendaComun()" in render
    modal = _fuente(src, "openModal")
    assert ".marcas, true));" in modal and "LeyendaComun.aplicar(modalChart, ocultasLeyenda)" in modal
