# -*- coding: utf-8 -*-
"""S223: completa los recortes VIIRS 375 nocturnos (NOAA-20 y NOAA-21, I04/I05) alrededor de Las Sopas con el mismo
lector por rango y el mismo recorte (PT Las Sopas, ±12 km) que los de noviembre de la etapa 2b de S220
(D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/recortes), para que el mes entero salga de un solo lector.
El lector se importa sin modificarlo. POR QUÉ procesos y no hilos: h5py serializa las llamadas a HDF5 (memoria
reference_s221_lectura_rango_laads). Tanda chica (decenas de pasadas): no compite con el NRT por el token.
Uso: python -I bajar_dic.py <carpeta_salida> <t0 ISO> <t1 ISO> [procesos]   (VRP_LECTOR=<ruta a v1_leer_750.py> para VIIRS 750)
"""
import importlib.util, io, os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
LECTOR = os.environ.get("VRP_LECTOR", "D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/v1_leer.py")  # VIIRS 750: v1_leer_750.py
spec = importlib.util.spec_from_file_location("v1", LECTOR)
V1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V1)
OUT, t0, t1 = sys.argv[1], sys.argv[2], sys.argv[3]
NP = int(sys.argv[4]) if len(sys.argv) > 4 else 4
assert V1.PT == (-40.495410, -72.160323) and V1.SEMI_KM == 12.0


def una(p):
    dest = os.path.join(OUT, f"{p['plat']}_{p['t'][:16].replace(':', '')}.npz")
    if os.path.exists(dest):
        return "ya"
    t = time.time()
    for k in range(3):
        try:
            out, nb, pos = V1.leer(p)
            if out is None:
                print(f"fuera {p['plat']} {p['t']}", flush=True)
                return "fuera"
            np.savez_compressed(dest, **out, t=p["t"], plat=p["plat"], bytes_leidos=nb or 0, **pos)
            print(f"ok {p['plat']} {p['t']} {out['lat'].shape} {time.time() - t:.0f} s", flush=True)
            return "ok"
        except Exception as ex:
            print(f"ERROR {k + 1} {p['plat']} {p['t']}: {type(ex).__name__}: {str(ex)[:150]}", flush=True)
            time.sleep(20 * (k + 1))
    return "error"


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ps = sorted(V1.pasadas("VJ1", t0, t1) + V1.pasadas("VJ2", t0, t1), key=lambda p: p["t"])
    print(f"{len(ps)} pasadas nocturnas pareadas {t0} a {t1}", flush=True)
    with ProcessPoolExecutor(max_workers=NP) as ex:
        r = list(ex.map(una, ps, chunksize=1))
    print({k: r.count(k) for k in ("ok", "fuera", "error", "ya")}, flush=True)
