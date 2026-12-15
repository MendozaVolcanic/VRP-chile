"""S227: rangos de 1 mes, 3 meses y 1 año en el gráfico del volcán, y franja de nubosidad por noche bajo las fechas.

POR QUÉ. Un hueco sin palitos puede ser un volcán tranquilo o una noche tapada: el infrarrojo no atraviesa las nubes. La
franja usa la nubosidad de un modelo (Open-Meteo) a la hora de las pasadas nocturnas. Es sólo display.
(1) la celda de cada noche promedia las pasadas nocturnas, no las de día, y una fecha sin dato no lleva celda;
(2) la consulta pide un año, una vez por volcán, y con la fuente caída devuelve null sin rechazar;
(3) la franja se dibuja dentro de la ventana y bajo el eje; (4) la página la cablea y los tres paneles existen.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

FRONT = Path(__file__).resolve().parents[1] / "frontend"
nodo = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _node(js):
    cab = "const N = require(" + json.dumps(str(FRONT / "nubes.js")) + ");\n(async () => {\n"
    r = subprocess.run(["node", "-e", cab + js + "\n})().catch(e => { console.error(e.stack); process.exit(1); });"],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


SERIE = """
const H = 3600000, T0 = Date.UTC(2026, 10, 1);
const cc = new Array(24 * 5).fill(50);
cc[5] = 90; cc[6] = 100; cc[18] = 0;           // 1-nov: noche cubierta, día despejado
cc[24 + 5] = 10;                               // 2-nov: noche despejada
cc[48 + 5] = null;                             // 3-nov: el modelo no trae dato
const S = { lat: -36.87, lon: -71.41, t0: T0, cc };
const p = (d, h, dia) => ({ t: T0 + (d * 24 + h) * H, dia: !!dia });
"""


@nodo
def test_una_celda_por_noche_y_el_dia_no_cuenta():
    o = _node(SERIE + """
const n = N.noches(S, [p(0, 5), p(0, 6), p(0, 18, true), p(1, 5), p(2, 5), p(3, 18, true), p(40, 5)]);
console.log(JSON.stringify({ n: n.map(x => [(x.t0 - T0) / H, (x.t1 - x.t0) / H, x.pct, x.clase]), vacio: N.noches(S, []), sin: N.noches(S, null) }));
""")
    assert o["n"] == [[-7, 24, 95, "cubierto"], [17, 24, 10, "despejado"]]
    assert o["vacio"] == [] and o["sin"] == []


@nodo
def test_umbrales_en_el_borde():
    o = _node(SERIE + """
const f = v => { cc[29] = v; return N.noches(S, [p(1, 5)])[0].clase; };
console.log(JSON.stringify([f(19.9), f(20), f(79.9), f(80)]));
""")
    assert o == ["despejado", "parcial", "parcial", "cubierto"]


@nodo
def test_consulta_un_anio_una_vez_y_no_rechaza():
    o = _node("""
const ahora = Date.UTC(2026, 11, 15, 4); const v = { name: "X", lat: -36.863, lon: -71.377 }; const urls = [];
const bien = u => { urls.push(u); return Promise.resolve({ ok: true, json: () => Promise.resolve({ latitude: 1, longitude: 2, hourly: { time: ["2025-12-14T00:00"], cloud_cover: [7] } }) }); };
const a = await N.cargarAnio(v, { fetch: bien, ahora }), b = await N.cargarAnio(v, { fetch: bien, ahora: ahora + 60000 });
const w = { name: "W", lat: 1, lon: 1 }; let mal = 0;
const cae = () => { mal++; return Promise.reject(new Error("sin red")); };
const c = await N.cargarAnio(w, { fetch: cae, ahora }), d = await N.cargarAnio(w, { fetch: cae, ahora: ahora + 60000 });
const e = await N.cargarAnio(w, { fetch: bien, ahora: ahora + 11 * 60000 });
const http = await N.cargarAnio({ name: "Z", lat: 1, lon: 1 }, { fetch: () => Promise.resolve({ ok: false }), ahora });
console.log(JSON.stringify({ url: urls[0], n: urls.length, a: a.cc, igual: a === b, c, d, mal, e: e.cc, http, sin: await N.cargarAnio({ name: "Q" }, { fetch: bien, ahora }) }));
""")
    assert o["url"] == ("https://historical-forecast-api.open-meteo.com/v1/forecast?latitude=-36.863&longitude=-71.377"
                        "&hourly=cloud_cover&start_date=2025-12-14&end_date=2026-12-15&timezone=GMT")
    assert o["a"] == [7] and o["igual"] is True and o["n"] == 2      # X una vez y W tras la espera
    assert o["c"] is None and o["d"] is None and o["mal"] == 1       # tras la falla no insiste en cada redibujo
    assert o["e"] == [7] and o["http"] is None and o["sin"] is None


@nodo
def test_la_franja_se_dibuja_bajo_el_eje_y_dentro_de_la_ventana():
    o = _node("""
const rects = []; const ctx = { save() {}, restore() {}, fillText() {}, fillRect(...a) { rects.push([this.fillStyle].concat(a)); } };
const chart = { ctx, height: 300, chartArea: { left: 50, right: 150, top: 10, bottom: 260 }, scales: { x: { min: 0, max: 100, getPixelForValue: t => 50 + t } } };
const n = (t0, t1, clase) => ({ t0, t1, clase });
N.franjaPlugin.afterDraw(chart, null, { noches: [n(-30, -10, "cubierto"), n(-10, 10, "cubierto"), n(40, 60, "despejado"), n(95, 115, "parcial"), n(120, 140, "parcial")] });
const con = rects.length; N.franjaPlugin.afterDraw(chart, null, {}); N.franjaPlugin.afterDraw(chart, null, { noches: [] });
console.log(JSON.stringify({ rects, con, sinNada: rects.length === con, C: N.COLOR }));
""")
    assert o["con"] == 3 and o["sinNada"] is True
    assert [r[0] for r in o["rects"]] == [o["C"]["cubierto"], o["C"]["despejado"], o["C"]["parcial"]]
    for _, x, y, w, h in o["rects"]:
        assert x >= 50 and x + w <= 150 and y > 260 and y + h <= 300


@nodo
def test_globo():
    o = _node(SERIE + "console.log(JSON.stringify([N.lineaGlobo(S, p(0, 5).t), N.lineaGlobo(S, p(2, 5).t)]));")
    assert o == [["  nubes 90 % (cubierto, modelo)"], []]


def test_la_pagina_cablea():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    assert "const EVOL_DIAS = [30, 90, 365];" in src
    assert 'const EVOL_PANELES = ["evol-0", "evol-1", "evol-2"];' in src
    assert "NubesTablero.cargarAnio(v).then(" in src and "c.options.plugins.franjaNubes = { noches }" in src
    assert '"evol-0", "evol-1"])' not in src                        # ninguna lista vieja de dos paneles
    assert "2 meses y 2 años" not in (FRONT / "vista_grafico.js").read_text(encoding="utf-8").split("antes 2 meses")[0]
    assert '[90, "Últimos 3 meses"]' in (FRONT / "comparacion_tiempo.js").read_text(encoding="utf-8")
    for f in ("nubes.js", "vista_grafico.js"):
        t = (FRONT / f).read_text(encoding="utf-8")
        assert "\u2014" not in t and "\u2013" not in t
