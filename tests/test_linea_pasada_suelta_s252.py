# -*- coding: utf-8 -*-
"""S252: una pasada suelta, sin potencia, que quedó con el método anterior no marca un cambio de método en el gráfico.

EL FENÓMENO. Al reemplazar la historia quedan pasadas sueltas que no se pudieron volver a medir. Van en 0 MW, en medio de una serie que
ya venía con las reglas nuevas: las cifras de antes y de después son comparables, y una línea ahí diría lo contrario.
"""
import pytest

from test_cambio_detector_s153 import HAY_NODE
from test_encender_recorte_s251 import dibujar, serie_de

pytestmark = pytest.mark.skipif(not HAY_NODE, reason="el módulo se prueba con node")


def serie(*pasos, vrp=0):
    """pasos (día, nivel); las pasadas de nivel 0 (sin reglas) llevan `vrp` MW."""
    v = serie_de(*pasos)
    for x in v:
        x["vrp_mw"] = vrp if not x["diag_codigo_mirova"].get("reglas_mirova") else 1.0
    return v


@pytest.mark.parametrize("nivel", [1, 2])
def test_una_pasada_vieja_sin_potencia_entre_nuevas_no_dibuja_linea(nivel):
    textos, o = dibujar(serie(("10", nivel), ("11", 0), ("12", nivel)))
    assert textos == [] and o == {"MODIS": [], "VIIRS375": [], "VIIRS750": []}


def test_con_potencia_la_linea_sigue_saliendo():
    o = dibujar(serie(("10", 1), ("11", 0), ("12", 1), vrp=0.4))[1]
    assert o == {k: ["12 nuevas"] for k in o}


def test_de_vieja_a_nueva_la_linea_va_en_la_primera_nueva():
    o = dibujar(serie(("10", 0), ("11", 0), ("12", 1), ("13", 1)))[1]
    assert o == {k: ["12 nuevas"] for k in o}


def test_la_pasada_suelta_no_mueve_la_linea_verdadera():
    """El salto de S250 al borde se dice una vez, donde ocurre, aunque después quede una pasada vieja en 0 MW."""
    o = dibujar(serie(("10", 1), ("20", 2), ("21", 0), ("22", 2)))[1]
    assert o["MODIS"] == ["20 borde"] and o["VIIRS750"] == []


def test_la_vuelta_atras_sigue_saliendo():
    o = dibujar(serie(("10", 0), ("11", 1), ("20", 0)))[1]
    assert o == {k: ["11 nuevas", "20 anteriores"] for k in o}
