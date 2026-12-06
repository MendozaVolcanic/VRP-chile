"""¿Hubo «fondo perdido en parte» en los records de la vía escritos antes de que existiera la marca alertados_sin_fondo?
(frente G, auditoría S213). Uso: python fondo_perdido_historia.py <repo> <commit>

Fenómeno: vrp_mirova suma L_bk con nansum; un alertado sin fondo (fillmissing2 no extrapola fuera de la envolvente)
aporta su radiancia ENTERA como exceso. Un píxel MODIS a 270 K vale ~coef x B(270 K) MW de más.
Detector indirecto: L_bk / npix es la radiancia media de fondo por alertado. Con un alertado sin fondo de cada n, esa
media baja a (n-1)/n del fondo real; con n chico la temperatura implícita cae muchos kelvin. Se compara, por volcán y
sensor, la temperatura implícita de cada record contra la mediana de su volcán y sensor; se marcan los que quedan
15 K o más por debajo. En los records CON el campo (desde 2026-11-16) se sabe la verdad: sirven de control (los que
tienen alertados_sin_fondo > 0 tendrían que marcarse; los que tienen 0, casi nunca).
Control positivo sintético: un record de 2 alertados a 270 K con uno sin fondo.
"""
import io
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
repo, commit = sys.argv[1], sys.argv[2]
MAIN = Path("D:/vrp-trabajo/temporales/s213-audit/main")
sys.path.insert(0, str(MAIN))
from pipeline import mirova_v750_codigo as MV  # noqa: E402

git = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True).stdout
fam = lambda s: "MODIS" if s.startswith("MODIS") else ("VIIRS750" if s.endswith("_750") else "VIIRS375")
LAM = {f: MV.FAMILIAS[f]["lam_mir"] for f in MV.FAMILIAS}

print("inflado por un alertado sin fondo a 270 K, MW:",
      {f: round(float(MV.temperatura_a_radiancia(270.0, LAM[f]) * MV.FAMILIAS[f]["coef"]), 3) for f in LAM})
b = float(MV.temperatura_a_radiancia(270.0, LAM["MODIS"]))
print("control sintético MODIS, 2 alertados, uno sin fondo: T implícita",
      round(float(MV.radiancia_a_temperatura(np.array([b / 2]), LAM["MODIS"])[0]), 1), "K contra 270")

arch = [l.split("\t")[1] for l in git("ls-tree", commit, "data/mirova_equivalent/").decode().splitlines() if l.endswith(".json")]
filas = defaultdict(list)
for a in arch:
    vol = a.split("/")[-1][:-5]
    for r in json.loads(git("show", f"{commit}:{a}"))["records"]:
        d = r.get("diag_codigo_mirova") or {}
        n = r.get("n_anomalous_pixels") or 0
        if r.get("via_codigo_mirova") is not True or n <= 0 or not isinstance(d.get("L_bk"), (int, float)):
            continue
        f = fam(str(r.get("sensor")))
        lb = d["L_bk"] / n
        t = float(MV.radiancia_a_temperatura(np.array([lb]), LAM[f])[0]) if lb > 0 else 0.0
        filas[(vol, f)].append((t, d.get("alertados_sin_fondo"), n, r.get("vrp_mw"), r.get("datetime_utc"),
                                d.get("dayflag")))
res = defaultdict(lambda: defaultdict(int))
ej = defaultdict(list)
for (vol, f), L in filas.items():
    med = float(np.median([x[0] for x in L]))
    for t, sf, n, v, dt, dfl in L:
        marcado = t < med - 15
        clave = "con_campo" if isinstance(sf, int) else "sin_campo"
        res[f][f"{clave}_n"] += 1
        if marcado:
            res[f][f"{clave}_marcados"] += 1
            if len(ej[f]) < 8:
                ej[f].append((vol, dt, round(t, 1), round(med, 1), n, v, sf, dfl))
        if isinstance(sf, int) and sf > 0:
            res[f]["con_campo_sin_fondo_verdad"] += 1
            res[f]["con_campo_sin_fondo_y_marcado"] += int(marcado)
print(json.dumps({k: dict(v) for k, v in res.items()}, indent=1))
print(json.dumps(ej, indent=1, default=str))
