# -*- coding: utf-8 -*-
"""Mide pasadas con el perfil de VRP_PROFILE cargado entero, como lo carga el pipeline, e imprime los records. No es una prueba:
la corre tests/test_encender_recorte_s251.py en un proceso por perfil, porque pipeline.profile se lee una sola vez, al importar.

Con un argumento CONSTANTE=valor (JSON) cambia esa constante antes de medir: es el control de la comparación."""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
for _d in (AQUI.parent, AQUI):
    sys.path.insert(0, str(_d))
import pipeline.profile as PERFIL  # noqa: E402
import scripts.recortes_via as RV  # noqa: E402
import test_reglas_mirova_s250 as T  # noqa: E402

# un foco en el cráter, otro al lado y otro pegado al marco oeste, donde el borde decide
FOCOS = ((0.0, 0.0, 340.0), (1.0, 0.5, 330.0), (-24.5, 3.0, 335.0))


def medir():
    out = {}
    for f in sorted((AQUI / "datos_s251_recorte").glob("*/*.npz")):
        sensor = {"MODIS": "MODIS_TERRA", "VIIRS750": "VIIRS_NOAA21_750", "VIIRS375": "VIIRS_NOAA21"}[f.name.split("__")[0]]
        out[f"real {f.parent.name} {f.name.split('.A')[0]}"] = RV.medir(f, T.V[f.parent.name], sensor)
    for luz, sol in (("noche", T.NOCHE), ("dia", T.DIA)):
        for sat in (False, True):
            out[f"VIIRS375 {luz}{' saturada' if sat else ''}"] = T.correr("VIIRS375", sol=sol, focos=FOCOS, saturados=sat)
    return out


if __name__ == "__main__":
    for a in sys.argv[1:]:
        k, v = a.split("=", 1)
        assert hasattr(PERFIL, k), k
        setattr(PERFIL, k, json.loads(v))
    print("@@" + json.dumps({"perfil": PERFIL.PROFILE_NAME, "records": medir()}))
