# -*- coding: utf-8 -*-
"""S209 (auditoría Codex ronda 9, frente W, R9FW-110): el filtro de noche de la búsqueda deja pasar el crepúsculo.

POR QUÉ. `pipeline/fetch.py::_filter_nighttime_granules` descarta, antes de bajar nada, los gránulos con el sol sobre el
horizonte del volcán (elevación >= 0). Las pasadas del amanecer, con el sol entre 0 y -12° bajo el horizonte, son
noche para el MIR (no hay reflejo solar) y MIROVA las publica: Aqua sobre Nevados de Chillán entre las 08:25 y las 08:55
UTC dio alertas de 4,11 a 24,74 MW en noviembre. El verificador de la ronda 9 movió el umbral a -6° y a -12° y las 316
pruebas de los 17 archivos que tocan el filtro pasaron igual: un cambio que a -12° habría perdido 99 pasadas del mes y
5 alertas de MIROVA no tenía quien lo detectara. Esta prueba fija el umbral en el horizonte. Sólo prueba: no cambia
el código.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el umbral en -6° o -12°? Sí: la pasada con el sol a -3,8° (y la
de -9,9° con -12°) quedaría fuera. (2) ¿Podría pasar sin mirar nada? No: el control con el sol sobre el horizonte
exige que esa pasada sí se descarte.
"""
from datetime import datetime

import pytest

fetch = pytest.importorskip("pipeline.fetch")

CHILLAN = (-36.863, -71.377)


def _granulo(inicio):
    return {"umm": {"GranuleUR": "MYD021KM.prueba", "TemporalExtent": {"RangeDateTime": {"BeginningDateTime": inicio}}}}


def _elev(inicio):
    return fetch._solar_elevation(*CHILLAN, datetime.strptime(inicio[:19], "%Y-%m-%dT%H:%M:%S"))


@pytest.mark.parametrize("inicio", [
    "2026-11-12T08:55:00.000Z",   # Aqua real sobre Chillán, sol a -9,9°: la mata un umbral de -12°
    "2026-11-12T09:30:00.000Z",   # sol a -3,8°: la mata un umbral de -6°
])
def test_el_crepusculo_es_noche(inicio):
    assert -12 < _elev(inicio) < 0, "el caso debe caer en el crepúsculo"
    assert fetch._filter_nighttime_granules([_granulo(inicio)], *CHILLAN) != []


def test_control_con_sol_se_descarta():
    inicio = "2026-11-12T15:00:00.000Z"   # mediodía local
    assert _elev(inicio) > 0
    assert fetch._filter_nighttime_granules([_granulo(inicio)], *CHILLAN) == []
