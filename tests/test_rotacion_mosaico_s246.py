# -*- coding: utf-8 -*-
"""S246 (aprobado por Nicolás el 2026-12-28): el mosaico alterna solo las tarjetas y el mapa, y recorre los volcanes por tandas.

POR QUÉ. En una pantalla de pared nadie toca los botones, y 53 volcanes no caben legibles a la vez. Se fija que ningún volcán
quede fuera de las tandas ni repetido, el orden del turno, y que la rotación espere a quien está usando la página.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

FRONT = Path(__file__).resolve().parents[1] / "frontend"
MOS = (FRONT / "mosaico.html").read_text(encoding="utf-8")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere node")


def _node(js):
    r = subprocess.run(["node", "-"], input="const R = require(" + json.dumps(str(FRONT / "rotacion_mosaico.js")) + ");\n" + js,
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_tandas_parejas_sin_perder_ni_mezclar():
    casos = [(11, 42), (11, 0), (0, 42), (11, 1), (11, 12), (11, 13), (25, 5), (0, 0)]
    o = _node("console.log(JSON.stringify(" + json.dumps(casos) + ".map(([a, b]) => R.tandas([...Array(a).keys()].map(i => 'c' + i), [...Array(b).keys()].map(i => 'p' + i)))))")
    for (a, b), t in zip(casos, o):
        assert [x for y in t for x in y] == [f"c{i}" for i in range(a)] + [f"p{i}" for i in range(b)]
        assert all(1 <= len(x) <= 12 and len({y[0] for y in x}) == 1 for x in t)
    assert [len(x) for x in o[0]] == [11, 11, 11, 10, 10] and [len(x) for x in o[5]] == [11, 7, 6] and o[7] == []


@pytest.mark.parametrize("vista,tandas,n,espera", [
    (True, False, 0, [[1, 0], [0, 0], [1, 0]]),
    (False, True, 3, [[0, 1], [0, 2], [0, 0]]),
    (True, True, 2, [[1, 0], [0, 1], [1, 1], [0, 0]]),     # tarjetas y mapa de una tanda, y recién ahí la siguiente
    (False, True, 0, [[0, 0]])])
def test_turno(vista, tandas, n, espera):
    o = _node("let e = { mapa: false, i: 0 }, s = []; for (let k = 0; k < %d; k++) { e = R.siguiente(e, %s); s.push([+e.mapa, e.i]); } console.log(JSON.stringify(s))"
              % (len(espera), json.dumps({"vista": vista, "tandas": tandas, "n": n})))
    assert o == espera


def test_solo_tandas_respeta_el_mapa_elegido_a_mano():
    assert _node("console.log(JSON.stringify(R.siguiente({ mapa: true, i: 0 }, { vista: false, tandas: true, n: 5 })))") == {"mapa": True, "i": 1}


def test_reloj_cada_10_s_y_espera_a_quien_usa_la_pagina():
    o = _node("""let act = true, uso = false, av = 0; const vis = [], r = R.reloj({ activo: () => act, enUso: () => uso, avanzar: () => av++, mostrar: x => vis.push(x) });
const L = n => { for (let i = 0; i < n; i++) r.latido(); return av; }, s = [];
s.push(L(9), L(1), L(10)); L(6); uso = true; s.push(L(60)); s.push(vis[vis.length - 1]); uso = false; s.push(L(3), L(1));
L(5); act = false; L(1); act = true; s.push(L(9), L(1)); L(5); r.reiniciar(); s.push(L(9), L(1)); console.log(JSON.stringify(s))""")
    assert o == [0, 1, 2, 2, None, 2, 3, 3, 4, 4, 5]
    assert _node("console.log(R.SEGUNDOS)") == 10


def test_cableado_en_la_pagina():
    assert MOS.count('<script src="rotacion_mosaico.js"></script>') == 1
    assert re.findall(r'data-rota="(\w+)"', MOS.split('id="grupo-rota"')[1].split("</span></span>")[0]) == ["vista", "tandas"]
    assert "initRotacion();" in MOS and "for (const v of tanda || ordenarVolcanes(" in MOS
