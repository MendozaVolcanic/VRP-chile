# -*- coding: utf-8 -*-
"""S255 (D43): el borde norte de la caja sensible del cráter de 2011 en Cordón Caulle, VIIRS 375.

EL FENÓMENO. Dentro de la caja el detector acepta contrastes chicos (0,003) y fuera exige 0,02 en NTI y 0,01 en ETI. El 2026-11-29 04:36 (NOAA-20)
el calor del cráter de 2011 llega justo al borde norte: la celda (43, 60), a 9,28 km del centro, tiene un contraste cercano a
0,006. Con la fila 43 dentro de la caja alerta y salen 0,891 MW a 9,28 km; con ella fuera salen 0,775 MW a 9,13 km, que es lo
que publica MIROVA (0,78 a 9,13). La fila 44 tiene que seguir dentro: sin ella se pierden cuatro pasadas que calzan.

QUÉ VIGILA (las celdas de la caja las fija tests/test_reglas_mirova_s250.py). (1) La cifra de esa pasada real con las reglas de producción. (2) Que MODIS, VIIRS 750
y los demás volcanes no lleven este rectángulo. (3) Que la historia medida con la caja anterior sólo se reemplace si se
nombra la regla que se retira.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO, REPO / "tests", REPO / "experiments" / "_s249_historia"):
    sys.path.insert(0, str(_d))
import aplicar_historia as A  # noqa: E402
import pipeline.mirova_v750_codigo as MV  # noqa: E402
import pipeline.profile as PERFIL  # noqa: E402
import pipeline.reglas_mirova as RG  # noqa: E402
import scripts.recortes_via as RV  # noqa: E402
import test_reglas_mirova_s250 as T  # noqa: E402

CAULLE = "PuyehueCordonCaulle"
MARCA = "v375_caja_2500m_r-4000_-250_5000_8375"


@pytest.fixture
def produccion(monkeypatch):
    f = A.flags_de("mirova_equivalent")
    for k in RG.CLAVES:
        monkeypatch.setattr(PERFIL, k, getattr(f, k))
    return f


def test_el_29_de_noviembre_da_la_cifra_y_la_distancia_de_mirova(produccion):
    ruta, = (REPO / "tests" / "datos_s255_caulle" / CAULLE).glob("*.npz")
    r = RV.medir(ruta, T.V[CAULLE], "VIIRS_NOAA20")
    celdas = {(p["fila"], p["col"]) for p in r["anomaly_pixels"]}
    g = MV.grilla_del_volcan(CAULLE, paso_m=375.0, clave_roi="roi_v375")
    lejos = max(np.hypot(f - 67, c - 66) * g["paso"] / 1000 for f, c in celdas)
    assert celdas == {(44, 58), (44, 59), (44, 60), (45, 58), (45, 59), (45, 60)}
    assert r["vrp_mw"] == pytest.approx(0.775, abs=0.002)      # MIROVA: 0,78
    assert lejos == pytest.approx(9.13, abs=0.005)             # MIROVA: 9,13 km, la celda alertada más lejana
    assert MARCA in r["diag_codigo_mirova"]["reglas_mirova"]


def test_ningun_otro_volcan_ni_sensor_lleva_el_rectangulo(produccion):
    con = {(f, v) for f in ("VIIRS375", "VIIRS750", "MODIS") for v in T.V
           if (RG.caja(produccion, f, v) or {}).get("rectangulo_m")}
    assert con == {("VIIRS375", CAULLE)}


# ------------------------------------------------------------------------------------- reemplazo de lo medido con la caja anterior
VIEJA, S251 = "v375_caja_2500m_r-4000_-250_5000_8750", "_s172_retro_s251"


def _rec(caja, vrp, perfil=S251, mas=()):
    reglas = sorted([x for x in RG.vigentes(A.flags_de(S251), "VIIRS375", CAULLE, 0) if "caja" not in x] + [caja, *mas])
    return {"datetime_utc": "2026-11-29 04:36", "sensor": "VIIRS_NOAA20", "vrp_mw": vrp, "n_anomalous_pixels": 6, "via_codigo_mirova": True,
            "product_version": "standard", "regimen": {"perfil": perfil, "codigo_sha": "a" * 40},
            "diag_codigo_mirova": {"triangulos": "grados", "dayflag": 0, "motivo_vacio": None, "reglas_mirova": reglas}}


def _reemplazar(publicado, **k):
    st = lambda r: {"volcano": CAULLE, "records": [r]}  # noqa: E731
    return A.reemplazar(st(publicado), st(_rec(MARCA, 0.775)), [], "2026-11-29", "2026-11-29", perfil=S251, **k)


def test_sin_nombrar_la_regla_que_se_retira_el_reemplazo_se_rehusa():
    with pytest.raises(A.Rehusado, match="5000_8750"):
        _reemplazar(_rec(VIEJA, 0.891))


def test_nombrandola_se_reemplaza_y_queda_listado():
    s, inf = _reemplazar(_rec(VIEJA, 0.891), retiradas=(VIEJA,))
    assert [r["vrp_mw"] for r in s["records"]] == [0.775]
    assert inf["reemplazados"] == 1 and inf["quedan_con_metodo_anterior"] == 0 and len(inf["cambios"]) == 1


def test_retirar_una_regla_no_abre_la_puerta_a_otra_ajena():
    with pytest.raises(A.Rehusado, match="regla_posterior"):
        _reemplazar(_rec(VIEJA, 0.891, mas=["regla_posterior"]), retiradas=(VIEJA,))


def test_no_se_puede_retirar_una_regla_que_el_perfil_si_trae():
    with pytest.raises(A.Rehusado, match="5000_8375"):
        _reemplazar(_rec(VIEJA, 0.891), retiradas=(MARCA,))


def test_un_paquete_medido_con_la_caja_anterior_ya_no_se_acepta():
    """Aplicar otra vez los de S252 a S254 devolvería la fila 43: tienen que rehusarse."""
    u = {"volcano": CAULLE, "records": [_rec(VIEJA, 0.891)]}
    inf = {"desde": "2026-11-29", "hasta": "2026-11-29", "huecos": []}
    with pytest.raises(A.Rehusado, match="5000_8750"):
        A.validar_union(u, inf, CAULLE, "2026-11-29", "2026-11-29", {"a" * 40}, S251)
