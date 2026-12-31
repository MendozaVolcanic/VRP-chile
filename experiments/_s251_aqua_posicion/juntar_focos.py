# -*- coding: utf-8 -*-
"""Arma las dos tablas de --focos-aqua para un tramo, desde la copia de los focos (INPE viene por mes y FIRMS por país).

Uso: python juntar_focos.py CARPETA_COPIA DESDE HASTA SALIDA   (AAAA-MM-DD; deja SALIDA/rapida.csv.gz y SALIDA/definitiva.csv.gz)
Para 2026 la definitiva es la tabla del flujo focos-myd14.yml, tal como viene. Las mismas entradas dan siempre los mismos bytes."""
import gzip
import sys
from pathlib import Path

import pandas as pd


def escribir(d, ruta):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as g:
        g.write(d.to_csv(index=False, lineterminator="\n").encode("utf-8"))
    print(ruta, len(d), "focos")


def leer(rutas, columnas, satelite, desde, hasta):
    partes = []
    for r in rutas:
        d = pd.read_csv(r, dtype=str, keep_default_na=False)
        k = d[columnas["satelite"]].str.contains(satelite) & (d[columnas["dia"]].str[:10] >= desde) & (d[columnas["dia"]].str[:10] <= hasta)
        partes.append(d.loc[k, columnas["guardar"]])
    d = pd.concat(partes).drop_duplicates()
    return d.sort_values(list(d.columns), kind="stable")


if __name__ == "__main__":
    copia, desde, hasta, salida = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
    meses = [str(m).replace("-", "") for m in pd.period_range(desde[:7], hasta[:7], freq="M")]
    inpe = [copia / f"inpe_{m}.csv.gz" for m in meses]
    escribir(leer(inpe, {"satelite": "satelite", "dia": "data_hora_gmt", "guardar": ["lat", "lon", "data_hora_gmt", "satelite", "frp"]}, "AQUA", desde, hasta),
             salida / "rapida.csv.gz")
    firms = [f for a in range(int(desde[:4]), int(hasta[:4]) + 1) for f in sorted(copia.glob(f"firms_modis_{a}_*.csv.gz"))]
    if firms:
        escribir(leer(firms, {"satelite": "satellite", "dia": "acq_date", "guardar": ["latitude", "longitude", "acq_date", "acq_time", "satellite", "version", "frp"]},
                      "^A", desde, hasta), salida / "definitiva.csv.gz")
