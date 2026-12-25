"""S237. Baja las radiancias de cada toma de lista_tomas.csv con el lector del laboratorio. NO clasifica nada.

Uso: python s02_bajar.py <carpeta de salida> [hilos]     (se puede repetir: salta lo que ya está)
"""
import csv, json, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1]))
from swir import laboratorio_nhi as lab  # noqa: E402

ARCHIVO = {"rededge1": "B05", "nir08": "B8A", "swir16": "B11", "swir22": "B12"}


def item(i):
    """S2B_19HBV_20251009_0_L1C -> rutas del bucket público sentinel-s2-l1c."""
    _, t, f, n, _ = i.split("_")
    base = f"s3://sentinel-s2-l1c/tiles/{int(t[:2])}/{t[2]}/{t[3:]}/{f[:4]}/{int(f[4:6])}/{int(f[6:])}/{n}/"
    return NS(id=i, assets={a: NS(href=f"{base}{b}.jp2") for a, b in ARCHIVO.items()})


def una(fila, area, salida, cache, intentos=5):
    ruta = salida / fila["area"] / f"{fila['id']}.npz"
    if ruta.exists():
        return
    for k in range(intentos):
        try:
            rad, tr, crs, meta = lab.leer_toma(item(fila["id"]), area, cache)
            if meta["producto"] != fila["producto"]:
                raise RuntimeError(f"otro producto: {meta['producto']}")
            if lab.bandas_vacias(rad):
                raise RuntimeError("banda vacía")
            break
        except Exception:
            if k == intentos - 1:
                raise
            time.sleep(3 * (k + 1))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, meta=json.dumps({"transform": tr, "crs": crs, **meta}), **rad)
    tmp.replace(ruta)


def main():
    salida, hilos = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 8
    areas = {a["id"]: a for a in lab.cargar_areas()}
    filas = list(csv.DictReader(open(AQUI / "lista_tomas.csv", encoding="utf-8")))
    cache, malas, t0 = {}, [], time.time()
    with ThreadPoolExecutor(hilos) as ex:
        fut = {ex.submit(una, f, areas[f["area"]], salida, cache): f["id"] for f in filas}
        for n, x in enumerate(as_completed(fut), 1):
            if x.exception():
                malas.append([fut[x], repr(x.exception())[:160]])
            if n % 50 == 0:
                print(f"{n}/{len(filas)} en {time.time() - t0:.0f} s, {len(malas)} sin leer", flush=True)
    print("sin leer:", json.dumps(malas, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
