"""S221: el piso B no resta 0,29 W m-2 sr-1 um-1 a la banda 10 de Landsat 8 en Colección 2 (doble corrección).

POR QUÉ: Layana et al. 2020 §2.5 (p. 8) resta 0,29 a la radiancia de la banda 10 citando a Blackett 2014 (Remote
Sens. 6:2282, p. 7, Ec. 3), que trabajó con productos procesados antes del 3 de febrero de 2014. Ese 0,29 es el
offset medio de luz parásita que USGS empezó a quitar en el procesamiento desde esa fecha (Gerace y Montanaro 2017,
RSE 191:246, p. 247: «average absolute error removed (0.29 ... Band 10 ...)»); en la Colección 1 USGS lo reemplazó
por la corrección completa de luz parásita (aviso de calibración del 2019-12-15: la corrección inicial de 2014 «was
removed with the Collection 1 implementation of the comprehensive stray light correction»), y la Colección 2 la trae
(DFCB LSDS-1822 v7.0, p. 34 del PDF: campo DATA_SOURCE_TIRS_STRAY_LIGHT_CORRECTION). El lector del proyecto sólo lee
Colección 2 nivel 1 (landsat_ot_c2_l1), así que restar 0,29 quita dos veces el mismo sesgo.
"""
import math
from types import SimpleNamespace

import numpy as np
import pytest

from swir import detector_piso_b as pb

K1_L8_B10 = 774.8853
K2_L8_B10 = 1321.0789
EPS, TAU, UP = 0.82, 0.97, 0.19


def _escena(tir, plataforma, id_escena):
    forma = tir.shape
    falso = np.zeros(forma, dtype=bool)
    nir = np.full(forma, 1.0)
    filas, cols = np.indices(forma)
    signo = np.where((filas + cols) % 2 == 0, -1.0, 1.0)
    return SimpleNamespace(
        id_escena=id_escena, plataforma=plataforma, sensor="OLI", pixel_m=30.0,
        nir=np.full(forma, 0.2), swir1=np.full(forma, 0.2), swir2=np.full(forma, 0.2),
        rad_nir=nir, rad_swir1=20.0 + signo, rad_swir2=10.0 + signo, tir_rad=tir, tir_tb_k=None,
        saturado_nir=falso.copy(), saturado_swir1=falso.copy(), saturado_swir2=falso.copy(),
        nube=falso.copy(), valido=~falso, meta={"K1": K1_L8_B10, "K2": K2_L8_B10})


def _tir_sensor(r_term):
    """Radiancia del sensor que, con la Ec. 32 sin offset, da r_term: L = R x eps x tau + U."""
    return r_term * EPS * TAU + UP


def _caso():
    forma = (6, 6)
    filas, cols = np.indices(forma)
    r_term = 9.0 + np.where((filas + cols) % 2 == 0, -1.0, 1.0)   # fondo: media 9, desvío 1, umbral 11
    r_term[0, 0] = 12.5                                              # candidato térmico
    cand = np.zeros(forma, dtype=bool)
    cand[0, 0] = cand[0, 1] = True
    return _tir_sensor(r_term), cand


def test_landsat8_coleccion2_no_resta_0_29_a_la_banda_10():
    tir, cand = _caso()
    t = pb.medir(_escena(tir, "Landsat-8", "LC08_L1TP_233076_20130428_20200912_02_T1"), cand)["tir"]
    assert t["n_pix"] == 1
    # Con la resta, la radiancia térmica bajaría 0,29 / (0,82 x 0,97) = 0,3646 en cada píxel.
    assert t["radiancia_w_m2_sr_um"] == pytest.approx(12.5, rel=1e-6)
    assert t["mu"] == pytest.approx(9.0, rel=1e-6)
    tb = K2_L8_B10 / math.log(K1_L8_B10 / 12.5 + 1.0)
    assert t["tb_max_k"] == pytest.approx(tb, rel=1e-6)
    assert t["flujo_radiativo_mw"] == pytest.approx(5.670374419e-8 * EPS * tb ** 4 * 900.0 / 1e6, rel=1e-5)


def test_landsat8_y_landsat9_dan_el_mismo_bloque_tir_con_la_misma_radiancia():
    tir, cand = _caso()
    t8 = pb.medir(_escena(tir, "Landsat-8", "LC08_L1TP_233076_20261110_20261124_02_T1"), cand)["tir"]
    t9 = pb.medir(_escena(tir, "Landsat-9", "LC09_L1TP_233076_20261204_20261204_02_T1"), cand)["tir"]
    assert t8 == t9


def test_ec32_sin_offset_por_defecto():
    # (10 - 0,19) / (0,82 x 0,97) = 9,81 / 0,7954
    r = pb.radiancia_tir_termica(np.array([10.0]))
    assert r[0] == pytest.approx(9.81 / 0.7954)


def test_version_del_bloque_sube_a_2_para_distinguir_registros_con_el_0_29():
    """Los registros con version 1 (hasta S220) tienen la banda 10 de Landsat 8 menos 0,29; los de version 2, no.

    POR QUÉ: el flujo diario no vuelve a leer las escenas ya registradas, así que en data/swir/ conviven las dos; la
    versión es lo que dice cuál es cuál (docs/SWIR_ESQUEMA.md).
    """
    tir, cand = _caso()
    assert pb.VERSION == 2
    assert pb.medir(_escena(tir, "Landsat-8", "LC08_X_02_T1"), cand)["version"] == 2


def test_la_ficha_ya_no_dice_que_se_resta_el_0_29():
    """Verificador del PR (S221, hallazgo 1): la ficha publicable tiene que decir lo mismo que el código."""
    from pathlib import Path
    ficha = (Path(__file__).resolve().parents[1] / "docs" / "SWIR_FICHA.md").read_text(encoding="utf-8")
    assert "menos 0,29 W m⁻² sr⁻¹ µm⁻¹ en Landsat 8" not in ficha
    assert "pendiente de decisión" not in ficha.split("Sin el 0,29 de la banda 10")[1].split("\n- ")[0]
    assert "Sin el 0,29 de la banda 10" in ficha and "doble corrección" in ficha


def test_la_bibliografia_tiene_las_fuentes_del_arreglo():
    """Las fuentes que citan el código y la ficha para el arreglo están en docs/SWIR_BIBLIOGRAFIA.md con su DOI."""
    import re
    from pathlib import Path
    texto = (Path(__file__).resolve().parents[1] / "docs" / "SWIR_BIBLIOGRAFIA.md").read_text(encoding="utf-8")
    m = re.search(r"^### Blackett 2014.*?(?=^### |\Z)", texto, flags=re.M | re.S)
    assert m, "falta la sección de las fuentes de la banda 10"
    sec = m.group(0)
    for doi in ("10.3390/rs6032282", "10.1016/j.rse.2017.01.029", "10.1117/12.2276045"):
        assert re.search(re.escape("DOI " + doi) + r"(?![\w/-])", sec), doi
    assert "LSDS-1822" in sec and "DATA_SOURCE_TIRS_STRAY_LIGHT_CORRECTION" in sec
    assert "landsat-8-oli-and-tirs-calibration-notices" in sec
