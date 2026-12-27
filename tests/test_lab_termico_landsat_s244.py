# -*- coding: utf-8 -*-
"""S244. Serie térmica de Landsat en el cráter (laboratorio): medida, controles, nube y veredicto, con escenas sintéticas."""
import json
from pathlib import Path

import numpy as np
import pytest

from swir import termico_landsat as tl

N = 401


def cono(radio=150.0):
    """Cono de 3000 m con pendiente suave, centrado en el cráter; grilla de 30 m."""
    c = (N * 30) / 2
    xx, yy = np.meshgrid((np.arange(N) + .5) * 30, N * 30 - (np.arange(N) + .5) * 30)
    d = np.hypot(xx - c, yy - c)
    ang = np.arctan2(yy - c, xx - c)
    z = 3000 - 0.25 * d + 40 * np.sin(3 * ang)
    return tl.Geometria(z, 0.0, N * 30.0, c, c, radio, 32719)


GEO = cono()


def noche(calor=0.0, ruido=0.2, semilla=0, grad=-6.5):
    t = 5 + grad * GEO.z / 1000 + np.random.default_rng(semilla).normal(0, ruido, GEO.z.shape)
    t[GEO.crater] += calor
    return t


def test_controles_son_ocho_sin_traslape_y_fuera_del_crater():
    c = np.array(GEO.controles)
    assert len(c) == 8
    r = np.hypot(c[:, 0] - GEO.cx, c[:, 1] - GEO.cy)
    assert r.min() >= tl.CONTROL_MIN_M and r.max() <= tl.CONTROL_MAX_M
    for i in range(8):
        for j in range(i):
            assert np.hypot(*(c[i] - c[j])) >= 2 * GEO.radio_m


def test_controles_dependen_solo_del_relieve():
    assert cono().controles == GEO.controles


def test_noche_mide_el_calor_del_crater_y_no_el_efecto_de_la_altura():
    m = tl.medir(noche(12.0), GEO, dia=False)
    assert m["despejada"] is True
    assert m["dif"] == pytest.approx(12.0, abs=1.2)
    assert m["senal"] == pytest.approx(12.0, abs=1.0)
    assert m["t_max"] == pytest.approx(m["t_entorno"] + m["dif"], abs=0.11)
    assert all(abs(k) < 1.5 for k in m["dif_controles"])


def test_sin_calor_la_senal_es_nula():
    assert abs(tl.medir(noche(0.0), GEO, dia=False)["senal"]) < 0.6


def test_noche_nublada_por_gradiente():
    assert tl.medir(noche(12.0, grad=-1.0), GEO, dia=False)["despejada"] is False


def test_dia_corrige_el_sol_de_cada_ladera():
    sol = (60.0, 40.0)
    t = 20 - 6.0 * GEO.z / 1000 + 25 * GEO.iluminacion(*sol)
    m = tl.medir(t, GEO, dia=True, qa=np.zeros(t.shape, np.uint16), sol=sol)
    assert abs(m["senal"]) < 0.5 and max(map(abs, m["dif_controles"])) < 1.0


@pytest.mark.parametrize("b,desp", [(1, False), (2, False), (3, False), (4, True), (5, True)])
def test_dia_nube_descarta_y_sombra_o_nieve_no(b, desp):
    qa = np.zeros(GEO.z.shape, np.uint16)
    qa[GEO.d <= 600] = 1 << b
    m = tl.medir(noche(5.0), GEO, dia=True, qa=qa, sol=(60.0, 40.0))
    assert m["despejada"] is desp


def test_sin_dato_en_el_crater_no_es_frio():
    t = noche(5.0)
    t[GEO.crater] = np.nan
    m = tl.medir(t, GEO, dia=False)
    assert m["util"] is False and "t_max" not in m


def test_control_tapado_no_cuenta_y_con_menos_de_seis_no_hay_senal():
    t = noche(5.0)
    for k in GEO.discos[:3]:
        t[k] = np.nan
    m = tl.medir(t, GEO, dia=False)
    assert m["dif_controles"][:3] == [None] * 3 and m["util"] is False


def tomas(senales, controles):
    return [{"dia": False, "despejada": True, "util": True, "dif": s, "senal": round(s - float(np.median(c)), 2),
             "dif_controles": list(c)} for s, c in zip(senales, controles)]


def test_veredicto_sirve_cuando_se_ve_encenderse():
    r = np.random.default_rng(1)
    c = r.normal(0, 1, (30, 8))
    s = np.r_[r.normal(5, 1, 20), r.normal(60, 5, 10)]
    v = tl.veredicto(tomas(s, c))
    assert v["resalta"] and not v["control_se_mueve_igual"] and v["sirve"] == "si"


def test_veredicto_no_sirve_si_el_control_se_mueve_igual():
    r = np.random.default_rng(2)
    comun = r.normal(0, 10, 30)
    v = tl.veredicto(tomas(20 + comun, comun[:, None] + r.normal(0, .5, (30, 8))))
    assert v["control_se_mueve_igual"] and v["sirve"] == "no"


def test_veredicto_no_sirve_si_la_senal_cabe_en_el_ruido():
    r = np.random.default_rng(3)
    v = tl.veredicto(tomas(1 + r.normal(0, 3, 40), r.normal(0, 3, (40, 8))))
    assert v["sirve"] == "no" and not v["resalta"]


def test_veredicto_con_pocas_tomas_no_se_puede_decir():
    v = tl.veredicto(tomas([50.0] * 9, np.zeros((9, 8))))
    assert v["sirve"] == "no_se_puede_decir" and v["n"] == 9


def test_veredicto_ignora_las_nubladas():
    t = tomas([50.0] * 12, np.zeros((12, 8)))
    for x in t[:5]:
        x["despejada"] = False
    assert tl.veredicto(t)["n"] == 7


def test_un_paso_una_toma_y_la_definitiva_gana():
    e = [{"id": "LC08_L1GT_120158_20260908_20260908_02_RT"}, {"id": "LC08_L1GT_120158_20260908_20260915_02_T2"},
         {"id": "LC09_L2SP_233086_20260908_20260915_02_T1"}, {"id": "LC09_L2SP_233085_20260908_20260915_02_T1"}]
    assert [x["id"] for x in tl.una_por_paso(e)] == [e[1]["id"], e[3]["id"]]


def test_radiancia_de_st_trad_con_la_escala_de_usgs():
    r = tl.radiancia_trad(np.array([[9000, -9999]], np.int16))
    assert r[0, 0] == pytest.approx(9.0) and np.isnan(r[0, 1])


@pytest.mark.parametrize("azimut,ladera", [(0, (0, 1)), (90, (1, 0)), (180, (0, -1)), (270, (-1, 0))])
def test_la_ladera_que_mira_al_sol_recibe_mas(azimut, ladera):
    """En un cono, con el sol al norte la ladera norte es la más iluminada; y así con los cuatro rumbos."""
    i = GEO.iluminacion(azimut, 30.0)
    hacia = ((GEO.xx - GEO.cx) * ladera[0] + (GEO.yy - GEO.cy) * ladera[1]) / np.maximum(GEO.d, 1)
    anillo = (GEO.d > 1000) & (GEO.d < 5000)
    assert i[anillo & (hacia > .9)].mean() > i[anillo & (hacia < -.9)].mean() + 0.1


def test_encenderse_basta_aunque_la_senal_tipica_quepa_en_el_ruido():
    r = np.random.default_rng(4)
    c = r.normal(0, 1, (30, 8))
    v = tl.veredicto(tomas(np.r_[r.normal(0, 1, 25), [60] * 5], c))
    assert not v["se_veria_apagarse"] and v["se_vio_encenderse"] and v["sirve"] == "si"


def test_villarrica_sin_las_noches_del_ultimo_anio_queda_en_reserva():
    """Las noches que hay se eligieron por estar frías: mientras falten las otras, el juicio de 12 meses no se afirma."""
    s = {"area": {"id": "villarrica_crater"}, "hasta": "2026-12-27", "noches_sin_bajar": ["2026-05-01"],
         "veredicto": {p: {"dia": {"sirve": "no"}, "noche": {"sirve": "si"}} for p in ("12_meses", "toda")}}
    s["reservas"] = tl.reservas(s)
    assert tl.lectura(s, "12_meses", "noche") == "no_se_puede_decir"
    assert tl.lectura(s, "toda", "noche") == "si" and tl.lectura(s, "12_meses", "dia") == "no"
    assert s["veredicto"]["12_meses"]["noche"]["sirve"] == "si"      # el resultado del criterio sellado queda a la vista


@pytest.mark.parametrize("area,faltan", [("villarrica_crater", ["2025-12-01"]), ("villarrica_crater", []), ("chillan_crater", ["2026-05-01"])])
def test_la_reserva_se_levanta_al_completar_el_anio_y_es_solo_de_villarrica(area, faltan):
    assert tl.reservas({"area": {"id": area}, "hasta": "2026-12-27", "noches_sin_bajar": faltan}) == {}
