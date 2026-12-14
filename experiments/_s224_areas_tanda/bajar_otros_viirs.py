# S224: copia de bajar_viirs.py de vrp-areas-otros; el lector puede venir de VRP_LECTOR (en Actions, lectores/).
# -*- coding: utf-8 -*-
"""S223, vrp-areas-otros: recortes VIIRS nocturnos (375 m: I04/I05; 750 m: M13/M15) de NOAA-20 y NOAA-21 alrededor del
vent de un volcán, con los MISMOS lectores por rango de S220 (v1_leer.py y v1_leer_750.py), importados sin modificar.
Sólo se cambian, en el módulo ya cargado, el punto central (PT) y el semiancho del recorte (SEMI_KM): POR QUÉ, los
lectores se escribieron para Las Sopas a ±12 km; aquí el centro es el vent de cada volcán y el recorte ±20 km, para que
quepan los controles del cráter de Chillán (R = 4 km, anillo hasta 7 km).

Token: el de ~/.earthdata_token (lo lee el lector), el mismo del NRT. Para no coincidir con el NRT (cron a los HH:10,
dura 3 a 30 min), ninguna pasada EMPIEZA entre los minutos 08 y 35 de cada hora; 3 procesos (procesos y no hilos:
h5py serializa, memoria reference_s221_lectura_rango_laads).
Uso: python -I bajar_viirs.py <375|750> <Volcan> <lat> <lon> <t0 ISO> <t1 ISO> <carpeta_salida> [procesos]
"""
import importlib.util, io, os, sys, time
from datetime import datetime, timezone
from concurrent.futures import ProcessPoolExecutor
import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
RES, VOLC, LAT, LON, t0, t1, OUT = sys.argv[1:8]
NP = int(sys.argv[8]) if len(sys.argv) > 8 else 3
LECTOR = os.environ.get("VRP_LECTOR") or {"375": "D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/v1_leer.py",
          "750": "D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/v1_leer_750.py"}[RES]
spec = importlib.util.spec_from_file_location("v1_" + RES, LECTOR)
V1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V1)
assert V1.PT == (-40.495410, -72.160323) and V1.SEMI_KM == 12.0   # el lector es el de S220, sin cambios
V1.PT = (float(LAT), float(LON))
V1.SEMI_KM = 20.0


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guarda_nrt  # noqa: E402


def esperar_ventana():
    guarda_nrt.esperar()   # espera mientras corre el NRT (antes: ventana fija HH:08 a HH:35)


def una(p):
    dest = os.path.join(OUT, f"{p['plat']}_{p['t'][:16].replace(':', '')}.npz")
    if os.path.exists(dest):
        return "ya"
    esperar_ventana()
    t = time.time()
    for k in range(3):
        try:
            out, nb, pos = V1.leer(p)
            if out is None:
                print(f"fuera {p['plat']} {p['t']}", flush=True)
                return "fuera"
            tmp = dest[:-4] + ".tmp.npz"   # escritura atómica: un corte a mitad no deja un .npz roto
            np.savez_compressed(tmp, **out, t=p["t"], plat=p["plat"], bytes_leidos=nb or 0, centro=np.array(V1.PT),
                                **pos)
            os.replace(tmp, dest)
            print(f"ok {p['plat']} {p['t']} {out['lat'].shape} {time.time() - t:.0f} s", flush=True)
            return "ok"
        except Exception as ex:
            print(f"ERROR {k + 1} {p['plat']} {p['t']}: {type(ex).__name__}: {str(ex)[:150]}", flush=True)
            time.sleep(20 * (k + 1))
    return "error"


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ps = sorted(V1.pasadas("VJ1", t0, t1) + V1.pasadas("VJ2", t0, t1), key=lambda p: p["t"])
    print(f"{VOLC} VIIRS {RES}: {len(ps)} pasadas nocturnas pareadas {t0} a {t1}, centro {V1.PT}", flush=True)
    with ProcessPoolExecutor(max_workers=NP) as ex:
        r = list(ex.map(una, ps, chunksize=1))
    print({k: r.count(k) for k in ("ok", "fuera", "error", "ya")}, flush=True)
