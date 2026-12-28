# -*- coding: utf-8 -*-
"""S246 (aprobado por Nicolás el 2026-12-28): el mapa del mosaico encuadra donde se concentra el calor y se acerca con botones.

POR QUÉ. Una sola pasada a 10 km alejaba el mapa entero y no se veía el lugar de las demás. Y cada volcán pide otra distancia:
quien lo ajusta en la pantalla no tiene que hacerlo de nuevo.
"""
import pytest

from test_mapa_mosaico_s244 import FRONT, M, _n


def _arm(e_n, vista="null"):
    pts = ",".join("P(%d, 1, 'VIIRS_NOAA20', V.vent_lat + %r / 110.95, V.vent_lon + %r / (111.32 * Math.cos(V.vent_lat * Math.PI / 180)))"
                   % (i, n, e) for i, (e, n) in enumerate(e_n))
    return "MM.armar([%s], V, 400, 290, TG, %s)" % (pts, vista)


def test_una_pasada_lejana_no_aleja_el_mapa_y_se_dice():
    cerca = [(0.3, 0.2)] * 29
    m, s = _n("(() => { const A = " + _arm(cerca + [(8.0, -6.0)]) + "; return [A.medio, MM.svg(A, 400, 290, O)]; })()")
    assert m == 1 and "fuera del mapa" in s, "la última es la lejana: el mapa lo dice"
    assert _n(_arm([(0.3, 0.2)] * 9 + [(8.0, -6.0)]) + ".medio") > 6, "con 10 o menos entran todas"
    assert _n(_arm([(3.0, 2.0)] * 30) + ".medio") > 2.5, "si el calor está lejos, el mapa llega hasta ahí"


def test_encuadre_guardado_manda_y_la_cruz_se_corre():
    a = _n("(() => { const A = " + _arm([(1.0, 0.5)], "{m: 0.5, e: 1, n: 0.5}") + ", s = MM.svg(A, 400, 290, O); return [A.medio, s]; })()")
    assert a[0] == 0.5 and 'x="196.0" y="141.0"' in a[1], "centrado en el punto: (200, 145) menos medio símbolo"


@pytest.mark.parametrize("x,ok", [({"m": 1, "e": 0, "n": 0}, True), ({"m": 1}, False), (None, False), ("texto", False), ({"m": "1", "e": 0, "n": 0}, False),
                                  ({"m": 1, "e": 500, "n": 0}, False)])
def test_un_guardado_roto_no_sirve(x, ok):
    import json
    assert (_n("MM.vistaValida(%s)" % json.dumps(x)) is not None) is ok


def test_limites():
    assert _n("[MM.vistaValida({m: 0.01, e: 0, n: 0}).m, MM.vistaValida({m: 900, e: 0, n: 0}).m]") == [0.25, 45]


def test_botones_y_guardado_en_la_pagina():
    js = (FRONT / "mapa_mosaico.js").read_text(encoding="utf-8")
    assert all('data-z="%s"' % z in js for z in ("mas", "menos", "auto"))
    f = M._fuente(M.MOS, "armarGrafico")
    assert "vista: _vistas[v.name]" in f and 'guardarPreferencia("vrp_mosaico_vistas", JSON.stringify(_vistas))' in f
