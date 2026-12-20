# -*- coding: utf-8 -*-
"""S230, laboratorio: conteo de píxeles NHI por intensidad en las cinco zonas de Cordón Caulle y en discos de control
del flanco, por escena Sentinel-2. Lee los .npz de bajar_nhi.py.

POR QUÉ discos de control: de día, B11 y B12 reciben sobre todo luz solar reflejada; una nube, nieve o una superficie
brillante puede pasar las pruebas del NHI sin que haya calor. Un disco del flanco sin calor conocido, del mismo radio y
en la misma escena, dice cuántos píxeles «calientes» aparecen por esa vía. Una zona tiene señal sólo si su conteo
supera claramente al de los controles en las mismas escenas despejadas.
Zonas y calor conocido: comun.py del estudio VIIRS (config/areas_laboratorio.yaml). Un píxel pertenece a un disco si
su centro cae dentro. Escena despejada en un disco: menos del 10 % de sus píxeles válidos con nube (MSK_CLASSI de ESA).
Uso: python -I zonas_nhi.py <carpeta recortes> <salida.csv>
"""
import csv, glob, io, json, math, os, sys
import numpy as np
from pyproj import Transformer
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "scripts"))
import comun as C  # noqa: E402
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
REC, SAL = sys.argv[1], sys.argv[2]
POLIS = C.poligonos_agua(os.path.join(AQUI, "..", "..", "insumos", "PuyehueCordonCaulle.geojson"))
CAJA = (-40.498, -72.200, 7.0)
R_CTRL = 0.6


def controles():
    """Discos de 0,6 km en malla de 1 km dentro de la caja (margen 0,5 km), a 1,5 km o más del borde de todo calor
    conocido y sin agua. Sólo geometría, fijado antes de contar."""
    out = []
    kx = 111.2 * math.cos(math.radians(CAJA[0]))
    g = np.arange(-CAJA[2] + R_CTRL + 0.5, CAJA[2] - R_CTRL - 0.5 + 1e-9, 1.0)
    for dx in g:
        for dy in g:
            la, lo = CAJA[0] + dy / 111.2, CAJA[1] + dx / kx
            if any(C.dist(la, lo, c[1], c[2]) - R_CTRL - c[3] < 1.5 for c in C.CALOR):
                continue
            s = np.arange(-R_CTRL, R_CTRL + 1e-9, 0.1)
            sx, sy = np.meshgrid(s, s)
            k = np.hypot(sx, sy) <= R_CTRL
            if C.en_agua(POLIS, la + sy[k] / 111.2, lo + sx[k] / kx).any():
                continue
            out.append((f"ctrl_{len(out):03d}", la, lo, R_CTRL))
    return out


def main():
    discos = [(a[0], a[2], a[3], a[4]) for a in C.AREAS] + controles()
    print(f"{len(discos) - len(C.AREAS)} discos de control de {R_CTRL} km", flush=True)
    filas = []
    for f in sorted(glob.glob(os.path.join(REC, "*.npz"))):
        d = np.load(f)
        cl, val, nube = d["clase"], d["valido"], d["nube"]
        t = d["transform"]
        h, w = cl.shape
        cols, rows = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
        x, y = t[0] + cols * t[1], t[3] + rows * t[5]
        lon, lat = Transformer.from_crs(str(d["crs"]), "EPSG:4326", always_xy=True).transform(x, y)
        for idd, la, lo, R in discos:
            m = C.dist(lat, lon, la, lo) <= R
            nv = int((m & val).sum())
            fn = float((m & val & nube).sum() / nv) if nv else None
            filas.append({"escena": os.path.basename(f)[:-4], "fecha_utc": str(d["fecha_utc"]), "plataforma": str(d["plataforma"]),
                          "zenit_sol": round(float(d["zenit_sol"]), 2), "disco": idd, "tipo": "control" if idd.startswith("ctrl") else "zona",
                          "radio_km": R, "n_pix": int(m.sum()), "n_validos": nv, "frac_nube": None if fn is None else round(fn, 4),
                          "despejada": bool(fn is not None and fn < 0.10 and nv >= 0.9 * m.sum()),
                          "n_baja_media": int((m & (cl == 1)).sum()), "n_alta": int((m & (cl == 2)).sum()),
                          "n_extrema": int((m & (cl == 3)).sum()),
                          "rad1600_suma_nhi": round(float(np.nansum(d["rad1600"][m & (cl > 0)])), 3),
                          "rad2200_suma_nhi": round(float(np.nansum(d["rad2200"][m & (cl > 0)])), 3)})
    with open(SAL, "w", newline="", encoding="utf-8") as fo:
        wr = csv.DictWriter(fo, list(filas[0].keys()))
        wr.writeheader()
        wr.writerows(filas)
    print(f"{len(filas)} filas, {len({r['escena'] for r in filas})} escenas -> {SAL}", flush=True)


if __name__ == "__main__":
    main()
