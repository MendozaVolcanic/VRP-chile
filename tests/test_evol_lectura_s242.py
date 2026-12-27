"""S242: lectura del gráfico de evolución de la página del volcán (frontend/evol_lectura.js y su cableado en index.html).

POR QUÉ: con el eje hasta 100.000 MW la señal de un volcán de 1 MW quedaba aplastada; en un año los palitos y los soles se
tapaban; y las rayas que separan «no había calor» de «no se pudo medir» no tenían nombre. Se fija:
(1) el eje parte en 100 MW para todos y sube sólo si una pasada lo pide, sin dejar ninguna fuera;
(2) los rótulos son de la noche, no repiten una cifra ya escrita y conservan el aviso de cráter y el de tope;
(3) una serie apagada no lleva flecha y los rótulos no pisan los de los ceses de satélites;
(4) en un mes nada se atenúa; en ventanas largas no se pierde ninguna pasada, sólo cambia cómo se dibuja;
(5) cada estado de pasada sin palito tiene su muestra en la clave a la vista.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import test_tablero_evolucion_como_mirova_s184 as s184

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere node")


def _js(tmp_path, cuerpo):
    f = tmp_path / "x.js"
    f.write_text('const E = require(%s), TG = require(%s);\n' % (json.dumps(str(FRONT / "evol_lectura.js")), json.dumps(str(FRONT / "tarjeta_grafico.js"))) + cuerpo, encoding="utf-8")
    r = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


P = """
const p = (t, y, x) => Object.assign({ t, y, enCrater: true, dia: false }, x);
const o = x => Object.assign({ incluirLejanas: false, maxCaja: 0, tCaja: null, fecha: t => "d" + t, aviso: "⊘", censurado: () => false }, x);
const R = (pts, x) => E.rotulos(TG, pts, o(x)).map(r => r.texto);
"""


def test_eje_parte_en_100_y_no_deja_nada_afuera(tmp_path):
    casos = [[], [0.003, 5], [2.8], [90], [91], [121], [950], [25000], [90000]]
    ejes = s184._node(tmp_path, "console.log(JSON.stringify(DATOS.map(ejeLogEvol)));", casos)
    assert [e["max"] for e in ejes] == [100, 100, 100, 100, 1000, 1000, 10000, 100000, 100000]
    assert all(e["min"] <= min(c) and max(c) <= e["max"] for e, c in zip(ejes, casos) if c)


def test_rotulos_son_de_noche_y_no_repiten_cifras(tmp_path):
    o = _js(tmp_path, P + """
const pts = [p(1, 0.5), p(2, 1.32), p(3, 9, { dia: true }), p(4, 5, { enCrater: false }), p(5, 0.1)];
console.log(JSON.stringify({ base: R(pts), caja: R(pts, { maxCaja: 1.3204 }), rec: R(pts, { tCaja: 5 }), lejos: R(pts, { incluirLejanas: true }),
  una: R([p(1, 2)]), unaDicha: R([p(1, 2)], { tCaja: 1 }), vacio: R([p(3, 9, { dia: true })]), nada: R([]) }));""")
    assert o["base"] == ["MÁX. DE NOCHE 1,32 MW · d2", "ÚLTIMA DE NOCHE 0,10 MW"]     # ni el sol de 9 ni la lejana de 5
    assert o["caja"] == ["MÁX. DE NOCHE · d2", "ÚLTIMA DE NOCHE 0,10 MW"]
    assert o["rec"] == ["MÁX. DE NOCHE 1,32 MW · d2", "ÚLTIMA DE NOCHE"]
    assert o["lejos"][0] == "MÁX. DE NOCHE 5,00 MW · d4"
    assert o["una"] == ["MÁX. Y ÚLTIMA DE NOCHE 2,00 MW"] and o["unaDicha"] == ["MÁX. Y ÚLTIMA DE NOCHE"]
    assert o["vacio"] == [] and o["nada"] == []


def test_rotulos_conservan_los_avisos(tmp_path):
    o = _js(tmp_path, P + """
const pts = [p(1, 5, { cnm: { x: 1 } }), p(2, 1)];
console.log(JSON.stringify([R(pts, { maxCaja: 5 }), R(pts, { censurado: v => v === 5 })]));""")
    assert o[0][0] == "MÁX. DE NOCHE ⊘ · d1"                 # sin la cifra, el aviso queda
    assert o[1][0] == "MÁX. DE NOCHE 5,00 MW (tope) ⊘ · d1"


def test_plugin_serie_apagada_y_ceses(tmp_path):
    o = _js(tmp_path, P + """
const G = globalThis; const pts = [p(10, 5, { s: 0 }), p(20, 1, { s: 1 }), p(200, 99, { s: 1 })]; const sal = [];
G.TarjetaGrafico = Object.assign({}, TG, { dibujarRotulos: (c, l, pt, oc) => sal.push([l.map(r => r.p.t).sort((x, y) => x - y), pt.length, oc]) });
G.CesePlataformas = { cajasRotulos: () => [[1, 2, 3, 4]] };
const eje = { min: 0, max: 100, getPixelForValue: v => v }; const apag = new Set();
const c = { chartArea: { top: 0 }, scales: { x: eje, y: eje }, data: { datasets: [0, 1].map(s => ({ data: pts.filter(q => q.s === s).map(q => ({ p: q })) })) }, isDatasetVisible: i => !apag.has(i) };
E.plugin.afterDatasetsDraw(c, {}, o({ ahoraMs: 90 })); apag.add(0); E.plugin.afterDatasetsDraw(c, {}, o({ ahoraMs: 90 }));
E.plugin.afterDatasetsDraw(c, {}, {});
console.log(JSON.stringify(sal));""")
    assert len(o) == 2                                        # en distancia no hay rótulos
    assert o[0] == [[10, 20], 2, [[1, 2, 3, 4], [52, 0, 38, 14]]]   # lo de t=200 está fuera de la ventana
    assert o[1][0] == [20]


def test_ampliado_dice_la_cifra_que_tapa(tmp_path):
    """Con «Ampliar» la caja y el recuadro quedan tapados: el rótulo tiene que traer la cifra (S243)."""
    o = _js(tmp_path, P + """
const G = globalThis, sal = []; G.TarjetaGrafico = Object.assign({}, TG, { dibujarRotulos: (c, l) => sal.push(l.map(r => r.texto)) });
const eje = { min: 0, max: 100, getPixelForValue: v => v }; let amp = false;
const c = { canvas: { closest: s => (s === ".vg-ampliado" && amp ? {} : null) }, chartArea: { top: 0 }, scales: { x: eje, y: eje },
  data: { datasets: [{ data: [p(10, 5), p(20, 1)].map(q => ({ p: q })) }] }, isDatasetVisible: () => true };
const op = o({ maxCaja: 5, tCaja: 20 }); E.plugin.afterDatasetsDraw(c, {}, op); amp = true; E.plugin.afterDatasetsDraw(c, {}, op);
console.log(JSON.stringify(sal));""")
    assert o[0] == ["MÁX. DE NOCHE · d10", "ÚLTIMA DE NOCHE"]
    assert o[1] == ["MÁX. DE NOCHE 5,00 MW · d10", "ÚLTIMA DE NOCHE 1,00 MW"]


def test_estilo_por_ventana(tmp_path):
    e = _js(tmp_path, "console.log(JSON.stringify([30, 45, 90, 365].map(E.estilo)));")
    assert e[0] == e[1] == {"palito": 1, "radio": 2.8, "solChico": False}
    assert 0 < e[3]["palito"] < e[2]["palito"] < 1 and e[2]["solChico"] and e[3]["solChico"]


def test_ventana_larga_dibuja_las_mismas_pasadas(tmp_path):
    pts = [{"t": i, "grupo": g, "y": 1.0 + i, "enCrater": i % 3 > 0, "dia": i % 4 == 0, "dist": 1.0, "sensor": "X"}
           for i, g in enumerate(["MODIS", "VIIRS375", "VIIRS750"] * 5)]
    cuerpo = """
const EvolLectura = require(%s), DiurnoTablero = { SIMBOLO: "S", RAYOS: "#ffc400", iconoSol: () => "sol" };
const f = dias => datasetsEvol(DATOS, "log", false, null, null, dias);
const n = ds => ds.flatMap(d => d.data.map(x => [d.label, x.x, x.y]));
const sol = f(365).find(d => d.claveLeyenda === "diurna"), color = i => sol.pointBackgroundColor({ raw: sol.data[i] });
console.log(JSON.stringify({ igual: JSON.stringify(n(f(30))) === JSON.stringify(n(f(365))), n: n(f(365)).length, orden: sol.order,
  otros: f(365).filter(d => d.claveLeyenda !== "diurna").map(d => d.order), op: [f(30)[0].opacidadPalito, f(365)[0].opacidadPalito],
  colores: sol.data.map((x, i) => [x.p.enCrater, color(i)]), gris: EVOL_GRIS }));""" % json.dumps(str(FRONT / "evol_lectura.js"))
    o = s184._node(tmp_path, cuerpo, pts)
    assert o["igual"] is True and o["n"] == len(pts)
    assert all(o["orden"] > x for x in o["otros"])            # en Chart.js, orden mayor = dibujado antes, o sea detrás
    assert o["op"][0] == 1 and o["op"][1] < 0.5
    assert all((c == o["gris"]) is (not en) for en, c in o["colores"])


def test_clave_a_la_vista_cubre_todos_los_estados(tmp_path):
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    colores = re.search(r"const EVOL_COLOR_MARCA = (\{.*?\});", src, re.S).group(1)
    o = _js(tmp_path, """
const C = %s; const nodo = t => ({ t, h: [], style: {}, appendChild(x) { this.h.push(x); return x; } });
const doc = { createElement: nodo, createTextNode: t => ({ t: "#", textContent: t }) };
const d = E.clave(doc, C); console.log(JSON.stringify({ c: Object.values(C), m: d.h.filter(s => s.h.length).map(s => s.h[0].style.background), cls: d.className, filas: E.FILAS.map(f => f.rotulo) }));""" % colores)
    assert sorted(o["m"]) == sorted(o["c"]) and o["cls"] == "evol-pasadas"
    # la fila 0 es lo que no se pudo medir (EVOL_FILA_MARCA)
    assert o["filas"] == ["no midió", "sin calor"]
    assert re.search(r"EVOL_FILA_MARCA = \{ sin_datos: 0, reflejo: 0, no_medido: 0, nada: 1, no_publicada: 1 \}", src)


def test_cableado_en_la_pagina():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    assert src.index('src="tarjeta_grafico.js"') < src.index('src="evol_lectura.js"') < src.index("function armarEvolucion")
    arm = s184._fuente(src, "armarEvolucion")
    assert "EvolLectura.plugin" in arm and "EvolLectura.clave(document, EVOL_COLOR_MARCA)" in arm and "w.dias) }," in arm
    assert ": _maxCajaVolcan," in arm and "_maxCajaVolcan = maxVrp;" in s184._fuente(src, "renderDetail")
    for f in ("evol_lectura.js", "tarjeta_grafico.js"):
        t = (FRONT / f).read_text(encoding="utf-8")
        assert "\u2014" not in t and "\u2013" not in t, f
