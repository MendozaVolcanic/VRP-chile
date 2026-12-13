# -*- coding: utf-8 -*-
"""Prueba sintética del núcleo de foco_nuevo.py (S222): casos con la respuesta conocida antes de mirar datos reales.

Uso: python -m pytest experiments/_s222_p0_2_foco_nuevo/test_foco_nuevo.py -q
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import foco_nuevo as F  # noqa: E402

D0 = dt.date(2025, 1, 1)


def dia(i):
    return D0 + dt.timedelta(days=i)


def escenario(alertas_por_dia, obs_dias=range(0, 200)):
    obs = {dia(i) for i in obs_dias}
    al = {}
    for i, us in alertas_por_dia.items():
        al[dia(i)] = set(us)
    return obs, al


def test_inicio_tras_silencio_con_persistencia():
    obs, al = escenario({0: [(0, 0)], 1: [(0, 0)], 45: [(0, 0)], 47: [(0, 0)]})
    ini, ev = F.inicios(obs, al, 30, 2, F.vecinos_celda, dia(0), dia(199))
    assert [(d, u) for d, u, _ in ini] == [(dia(45), (0, 0))]
    assert ini[0][2] == dia(47)          # se dispara cuando junta M = 2 noches
    # con N = 60 la base incluye los días 0 y 1: no es nueva
    ini60, _ = F.inicios(obs, al, 60, 2, F.vecinos_celda, dia(0), dia(199))
    assert ini60 == []
    # con M = 3 no alcanza
    ini3, _ = F.inicios(obs, al, 30, 3, F.vecinos_celda, dia(0), dia(199))
    assert ini3 == []


def test_vecina_no_es_nueva_y_persistencia_por_vecindad():
    # (1,0) alerta dos noches después de (0,0): no es nueva (su 3 x 3 alertó en la base); (0,0) persiste vía (1,0)
    obs, al = escenario({45: [(0, 0)], 47: [(1, 0)]})
    ini, _ = F.inicios(obs, al, 30, 2, F.vecinos_celda, dia(0), dia(199))
    assert [(d, u) for d, u, _ in ini] == [(dia(45), (0, 0))]


def test_persistencia_fuera_de_k_no_cuenta():
    obs, al = escenario({45: [(0, 0)], 52: [(0, 0)]})   # día 52 = d + 7, fuera de [d, d + 6]
    ini, _ = F.inicios(obs, al, 30, 2, F.vecinos_celda, dia(0), dia(199))
    assert ini == []


def test_base_sin_mirar_no_es_evaluable():
    obs, al = escenario({45: [(0, 0)], 46: [(0, 0)]}, obs_dias=list(range(0, 10)) + list(range(44, 200)))
    ini, ev = F.inicios(obs, al, 30, 1, F.vecinos_celda, dia(0), dia(199))
    assert dia(45) not in ev and ini == []           # sólo 1 de las 30 noches previas observada
    assert dia(80) in ev


def test_agrupar_celdas_contiguas_un_aviso():
    ini = [(dia(45), (0, 0), dia(45)), (dia(45), (1, 1), dia(46)), (dia(45), (5, 5), dia(45))]
    av = F.agrupar_celdas(ini)
    assert len(av) == 2
    assert {tuple(a["celdas"]) for a in av} == {((0, 0), (1, 1)), ((5, 5),)}


def test_sector_sin_vecindad():
    obs, al = escenario({0: ["crater"], 45: ["crater", "flanco"], 46: ["flanco"]})
    ini, _ = F.inicios(obs, al, 30, 2, F.vecinos_sector, dia(0), dia(199))
    assert [(d, u) for d, u, _ in ini] == [(dia(45), "flanco")]


def test_placebo():
    ev = {dia(i) for i in range(0, 400)}
    noches = [dia(10), dia(200), dia(201)]
    # ventana con 2 avisos: sólo las ventanas que contienen 200 y 201 tienen >= 2
    p, n = F.placebo(noches, ev, [(dia(195), dia(205))], 91, 2)
    assert n > 0 and p == 0.0                      # todas esas ventanas se solapan con la excluida
    p1, _ = F.placebo(noches, ev, [], 91, 1)
    assert 0 < p1 < 1
