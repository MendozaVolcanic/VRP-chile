# -*- coding: utf-8 -*-
"""Arma los datos reales de tests/test_posicion_aqua_s251.py. Corre una vez, en el PC que tiene los recortes.

- recortes/Villarrica/: recorte definitivo de Aqua del 1-ene-2024 05:55 UTC (prueba MODIS de S249) con la forma que deja scripts/recortes_via.py.
- rapida.csv.gz y definitiva.csv.gz: los focos de INPE y de FIRMS estándar de esa pasada y de la vecina.
- par_tupungatito.npz: posición rápida y definitiva de la misma imagen, 21-dic-2026 21:00 UTC (S248).

Uso: python tests/datos_s251_aqua/armar_fixtures.py ZIP_PMODIS NOMBRE_NPZ CARPETA_FOCOS RAPIDA.npz DEFINITIVA.npz"""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ, AQUI = Path(__file__).resolve().parents[2], Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
from pipeline import mirova_v750_codigo as MV  # noqa: E402
from pipeline.process_modis import merge_mir_bands  # noqa: E402

ANG = ("sensor_zenith", "sensor_azimuth", "solar_zenith", "solar_azimuth")


def main(zp, nombre, focos, rapida, definitiva):
    z = np.load(io.BytesIO(zipfile.ZipFile(zp).read(nombre)))
    la, lo = z["lat_mxd03"], z["lon_mxd03"]
    g = MV.grilla_del_volcan("Villarrica", paso_m=1000.0, clave_roi=MV.FAMILIAS["MODIS"]["clave_roi"])
    f, c = np.nonzero((abs(la - g["centro_lat"]) < .40) & (abs(lo - g["centro_lon"]) < .52))
    w = (slice(f.min(), f.max() + 1), slice(c.min(), c.max() + 1))
    out = {"lat": la[w].astype("f4"), "lon": lo[w].astype("f4"), "linea0": np.int32(z["linea"][f.min(), 0]), "col0": np.int32(c.min()),
           "rad_MIR": merge_mir_bands(z["b21"].astype(float), z["b22"].astype(float), True)[w].astype("f4"),
           "rad_TIR": z["b31"][w].astype("f4"), "rad_TIR32": z["b32"][w].astype("f4"), **{"ang_" + k: z[k][w].astype("f4") for k in ANG}}
    np.savez_compressed(AQUI / "recortes" / "Villarrica" / "MODIS__MYD021KM.A2024001.0555.recorte.hdf.npz", **out)
    print(out["lat"].shape)
    d = pd.read_csv(Path(focos) / "inpe_202401.csv.gz", dtype=str, keep_default_na=False)
    d = d[d.satelite.str.contains("AQUA") & d.data_hora_gmt.between("2024-01-01 05:40", "2024-01-01 07:50")]
    d[["lat", "lon", "data_hora_gmt", "satelite", "frp"]].to_csv(AQUI / "rapida.csv.gz", index=False)
    f = pd.concat([pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted(Path(focos).glob("firms_modis_2024_*.csv.gz"))])
    f = f[f.satellite.isin(["Aqua", "A"]) & (f.acq_date == "2024-01-01") & f.acq_time.str.zfill(4).between("0540", "0750")]
    f[["latitude", "longitude", "acq_date", "acq_time", "satellite", "version", "frp"]].to_csv(AQUI / "definitiva.csv.gz", index=False)
    print(len(d), "rapidos", len(f), "definitivos")
    a, b = np.load(rapida), np.load(definitiva)
    la, lo = b["lat_mxd03"], b["lon_mxd03"]
    f, c = np.nonzero((abs(la + 33.4) < .3) & (abs(lo + 69.8) < .35))
    i0, i1, j0, j1 = f.min(), f.max() + 1, c.min(), c.max() + 1
    di, dj = int(b["linea"][0, 0] - a["linea"][0, 0]), int(b["col0"] - a["col0"])
    np.savez_compressed(AQUI / "par_tupungatito.npz", lat=la[i0:i1, j0:j1].astype("f8"), lon=lo[i0:i1, j0:j1].astype("f8"),
                        lat_rapida=a["lat_mxd03"][i0 + di:i1 + di, j0 + dj:j1 + dj].astype("f8"), lon_rapida=a["lon_mxd03"][i0 + di:i1 + di, j0 + dj:j1 + dj].astype("f8"),
                        ang_sensor_zenith=b["sensor_zenith"][i0:i1, j0:j1].astype("f4"), ang_sensor_azimuth=b["sensor_azimuth"][i0:i1, j0:j1].astype("f4"))


if __name__ == "__main__":
    main(*sys.argv[1:])
