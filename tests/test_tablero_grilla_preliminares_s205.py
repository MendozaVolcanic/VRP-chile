# -*- coding: utf-8 -*-
"""S205 (tarea del 2026-11-29): la grilla de tarjetas muestra primero los 11 volcanes con referencia de MIROVA
y deja los 32 preliminares en un bloque plegable con tarjetas compactas (frontend/grilla_preliminares.js).

POR QUÉ. Los 32 de la sombra diaria (sin MIROVA con qué comparar) se mezclaban con los 11 y cada tarjeta repetía 4 o 5
líneas de estado iguales. El turno vigila primero los 11. El bloque se abre solo si alguno de los 32 tuvo anomalía en
las últimas 48 h (la misma cuenta que «Estado actual»), y el rótulo «Preliminar · paridad no medida» va una vez en su
título. Sólo display: ninguna tarjeta cambia su valor ni su nivel.

QUÉ FIJA:
(1) Funciones puras: cuándo se abre (anomalía en 48 h, «solo34», elección del usuario) y cuándo se esconde («solo11»),
    y el título.
(2) ajustar() en un DOM mínimo: título con el rótulo una vez, abre y cierra según la regla, y si el usuario lo abre o
    cierra a mano eso manda en los redibujos siguientes; el «toggle» que provoca el propio código no cuenta como
    elección.
(3) La página lo cablea: el bloque está en la línea de la grilla (G8), buildCards manda los 32 a su grilla y los marca
    compactos con la misma cuenta que «Estado actual» (vrp > 0 de latestDetection), y la hoja oculta las líneas
    repetidas pero no los avisos de una pasada concreta. El reparto 11 y 32 lo comprueba, ejecutando la página entera,
    tests/test_tablero_falla_de_carga_r4fef.py::test_index_control_sin_fallas.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Mutaciones comprobadas al escribirla: abrir siempre
(`return true`) cae (1) y (2); sin el filtro del «toggle» propio cae (2); `gridDe` que devuelve siempre `grid` cae (3)
y el reparto [11, 32] de r4fef. (2) ¿Y si la carga muriera? `_node` exige returncode 0.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "grilla_preliminares.js"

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
def test_reglas_de_apertura():
    js = "const G = require(" + json.dumps(str(MODULO)) + ");\n" + """
console.log(JSON.stringify({
  quieto: G.debeAbrir(0, "ns", null), conAnom: G.debeAbrir(2, "ns", null), solo34: G.debeAbrir(0, "solo34", false),
  cerradoAMano: G.debeAbrir(3, "vrp", false), abiertoAMano: G.debeAbrir(0, "sn", true),
  oculto11: G.debeOcultar("solo11", 32), visible: G.debeOcultar("ns", 32), vacio: G.debeOcultar("ns", 0),
  titulo: G.titulo(32), det0: G.detalleTitulo("Preliminar · paridad no medida", 0), det2: G.detalleTitulo("P", 2) }));
"""
    o = _node(js)
    assert o["quieto"] is False and o["conAnom"] is True and o["solo34"] is True
    assert o["cerradoAMano"] is False and o["abiertoAMano"] is True
    assert o["oculto11"] is True and o["visible"] is False and o["vacio"] is True
    assert o["titulo"] == "Otros 32 volcanes (preliminares, sin referencia de MIROVA)"
    assert o["det0"] == "Preliminar · paridad no medida · se actualizan una vez al día · ninguno con anomalía en las últimas 48 h"
    assert o["det2"] == "P · se actualizan una vez al día · 2 con anomalía en las últimas 48 h"


@necesita_node
def test_ajustar_respeta_la_eleccion_del_usuario():
    js = r"""
function mk(tag) {
  const e = { tagName: tag, children: [], oyentes: {}, textContent: "", hidden: false, open: false, title: "" };
  e.appendChild = c => { e.children.push(c); return c; }; e.append = (...cs) => cs.forEach(c => e.children.push(c));
  e.removeChild = c => { e.children.splice(e.children.indexOf(c), 1); };
  Object.defineProperty(e, "firstChild", { get: () => e.children[0] || null });
  e.addEventListener = (t, f) => { e.oyentes[t] = f; };
  e.querySelector = s => e.children.find(c => c.tagName === s) || null;
  return e;
}
global.document = { createElement: mk }; global.window = global;
new Function("module", require("fs").readFileSync(""" + json.dumps(str(MODULO)) + r""", "utf8"))(undefined);
const bloque = mk("details"); const sum = mk("summary"); sum.textContent = "viejo"; bloque.appendChild(sum);
const o = { n: 32, orden: "ns", rotulo: "Preliminar · paridad no medida", ayuda: "texto largo" };
const out = {};
GrillaPreliminares.ajustar(bloque, Object.assign({ conAnomalia: 0 }, o));
out.quieto = [bloque.open, bloque.hidden, sum.children.map(c => c.textContent), sum.children[1].title];
GrillaPreliminares.ajustar(bloque, Object.assign({ conAnomalia: 1 }, o));
bloque.oyentes.toggle();                                   // el toggle que provocó el código: no es elección
out.conAnom = bloque.open;
GrillaPreliminares.ajustar(bloque, Object.assign({ conAnomalia: 0 }, o));
bloque.oyentes.toggle();
out.vuelveACerrar = bloque.open;                           // sin elección del usuario, manda la regla
bloque.open = true; bloque.oyentes.toggle();               // el usuario lo abre a mano
GrillaPreliminares.ajustar(bloque, Object.assign({ conAnomalia: 0 }, o));
out.abiertoAMano = bloque.open;
GrillaPreliminares.ajustar(bloque, Object.assign({ conAnomalia: 0 }, o, { orden: "solo11" }));
out.solo11 = bloque.hidden;
console.log(JSON.stringify(out));
"""
    o = _node(js)
    assert o["quieto"] == [False, False, ["Otros 32 volcanes (preliminares, sin referencia de MIROVA)",
                                          "Preliminar · paridad no medida · se actualizan una vez al día · ninguno con anomalía en las últimas 48 h"],
                           "texto largo"]
    assert o["conAnom"] is True
    assert o["vuelveACerrar"] is False
    assert o["abiertoAMano"] is True
    assert o["solo11"] is True


def test_la_pagina_cablea_el_bloque():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    lineas = src.splitlines()
    i_grid = [i for i, l in enumerate(lineas, 1) if 'id="volcano-grid"' in l]
    assert i_grid == [i for i, l in enumerate(lineas, 1) if 'id="volcano-grid-34"' in l], "el bloque va en la línea de la grilla (G8)"
    assert re.search(r'id="volcano-grid"></div>.*<details class="grilla-34" id="grilla-34"><summary>.*</summary>'
                     r'<div class="volcano-grid volcano-grid-34" id="volcano-grid-34"></div></details>', lineas[i_grid[0] - 1])
    assert [i for i, l in enumerate(lineas, 1) if 'src="grilla_preliminares.js"' in l] == \
           [i for i, l in enumerate(lineas, 1) if 'src="descargas.js"' in l]
    bc = _fuente(src, "buildCards")
    assert 'const gridDe = v => (grid34 && esPreliminar(v) ? grid34 : grid);' in bc
    assert bc.count("gridDe(v).appendChild(card);") == 2 and "grid.appendChild(card)" not in bc
    # misma cuenta que «Estado actual»: el vrp de la última detección nocturna de 48 h (latestDetection)
    assert "const det = latestDetection(d.records, includeFarDistance, innerKm);" in bc
    assert "if (grid34 && esPreliminar(v)) { if (vrp > 0) n34Anom++; GrillaPreliminares.compactar(card, vrp > 0); }" in bc
    assert "GrillaPreliminares.ajustar(document.getElementById(\"grilla-34\"), { n: VOLCANOES.filter(esPreliminar).length, conAnomalia: n34Anom, atrasados: n34Atraso, orden: ordenTarjetas, rotulo: ROTULO_PRELIMINAR" in bc   # S207: R7FT-110
    css = (FRONT / "vista_volcan.css").read_text(encoding="utf-8")
    regla = re.search(r"\.vc-compacta \.vc-region, \.vc-compacta \.vc-sombra,(.*?)\{ display: none; \}", css, re.S)
    assert regla, "falta la regla que oculta las líneas repetidas"
    ocultas = set(re.findall(r"\.vc-compacta \.([a-z-]+)", ".vc-compacta .vc-region, .vc-compacta .vc-sombra," + regla.group(1)))
    assert ocultas == {"vc-region", "vc-sombra", "vc-vrp-sub", "vc-actual", "vc-monitor", "vc-spark-lbl"}, ocultas
    # los avisos de una pasada concreta NO se ocultan en la tarjeta compacta
    for aviso in ("vc-falla-carga", "vc-pixel-cumbre", "vc-diurna", "vc-sobre-agua", "vc-calor-cumbre", "vc-crater-no-medido", "vc-no-medido"):
        assert ".vc-compacta ." + aviso not in css, aviso


@necesita_node
def test_la_tarjeta_compacta_con_anomalia_conserva_su_numero():
    """R7FT-105 (auditoría Codex, ronda 7): compactar() no la ejecutaba ninguna prueba, y se podía quitar la clase que
    deja ver la potencia de un preliminar con anomalía con todo en verde. Va con la regla de la hoja: el número de una
    tarjeta compacta se esconde salvo que lleve esa clase."""
    o = _node("global.window = global;\nnew Function('module', require('fs').readFileSync(" + json.dumps(str(MODULO)) + """, 'utf8'))(undefined);
const clases = con => { const s = new Set(); GrillaPreliminares.compactar({ classList: { add: c => s.add(c) } }, con); return [...s]; };
console.log(JSON.stringify([clases(true), clases(false)]));""")
    assert o == [["vc-compacta", "vc-con-valor"], ["vc-compacta"]]
    css = (FRONT / "vista_volcan.css").read_text(encoding="utf-8")
    assert re.search(r"\.vc-compacta:not\(\.vc-con-valor\) \.vc-vrp\b[^{}]*\{\s*display:\s*none", css)
