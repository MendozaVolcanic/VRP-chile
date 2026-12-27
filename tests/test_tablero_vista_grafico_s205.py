# -*- coding: utf-8 -*-
"""S205 (tarea del 2026-11-29: gráficos menos cargados): la página del volcán junta la
evolución «como MIROVA» y el gráfico del período en UN panel con selector de ventana, explicaciones plegadas y
«Ampliar» (frontend/vista_grafico.js).

POR QUÉ. La misma serie salía dos veces (dos gráficos fijos de mes y año arriba, el del período con pestañas abajo), con
dos párrafos y una leyenda larga antes de llegar al dato. El módulo sólo mueve nodos y marca `data-ventana`; los gráficos
los dibujan armarEvolucion, drawChart y drawSecondary como antes. Sólo display: ningún valor publicado cambia.

QUÉ FIJA:
(1) Funciones puras: rótulos del selector (1 mes, 3 meses y 1 año desde S227, el período en
    barras), la ventana por defecto («corto», el estilo de MIROVA) y desde cuándo muestra datos cada ventana.
(2) montar() en un DOM mínimo: el panel queda en el lugar de la evolución y contiene, en orden, la cabecera, la
    evolución, las pestañas del período y su gráfico, y la leyenda de barras plegada; el selector cambia `data-ventana`
    y avisa a la página; «Ampliar» pone el panel a pantalla completa y Esc lo cierra.
(3) La página lo cablea: el módulo se carga en la línea de los otros módulos (G8), renderDetail llama a montar después
    del gráfico del período, armarEvolucion pliega sus notas y el cenit en «¿Cómo leer este gráfico?» y rotula cada
    panel como corto o largo, y la hoja oculta lo que no corresponde a la ventana elegida.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Mutaciones comprobadas al escribirla: con la ventana
por defecto «largo» cae (1); sin `fijarVentana` en el clic cae (2); con `host.append(hdr, caja, nota, ...)` de antes
cae (3). (2) ¿Y si la carga muriera? `_node` exige returncode 0 y cada caso compara contra valores esperados.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "vista_grafico.js"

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
def test_rotulos_y_ventana_por_defecto():
    js = "const V = require(" + json.dumps(str(MODULO)) + ");\n" + """
const comb = V.opciones([{ dias: 30 }, { dias: 90 }, { dias: 365 }], "30 d").map(o => o.rotulo);
const sensor = V.opciones([{ dias: 30 }, { dias: 90 }, { dias: 365 }], "24 h").map(o => o.rotulo);
console.log(JSON.stringify({ comb, sensor, todo: V.rotuloBarras("todo"), uno: V.rotuloBarras("1 d"),
  rango: V.rotuloBarras("3 nov a 5 nov"), defecto: V.POR_DEFECTO, malo: V.normalizar("x"), bueno: V.normalizar("barras"),
  desdeCorto: V.desdeMs("corto", V.opciones([{ dias: 30 }, { dias: 90 }, { dias: 365 }], "30 d"), 100 * 86400000, 5),
  desdeBarras: V.desdeMs("barras", V.opciones([{ dias: 30 }, { dias: 90 }, { dias: 365 }], "30 d"), 100 * 86400000, 5) }));
"""
    o = _node(js)
    assert o["comb"] == ["1 mes", "3 meses", "1 año", "30 días (barras)"]
    assert o["sensor"] == ["1 mes", "3 meses", "1 año", "24 h (barras)"]
    assert o["todo"] == "Todo el período (barras)" and o["uno"] == "1 día (barras)"
    assert o["rango"] == "3 nov a 5 nov (barras)"
    assert o["defecto"] == "corto" and o["malo"] == "corto" and o["bueno"] == "barras"
    assert o["desdeCorto"] == 70 * 86400000          # 100 días menos 30
    assert o["desdeBarras"] == 5                      # el comienzo del período, tal cual


# DOM mínimo: lo justo para montar() (clases, atributos, oyentes, querySelector por clase y por etiqueta).
DOM = r"""
const oyentesDoc = {};
function mk(tag) {
  const e = { tagName: tag.toUpperCase(), children: [], parentNode: null, attrs: {}, oyentes: {}, textContent: "", open: false };
  let cls = new Set();
  Object.defineProperty(e, "className", { get: () => [...cls].join(" "), set: v => { cls = new Set(String(v).split(/\s+/).filter(Boolean)); } });
  e.classList = { add: c => cls.add(c), remove: c => cls.delete(c), contains: c => cls.has(c),
                  toggle: (c, f) => { const on = f === undefined ? !cls.has(c) : !!f; on ? cls.add(c) : cls.delete(c); return on; } };
  e.setAttribute = (k, v) => { e.attrs[k] = String(v); }; e.getAttribute = k => (k in e.attrs ? e.attrs[k] : null);
  e.addEventListener = (t, f) => { e.oyentes[t] = f; };
  e.appendChild = c => { if (c.parentNode) c.parentNode.children.splice(c.parentNode.children.indexOf(c), 1); c.parentNode = e; e.children.push(c); return c; };
  e.append = (...cs) => cs.forEach(c => e.appendChild(c));
  e.insertBefore = (c, ref) => { if (c.parentNode) c.parentNode.children.splice(c.parentNode.children.indexOf(c), 1);
    c.parentNode = e; const i = e.children.indexOf(ref); if (i < 0) e.children.push(c); else e.children.splice(i, 0, c); return c; };
  const todos = () => { const out = []; const rec = n => n.children.forEach(c => { out.push(c); rec(c); }); rec(e); return out; };
  const coincide = (n, s) => s.startsWith(".") ? s.slice(1).split(".").every(c => n.classList.contains(c)) : n.tagName === s.toUpperCase();
  e.querySelectorAll = s => todos().filter(n => coincide(n, s));
  e.querySelector = s => e.querySelectorAll(s)[0] || null;
  return e;
}
global.document = { createElement: mk, body: mk("body"),
  addEventListener: (t, f) => { oyentesDoc[t] = f; }, removeEventListener: (t, f) => { if (oyentesDoc[t] === f) delete oyentesDoc[t]; },
  querySelector: s => document.body.querySelector(s) };
global.window = global;
const ALMACEN = {}; global.sessionStorage = { getItem: k => ALMACEN[k] || null, setItem: (k, v) => { ALMACEN[k] = v; } };
const REDIM = []; global.Chart = { getChart: c => ({ resize: () => REDIM.push(c.id) }) };
global.requestAnimationFrame = f => f();
"""


@necesita_node
def test_montar_mueve_los_nodos_y_el_selector_cambia_la_ventana():
    # Sin `module`: así el módulo se instala como en el navegador (window.VistaGrafico, con montar).
    js = DOM + "new Function('module', require('fs').readFileSync(" + json.dumps(str(MODULO)) + ", 'utf8'))(undefined);\n" + r"""
const dp = mk("div"); document.body.appendChild(dp);
const antes = mk("div"); antes.className = "stats-row";
const evolHost = mk("div"); evolHost.className = "evol";
const cvE = mk("canvas"); cvE.id = "evol-0"; evolHost.appendChild(cvE);
const tabs = mk("div"); tabs.className = "chart-tabs";
const chartsGrid = mk("div"); chartsGrid.className = "charts-grid";
const cvB = mk("canvas"); cvB.id = "main-chart"; chartsGrid.appendChild(cvB);
const nota = mk("div"); nota.textContent = "MIROVA: ▲ ...";
chartsGrid.appendChild(nota);
const mapa = mk("div"); mapa.className = "mapa";
dp.append(antes, evolHost, tabs, chartsGrid, mapa);
const avisos = [];
const sec = VistaGrafico.montar(dp, { evolHost, tabs, chartsGrid, notaBarras: nota, evol: [{ dias: 30 }, { dias: 90 }, { dias: 365 }],
                                       rotuloPeriodo: "30 d", alCambiar: v => avisos.push(v) });
const out = {};
out.ordenDp = dp.children.map(c => c.className);
out.ordenSec = sec.children.map(c => c.className);
out.notaEnLeer = nota.parentNode.className + "|" + nota.parentNode.open;
out.ventana0 = sec.getAttribute("data-ventana");
const botones = sec.querySelectorAll(".vg-ventana");
out.botones = botones.map(b => [b.textContent, b.classList.contains("active")]);
botones[3].oyentes.click();
out.ventana1 = [sec.getAttribute("data-ventana"), botones.map(b => b.classList.contains("active")), avisos.slice(), ALMACEN.vrp_vista_ventana];
botones[3].oyentes.click();                       // la misma ventana otra vez: no avisa de nuevo
out.avisos2 = avisos.length;
const amp = sec.querySelector(".vg-ampliar");
REDIM.length = 0; amp.oyentes.click();
out.ampliado = [sec.classList.contains("vg-ampliado"), document.body.classList.contains("vg-sin-scroll"), amp.textContent, REDIM.slice().sort()];
oyentesDoc.keydown({ key: "Enter" }); out.trasEnter = sec.classList.contains("vg-ampliado");
oyentesDoc.keydown({ key: "Escape" });
out.trasEsc = [sec.classList.contains("vg-ampliado"), document.body.classList.contains("vg-sin-scroll"), amp.textContent, "keydown" in oyentesDoc];
// un redibujo de la página recuerda la ventana elegida
const dp2 = mk("div"); const e2 = mk("div"); dp2.appendChild(e2);
out.recuerda = VistaGrafico.montar(dp2, { evolHost: e2, evol: [{ dias: 30 }, { dias: 365 }], rotuloPeriodo: "30 d" }).getAttribute("data-ventana");
console.log(JSON.stringify(out));
"""
    o = _node(js)
    assert o["ordenDp"] == ["stats-row", "vista-grafico", "mapa"], o["ordenDp"]
    assert o["ordenSec"] == ["vg-cab", "evol", "chart-tabs", "charts-grid", "vg-leer vg-leer-barras"], o["ordenSec"]
    assert o["notaEnLeer"] == "vg-leer vg-leer-barras|false"      # la leyenda de barras queda plegada
    assert o["ventana0"] == "corto"
    assert o["botones"] == [["1 mes", True], ["3 meses", False], ["1 año", False], ["30 días (barras)", False]]
    assert o["ventana1"] == ["barras", [False, False, False, True], ["barras"], "barras"]
    assert o["avisos2"] == 1
    assert o["ampliado"] == [True, True, "✕ Cerrar", ["evol-0", "main-chart"]]   # Chart.js se redimensiona al abrir
    assert o["trasEnter"] is True
    assert o["trasEsc"] == [False, False, "⤢ Ampliar", False]                     # Esc cierra y suelta el oyente
    assert o["recuerda"] == "barras"


def test_la_pagina_cablea_el_panel():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    lineas = src.splitlines()
    con = [i for i, l in enumerate(lineas, 1) if 'src="vista_grafico.js"' in l]
    assert con == [i for i, l in enumerate(lineas, 1) if 'src="descargas.js"' in l], "misma línea que los otros módulos (G8)"
    rd = _fuente(src, "renderDetail")
    i_grid, i_montar = rd.index("dp.appendChild(chartsGrid);"), rd.index("VistaGrafico.montar(dp, { evolHost, tabs, chartsGrid, notaBarras,")   # S226: la nota de barras ya no es de MIROVA
    assert i_grid < i_montar < rd.index("dp.appendChild(mapaHost);")
    ae = _fuente(src, "armarEvolucion")
    assert "host.append(hdr, caja, grid);" in ae and ae.index("host.append(hdr, caja, grid);") < ae.index("EvolLectura.clave(") < ae.index("host.append(leer);")   # S242: la clave de las pasadas, entre el gráfico y lo plegado
    assert "leer.append(leerSum, nota, claves, cenitInfo);" in ae
    assert 'leerSum.textContent = "¿Cómo leer este gráfico?"' in ae
    assert '"chart-panel evol-panel evol-panel-" + EVOL_CLASES[i]' in ae
    css = (FRONT / "vista_volcan.css").read_text(encoding="utf-8")
    for regla in ['.vista-grafico[data-ventana="corto"] .evol-panel-largo',
                  '.vista-grafico[data-ventana="corto"] .evol-panel-medio',
                  '.vista-grafico[data-ventana="medio"] .evol-panel-corto',
                  '.vista-grafico[data-ventana="medio"] .evol-panel-largo',
                  '.vista-grafico[data-ventana="largo"] .evol-panel-medio',
                  '.vista-grafico[data-ventana="largo"] .evol-panel-corto',
                  '.vista-grafico[data-ventana="barras"] .evol-grid',
                  '.vista-grafico:not([data-ventana="barras"]) > .charts-grid',
                  '.vista-grafico.vg-ampliado { position: fixed;']:
        assert regla in css, regla


def test_sin_guiones_largos_ni_voseo():
    txt = MODULO.read_text(encoding="utf-8")
    assert "\u2014" not in txt and "\u2013" not in txt
    assert not re.search(r"\b(mirá|tocá|elegí|podés|tenés|querés)\b", txt)


def test_control_extraccion_muerta():
    with pytest.raises(AssertionError):
        _fuente("function otra() { return 1; }", "renderDetail")


def test_miniaturas_justo_bajo_el_grafico():
    """S205, punto 2: «Últimas 10 pasadas» va justo debajo del panel del gráfico, antes del mapa y de la tabla (antes iba
    al final, después de la tabla). Miniaturas.montar agrega su panel al final de `dp` en el momento de la llamada, así
    que el orden de las llamadas es el orden en la página (comprobado en el navegador: vista-grafico, mini-panel, mapa)."""
    rd = _fuente((FRONT / "index.html").read_text(encoding="utf-8"), "renderDetail")
    i_vista = rd.index("VistaGrafico.montar(dp,")
    i_mini = rd.index("Miniaturas.montar(dp, v.name,")
    assert i_vista < i_mini < rd.index("dp.appendChild(mapaHost);") < rd.index("dp.appendChild(tblScroll);")
    assert rd.count("Miniaturas.montar(") == 1
