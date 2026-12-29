"""Parte A: baja cada imagen de objetivos.json y mide todos los brazos. Sólo lectura: no escribe en data/ ni en el repo.
Uso: python correr.py TROZO N_TROZOS SALIDA    Sale con 1 si falta alguna imagen."""
import json
import re
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from medir import MV, agregar_grillas, medir, objetivos

import scripts.recortes_via as RV

GEO = {"VJ102IMG": "VJ103IMG", "MOD021KM": "MOD03"}


def elegir(granulos, prod, t):
    """La imagen de esa hora exacta con la versión más nueva (en MODIS, la 6.1, que es la de producción)."""
    patron = re.compile(rf"{prod}\.A{t:%Y%j}\.{t:%H%M}\.(\d+)\.")
    c = [(int(m[1]), i) for i, g in enumerate(granulos) for m in [patron.search(" ".join(map(str, g.data_links())))] if m]
    if prod.startswith("MOD"):
        c = [x for x in c if x[0] == 61]
    return granulos[max(c)[1]] if c else None


def bajar(prod, t, carpeta):
    import earthaccess

    from pipeline import fetch
    gs = earthaccess.search_data(short_name=prod, temporal=((t + timedelta(seconds=30)).isoformat(), (t + timedelta(minutes=4)).isoformat()), count=80)
    g = elegir(gs, prod, t)
    fs = fetch.download_granules([g], Path(carpeta) / prod) if g is not None else []
    if not fs:
        raise RuntimeError(f"sin {prod} a esa hora ({len(gs)} en CMR)")
    return fs[0]


def main():
    from pipeline import fetch
    k, n, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    (out / "rec").mkdir(parents=True, exist_ok=True)
    O, por = objetivos(), {}
    agregar_grillas(O)
    for o in O:
        por.setdefault((o["prod"], o["hora_utc"]), []).append(o)
    mios, res, faltan = sorted(por)[k::n], {}, []
    fetch.auth()
    for i, (prod, hora) in enumerate(mios):
        t, familia = datetime.strptime(hora, "%Y-%m-%d %H:%M"), "MODIS" if prod.startswith("MOD") else "VIIRS375"
        for intento in (1, 2):
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    l1b, geo = bajar(prod, t, tmp), bajar(GEO[prod], t, tmp)
                    if familia == "MODIS":
                        rad, (lat, lon, ang) = MV.leer_radiancia_modis(l1b), MV.leer_geo_mxd03(geo)
                    else:
                        rad, (lat, lon, ang) = MV.leer_radiancia_l1b(l1b, bandas=("I04", "I05")), MV.leer_geo_l1b(geo)
                    for o in por[prod, hora]:
                        z = RV.recortar(rad, lat, lon, ang, o["volcan"], familia)
                        if z is not None:
                            np.savez_compressed(out / "rec" / f"{familia}__{o['id']:04d}.npz", **z)
                        res[o["id"]] = {"archivo": Path(l1b).name, "brazos": medir(rad, lat, lon, ang, o["volcan"], familia)}
                break
            except Exception as e:  # noqa: BLE001
                print("FALTA" if intento == 2 else "reintento", prod, hora, type(e).__name__, str(e)[:200], flush=True)
                if intento == 2:
                    faltan.append([prod, hora])
        print(i + 1, "de", len(mios), prod, hora, flush=True)
        (out / f"res_{k}.json").write_text(json.dumps(res), encoding="utf-8")
    (out / f"faltan_{k}.json").write_text(json.dumps(faltan), encoding="utf-8")
    return 1 if faltan else 0


if __name__ == "__main__":
    sys.exit(main())
