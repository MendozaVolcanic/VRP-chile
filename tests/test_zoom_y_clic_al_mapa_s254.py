# -*- coding: utf-8 -*-
"""S254: acercar un tramo arrastrando y, al tocar un punto de la serie, ver esa pasada en el mapa (frontend/zoom_serie.js).

POR QUÉ. Las tarjetas de Mirova-v1 dejan acercar; aquí no se podía, y un punto de la serie no llevaba al mapa."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

FRONT = Path(__file__).resolve().parents[1] / "frontend"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="necesita node")


def node(codigo):
    r = subprocess.run(["node", "-e", "const Z = require(" + json.dumps(str(FRONT / "zoom_serie.js")) + ");\n" + codigo],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_un_clic_no_es_un_arrastre_y_el_tramo_sale_ordenado():
    o = node("const e = {getValueForPixel: p => p * 10}; console.log(JSON.stringify([Z.tramo(e, 100, 104), Z.tramo(e, 300, 100)]))")
    assert o == [None, {"min": 1000, "max": 3000}]


def test_al_acercar_el_eje_sigue_lo_visible_y_doble_clic_vuelve():
    o = node("""
const tg = {pasadas: [{t: 1, v: 90}, {t: 5, v: 4}]};
const ch = {options: {scales: {x: {min: 0, max: 10}, y: {type: "linear"}}, plugins: {tarjetaGrafico: tg}},
            data: {datasets: [{data: [{x: 1, y: 90}, {x: 5, y: 4}]}]}, update() {}};
Z.aplicar(ch, {min: 4, max: 6});
const acercado = [ch.options.scales.x.min, ch.options.scales.x.max, ch.options.scales.y.max, tg.pasadas.length, tg.tramo];
Z.volver(ch);
console.log(JSON.stringify([acercado, [ch.options.scales.x.min, ch.options.scales.x.max, ch.options.scales.y.max === undefined, tg.pasadas.length, tg.tramo]]))""")
    assert o[0][:2] == [4, 6] and abs(o[0][2] - 4.6) < 1e-9 and o[0][3:] == [1, True]
    assert o[1] == [0, 10, True, 2, False]


def test_el_punto_tocado_abre_su_marcador_y_baja_al_mapa():
    o = node("""
const hecho = [];
const marca = {getLatLng: () => [1, 2], openPopup: () => hecho.push("globo")};
const refs = {map: {setView: (p, z) => hecho.push(["vista", p, z])}, markers: new Map([["2026-12-30 08:10|MODIS_AQUA", marca]])};
const el = {scrollIntoView: () => hecho.push("bajar")};
const si = Z.verEnMapa(refs, {datetime_utc: "2026-12-30 08:10", sensor: "MODIS_AQUA"}, el);
const no = Z.verEnMapa(refs, {datetime_utc: "x", sensor: "y"}, null);
console.log(JSON.stringify([si, no, hecho]))""")
    assert o == [True, False, [["vista", [1, 2], 14], "globo", "bajar"]]
