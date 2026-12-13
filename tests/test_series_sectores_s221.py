# -*- coding: utf-8 -*-
"""S221: lógica de experiments/_s221_series/series.py (estado de la noche y lectura de ERA5).

POR QUÉ: la franja de estado separa noches con calor, despejadas, probablemente nubladas y sin dato; un error de un día
o de una hora cambia qué noche se ve nublada en la lámina del laboratorio.
"""
import datetime as dt
import importlib.util
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("series_s221", RAIZ / "experiments" / "_s221_series" / "series.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def _o(validas, nubladas=0, sin_nube=0, calor=0):
    return {"validas": validas, "nubladas": nubladas, "sin_nube_dato": sin_nube, "con_calor": calor}


def test_estado_de_la_noche():
    assert S.estado(None) == "sin_dato"
    assert S.estado(_o(0)) == "sin_dato"                       # sólo escenas inválidas
    assert S.estado(_o(3, nubladas=3, calor=1)) == "calor"      # el calor manda aunque esté nublado
    assert S.estado(_o(3, nubladas=3)) == "nublada"             # todas las pasadas nubladas
    assert S.estado(_o(3, nubladas=2)) == "despejada"           # una pasada con cielo despejado basta
    assert S.estado(_o(3, nubladas=2, sin_nube=1)) == "sin_nube"
    assert S.estado(_o(2, sin_nube=2)) == "sin_nube"


def test_hora_de_era5_media_hora_hacia_arriba():
    t0 = dt.datetime(2025, 2, 14, 0, 0)
    cc = list(range(100))
    assert S.nube_de(t0, cc, "2025-02-14 03:29") == 3
    assert S.nube_de(t0, cc, "2025-02-14 02:30") == 3          # round() de Python daba 2 (redondeo al par)
    assert S.nube_de(t0, cc, "2025-02-14 03:30") == 4
    assert S.nube_de(t0, cc, "2025-02-20 00:00") is None        # fuera del caché


def test_la_noche_local_empieza_a_las_12_utc():
    assert S.P.noche_de("2025-02-15 05:30") == "2025-02-14"
    assert S.P.noche_de("2025-02-15 23:30") == "2025-02-15"
