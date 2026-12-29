"""Baja cada gránulo de objetivos.json y mide todos los brazos de reglas.py. Sólo lectura: no escribe en data/ ni en el repo.
Uso: python correr.py TROZO N_TROZOS SALIDA    Salida 1 si falta algún gránulo. Copiado de experiments/_s249_prueba_v375/correr.py."""
import json
import re
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_s250_prueba_v375b"))
import reglas_b as RB  # noqa: E402
from reglas_b import R  # noqa: E402

MV = R.MV
AQUI = Path(__file__).resolve().parent


def elegir(granulos, prod, t):
    """El gránulo de esa hora exacta con la versión más nueva; None si no está."""
    patron = re.compile(rf"{prod}\.A{t:%Y%j}\.{t:%H%M}\.(\d+)\.")
    c = [(int(m[1]), i) for i, g in enumerate(granulos) for m in [patron.search(" ".join(map(str, g.data_links())))] if m]
    return granulos[max(c)[1]] if c else None


def bajar(prod, t, carpeta):
    import earthaccess
    from pipeline import fetch
    for p in (prod, prod + "_NRT"):   # la rápida sólo si la definitiva aún no sale (últimos días)
        gs = earthaccess.search_data(short_name=p, temporal=((t + timedelta(seconds=30)).isoformat(), (t + timedelta(minutes=4)).isoformat()), count=80)
        g = elegir(gs, p, t)
        fs = fetch.download_granules([g], Path(carpeta) / p) if g is not None else []
        if fs:
            return fs[0]
    raise RuntimeError(f"sin {prod} a esa hora")


def recorte(lat, lon, o, km):
    g = R.geometria(o["volcan"])[0]
    with np.errstate(invalid="ignore"):
        f, c = np.nonzero(MV._haversine(lat, lon, g["centro_lat"], g["centro_lon"]) < km)
    return (slice(f.min(), f.max() + 1), slice(c.min(), c.max() + 1)) if len(f) else None


def procesar(o, rad, lat, lon, ang, carpeta_rec):
    w = recorte(lat, lon, o, 50)
    if w is None:
        return {"brazos": None}
    corta = lambda w: ({a: v[w] if isinstance(v, np.ndarray) and v.shape == lat.shape else v for a, v in rad.items()}, lat[w], lon[w], {a: v[w] for a, v in ang.items()})  # noqa: E731
    a = corta(w)
    s9, s5 = R.medir(*a, o["volcan"]), RB.medir(*a, o["volcan"])
    r = {"brazos": None} if s9 is None else {"z": s9["z"], "brazos": s9["brazos"], "s249": s9["brazos"], "s250": s5["brazos"]}
    if o["id"] % 10 == 0:
        r["produccion"] = R.produccion(*a, o["volcan"], o["sensor"])
    b = r["brazos"]
    if b:   # aquí se guarda siempre, para no volver a bajar
        rr, la, lo, an = corta(recorte(lat, lon, o, 42))
        np.savez_compressed(carpeta_rec / f"v_{o['id']:04d}.npz", lat=la.astype("f4"), lon=lo.astype("f4"), I04=rr["I04"].astype("f4"), I05=rr["I05"].astype("f4"), saturado_mir=rr["saturado_mir"],
                            **{"ang_" + k: v.astype("f4") for k, v in an.items()})
    return r


def main():
    from pipeline import fetch
    k, n, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    (out / "rec").mkdir(parents=True, exist_ok=True)
    por = {}
    for o in json.loads((AQUI / "objetivos.json").read_text(encoding="utf-8")):
        por.setdefault((o["hora_utc"], o["producto"]), []).append(o)
    mios, res, faltan = sorted(por)[k::n], {}, []
    fetch.auth()
    for i, (hora, prod) in enumerate(mios):
        t = datetime.strptime(hora, "%Y-%m-%d %H:%M")
        for intento in (1, 2):
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    l1b, geo = bajar(prod, t, tmp), bajar(prod.replace("02IMG", "03IMG"), t, tmp)
                    rad = MV.leer_radiancia_l1b(l1b, bandas=R.FAM["bandas"])
                    lat, lon, ang = MV.leer_geo_l1b(geo)
                    for o in por[hora, prod]:
                        res[o["id"]] = dict(procesar(o, rad, lat, lon, ang, out / "rec"), archivo=Path(l1b).name)
                break
            except Exception as e:  # noqa: BLE001
                print("FALTA" if intento == 2 else "reintento", hora, prod, type(e).__name__, str(e)[:200], flush=True)
                if intento == 2:
                    faltan.append([hora, prod])
        if i % 10 == 0:
            print(i, "de", len(mios), hora, prod, flush=True)
            (out / f"res_{k}.json").write_text(json.dumps(res), encoding="utf-8")
    (out / f"res_{k}.json").write_text(json.dumps(res), encoding="utf-8")
    (out / f"faltan_{k}.json").write_text(json.dumps(faltan), encoding="utf-8")
    print(len(mios) - len(faltan), "de", len(mios))
    return 1 if faltan else 0


if __name__ == "__main__":
    sys.exit(main())
