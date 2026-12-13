"""S221: recorte RGB (SWIR2, SWIR1, NIR) de una escena Sentinel-2 con los píxeles del piso A y del piso B encima.

POR QUÉ: para llamar «falso positivo» a lo que el piso B mide en un volcán sin calor hay que mirar la imagen (nube,
nieve, borde de nube, roca), no sólo el número. Lee la escena con el mismo lector del flujo diario, corre los dos
pisos y dibuja: contorno rojo = piso A; cruz amarilla = térmico del piso B sin marca; cruz celeste = marcado por Planck.
Imprime la tabla de píxeles (reflectancias, exceso, nube, distancia al centro de la caja).

Uso: python experiments/_s221_piso_b/mirar_escena.py VOLCAN ID_ESCENA_S2 SALIDA.png
"""
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))


def main():
    volcan, did, salida = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from swir import detector_piso_a as A, detector_piso_b as B, lector_s2 as L
    from swir.volcanes import por_nombre
    v = por_nombre(volcan)
    fecha = f"{did.split('_')[2][:4]}-{did.split('_')[2][4:6]}-{did.split('_')[2][6:8]}"
    item = next(i for i in L.buscar(v, fecha, fecha) if i["id_escena"] == did)
    esc = L.leer(item, v)
    masc = A.ejecutar(esc.nir, esc.swir1, esc.swir2, esc.valido).caliente
    b = B.medir(esc, masc)
    # Recalcular las máscaras térmicas del piso B con sus mismas funciones para dibujarlas.
    forma = masc.shape
    nube = np.zeros(forma, bool) if esc.nube is None else np.asarray(esc.nube, bool)
    r = {k: np.asarray(getattr(esc, f"rad_{k}"), float) for k in ("nir", "swir1", "swir2")}
    fin = np.isfinite(r["nir"]) & np.isfinite(r["swir1"]) & np.isfinite(r["swir2"])
    cand = masc & esc.valido & ~nube & fin
    sat = esc.saturado_nir | esc.saturado_swir1 | esc.saturado_swir2
    fondo = esc.valido & fin & ~masc & ~sat & ~nube
    e1, u1, mu1, _, t1 = B._exceso_swir(r["swir1"], r["nir"], cand, fondo)
    e2, u2, mu2, _, t2 = B._exceso_swir(r["swir2"], r["nir"], cand, fondo)
    dud = B.marca_planck(e1, e2, mu1, mu2, t1, t2, esc.saturado_swir1, esc.saturado_swir2)
    print(f"{did}: piso A {int(masc.sum())} px; piso B S1 {b['swir1']}; S2 {b['swir2']}; dudosos "
          f"{b['n_pix_dudosos_planck']}; avisos {b['advertencias']}; nube en la caja {int((nube & esc.valido).sum())} px")
    cy, cx = forma[0] // 2, forma[1] // 2
    for y, x in zip(*np.where(masc)):
        d = np.hypot(y - cy, x - cx) * esc.pixel_m / 1000
        print(f"  ({y},{x}) d={d:.2f} km rho8a={esc.nir[y, x]:.3f} rho11={esc.swir1[y, x]:.3f} "
              f"rho12={esc.swir2[y, x]:.3f} e1={e1[y, x]:.2f} e2={e2[y, x]:.2f} termico={bool(t1[y, x] or t2[y, x])} "
              f"dudoso={bool(dud[y, x])} nube={bool(nube[y, x])} nube_vecina={bool(nube[max(0, y-2):y+3, max(0, x-2):x+3].any())}")
    rgb = np.dstack([esc.swir2, esc.swir1, esc.nir]).astype(float)
    rgb = np.clip(np.nan_to_num(rgb) / np.nanpercentile(rgb, 99.5), 0, 1)
    if masc.any():
        ys, xs = np.where(masc)
        y0, y1 = max(0, ys.min() - 60), min(forma[0], ys.max() + 61)
        x0, x1 = max(0, xs.min() - 60), min(forma[1], xs.max() + 61)
    else:
        y0, y1, x0, x1 = 0, forma[0], 0, forma[1]
    fig, ax = plt.subplots(1, 2, figsize=(12, 6))
    ax[0].imshow(rgb)
    ax[0].contour(nube, levels=[0.5], colors="cyan", linewidths=0.5)
    ax[0].set_title(f"{volcan} {fecha} caja completa (celeste: nube)")
    ax[1].imshow(rgb[y0:y1, x0:x1])
    ax[1].contour(masc[y0:y1, x0:x1], levels=[0.5], colors="red", linewidths=1)
    for m, col in (((t1 | t2) & ~dud, "yellow"), (dud, "deepskyblue")):
        yy, xx = np.where(m[y0:y1, x0:x1])
        ax[1].plot(xx, yy, "+", color=col, ms=8)
    ax[1].set_title("zoom: rojo piso A, + amarillo térmico B, + celeste dudoso")
    salida.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(salida, dpi=110, bbox_inches="tight")
    print(f"figura: {salida}")


if __name__ == "__main__":
    main()
