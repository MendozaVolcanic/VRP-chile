# -*- coding: utf-8 -*-
"""Arma config/relieve_aqua_s251.npz: la altura del suelo alrededor de los volcanes de radio 25 km, para scripts/posicion_aqua.py.

De dónde sale: mosaicos públicos de relieve «terrarium» (elevation-tiles-prod en AWS, Mapzen; en Sudamérica, SRTM y GMTED), zoom 8,
unos 0,5 km por punto. Se suaviza con una gaussiana de 1 punto: así el corrimiento reproduce la posición rápida real a 0,9 m de
mediana (2,6 sin relieve; 12 pares del 21 al 27-dic-2026). El valor 1 se eligió con esos mismos pares.

Uso: python experiments/_s251_aqua_posicion/armar_relieve.py CARPETA_DE_MOSAICOS   (baja lo que falte)"""
import io
import sys
import urllib.request
from pathlib import Path

import numpy as np
import yaml
from PIL import Image
from scipy.ndimage import gaussian_filter

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from scripts.posicion_aqua import MUNDO, a_mosaico  # noqa: E402

RADIO_KM, SUAVIZADO = 65.0, 1.0


def mosaico(carpeta, x, y):
    f = carpeta / f"{x}_{y}.png"
    if not f.exists():
        url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/8/{x}/{y}.png"
        f.write_bytes(urllib.request.urlopen(url, timeout=60).read())
    a = np.asarray(Image.open(io.BytesIO(f.read_bytes())).convert("RGB")).astype(float)
    return np.maximum(a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768, 0)


def main(carpeta):
    carpeta, sal = Path(carpeta), {}
    for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]:
        if v.get("radius_km") != 25:
            continue
        dla = RADIO_KM / 111.2
        dlo = dla / np.cos(np.radians(v["lat"]))
        x, y = a_mosaico(np.array([v["lat"] + dla, v["lat"] - dla]), np.array([v["lon"] - dlo, v["lon"] + dlo]))
        i0, i1, j0, j1 = int(y[0]), int(y[1]) + 2, int(x[0]), int(x[1]) + 2
        m = 8                                   # el suavizado necesita vecinos fuera del recorte
        tj, ti = range((j0 - m) // 256, (j1 + m) // 256 + 1), range((i0 - m) // 256, (i1 + m) // 256 + 1)
        z = np.vstack([np.hstack([mosaico(carpeta, a, b) for a in tj]) for b in ti])
        z = gaussian_filter(z, SUAVIZADO)[i0 - ti[0] * 256:i1 - ti[0] * 256, j0 - tj[0] * 256:j1 - tj[0] * 256]
        sal[v["name"]] = np.round(z * 10).astype("u2")        # décimas de metro
        sal[v["name"] + "__origen"] = np.array([i0, j0], "i4")
    assert MUNDO == 65536
    np.savez_compressed(RAIZ / "config" / "relieve_aqua_s251.npz", **sal)
    print(len(sal) // 2, "volcanes", (RAIZ / "config" / "relieve_aqua_s251.npz").stat().st_size, "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
