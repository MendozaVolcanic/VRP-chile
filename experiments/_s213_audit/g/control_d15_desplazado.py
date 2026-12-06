"""Control más justo para C2 (D15): las mismas distancias de MIROVA desplazadas +0,137 km contra la red del paso REAL.
Si la red es tan densa que cualquier número cae cerca de un nodo, este control también daría cerca de 1.
Uso: python control_d15_desplazado.py <raiz_main>"""
import csv, io, math, sys
from pathlib import Path
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
raiz = Path(sys.argv[1]); sys.path.insert(0, str(raiz))
from pipeline.mirova_csv_loader import normalize_sensor
paso = {"VIIRS375": 0.375, "VIIRS750": 0.75, "MODIS": 1.0}; d = {k: [] for k in paso}
for r in csv.DictReader(open(raiz/"latest_consolidado.csv", encoding="utf-8")):
    try: v, x = float(r["VRP_MW"]), float(r["Distancia_km"])
    except: continue
    b = normalize_sensor(r["Sensor"])
    if v > 0 and b in d: d[b].append(x)
for b, xs in d.items():
    p = paso[b]; n = int(31/p)+2
    nd = np.array(sorted({round(math.hypot(i, j)*p, 6) for i in range(n) for j in range(i, n)}))
    for etq, a in (("real", np.array(xs)), ("desplazado_+0.137", np.array(xs)+0.137)):
        i = np.clip(np.searchsorted(nd, a), 1, len(nd)-1)
        c = np.minimum(abs(a-nd[i]), abs(a-nd[i-1]))
        print(b, etq, "n", a.size, "frac<=0.01km", round(float((c <= 0.01).mean()), 3), "mediana_dist_km", round(float(np.median(a)), 2))
