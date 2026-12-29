# -*- coding: utf-8 -*-
"""Arma los cuatro recortes reales de tests/test_recorte_cuadro_s251.py. Corre una vez, en el PC que tiene los zips.

POR QUÉ sólo el cuadro de la grilla más un margen: la regla que se prueba bota todo lo que está fuera de ese cuadro, así que
basta con que haya algo que botar. Con el margen de 0,15 grados el borde de la grilla se interpola igual que con la imagen
entera. Los ángulos se guardan constantes, los del píxel más cercano al centro: el detector no usa otros.

Uso: python tests/datos_s251_recorte/armar_fixtures.py CARPETA_DE_ZIPS OBJETIVOS_PMODIS.json
CARPETA_DE_ZIPS trae recortes-2.zip, recortes-4.zip (artefactos del reproceso compartido) y pmodis/rec*.zip (prueba MODIS de
S249); el JSON son los objetivos de esa prueba (rama de S249, experiments/_s249_prueba_modis/objetivos.json)."""
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from pipeline import mirova_v750_codigo as MV  # noqa: E402
from pipeline.process_modis import merge_mir_bands  # noqa: E402

MARGEN = 0.15
ANGULOS = ("sensor_zenith", "sensor_azimuth", "solar_zenith", "solar_azimuth")
DE_ZIP = (("recortes-2.zip", "Isluga", "MODIS__MOD021KM.A2026255.1325."), ("recortes-4.zip", "Isluga", "VIIRS750__VJ202MOD.A2026262.0542."))
DE_PMODIS = (("Copahue", "2022-04-17 03:10", "A2022107.0310"), ("Llaima", "2024-02-15 02:10", "A2024046.0210"))


def guardar(d, volcan, familia, nombre):
    cfg = MV.FAMILIAS[familia]
    g = MV.grilla_del_volcan(volcan, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
    n = g["n"] - 1
    esq = np.array([MV.latlon_de(g, f, c) for f in (0, n / 2, n) for c in (0, n / 2, n)])
    (a0, o0), (a1, o1) = esq.min(axis=0) - MARGEN, esq.max(axis=0) + MARGEN
    la, lo = d["lat"].astype(float), d["lon"].astype(float)
    f, c = np.nonzero((la > a0) & (la < a1) & (lo > o0) & (lo < o1))
    w = (slice(f.min(), f.max() + 1), slice(c.min(), c.max() + 1))
    i = np.unravel_index(np.nanargmin(MV._haversine(la, lo, g["centro_lat"], g["centro_lon"])), la.shape)
    out = {"linea0": np.int32(int(d["linea0"]) + f.min()), "col0": np.int32(0)}
    for k, v in d.items():
        if k.startswith("ang_"):
            out[k] = np.full(la[w].shape, v[i], "f4")
        elif k not in ("linea0", "col0"):
            out[k] = v[w] if v.dtype == bool else v[w].astype("f4")
    ruta = Path(__file__).parent / volcan / f"{nombre}.npz"      # como los guarda scripts/recortes_via.py
    ruta.parent.mkdir(exist_ok=True)
    np.savez_compressed(ruta, **out)
    print(volcan, ruta.name, out["lat"].shape, ruta.stat().st_size)


def main(carpeta, objetivos):
    for arch, volcan, inicio in DE_ZIP:
        with zipfile.ZipFile(Path(carpeta) / arch) as zf:
            x, = [n for n in zf.namelist() if n.startswith(f"{volcan}/{inicio}")]
            z = np.load(io.BytesIO(zf.read(x)))
            guardar({k: z[k] for k in z.files}, volcan, inicio.split("__")[0], x.split("/")[1][:-4])
    quiero = {}
    for o in json.loads(Path(objetivos).read_text(encoding="utf-8")):
        for volcan, hora, sello in DE_PMODIS:
            if o["volcan"] == volcan and o["hora_utc"][:16] == hora and o["sensor"] == "MODIS_TERRA":
                quiero[f"n_{int(o['id'])}"] = (volcan, sello, o["mirova_mw"])
    for arch in sorted((Path(carpeta) / "pmodis").glob("rec*.zip")):
        with zipfile.ZipFile(arch) as zf:
            for x in zf.namelist():
                clave = "n_" + (x.split("n_")[-1].split(".")[0].lstrip("0") or "0")
                if not x.endswith(".npz") or "unidos" in x or clave not in quiero:
                    continue
                volcan, sello, mw = quiero.pop(clave)
                z = np.load(io.BytesIO(zf.read(x)))
                d = {"lat": z["lat_mxd03"], "lon": z["lon_mxd03"], "linea0": z["linea"][0, 0], "rad_TIR": z["b31"], "rad_TIR32": z["b32"],
                     "rad_MIR": merge_mir_bands(z["b21"].astype(float), z["b22"].astype(float), True), **{"ang_" + k: z[k] for k in ANGULOS}}
                print(x, "MIROVA", mw)
                guardar(d, volcan, "MODIS", f"MODIS__MOD021KM.{sello}.recorte.hdf")
    assert not quiero, quiero


if __name__ == "__main__":
    main(*sys.argv[1:])
