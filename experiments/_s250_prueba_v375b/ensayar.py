"""Control sin NASA: sobre los recortes viejos (los que sirvieron para hallar las reglas) los brazos repiten el estudio. Uso: python ensayar.py FINAL2.json OBJ_S247.json CARPETA_REC"""
import glob, json, re, sys
import numpy as np
import reglas_b as RB
F, O = json.load(open(sys.argv[1])), {o["id"]: o for o in json.load(open(sys.argv[2], encoding="utf-8"))}
n = b = 0
sal = {}
for f in sorted(glob.glob(sys.argv[3] + "/**/v_*.npz", recursive=True))[int(sys.argv[4])::6]:   # sexto que toca
    i = int(re.search(r"v_(\d+)", f)[1])
    if O[i]["banda"] != "VIIRS375" or str(i) not in F:
        continue
    z = np.load(f)
    r = RB.medir({k: z[k].astype(float) if k != "saturado_mir" else z[k] for k in ("I04", "I05", "saturado_mir")}, z["lat"].astype(float), z["lon"].astype(float), {k[4:]: z[k] for k in z.files if k[:4] == "ang_"}, O[i]["volcan"])
    if r is None:
        continue
    n += 1
    ig = abs(r["brazos"]["todo"]["mw"] - F[str(i)]["x"]) <= 2e-3
    b += ig
    if not ig:
        print("DIF", i, O[i]["volcan"], O[i]["hora_utc"], r["brazos"]["todo"], F[str(i)]["x"])
    sal[i] = r
json.dump(sal, open("C:/vrp-trabajo/temporales/s250/res_viejos_" + sys.argv[4] + ".json", "w"))
print("igual al estudio", b, "de", n)
