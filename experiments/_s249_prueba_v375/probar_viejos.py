"""Prueba local: los 655 recortes de la cohorte anterior tienen que dar lo mismo que S249 (final.json). Uso: python probar_viejos.py RECORTES FINAL OBJETIVOS SALIDA"""
import glob
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import reglas as R


def una(a):
    i, f, v = a
    z = np.load(f)
    return i, R.medir({k: z[k] for k in ("I04", "I05", "saturado_mir")}, z["lat"], z["lon"], {k[4:]: z[k] for k in z.files if k[:4] == "ang_"}, v)


if __name__ == "__main__":
    rec, fin, obj, sal = sys.argv[1:5]
    F = {int(k): v for k, v in json.load(open(fin)).items()}
    ruta = {int(re.search(r"v_(\d+)", f)[1]): f for f in glob.glob(rec + "/**/v_*.npz", recursive=True)}
    with ProcessPoolExecutor(2) as ex:
        S = dict(ex.map(una, [(i, ruta[i], F[i]["v"]) for i in F], chunksize=8))
    mal = [(i, S[i]["brazos"]["hoy"]["mw"], F[i]["h_mw"], S[i]["brazos"]["tres"]["mw"], F[i]["x"]) for i in F
           if abs(S[i]["brazos"]["hoy"]["mw"] - F[i]["h_mw"]) > 1e-3 or abs(S[i]["brazos"]["tres"]["mw"] - F[i]["x"]) > 1e-3]
    print("iguales", len(F) - len(mal), "de", len(F), mal[:10])
    # con el formato de los objetivos nuevos, para ensayar el evaluador
    est = lambda r: "calor" if r["M"] > 0 else "quieta"  # noqa: E731
    json.dump([dict(id=i, grupo="A", volcan=r["v"], sensor="VIIRS_" + r["sen"], hora_utc=r["t"], luz=r["luz"], estrato=est(r), mirova_mw=r["M"], tipo="ALERTA_TERMICA" if r["M"] else "RUTINA") for i, r in F.items()], open(obj, "w"))
    json.dump({str(i): S[i] for i in S}, open(sal, "w"))
