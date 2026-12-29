"""Ensayo local del evaluador y del guion, sin NASA. Uso: python ensayar.py RES_ENSAYO.json OBJ_ENSAYO.json CARPETA_RECORTES
Controles: con los recortes viejos las reglas CUMPLEN; con los brazos cambiados NO CUMPLEN; con brazos iguales SIN DATO; con datos incompletos o producción distinta se DETIENE; una quieta de más, tres nuevas o una alerta fuerte perdida se notan."""
import contextlib
import copy
import glob
import io
import json
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np

import correr
import evaluar as E
import reglas as R


def correr_eval(O, S, mudo=True):
    n = {f"NOAA {l}": 6000 for l in ("noche", "dia")}
    b = io.StringIO()
    with contextlib.redirect_stdout(b if mudo else sys.stdout):
        v = E.evaluar(E.Banco(O, S, {"quietas_total": n}))
    return v, b.getvalue()


def main():
    S = {int(k): v for k, v in json.load(open(sys.argv[1])).items()}
    O = json.load(open(sys.argv[2]))
    ruta = {int(re.search(r"v_(\d+)", f)[1]): f for f in glob.glob(sys.argv[3] + "/**/v_*.npz", recursive=True)}
    ok = []

    def ver(nom, c):
        ok.append(bool(c))
        print("BIEN" if c else "MAL ", nom, flush=True)
    # el guion entero sobre recortes viejos, sin red: procesar(), produccion y el recorte guardado
    with tempfile.TemporaryDirectory() as t:
        for o in [x for x in O if x["id"] in (25, 42, 9, 294, 423, 310)]:
            z = np.load(ruta[o["id"]])
            rad = {k: z[k] for k in z.files if k not in ("lat", "lon") and k[:4] != "ang_"}
            r = correr.procesar(dict(o, id=o["id"] * 10), rad, z["lat"], z["lon"], {k[4:]: z[k] for k in z.files if k[:4] == "ang_"}, Path(t))
            ver(f"procesar {o['id']} igual al cálculo por lote y hoy = producción", r["brazos"] == S[o["id"]]["brazos"] and abs(r["produccion"] - r["brazos"]["hoy"]["mw"]) < 2e-3)
            with np.load(Path(t) / f"v_{o['id'] * 10:04d}.npz") as a:
                y = {k: a[k] for k in a.files}
            q = R.medir({k: y[k].astype(float) if y[k].dtype != bool else y[k] for k in ("I04", "I05", "saturado_mir")}, y["lat"].astype(float), y["lon"].astype(float), {k[4:]: y[k] for k in y if k[:4] == "ang_"}, o["volcan"])
            ver(f"el recorte guardado de {o['id']} repite las tres reglas", abs(q["brazos"]["tres"]["mw"] - r["brazos"]["tres"]["mw"]) < 2e-3)
    G = lambda n: type("G", (), {"data_links": lambda s: [f"https://x/{n}"]})()  # noqa: E731
    g = [G("VJ102IMG.A2026342.1900.021.2026343.nc"), G("VJ102IMG.A2026342.1906.002.2026343.nc"), G("VJ102IMG.A2026342.1906.021.2026343.nc")]
    ver("elegir toma la hora exacta y la versión más nueva", correr.elegir(g, "VJ102IMG", datetime(2026, 12, 8, 19, 6)) is g[2] and correr.elegir(g, "VJ102IMG", datetime(2026, 12, 8, 19, 12)) is None)
    # evaluador. La cohorte vieja no guardó la vía de producción por pasada: se usa hoy, ya comprobado igual aparte
    for i in S:
        if i % 10 == 0:
            S[i]["produccion"] = S[i]["brazos"]["hoy"]["mw"]
    ver("pocas quietas (133 y 71): SIN DATO, no CUMPLE", set(correr_eval(O, S)[0].values()) == {"SIN DATO"})
    # la cohorte nueva trae 600 quietas por turno: se repiten las viejas de NOAA hasta pasar de ahí
    for k in range(1, 10):
        for o in [x for x in O if x["mirova_mw"] == 0 and x["id"] < 1000 and "SNPP" not in x["sensor"]]:
            O.append(dict(o, id=o["id"] + 1000 * k))
            S[o["id"] + 1000 * k] = S[o["id"]]
    v, txt = correr_eval(O, S)
    print(txt)
    ver("cohorte vieja: techo, caja, día y las tres CUMPLEN", v == {"techo": "CUMPLE", "caja": "CUMPLE", "dia": "CUMPLE", "tres": "CUMPLE"})
    X = copy.deepcopy(S)
    for r in X.values():
        b = r["brazos"]
        for p, q in (("tres", "hoy"), ("caja_dia", "techo"), ("techo_dia", "caja"), ("techo_caja", "dia")):
            b[p], b[q] = b[q], b[p]
        if "produccion" in r:
            r["produccion"] = b["hoy"]["mw"]
    ver("brazos cambiados: ninguna CUMPLE", "CUMPLE" not in correr_eval(O, X)[0].values())
    X = copy.deepcopy(S)
    for r in X.values():
        r["brazos"] = {k: r["brazos"]["hoy"] for k in r["brazos"]}
    ver("brazos iguales: SIN DATO", set(correr_eval(O, X)[0].values()) == {"SIN DATO"})
    ver("faltan 10 % de las pasadas: se detiene", correr_eval(O, {i: S[i] for i in S if i % 10 != 1})[0] is None)
    X = copy.deepcopy(S)
    for i in X:
        if i % 50 == 0:
            X[i]["produccion"] += 1
    ver("producción distinta en 1 de 5: se detiene", correr_eval(O, X)[0] is None)
    z = [o["id"] for o in O if o["mirova_mw"] == 0 and "SNPP" not in o["sensor"] and o["luz"] == "noche" and S[o["id"]]["brazos"]["hoy"]["mw"] == 0]
    X = copy.deepcopy(S)
    for i in z[:3]:
        X[i]["brazos"]["tres"] = dict(X[i]["brazos"]["tres"], mw=0.1)
    ver("tres quietas nuevas de noche: NO CUMPLE", correr_eval(O, X)[0]["caja"] == "NO CUMPLE")
    f = next(o["id"] for o in O if o["mirova_mw"] >= 1 and "SNPP" not in o["sensor"] and o["luz"] == "dia" and o["volcan"] != "NevadosDeChillan" and S[o["id"]]["brazos"]["hoy"]["mw"] > 0)
    X = copy.deepcopy(S)
    X[f]["brazos"]["tres"] = dict(X[f]["brazos"]["tres"], mw=0.0)
    w = correr_eval(O, X)[0]
    ver("una alerta de 1 MW o más perdida de día: NO CUMPLE", w["dia"] == w["tres"] == "NO CUMPLE")
    ver("cota binomial: 0, 1 y 2 de 600", [round(100 * E.cota(k, 600), 2) for k in (0, 1, 2)] == [0.5, 0.79, 1.05])
    print(sum(ok), "de", len(ok))
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
