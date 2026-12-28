"""Baja los gránulos MODIS de objetivos.json y guarda el recorte nativo de cada volcán (S247, bow tie). Sólo lectura.
Uso: python recortar.py TROZO N_TROZOS SALIDA    Salida 1 si falta algún recorte (se sube lo que haya)."""
import json
import re
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1]))
import earthaccess  # noqa: E402
from pipeline import fetch, process_modis as PM  # noqa: E402
from pipeline.mirova_v750_codigo import grilla_del_volcan, leer_geo_mxd03, _haversine, FAMILIAS  # noqa: E402

k, n, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
objs = json.loads((AQUI / "objetivos.json").read_text(encoding="utf-8"))
por = {}
for o in objs:
    por.setdefault(o["granule"].split(".")[0] + "." + ".".join(o["granule"].split(".")[1:3]), []).append(o)   # MOD021KM.A2026060.0135
mios = sorted(por)[k::n]
fetch.auth()
faltan = []
for clave in mios:
    prod, dia, hm = clave.split(".")
    t = datetime.strptime(dia[1:] + hm, "%Y%j%H%M")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            r = {}
            for p in (prod, prod.replace("021KM", "03")):
                gs = earthaccess.search_data(short_name=p, version="6.1", temporal=((t + timedelta(seconds=30)).isoformat(), (t + timedelta(minutes=4)).isoformat()), count=50)
                gs = [g for g in gs if any(re.search(rf"{p}\.{dia}\.{hm}\.061\.", str(u)) for u in g.data_links())]
                fs = fetch.download_granules(gs[:1], Path(tmp) / p) if gs else []
                if not fs:
                    raise RuntimeError(f"sin {p} ({len(gs)} en CMR)")
                r[p[3:]] = fs[0]
            d = PM.read_modis_l1b(r["021KM"])
            # banda 32 (12 micrones, D20: el NTI de los papers la usa y nosotros la 31): fila 11 de EV_1KM_Emissive
            from pyhdf.SD import SD, SDC
            em = SD(str(r["021KM"]), SDC.READ).select("EV_1KM_Emissive")
            at, dn = em.attributes(), em[11].astype(np.float64)
            assert at["band_names"].split(",")[10:12] == ["31", "32"], at["band_names"]
            b32 = np.where(dn > 32767, np.nan, (dn - at["radiance_offsets"][11]) * at["radiance_scales"][11])
            lat, lon, ang = leer_geo_mxd03(r["03"])
            for o in por[clave]:
                c = FAMILIAS["MODIS"]
                g = grilla_del_volcan(o["volcan"], paso_m=c["paso_m"], clave_roi=c["clave_roi"])
                dist = _haversine(lat, lon, g["centro_lat"], g["centro_lon"])
                f, col = np.nonzero(np.isfinite(dist) & (dist < 60))
                w = (slice(f.min(), f.max() + 1), slice(col.min(), col.max() + 1))
                np.savez_compressed(out / f"n_{o['id']:04d}.npz", lat_mxd03=lat[w], lon_mxd03=lon[w],
                                    b21=np.asarray(d["band21"])[w], b22=np.asarray(d["band22"])[w], b31=np.asarray(d["band31"])[w], b32=b32[w],
                                    linea=np.broadcast_to(np.arange(f.min(), f.max() + 1)[:, None], lat[w].shape),
                                    archivo=r["021KM"].name, **{a: v[w] for a, v in ang.items()})
        print("ok", clave, len(por[clave]), flush=True)
    except Exception as e:  # noqa: BLE001
        faltan.append(clave)
        print("FALTA", clave, type(e).__name__, str(e)[:200], flush=True)
print(len(mios) - len(faltan), "de", len(mios))
sys.exit(1 if faltan else 0)
