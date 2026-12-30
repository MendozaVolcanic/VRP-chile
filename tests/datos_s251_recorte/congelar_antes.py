# -*- coding: utf-8 -*-
"""Congela antes.json: los records de la vía ANTES de S251, con el perfil de producción. Se corrió una vez sobre origin/main
3e42ff271, sin las reglas nuevas en el código; correrlo después no prueba nada."""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
for d in (AQUI.parents[1], AQUI.parent):
    sys.path.insert(0, str(d))
import scripts.recortes_via as RV  # noqa: E402
import test_reglas_mirova_s250 as T  # noqa: E402

FOCOS = ((0.0, 0.0, 340.0), (1.0, 0.5, 330.0), (-24.5, 3.0, 335.0))      # el último, pegado al marco oeste
SOLES = {"noche": T.NOCHE, "dia": T.DIA, "reflejo": T.REFLEJO}


def casos():
    for fam in ("VIIRS750", "VIIRS375", "MODIS"):
        for nombre, sol in SOLES.items():
            yield f"{fam} {nombre}", lambda fam=fam, sol=sol: T.correr(fam, sol=sol, focos=FOCOS, saturados=fam == "VIIRS375")
    for f in sorted(AQUI.glob("*/*.npz")):
        yield f"{f.parent.name} {f.name}", lambda f=f: RV.medir(f, T.V[f.parent.name], "X")


if __name__ == "__main__":
    (AQUI / "antes.json").write_text(json.dumps({k: f() for k, f in casos()}, indent=1) + "\n", encoding="utf-8", newline="\n")
