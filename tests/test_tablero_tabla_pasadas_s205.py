# -*- coding: utf-8 -*-
"""S205 (decisión de Nicolás, 2026-11-29): «Mostrar 20 más» al pie de «Últimas pasadas» (frontend/tabla_pasadas.js).

POR QUÉ. La tabla cortaba en las 20 pasadas más nuevas del período (`.slice(0, 20)` en renderDetail): con tres
sensores eso es uno o dos días, y una pasada de la semana anterior no se podía ver sin achicar el período. Ahora abre
igual, con 20, y el pie agrega de a 20 hasta completar el período, pintando con la misma función que las primeras
(mismo valor, mismas marcas, mismo clic al mapa). Sólo display: ningún valor publicado cambia.

QUÉ FIJA:
(1) Funciones puras: 20 al abrir (o menos si el período tiene menos), el tramo de cada clic y el texto del pie.
(2) montarPie en un DOM mínimo: cada clic pide el tramo siguiente, el último tramo es el resto, el botón desaparece al
    completar y la vista recuerda cuántas filas se veían (el sondeo de 5 min redibuja la página).
(3) La página lo cablea: renderDetail ya no corta fijo en 20, pinta con pintarFila en las dos llamadas y pone el pie
    después de la tabla; descargas.js dice que baja lo que se ve.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Mutaciones comprobadas al escribirla: PASO = 10 cae
(1) y (2); sin `_mostradas.set` cae (2); con `.slice(0, 20)` de vuelta cae (3). (2) ¿Y si la carga muriera? `_node`
exige returncode 0 y cada caso compara contra valores esperados.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "tabla_pasadas.js"

necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _fuente(src, nombre):
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    assert m, "no encontré la función " + nombre
    i = src.index(") {", m.end()) + 2
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


@necesita_node
def test_funciones_puras():
    js = "const T = require(" + json.dumps(str(MODULO)) + ");\n" + """
console.log(JSON.stringify({ paso: T.PASO, abre: T.cuantas("x", 137), corto: T.cuantas("x", 7), vacio: T.cuantas("x", 0),
  tramo: T.siguienteTramo(20, 137), ultimo: T.siguienteTramo(120, 137), lleno: T.siguienteTramo(137, 137),
  pie: T.textoPie(20, 137), pieFin: T.textoPie(137, 137), pieResto: T.textoPie(120, 137) }));
"""
    o = _node(js)
    assert o["paso"] == 20 and o["abre"] == 20 and o["corto"] == 7 and o["vacio"] == 0
    assert o["tramo"] == [20, 40] and o["ultimo"] == [120, 137] and o["lleno"] == [137, 137]
    assert o["pie"] == {"resumen": "Se ven 20 de 137 pasadas del período", "boton": "Mostrar 20 más"}
    assert o["pieFin"] == {"resumen": "Se ven 137 de 137 pasadas del período", "boton": None}
    assert o["pieResto"]["boton"] == "Mostrar 17 más"


@necesita_node
def test_pie_agrega_de_a_20_y_recuerda():
    js = r"""
function mk(tag) {
  const e = { tagName: tag, children: [], oyentes: {}, textContent: "", hidden: false, style: {}, className: "" };
  e.appendChild = c => { e.children.push(c); return c; }; e.append = (...cs) => cs.forEach(c => e.children.push(c));
  e.removeChild = c => { e.children.splice(e.children.indexOf(c), 1); };
  Object.defineProperty(e, "firstChild", { get: () => e.children[0] || null });
  e.addEventListener = (t, f) => { e.oyentes[t] = f; };
  return e;
}
global.document = { createElement: mk }; global.window = global;
new Function("module", require("fs").readFileSync(""" + json.dumps(str(MODULO)) + r""", "utf8"))(undefined);
const pedidos = []; const host = mk("div");
const total = 45, clave = "Chillan|COMB|{dias:30}|true";
TablaPasadas.montarPie(host, { clave, total, mostradas: TablaPasadas.cuantas(clave, total), alPedir: (a, b) => pedidos.push([a, b]) });
const [res, bot] = host.children;
const out = { inicio: [res.textContent, bot.textContent, bot.hidden] };
bot.oyentes.click(); out.uno = [res.textContent, bot.textContent, bot.hidden];
bot.oyentes.click(); out.dos = [res.textContent, bot.hidden];
bot.oyentes.click();                 // ya completo: no pide nada
out.pedidos = pedidos;
out.recuerda = TablaPasadas.cuantas(clave, total);
out.otraVista = TablaPasadas.cuantas("Chillan|MODIS|{dias:30}|true", total);
TablaPasadas.montarPie(host, { clave, total, mostradas: out.recuerda });   // redibujo: el pie se rehace, sin duplicar
out.hijos = host.children.length;
console.log(JSON.stringify(out));
"""
    o = _node(js)
    assert o["inicio"] == ["Se ven 20 de 45 pasadas del período", "Mostrar 20 más", False]
    assert o["uno"] == ["Se ven 40 de 45 pasadas del período", "Mostrar 5 más", False]
    assert o["dos"] == ["Se ven 45 de 45 pasadas del período", True]
    assert o["pedidos"] == [[20, 40], [40, 45]]
    assert o["recuerda"] == 45 and o["otraVista"] == 20
    assert o["hijos"] == 2


def test_la_pagina_cablea_el_pie():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    lineas = src.splitlines()
    assert [i for i, l in enumerate(lineas, 1) if 'src="tabla_pasadas.js"' in l] == \
           [i for i, l in enumerate(lineas, 1) if 'src="descargas.js"' in l], "misma línea que los otros módulos (G8)"
    rd = _fuente(src, "renderDetail")
    assert ".slice(0, 20)" not in rd
    assert "const recent = ordenadas.slice(0, typeof TablaPasadas !== \"undefined\" ? TablaPasadas.cuantas(claveTabla, ordenadas.length) : 20);" in rd
    assert "recent.forEach(pintarFila);" in rd
    assert "alPedir: (a, b) => ordenadas.slice(a, b).forEach(pintarFila)" in rd
    assert rd.index("dp.appendChild(tblScroll);") < rd.index("dp.appendChild(pieTabla);") < rd.index("dp.appendChild(actionRow);")
    # el filtro de la tabla no cambió (todas las pasadas o sólo con anomalía), sólo dónde corta
    assert ".filter(r => tablaTodasPasadas || eqVrp(r) > 0)" in rd
    desc = (FRONT / "descargas.js").read_text(encoding="utf-8")
    assert "a lo más las 20" not in desc and "«Mostrar 20 más» agrega" in desc
