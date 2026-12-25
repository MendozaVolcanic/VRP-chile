"""Pruebas de la regla de decisión de s03_evaluar.py. python -m pytest --noconftest -p no:cacheprovider prueba_s03.py"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s03_evaluar as e  # noqa: E402


def f(area="isluga_crater", papel="control", cielo="nublada", alto=False, leida=True, marcada=False, vrp="0"):
    return dict(area=area, papel=papel, cielo=cielo, sol_alto=alto, leida=leida, marcada=marcada, vrp_max_1d_mw=vrp)


def control(marcadas=0, altas=0, desp=0, sin_leer=0):
    v = ["chaiten_domo", "tupungatito_crater", "isluga_crater"]
    n = [f(v[i % 3], alto=i < 131, marcada=(i < altas) or (131 <= i < 131 + marcadas - altas), leida=i < 681 - sin_leer) for i in range(681)]
    return n + [f(v[i % 3], cielo="despejada", marcada=i < desp) for i in range(149)]


def contraste(marcadas, con_vrp, ceros=100, ceros_vrp=20, area="lascar_crater"):
    return [f(area, "contraste", marcada=True, vrp="2" if i < con_vrp else "1.0") for i in range(marcadas)] + \
           [f(area, "contraste", vrp="2" if i < ceros_vrp else "0") for i in range(ceros)]


@pytest.mark.parametrize("m,a,d,s,esperado", [(6, 2, 1, 0, "pasa"), (7, 2, 1, 0, "no pasa"), (6, 3, 1, 0, "no pasa"), (6, 2, 2, 0, "no pasa"),
                                              (4, 2, 1, 2, "pasa"), (5, 2, 1, 2, "no concluyente")])
def test_control(m, a, d, s, esperado):
    assert e.decidir(control(m, a, d, s) + contraste(10, 8))["veredicto"] == esperado


@pytest.mark.parametrize("m,v,cv,esperado", [(10, 8, 20, "pasa"), (10, 7, 20, "no pasa"), (9, 9, 0, "no concluyente"), (10, 8, 41, "no pasa"), (10, 8, 40, "pasa")])
def test_contraste(m, v, cv, esperado):
    assert e.decidir(control() + contraste(m, v, 100, cv))["contraste"]["resultado"] == esperado


def test_el_azar_se_pondera_por_volcan():
    c = e.decidir(control() + contraste(15, 15, 100, 30) + contraste(5, 5, 100, 10, "chillan_crater"))["contraste"]
    assert c["pct_en_cero"] == 25.0


def test_por_volcan_dos_de_69_pasan_y_tres_no():
    r = lambda k: e.decidir([f("caulle_crater", marcada=i < k) for i in range(69)])["por_volcan"]["caulle_crater"]["resultado"]
    assert (r(2), r(3)) == ("pasa", "no pasa")


def test_la_variante_contiene_a_v15_y_a_todo_pixel_con_1600_sobre_70():
    g = np.random.default_rng(1); rad = {k: g.uniform(0, 120, (200, 200)) for k in ("b703", "b800", "b1600", "b2200")}
    v15, n, var, completa = e.contar(rad, np.ones((200, 200), bool))
    from swir import nhi
    assert completa and (var >= np.any(nhi.clases_nhi_s2(**rad), axis=0)).all() and var[rad["b1600"] >= 70].all() and n > v15 > 0
