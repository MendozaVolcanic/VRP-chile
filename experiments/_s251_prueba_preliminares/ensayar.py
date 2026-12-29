"""Ensayo sin NASA: la misma medición y el mismo juez sobre recortes ya usados de volcanes de aquí, tratados como ajenos. Tiene que ver
la ganancia conocida (la caja en Isluga) y, con los brazos al revés, decir NO. Uso: python ensayar.py CARPETA_ZIPS OBJETIVOS_CAJA_S250 K N"""
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from evaluar import celdas, comparar, fondo
from medir import medir

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    O, R, k, n = {o["id"]: o for o in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))}, {}, int(sys.argv[3]), int(sys.argv[4])
    S = []
    for f in sorted(Path(sys.argv[1]).glob("*.zip")):
        z = zipfile.ZipFile(f)
        S += [(z, x) for x in z.namelist() if x.endswith(".npz")]
    for z, x in S[k::n]:
        o = O[int(re.search(r"v_(\d+)", x)[1])]
        with np.load(io.BytesIO(z.read(x))) as q:
            d = {a: q[a] for a in q.files}
        R[str(o["id"])] = {"brazos": medir({a: d[a] for a in ("I04", "I05", "saturado_mir")}, d["lat"], d["lon"],
                                           {a[4:]: v for a, v in d.items() if a.startswith("ang_")}, o["volcan"], "VIIRS375")}
    H = [dict(id=i, volcan=o["volcan"], hora_utc=o["hora_utc"], npix=o["mirova_npix"], l_hot=o["mirova_l_hot"], l_bk=o["mirova_l_bk"],
              mw=o["mirova_mw"]) for i, o in O.items() if str(i) in R]
    comparar("caja", H, R, "hoy", "caja", celdas, 6)
    comparar("caja AL REVÉS (control: NO)", H, R, "caja", "hoy", celdas, 6)
    g = [o for o in H if o["npix"] >= 4]
    comparar("fondo", g, R, "caja", "caja_fondo", fondo, 6)
