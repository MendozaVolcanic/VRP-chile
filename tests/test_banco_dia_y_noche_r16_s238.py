# -*- coding: utf-8 -*-
"""S238 (auditoría de Codex, ronda 16, R16FAD-104; decisión 5 del acta 16, aprobado por Nicolás el 2026-12-25).

EL FENÓMENO. De día el Sol reflejado obliga a un umbral mucho más alto que de noche: son dos problemas físicos. La
«noche» del banco de paridad es la fecha UTC, así que junta las dos cosas, y un acierto nocturno tapa la alerta diurna
que se perdió en la misma fecha (en Chillán MODIS tapó 3 de 23). `metricas()` ahora entrega además `por_luz`, donde
cada fecha se cuenta aparte de día y de noche. Las cifras de siempre no cambian.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Sin el arreglo no hay `por_luz` y el caso del acierto que tapa cae. (2) El control
sin records diurnos da de noche lo mismo que la cifra de siempre.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "scripts"), str(RAIZ)]
import banco_paridad as bp  # noqa: E402


def rec(luz, lab, pub, noche="2026-11-14", vol="NevadosDeChillan"):
    return {"vol": vol, "b": "MODIS", "noche": noche, "lab": lab, "pub": pub, "neg_estricto": False, "luz": luz}


def medir(recs):
    return bp.metricas(recs, {}, lambda r: True)[1]


def test_un_acierto_de_noche_no_tapa_la_perdida_de_dia():
    n = medir([rec("noche", "pos", 1), rec("dia", "pos", 0)])
    assert (n["n_pos"], n["recall_pos"]) == (1, 1.0)   # la cifra de siempre: la fecha sale vista
    assert (n["por_luz"]["noche"]["n_pos"], n["por_luz"]["noche"]["recall_pos"]) == (1, 1.0)
    assert (n["por_luz"]["dia"]["n_pos"], n["por_luz"]["dia"]["recall_pos"]) == (1, 0.0)


def test_una_publicacion_de_dia_no_ensucia_la_noche_negativa():
    n = medir([rec("noche", "neg_limpio", 0), rec("dia", "neg_limpio", 1)])
    assert n["tasa_pub_neg"] == 1.0
    assert (n["por_luz"]["noche"]["tasa_pub_neg"], n["por_luz"]["dia"]["tasa_pub_neg"]) == (0.0, 1.0)


def test_control_solo_noche_da_lo_mismo_que_siempre():
    n = medir([rec("noche", "pos", 1), rec("noche", "pos", 0, "2026-11-15"), rec("noche", "neg_limpio", 1, "2026-11-16")])
    assert {k: v for k, v in n.items() if k != "por_luz"} == n["por_luz"]["noche"]
    assert n["por_luz"]["dia"] == {"n_pos": 0, "recall_pos": None, "n_neg": 0, "tasa_pub_neg": None}


def test_records_sin_luz_no_inventan_el_desglose():
    r = rec("noche", "pos", 1)
    del r["luz"]
    assert "por_luz" not in medir([r])


def test_la_luz_sale_del_sol_sobre_el_volcan():
    lat, lon = -36.863, -71.377
    assert bp.luz_de(lat, lon, datetime(2026, 11, 14, 13, 35, tzinfo=timezone.utc)) == "dia"
    assert bp.luz_de(lat, lon, datetime(2026, 11, 29, 2, 25, tzinfo=timezone.utc)) == "noche"
