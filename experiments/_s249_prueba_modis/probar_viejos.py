"""Prueba local, sin NASA: los 797 recortes MODIS ya bajados (216 de 2026, 277 de 2025 y 304 diurnos quietos) tienen que dar, con reglas.py, lo mismo
que el estudio que halló las reglas (ref_viejos.json, hecho con otro código). Deja además objetivos y resultados con el formato nuevo, para ensayar el evaluador.
Uso: python probar_viejos.py REF_VIEJOS.json SALIDA RECORTES_2026 RECORTES_2025 RECORTES_QUIETAS   (las tres carpetas de recortes de S247 y S248; los objetivos, los del repo)"""
import glob
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import reglas as R

A = Path(__file__).resolve().parent
OBJ = {"26": "_s247_bowtie_modis/objetivos.json", "25": "_s248_fondo_modis/objetivos.json", "neg": "_s248_modis_completo/objetivos.json"}
BASE = {"26": 0, "25": 1000, "neg": 2000}


def una(a):
    k, f, v = a
    return k, R.medir(dict(np.load(f)), v)


def main():
    ref, sal = json.load(open(sys.argv[1])), Path(sys.argv[2])
    REC, trozo, n = dict(zip(("26", "25", "neg"), sys.argv[3:6])), 0, 1
    T, O = [], {}
    for c in REC:
        ob = {o["id"]: o for o in json.loads((A.parent / OBJ[c]).read_text(encoding="utf-8"))}
        for f in glob.glob(REC[c] + "/**/n_*.npz", recursive=True):
            i = int(re.search(r"n_(\d+)", f)[1])
            if i in ob:
                O[f"{c}_{i}"] = ob[i]
                T.append((f"{c}_{i}", f, ob[i]["volcan"]))
    T = sorted(T)[trozo::n]
    with ProcessPoolExecutor(2) as ex:
        S = dict(ex.map(una, T, chunksize=8))
    mal, comparados = [], 0
    for k, r in S.items():
        for b, (mw, npix, lhot) in ref[k]["m"].items():
            x = (r["brazos"] if r else {}).get(b) or {"mw": 0.0, "npix": 0}
            comparados += 1
            if abs(x["mw"] - mw) > 1e-3 or x["npix"] != npix:
                mal.append((k, b, x["mw"], mw, x["npix"], npix))
    print("brazos iguales al estudio:", comparados - len(mal), "de", comparados, "| distintos:", mal[:12])
    objs, res = [], {}
    for k, r in S.items():
        c, i = k.split("_")
        o, j = O[k], BASE[c] + int(i)
        tu = ("T" if "TERRA" in o["sensor"] else "A") + ("n" if o["luz"] == "noche" else "d")
        if c == "25":
            objs.append(dict(id=j, grupo="B", estrato="archivo", volcan=o["volcan"], sensor=o["sensor"], turno=tu, hora_utc=o["hora_utc"][:16], mirova_mw=o["V"], mirova_npix=o["N"], mirova_l_hot=o["H"], mirova_l_bk=o["B"], anio=2025))
        else:
            objs.append(dict(id=j, grupo="A", estrato="calor" if o["mirova_mw"] > 0 else "quieta", volcan=o["volcan"], sensor=o["sensor"], turno=tu, hora_utc=o["hora_utc"][:16], mirova_mw=o["mirova_mw"]))
        res[j] = dict(r or {"brazos": None}, produccion=(r["brazos"]["a5"]["mw"] if r and j % 10 == 0 else None), marca={"daynight": None, "catalogo": None})
    sal.mkdir(parents=True, exist_ok=True)
    (sal / f"obj_{trozo}.json").write_text(json.dumps(objs), encoding="utf-8")
    (sal / f"res_{trozo}.json").write_text(json.dumps(res), encoding="utf-8")
    return 1 if len(mal) > 0.001 * comparados else 0   # las pocas distintas: alertadas todas pegadas a un hueco, que producción no mide y el estudio sí sumaba


if __name__ == "__main__":
    sys.exit(main())
