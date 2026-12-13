# -*- coding: utf-8 -*-
"""Búsqueda ciega v2 (S221): baja los recortes VIIRS 375 nocturnos (NOAA-20 y NOAA-21, I04/I05) de la grilla completa de
un volcán con el lector por rango de la etapa 2b (D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/v1_leer.py),
importado SIN modificarlo: sólo se cambian PT (centro de la grilla de grillas_mirova.yaml) y SEMI_KM (25,5) y se usa
leer(); nunca una() ni main(), que escriben en la carpeta de la otra sesión.

Uso: python -I bajar.py <Volcan> <lat> <lon> <carpeta_salida> <t0 ISO> <t1 ISO> [procesos]
POR QUÉ procesos y no hilos: h5py serializa toda llamada a HDF5 con un candado global, y la lectura por rango ocurre
dentro de esas llamadas; 4 hilos en un proceso bajaron 10 pasadas en 12 min (75 s por pasada), peor que 1 hilo.
Cada recorte: <carpeta>/<plat>_<inicio>.npz con lo que da leer() más t, plat, bytes_leidos, segundos.
Registro: <carpeta>/bajar_log.txt (una línea por pasada) y bajar_resumen.json al final.
"""
import importlib.util, io, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
LECTOR = os.environ.get("LECTOR_V1", "D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/v1_leer.py")
spec = importlib.util.spec_from_file_location("v1", LECTOR)
V1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V1)

volcan, la, lo, OUT, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6]
hilos = int(sys.argv[7]) if len(sys.argv) > 7 else 4   # procesos
V1.PT = (la, lo)
V1.SEMI_KM = 25.5
os.makedirs(OUT, exist_ok=True)
LOG = io.open(os.path.join(OUT, "bajar_log.txt"), "a", encoding="utf-8")


def log(s):
    print(s, flush=True)
    print(s, file=LOG, flush=True)


def una(p):
    dest = os.path.join(OUT, f"{p['plat']}_{p['t'][:16].replace(':', '')}.npz")
    if os.path.exists(dest):
        return ("ya", 0, 0.0)
    t = time.time()
    for intento in range(3):
        try:
            out, nb, pos = V1.leer(p)
            dt = time.time() - t
            if out is None:
                log(f"fuera {p['plat']} {p['t']} {nb or 0} B {dt:.1f} s")
                return ("fuera", nb or 0, dt)
            np.savez_compressed(dest, **out, t=p["t"], plat=p["plat"], bytes_leidos=nb or 0, segundos=dt, **pos)
            log(f"ok {p['plat']} {p['t']} {out['lat'].shape} {(nb or 0) / 1e6:.1f} MB {dt:.1f} s {os.path.getsize(dest) / 1e6:.2f} MB_disco")
            return ("ok", nb or 0, dt)
        except Exception as ex:
            log(f"ERROR intento {intento + 1} {p['plat']} {p['t']}: {type(ex).__name__}: {str(ex)[:160]}")
            time.sleep(20 * (intento + 1))
    return ("error", 0, time.time() - t)


def main():
    t_ini = time.time()
    ps = V1.pasadas("VJ1", t0, t1) + V1.pasadas("VJ2", t0, t1)
    ps.sort(key=lambda p: p["t"])
    log(f"{volcan}: {len(ps)} pasadas nocturnas pareadas ({t0} a {t1}); {hilos} procesos; centro {la}, {lo}")
    with ProcessPoolExecutor(max_workers=hilos) as ex:
        res = list(ex.map(una, ps, chunksize=1))
    n = {k: sum(r[0] == k for r in res) for k in ("ok", "fuera", "error", "ya")}
    tot_b = sum(r[1] for r in res)
    disco = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.endswith(".npz"))
    resumen = {"volcan": volcan, "pasadas": len(ps), **n, "bytes_leidos": tot_b, "segundos_reloj": time.time() - t_ini,
               "procesos": hilos, "mb_disco_npz": disco / 1e6,
               "mb_por_pasada": tot_b / 1e6 / max(n["ok"] + n["fuera"], 1),
               "s_reloj_por_pasada": (time.time() - t_ini) / max(n["ok"] + n["fuera"] + n["error"], 1)}
    log(json.dumps(resumen, ensure_ascii=False))
    json.dump(resumen, open(os.path.join(OUT, "bajar_resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
