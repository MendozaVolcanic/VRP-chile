"""El detector de producción contra el código original de MIROVA, en las tres resoluciones (S237).

QUÉ GUARDA. tests/data/octave_s237.npz trae entradas y salidas del .m de MIROVA (OSF zm62w) corrido en GNU Octave 11.3
el 2026-12-24: las alertas de cada escena y el VRP. Son una selección de las 1.853 escenas comparadas, con 0 diferencias
(experiments/_s237_octave/INFORME.md). Con esto la comparación se repite sin tener Octave instalado.

POR QUÉ. La cifra que se publica sale de una copia en Python del código de MIROVA. Las pruebas anteriores la comparan con
el original en VIIRS 750 de noche; ésta suma escenas de día, VIIRS 375, MODIS, varios focos, manto extenso, escenas con
huecos, calor pegado al borde del dato (fondo 0) y las cajas de los volcanes preliminares.

LÍMITE. En VIIRS 375 y MODIS el .m corrió con las longitudes de onda y el coeficiente de cada sensor: MIROVA no publica su
código para esos dos, así que ahí se prueba la traducción, no que MIROVA use esos números. El relleno del fondo
(fillmissing2) no existe en Octave y se prueba aparte contra MATLAB (tests/test_mirova_v750_codigo_s162.py)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import mirova_v750_codigo as M  # noqa: E402

Z = np.load(ROOT / "tests/data/octave_s237.npz")
META = json.loads(str(Z["meta"]))
IDS = [f"{i}-{m['familia']}-{m['grupo']}" for i, m in enumerate(META)]


def _correr(i, con_vrp=True):
    m, cfg = META[i], M.FAMILIAS[META[i]["familia"]]
    mir, tir = Z[f"mir_{i}"].astype(float), Z[f"tir_{i}"].astype(float)
    box = Z[f"box_{i}"].astype(float)
    box[box < 0] = np.nan
    mask = M.detectar_mirova(mir, tir, box, m["day"], m["sg"], lam_mir=cfg["lam_mir"], lam_tir=cfg["lam_tir"])
    vrp = M.vrp_mirova(mir, mask, coef=cfg["coef"])["VRP_MW"] if con_vrp and mask.any() else None
    return (np.flatnonzero(mask.ravel(order="F")) + 1).tolist(), vrp


@pytest.mark.parametrize("i", range(len(META)), ids=IDS)
def test_mismas_alertas_y_mismo_vrp_que_el_codigo_de_mirova(i):
    alertas, vrp = _correr(i)
    assert alertas == Z[f"ale_{i}"].tolist()
    if alertas:
        assert vrp == pytest.approx(META[i]["vrp"], rel=1e-9)


def test_la_muestra_cubre_los_tres_sensores_y_los_casos_dificiles():
    """Sin esto, una muestra recortada seguiría en verde sin probar lo que dice."""
    con = {(m["familia"], m["grupo"]) for i, m in enumerate(META) if Z[f"ale_{i}"].size}
    for f in M.FAMILIAS:
        assert {(f, g) for g in ("sint_focos", "sint_borde", "sint_huecos", "sint_manto")} <= con
        assert any(m["familia"] == f and not Z[f"ale_{i}"].size for i, m in enumerate(META))
    assert {("VIIRS750", "dia_real"), ("VIIRS375", "dia_real"), ("VIIRS375", "noche_real"), ("MODIS", "noche_real"),
            ("VIIRS375", "caja_preliminar"), ("MODIS", "caja_preliminar")} <= con


def test_la_muestra_acusa_un_detector_cambiado(monkeypatch):
    """Control: si el promedio de vecinos deja fuera a la celda central, escenas de los tres sensores dejan de coincidir."""
    con_centro = M._media_3x3_omitnan

    def sin_centro(a):
        n = np.isfinite(np.pad(a, 1, constant_values=0.0))
        cuenta = sum(n[1 + f:n.shape[0] - 1 + f, 1 + c:n.shape[1] - 1 + c].astype(int) for f in (-1, 0, 1) for c in (-1, 0, 1))
        propio = np.isfinite(a)
        with np.errstate(invalid="ignore", divide="ignore"):
            return (con_centro(a) * cuenta - np.where(propio, a, 0.0)) / (cuenta - propio)

    monkeypatch.setattr(M, "_media_3x3_omitnan", sin_centro)
    distintas = {m["familia"] for i, m in enumerate(META) if _correr(i, False)[0] != Z[f"ale_{i}"].tolist()}
    assert distintas == set(M.FAMILIAS)
