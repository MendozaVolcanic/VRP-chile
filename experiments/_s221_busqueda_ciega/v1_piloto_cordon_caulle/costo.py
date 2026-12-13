# -*- coding: utf-8 -*-
"""Costo de leer la grilla completa (51 x 51 km) de un volcán con el lector por rango de la etapa 2b (v1_leer.py, sin
modificarlo: se importa y sólo se cambian el punto y el semilado del recorte). Mide bytes leídos por red, tiempo y
tamaño en disco del recorte para N pasadas. Escribe los recortes y costo_salida.txt en esta carpeta (C:).

Uso: python -I costo.py <Volcan> <lat> <lon> <semilado_km> <n_pasadas> <t0 ISO> <t1 ISO>
"""
import importlib.util, io, os, sys, time
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
SV = "D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs"
spec = importlib.util.spec_from_file_location("v1", os.path.join(SV, "v1_leer.py"))
V1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V1)
volcan, la, lo, semi, n, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), sys.argv[6], sys.argv[7]
V1.PT = (la, lo)
V1.SEMI_KM = semi
out_dir = os.path.join(AQUI, "costo_recortes", volcan)
os.makedirs(out_dir, exist_ok=True)
sal = io.open(os.path.join(AQUI, "costo_salida.txt"), "a", encoding="utf-8")
ps = V1.pasadas("VJ1", t0, t1)[:n]
tot_b, tot_t, tot_d, ok = 0, 0.0, 0, 0
for p in ps:
    t = time.time()
    r, b, meta = V1.leer(p)
    dt = time.time() - t
    tot_t += dt
    tot_b += b or 0
    if r is not None:
        f = os.path.join(out_dir, f"VJ1_{p['t'][:16].replace(':', '')}.npz")
        np.savez_compressed(f, t=p["t"], plat="VJ1", **r)
        tot_d += os.path.getsize(f)
        ok += 1
        forma = r["lat"].shape
    else:
        forma = None
    print(f"{volcan} {p['t']}: {(b or 0) / 1e6:.1f} MB leídos, {dt:.0f} s, recorte {forma}", file=sal, flush=True)
print(f"{volcan} semilado {semi} km: {ok} de {len(ps)} pasadas; {tot_b / 1e6 / max(len(ps), 1):.1f} MB leídos por pasada; "
      f"{tot_t / max(len(ps), 1):.0f} s por pasada (1 hilo); {tot_d / 1e6 / max(ok, 1):.2f} MB en disco por pasada", file=sal, flush=True)
