"""Aplica PREREGISTRO.md a los recortes. Uso: python evaluar.py CARPETA_RECORTES [--controles]
Escrito antes de tener ningún recorte. --controles: sólo el control del instrumento, sin leer el resultado."""
import json
import math
import os
import statistics as st
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
os.environ["VRP_PROFILE"] = "mirova_equivalent"
sys.path.insert(0, str(RAIZ))
from pipeline.mirova_v750_codigo import calcular_vrp_granulo, grilla_del_volcan, FAMILIAS  # noqa: E402
from pipeline.process_modis import merge_mir_bands  # noqa: E402

METODOS = ("todos", "anterior", "siguiente", "central")


def quitar(lat, lon, linea, epsg):
    """{método: máscara de píxeles que se quitan}. u es la posición a lo largo de la traza, por columna."""
    from pyproj import Transformer
    x, y = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True).transform(lon, lat)
    b, d = linea[:, 0] // 10, linea[:, 0] % 10
    filas = {s: np.nonzero(b == s)[0] for s in np.unique(b)}
    ent = [s for s in filas if len(filas[s]) == 10]
    vx = np.nanmean([x[filas[s + 1]].mean(0) - x[filas[s]].mean(0) for s in ent if s + 1 in ent], axis=0)
    vy = np.nanmean([y[filas[s + 1]].mean(0) - y[filas[s]].mean(0) for s in ent if s + 1 in ent], axis=0)
    u = (x * vx + y * vy) / np.hypot(vx, vy)
    q = {m: np.zeros(u.shape, bool) for m in METODOS}
    for s, f in filas.items():
        for m, ref in (("anterior", s - 1), ("siguiente", s + 1)):
            if ref in filas:
                r = u[filas[ref]]
                q[m][f] = (u[f] >= np.nanmin(r, 0)) & (u[f] <= np.nanmax(r, 0))
    # central: en la franja común de s y s+1 el corte va en la mitad; cada barrido conserva su lado
    for s, f in filas.items():
        if s + 1 in filas:
            g = filas[s + 1]
            hi, lo = np.nanmax(u[f], 0), np.nanmin(u[g], 0)
            corte, pisa = (hi + lo) / 2, hi > lo
            q["central"][f] |= pisa & (u[f] > corte)
            # del siguiente sólo sale lo que el anterior todavía cubre: quitar las dos copias abriría un hueco (S162, método B)
            q["central"][g] |= pisa & (u[g] <= np.nanmax(np.where(u[f] > corte, np.nan, u[f]), 0))
    return q


def correr(args):
    ruta, o, volc = args
    z = np.load(ruta)
    c = FAMILIAS["MODIS"]
    g = grilla_del_volcan(o["volcan"], paso_m=c["paso_m"], clave_roi=c["clave_roi"])
    rad = {"MIR": merge_mir_bands(z["b21"], z["b22"], True), "TIR": z["b31"]}
    q = quitar(z["lat_mxd03"], z["lon_mxd03"], z["linea"], g["epsg"])
    ang = {k: z[k] for k in ("sensor_zenith", "sensor_azimuth", "solar_zenith", "solar_azimuth")}
    out = {}
    for m in METODOS:
        lat = np.where(q[m], np.nan, z["lat_mxd03"])
        r = calcular_vrp_granulo(rad, lat, z["lon_mxd03"], ang, o["volcan"], volc["vent_lat"], volc["vent_lon"],
                                 volc["inner_radius_km"], o["sensor"], grilla=g, familia="MODIS")
        out[m] = {"mw": (r or {}).get("vrp_mw") or 0.0, "clase": (r or {}).get("distance_class"), "quita": float(q[m].mean()),
                  "npix": (r or {}).get("n_anomalous_pixels")}
    return o["id"], out


def signos(g, p):
    n = g + p
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(g, p) + 1)) / 2 ** n) if n else 1.0


def main():
    import yaml
    volc = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
    objs = {o["id"]: o for o in json.loads((AQUI / "objetivos.json").read_text(encoding="utf-8"))}
    rutas = {int(p.stem[2:]): str(p) for p in Path(sys.argv[1]).rglob("n_*.npz")}
    for i in rutas:   # las 5 diurnas de S234 no traen el ángulo en la lista: sale del recorte
        if objs[i]["z"] is None:
            objs[i]["z"] = float(np.load(rutas[i])["sensor_zenith"].mean())
    with ProcessPoolExecutor(4) as ex:
        R = dict(ex.map(correr, [(rutas[i], objs[i], volc[objs[i]["volcan"]]) for i in sorted(rutas)], chunksize=4))
    print(f"recortes {len(R)} de {len(objs)}")
    dif = [i for i in R if abs(R[i]["todos"]["mw"] - objs[i]["nuestro_mw"]) > 0.01 * max(objs[i]["nuestro_mw"], 0.01)]
    dif = [i for i in dif if objs[i]["pv"] != "s234"]
    print(f"CONTROL 1: sin quitar nada igual a lo publicado en {len(R) - len(dif)} de {len(R)}", [(i, objs[i]["nuestro_mw"], round(R[i]["todos"]["mw"], 3)) for i in dif][:8])
    nad = [i for i in R if objs[i]["z"] < 15 and R[i]["todos"]["mw"] > 0]
    for m in METODOS[1:]:
        print(f"CONTROL 2: {m} bajo 15 grados cambia en mediana", round(st.median(abs(R[i][m]["mw"] / R[i]["todos"]["mw"] - 1) for i in nad), 4), "n", len(nad),
              "| quita en mediana", round(st.median(R[i][m]["quita"] for i in nad), 3), "y sobre 50 grados", round(st.median(R[i][m]["quita"] for i in R if objs[i]["z"] > 50), 3))
    if "--controles" in sys.argv:
        return
    (AQUI / "resultado.json").write_text(json.dumps(R, indent=0), encoding="utf-8")
    e = lambda i, m: abs(math.log(max(R[i][m]["mw"], 0.01) / objs[i]["mirova_mw"]))   # noqa: E731
    base = [i for i in R if objs[i]["luz"] == "noche" and objs[i]["mirova_mw"] >= 0.5]
    par = lambda i: int(objs[i]["hora_utc"][8:10]) % 2 == 0   # noqa: E731
    A, B = [i for i in base if objs[i]["z"] > 35 and not par(i)], [i for i in base if objs[i]["z"] > 35 and par(i)]
    ma = {m: st.median(e(i, m) for i in A) for m in METODOS}
    print("MITAD A n", len(A), {m: round(v, 4) for m, v in ma.items()})
    el = min(METODOS[1:], key=ma.get)
    mt, me = (st.median(e(i, m) for i in B) for m in ("todos", el))
    g, p = sum(e(i, el) < e(i, "todos") - 1e-9 for i in B), sum(e(i, el) > e(i, "todos") + 1e-9 for i in B)
    r50 = st.median(R[i][el]["mw"] / objs[i]["mirova_mw"] for i in B if objs[i]["z"] > 50)
    pierde = [i for i in R if objs[i]["mirova_mw"] >= 1 and objs[i]["pub"] and not (R[i][el]["mw"] > 0 and R[i][el]["clase"] == R[i]["todos"]["clase"])]
    ok = me <= 0.75 * mt and g > p and signos(g, p) < 0.05 and 0.9 <= r50 <= 1.1
    print(f"MITAD B elegido {el} n {len(B)}: mediana {mt:.4f} -> {me:.4f} | gana {g} pierde {p} p {signos(g, p):.4f} | razón sobre 50 grados {r50:.3f} | veto (alertas perdidas) {pierde}")
    print("VEREDICTO:", "CUMPLE" if ok and not pierde else "NO CUMPLE")
    for luz in ("noche", "dia"):
        for lo, hi in ((0, 35), (35, 50), (50, 90)):
            S = [i for i in R if objs[i]["luz"] == luz and objs[i]["mirova_mw"] >= 0.5 and lo <= objs[i]["z"] < hi and R[i]["todos"]["mw"] > 0]
            if S:
                print("INFORMA", luz, f"{lo}-{hi} n {len(S)}", {m: (round(st.median(R[i][m]["mw"] / objs[i]["mirova_mw"] for i in S), 3), round(st.median(e(i, m) for i in S), 3)) for m in METODOS})
    for t, f in (("MIROVA alerta y callamos", lambda i: objs[i]["mirova_mw"] > 0 and not objs[i]["pub"]), ("MIROVA 0 y publicamos", lambda i: objs[i]["mirova_mw"] == 0)):
        print("INFORMA", t, {m: f"{sum(R[i][m]['mw'] > 0 for i in R if f(i))} de {sum(map(f, R))} con potencia" for m in METODOS})


if __name__ == "__main__":
    main()
