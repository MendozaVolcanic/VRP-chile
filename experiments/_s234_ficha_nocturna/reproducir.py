"""S234. ¿El código de la ficha da los mismos estados que la prueba de S232 en las 488 noches ya leídas?

Uso (desde la raíz del repo): python experiments/_s234_ficha_nocturna/reproducir.py <carpeta landsat_noche de S232> [--geometria]
Con --geometria escribe antes swir/datos/noche_villarrica.npz desde dem.npz y discos.json (misma regla de S232 para
elegir los 21 círculos: altura media a 700 m o menos y pendiente media a 15 grados o menos de las del cráter).
Compara, noche a noche y contra el resultado.json original: estado, brillo, control, baja con la altura, corona y centro
de la luz. Sale 1 ante cualquier diferencia.
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from swir import noche_landsat as nl  # noqa: E402


def geometria(carpeta, epsg):
    g = np.load(carpeta / "dem.npz"); z, pen = g["z"], g["pen"]
    base = nl.Geometria(z, g["x0"], g["y0"], g["cx"], g["cy"], np.empty((0, 2)), epsg)
    hc, pc = z[base.crater].mean(), pen[base.crater].mean()
    ctl = []
    for x, y, *_ in json.loads((carpeta / "discos.json").read_text()):
        k = np.hypot(base.xx - x, base.yy - y) <= 250
        if abs(z[k].mean() - hc) <= 700 and abs(pen[k].mean() - pc) <= 15:
            ctl.append((x, y))
    return nl.Geometria(z, g["x0"], g["y0"], g["cx"], g["cy"], ctl, epsg)


def estado_s232(e):
    if not e["util"]:
        return "sin_datos"
    if e["b7"]["ubica"]:
        return "luz" if e["despejada"] else "luz_nube"
    if e["b7"]["det"]:
        return "revisar"
    return "sin_luz" if e["despejada"] else "tapado"


def comparar(nombre, carpeta, geo):
    malas, cuenta, n = [], collections.Counter(), 0
    for e in json.loads((carpeta / "resultado.json").read_text()):
        d = np.load(carpeta / "recortes" / f"{e['id']}.npz")
        m = nl.medir(d["b7"], d["b10"], geo); s = nl.estado(m); n += 1; cuenta[s] += 1
        igual = s == estado_s232(e)
        if m["util"]:
            igual &= abs(m["v"] - e["b7"]["v"]) <= .001 and abs(m["control"] - e["b7"]["cmax"]) <= .001
            igual &= abs(m["grad"] - e["grad"]) <= .01 and abs(m["corona"] - e["corona"]) <= .1
            if m["ubica"]:
                igual &= abs(m["foco"]["dist_m"] - e["b7"]["err"]) <= 1
        if not igual:
            malas.append((e["id"], s, estado_s232(e)))
    print(f"{nombre}: {n} noches, {len(malas)} diferencias; {dict(sorted(cuenta.items()))}")
    for x in malas[:10]:
        print("  ", x)
    return n, len(malas)


def main():
    c = Path(sys.argv[1])
    if "--geometria" in sys.argv:
        g = geometria(c, 32618)
        np.savez_compressed(nl.GEOMETRIA, z=g.z.astype("f4"), x0=g.x0, y0=g.y0, cx=g.cx, cy=g.cy, controles=g.controles, epsg=32618)
        print("geometría escrita:", len(g.controles), "controles")
    r = [comparar("Villarrica (geometría del repo)", c, nl.cargar_geometria()),
         comparar("Antuco (apagado)", c / "apagado", geometria(c / "apagado", 32619))]
    print("total", sum(n for n, _ in r), "noches,", sum(m for _, m in r), "diferencias")
    return int(any(m for _, m in r))


if __name__ == "__main__":
    sys.exit(main())
