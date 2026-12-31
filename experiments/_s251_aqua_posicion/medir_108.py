# -*- coding: utf-8 -*-
"""Las 108 alertas de Aqua de 2024 y 2025 con recorte de S249, medidas con scripts/posicion_aqua.py tal como quedó.
Uso: python medir_108.py K N p25.json CARPETA_FOCOS SALIDA.json   (perfil _s172_retro_s250; sólo lectura)"""
import glob
import io
import json
import os
import sys
import zipfile
from pathlib import Path

os.environ["VRP_PROFILE"] = "_s172_retro_s250"
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
import numpy as np  # noqa: E402
import yaml  # noqa: E402
import pipeline.mirova_v750_codigo as MV  # noqa: E402
import scripts.posicion_aqua as P  # noqa: E402
from pipeline.process_modis import merge_mir_bands  # noqa: E402

k, n, lista, focos, salida = int(sys.argv[1]), int(sys.argv[2]), *sys.argv[3:6]
ANG = ("sensor_zenith", "sensor_azimuth", "solar_zenith", "solar_azimuth")
V = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
O = sorted((o for o in json.loads(Path(lista).read_text(encoding="utf-8")) if o["hora_utc"][:4] in ("2024", "2025") and o["mirova_mw"] > 0
            and "AQUA" in o["sensor"]), key=lambda o: (o["hora_utc"], o["volcan"]))


def juntar(rutas):
    return P.Focos(*(np.concatenate(x) for x in zip(*(P.leer_focos(r) for r in rutas))))


meses = {o["hora_utc"][:7].replace("-", "") for o in O}
rap = juntar([f"{focos}/inpe_{m}.csv.gz" for m in sorted(meses)])
dfn = juntar(sorted(glob.glob(f"{focos}/firms_modis_202[45]_*.csv.gz")))
sal = {}
for o in O[k::n]:
    z = np.load(io.BytesIO(zipfile.ZipFile(o["z"]).read(o["n"])))
    d = {"lat": z["lat_mxd03"], "lon": z["lon_mxd03"], **{"ang_" + a: z[a].astype(float) for a in ANG}}
    rad = {"MIR": merge_mir_bands(z["b21"].astype(float), z["b22"].astype(float), True), "TIR": z["b31"].astype(float), "TIR32": z["b32"].astype(float)}
    v = V[o["volcan"]]

    def mw(la, lo):
        r = MV.calcular_vrp_granulo(rad, la, lo, {a: d["ang_" + a] for a in ANG}, v["name"], v.get("vent_lat", v["lat"]), v.get("vent_lon", v["lon"]),
                                    v["inner_radius_km"], "MODIS_AQUA", familia="MODIS", linea0=int(z["linea"][0, 0])) or {}
        return round(float(r.get("vrp_mw") or 0), 4)
    c = P.corrimiento(o["hora_utc"][:16].replace(" ", "T"), rap, dfn)
    s = {"mirova": o["mirova_mw"], "definitiva": mw(d["lat"], d["lon"]), "corrimiento": c, "cenit": round(float(np.nanmedian(d["ang_sensor_zenith"])), 1)}
    s["corregida"] = mw(*P.mover(d, v["name"], c)) if "motivo" not in c else s["definitiva"]
    sal[f"{o['hora_utc'][:16]} {o['volcan']}"] = s
    Path(salida).write_text(json.dumps(sal, indent=0), encoding="utf-8")
print("fin", len(sal))
