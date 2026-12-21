# -*- coding: utf-8 -*-
"""S230, cambio declarado 1 (después de ver el placebo; PREREGISTRO.md regla 4 dejó la regla 2 SIN CALIBRAR).

POR QUÉ. El placebo mostró que dos discos de flanco sin calor conocido «se distinguen» en 60 a 75 % de los pares: cada
sitio tiene un desvío persistente propio contra su anillo (altura, pendiente, tipo de suelo, emisividad, nieve), que el
remuesteo de noches no toma como ruido porque se repite todas las noches. La vara correcta no es el 0, sino la
distribución de diferencias entre sitios sin calor: la diferencia Los Venados menos X se compara con las diferencias de
TODOS los pares (control del radio de Los Venados, control del radio de X), medidas en las mismas pasadas con el mismo
cálculo. Veredicto: «VENADOS SUPERA A X» si la diferencia real queda sobre el percentil 95 de esa distribución; «X SUPERA
A VENADOS» si queda bajo el percentil 5; si no, «NO SE DISTINGUEN» (dentro de lo que dos sitios cualquiera difieren).
Además, para cada área, su posición entre las medias de sus controles (como apilado.py), que es la misma vara aplicada a
una sola área.
Uso: python -I comparar_calibrado.py <carpeta con pasadas.csv>; escribe comparar_calibrado.json y _salida.txt."""
import csv, io, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
OUT = sys.argv[1]
SAL = io.open(os.path.join(OUT, "comparar_calibrado_salida.txt"), "w", encoding="utf-8")
RADIO = {a[0]: a[4] for a in C.AREAS}
def log(*a):
    print(*a, flush=True); print(*a, file=SAL, flush=True)
filas = list(csv.DictReader(open(os.path.join(OUT, "pasadas.csv"), encoding="utf-8")))
cen = {r["t_utc"] + r["plat"]: float(r["cenit"]) for r in filas if r["tipo"] == "area" and r["clave"] == "crater"}
CONJ = {"todas": lambda p: True, "cenit<40": lambda p: cen.get(p, 99) < 40}
res = {}
for med in ("vrp_mw", "vrp_corr_mw"):
    v = {}
    for r in filas:
        if r[med] not in ("", None):
            v.setdefault(r["id"], {})[r["t_utc"] + r["plat"]] = float(r[med])
    for conj, f in CONJ.items():
        for otro in ("azufral", "sopas", "trahuilco", "crater"):
            for escala in ("total", "densidad"):
                fa = 1.0 if escala == "total" else 1 / (math.pi * RADIO["venados"] ** 2)
                fb = 1.0 if escala == "total" else 1 / (math.pi * RADIO[otro] ** 2)
                ps = [p for p in v["venados"] if p in v[otro] and f(p)]
                real = (np.mean([v["venados"][p] for p in ps]) * fa - np.mean([v[otro][p] for p in ps]) * fb)
                ca = [i for i in v if i.startswith("venados_c")]
                cb = [i for i in v if i.startswith(otro + "_c")]
                nul = []
                for ia in ca:
                    for ib in cb:
                        qs = [p for p in ps if p in v[ia] and p in v[ib]]
                        if len(qs) < 0.5 * len(ps):
                            continue
                        nul.append(np.mean([v[ia][p] for p in qs]) * fa - np.mean([v[ib][p] for p in qs]) * fb)
                nul = np.array(nul)
                p05, p95 = np.percentile(nul, [5, 95])
                pos = float((nul < real).mean())
                ver = "VENADOS SUPERA A " + otro.upper() if real > p95 else (otro.upper() + " SUPERA A VENADOS" if real < p05 else "NO SE DISTINGUEN")
                res[f"{med}|{conj}|{escala}|venados-{otro}"] = {"dif": float(real), "nulo_p05": float(p05), "nulo_p95": float(p95),
                                                              "fraccion_nulo_bajo_la_dif": pos, "pares_nulo": int(nul.size),
                                                              "n_pasadas": len(ps), "veredicto": ver}
                log(f"{med:12s} {conj:9s} {escala:8s} Venados - {otro:9s}: {real:+.3f}; pares de control: P5 {p05:+.3f}, "
                    f"P95 {p95:+.3f} ({nul.size} pares); la diferencia supera al {100 * pos:5.1f} % -> {ver}")
json.dump(res, open(os.path.join(OUT, "comparar_calibrado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
