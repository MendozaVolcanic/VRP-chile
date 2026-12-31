"""S254: copia de experiments/_s248_aqua_rapida/recortar.py con la ventana del 29-dic. Baja los gránulos Aqua en versión rápida (6.1NRT) y definitiva (6.1) y guarda el recorte de cada volcán. Sólo lectura.
Uso: python recortar.py TROZO N_TROZOS SALIDA"""
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ))
import earthaccess  # noqa: E402
from pipeline import fetch, process_modis as PM  # noqa: E402
from pipeline.mirova_v750_codigo import grilla_del_volcan, leer_geo_mxd03, _haversine, FAMILIAS  # noqa: E402

k, n, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
V = [v["name"] for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"] if v.get("radius_km") == 25]
fetch.auth()
IDX = {}
for ver in ("6.1NRT", "6.1"):
    for p in ("MYD021KM", "MYD03"):
        for g in earthaccess.search_data(short_name=p, version=ver, temporal=("2026-12-29", "2026-12-30"), bounding_box=(-74, -43.5, -67, -19), count=400):
            m = re.search(rf"{p}\.(A\d{{7}}\.\d{{4}})\.061\.", " ".join(map(str, g.data_links())))
            if m:
                IDX.setdefault(m[1], {})[ver, p] = g
claves = sorted(c for c, x in IDX.items() if ("6.1NRT", "MYD021KM") in x and ("6.1NRT", "MYD03") in x)
print("rapidas", len(claves), "con definitiva", sum(("6.1", "MYD03") in IDX[c] and ("6.1", "MYD021KM") in IDX[c] for c in claves), claves[:1], claves[-1:], flush=True)
mal = 0
for c in claves[k::n]:
    for ver in ("6.1NRT", "6.1"):
        if (ver, "MYD03") not in IDX[c] or (ver, "MYD021KM") not in IDX[c]:
            continue
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f = {p: fetch.download_granules([IDX[c][ver, p]], Path(tmp) / p)[0] for p in ("MYD03", "MYD021KM")}
                lat, lon, ang = leer_geo_mxd03(f["MYD03"])
                d = PM.read_modis_l1b(f["MYD021KM"])
                for v in V:
                    g = grilla_del_volcan(v, paso_m=FAMILIAS["MODIS"]["paso_m"], clave_roi=FAMILIAS["MODIS"]["clave_roi"])
                    dist = _haversine(lat, lon, g["centro_lat"], g["centro_lon"])
                    if not np.nanmin(dist) < 5:
                        continue
                    i, j = np.nonzero(np.isfinite(dist) & (dist < 60))
                    w = (slice(i.min(), i.max() + 1), slice(j.min(), j.max() + 1))
                    np.savez_compressed(out / f"a_{v}_{c}_{'rapida' if 'NRT' in ver else 'definitiva'}.npz", lat_mxd03=lat[w], lon_mxd03=lon[w], b21=np.asarray(d["band21"])[w],
                                        b22=np.asarray(d["band22"])[w], b31=np.asarray(d["band31"])[w], fila0=i.min(), col0=j.min(),
                                        linea=np.broadcast_to(np.arange(i.min(), i.max() + 1)[:, None], lat[w].shape), archivo=f["MYD021KM"].name, **{a: x[w] for a, x in ang.items()})
            print("ok", c, ver, flush=True)
        except Exception as e:  # noqa: BLE001
            mal += 1
            print("FALTA", c, ver, type(e).__name__, str(e)[:200], flush=True)
sys.exit(1 if mal else 0)
