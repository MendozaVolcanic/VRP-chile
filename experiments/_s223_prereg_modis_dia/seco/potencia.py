"""Potencia de la regla final (leer_prereg.py) si el régimen de los días 2026-12-09 a 12-12 (sólo Aqua, ya vistos) se
mantuviera: 200 ventanas de 14 días armadas sorteando días de esos 4 con reemplazo (semilla 1). Peor caso: cada pasada
pareada tiene probabilidad 8/186 (la tasa sin pareo de la ventana de S222) de sumar una pasada de MIROVA sin pareo.
Optimista: 4 días de origen y sin dependencia entre días vecinos."""
import csv, importlib.util, math, os, random, sys
from collections import Counter, defaultdict
sys.dont_write_bytecode = True
P = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("lp", os.path.join(os.path.dirname(P), "leer_prereg.py"))
lp = importlib.util.module_from_spec(spec); spec.loader.exec_module(lp)
dias = defaultdict(list)
for r in csv.DictReader(open(os.path.join(P, "a_14d_1129_1212", "pasadas.csv"), encoding="utf-8")):
    if r["b"] == "MODIS" and r["franja"] == "dia" and r["h_mirova"] and r["h_tablero"] and "2026-12-09" <= r["acq"][:10] <= "2026-12-12":
        dias[r["acq"][:10]].append(float(r["h_tablero"]) - float(r["h_mirova"]))
claves = sorted(dias); rng = random.Random(1); c = Counter()
for _ in range(200):
    pd, peor = {}, {}
    for k in range(14):
        xs = list(dias[claves[rng.randrange(4)]])
        pd[f"d{k:02d}"] = xs
        peor[f"d{k:02d}"] = xs + [math.inf] * sum(rng.random() < 8 / 186 for _ in xs)
    a = lp.regla(*lp.ic90_bloques(pd)); b = lp.regla(*lp.ic90_bloques(peor))
    c[(a, b, a if a == b else "INDETERMINADO")] += 1
for k, n in sorted(c.items(), key=lambda x: -x[1]): print(n, "pareadas", k[0], "| peor caso", k[1], "| veredicto", k[2])
