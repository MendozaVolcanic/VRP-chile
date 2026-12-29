# -*- coding: utf-8 -*-
"""Convierte los recortes rescatados de Aqua (versión rápida, 21 al 28-dic-2026) en records iguales a los del NRT (S249).

POR QUÉ. MIROVA publica Aqua con la versión rápida de NASA, que trae otra posición del satélite y reparte distinto el calor
(experiments/_s248_aqua_rapida). NASA la borra a los días y el reproceso sólo encuentra la definitiva. Estos recortes de
60 km son lo único que queda de esas pasadas: se miden con el mismo detector y pasan por el mismo almacén que el NRT.
CONTROL: los recortes de la versión definitiva se miden igual y se guardan aparte, para compararlos campo por campo con el
reproceso, que parte del archivo entero de NASA (comparar_definitivas.py). Si no fueran iguales, el recorte no serviría.
BANDA 32 (S250): los recortes del 21 al 28-dic se guardaron sin ella. Con un perfil que la pide, el guion se detiene: medirlos
con la 31 daría records que dicen una regla y traen la cifra de otra.
No baja nada. Uso: python rapidas_aqua.py CARPETA_RECORTES SALIDA_RAPIDAS.json.gz SALIDA_DEFINITIVAS.json.gz [PERFIL]
"""
import gzip
import json
import os
import re
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
os.environ["VRP_PROFILE"] = sys.argv[4] if len(sys.argv) > 4 else "_s172_retro_s248"
sys.path.insert(0, str(RAIZ))
PAT = re.compile(r"a_(\w+?)_A(\d{7})\.(\d{4})_(rapida|definitiva)\.npz$")


def un_volcan(trabajo):
    import numpy as np
    import yaml
    import pipeline.mirova_v750_codigo as MV
    import pipeline.profile as P
    from pipeline import store
    from pipeline.process_modis import merge_mir_bands
    from pipeline.product_version import product_version_from_granule
    volcan, archivos = trabajo
    o = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}[volcan]
    out = {}
    for version in ("rapida", "definitiva"):
        with tempfile.TemporaryDirectory() as tmp:
            store.DATA_DIR = Path(tmp)
            for f in sorted(archivos):
                m = PAT.search(f)
                if m[4] != version:
                    continue
                z = np.load(f)
                nombre = str(z["archivo"])
                pv = product_version_from_granule(nombre)
                if pv != {"rapida": "nrt", "definitiva": "standard"}[version]:
                    raise SystemExit(f"ALTO: {f} dice {version} y su archivo es {nombre}")
                r = MV.calcular_vrp_granulo(
                    {"MIR": merge_mir_bands(z["b21"], z["b22"], True), "TIR": z["b31"], **({"TIR32": z["b32"]} if "b32" in z.files else {})},
                    z["lat_mxd03"], z["lon_mxd03"],
                    {k: z[k] for k in ("sensor_zenith", "sensor_azimuth", "solar_zenith", "solar_azimuth")}, volcan,
                    o["vent_lat"], o["vent_lon"], o["inner_radius_km"], "MODIS_AQUA", familia="MODIS",
                    linea0=int(z["linea"][0, 0]))
                if r is None:      # menos de la mitad de la escena: el NRT tampoco escribe record
                    continue
                r.update(granule=nombre, product_version=pv,
                         datetime_utc=datetime.strptime(m[2] + m[3], "%Y%j%H%M").strftime("%Y-%m-%d %H:%M"))
                store.append_record(volcan, r, volcano_lat=o["lat"], volcano_lon=o["lon"], overwrite=False,
                                    max_hotspot_dist_km=o.get("radius_km"),
                                    enable_pixel_level_distance_filter=P.ENABLE_PIXEL_LEVEL_DISTANCE_FILTER,
                                    max_cluster_pixels=o.get("max_cluster_pixels"), inner_radius_km=o.get("inner_radius_km"))
            p = Path(tmp) / f"{volcan}.json"
            out[version] = json.loads(p.read_text(encoding="utf-8"))["records"] if p.exists() else []
    return volcan, out


def main():
    entrada, sal_r, sal_d = sys.argv[1:4]
    por = {}
    for f in Path(entrada).rglob("a_*.npz"):
        por.setdefault(PAT.search(f.name)[1], []).append(str(f))
    with ProcessPoolExecutor(4) as ex:
        res = dict(ex.map(un_volcan, sorted(por.items())))
    for ruta, version in ((sal_r, "rapida"), (sal_d, "definitiva")):
        crudo = json.dumps({"volcanes": {v: res[v][version] for v in sorted(res)}}, indent=1, ensure_ascii=False).encode()
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
        with open(ruta, "wb") as fh, gzip.GzipFile(fileobj=fh, mode="wb", mtime=0, filename="") as g:
            g.write(crudo)
        rs = [r for v in res for r in res[v][version]]
        print(version, len(rs), "records", min(r["datetime_utc"] for r in rs), max(r["datetime_utc"] for r in rs), "alertas",
              sum((r["vrp_mw"] or 0) > 0 for r in rs), "sin medir", sum(bool(r["diag_codigo_mirova"]["motivo_vacio"]) for r in rs))


if __name__ == "__main__":
    main()
