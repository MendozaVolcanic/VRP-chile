"""Corre las pasadas de objetivos.json con la vía de producción y tres triangulaciones (S247). Sólo lectura.
Uso: python correr.py TROZO N_TROZOS SALIDA    Salida 1 si falta alguna."""
import json
import re
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import yaml

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ))
import pipeline.mirova_v750_codigo as MV  # noqa: E402

UTM = MV.remuestrear_grilla


def remuestrear(modo):
    """remuestrear_grilla de producción, con el Delaunay en otras coordenadas."""
    from pyproj import Transformer
    from scipy.interpolate import griddata

    def f(lat, lon, mir, tir, grilla, radio_km=MV.RADIO_RECORTE_KM):
        n, paso = int(grilla["n"]), float(grilla["paso"])
        lat, lon = np.asarray(lat, float), np.asarray(lon, float)
        with np.errstate(invalid="ignore"):
            sel = np.isfinite(lat) & (MV._haversine(lat, lon, grilla["centro_lat"], grilla["centro_lon"]) < radio_km)
        X, Y = np.meshgrid(grilla["ul_x"] + paso * (np.arange(n) + 0.5), grilla["ul_y"] - paso * (np.arange(n) + 0.5))
        LO, LA = Transformer.from_crs(f"EPSG:{grilla['epsg']}", "EPSG:4326", always_xy=True).transform(X, Y)
        k = 1.0 if modo == "grados" else np.cos(np.radians(grilla["centro_lat"])) ** 2   # metros es cos; el inverso, cos al cuadrado
        out = []
        for v in (mir, tir):
            v = np.asarray(v, float)
            ok = sel & np.isfinite(v)
            out.append(griddata(np.column_stack([lon[ok] * k, lat[ok]]), v[ok], (LO * k, LA), method="linear"))
        return tuple(out)
    return f


BRAZOS = {"metros": UTM, "grados": remuestrear("grados"), "inverso": remuestrear("inverso")}


def medir(rad, lat, lon, ang, o, volc):
    out = {}
    for b, f in BRAZOS.items():
        MV.remuestrear_grilla = f
        r = MV.calcular_vrp_granulo(rad, lat, lon, ang, o["volcan"], volc.get("vent_lat", volc["lat"]), volc.get("vent_lon", volc["lon"]),
                                    volc["inner_radius_km"], o["sensor"], familia=o["banda"]) or {}
        c = ((r.get("diag_codigo_mirova") or {}).get("s1") or {}).get("celda_decisiva") or {}
        out[b] = {"mw": r.get("vrp_mw") or 0.0, "npix": r.get("n_anomalous_pixels"), "clase": r.get("distance_class"),
                  "dist": r.get("final_hotspot_dist_km"), "margen": c.get("margen")}
    MV.remuestrear_grilla = UTM
    return out


def main():
    import earthaccess
    from pipeline import fetch
    k, n, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    (out / "rec").mkdir(parents=True, exist_ok=True)
    objs = json.loads((AQUI / "objetivos.json").read_text(encoding="utf-8"))
    volc = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
    por = {}
    for o in objs:
        por.setdefault(".".join(o["granule"].split(".")[:4]), []).append(o)   # VJ102IMG.A2026342.1906.021
    mios, res, faltan = sorted(por)[k::n], {}, []
    fetch.auth()
    for clave in mios:
        prod, dia, hm, ver = clave.split(".")
        t = datetime.strptime(dia[1:] + hm, "%Y%j%H%M")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                r = {}
                for p in (prod, prod.replace("02", "03", 1) if prod.startswith("VNP") else prod[:3] + "03" + prod[5:]):
                    gs = earthaccess.search_data(short_name=p, temporal=((t + timedelta(seconds=30)).isoformat(), (t + timedelta(minutes=4)).isoformat()), count=80)
                    gs = [g for g in gs if any(re.search(rf"{p}\.{dia}\.{hm}\.{ver}\.", str(u)) for u in g.data_links())]
                    fs = fetch.download_granules(gs[:1], Path(tmp) / p) if gs else []
                    if not fs:
                        raise RuntimeError(f"sin {p} ({len(gs)} en CMR)")
                    r[p] = fs[0]
                l1b, geo = r.values()
                bandas = MV.FAMILIAS[por[clave][0]["banda"]]["bandas"]
                rad = MV.leer_radiancia_l1b(l1b, bandas=bandas)
                lat, lon, ang = MV.leer_geo_l1b(geo)
                for o in por[clave]:
                    g = MV.FAMILIAS[o["banda"]]
                    G = MV.grilla_del_volcan(o["volcan"], paso_m=g["paso_m"], clave_roi=g["clave_roi"])
                    with np.errstate(invalid="ignore"):
                        f, c = np.nonzero(MV._haversine(lat, lon, G["centro_lat"], G["centro_lon"]) < 50)
                    w = (slice(f.min(), f.max() + 1), slice(c.min(), c.max() + 1))
                    rr = {a: (v[w] if isinstance(v, np.ndarray) and v.shape == lat.shape else v) for a, v in rad.items()}
                    aa = {a: v[w] for a, v in ang.items()}
                    res[o["id"]] = medir(rr, lat[w], lon[w], aa, o, volc[o["volcan"]])
                    np.savez_compressed(out / "rec" / f"v_{o['id']:04d}.npz", lat=lat[w], lon=lon[w], **{a: v for a, v in rr.items() if isinstance(v, np.ndarray)},
                                        **{"ang_" + a: v.astype(np.float32) for a, v in aa.items()})
            print("ok", clave, [(o["id"], o["mirova_mw"], {b: round(x["mw"], 3) for b, x in res[o["id"]].items()}) for o in por[clave]] if 0 else len(por[clave]), flush=True)
        except Exception as e:  # noqa: BLE001
            faltan.append(clave)
            print("FALTA", clave, type(e).__name__, str(e)[:200], flush=True)
        (out / f"res_{k}.json").write_text(json.dumps(res), encoding="utf-8")
    print(len(mios) - len(faltan), "de", len(mios))
    return 1 if faltan else 0


if __name__ == "__main__":
    sys.exit(main())
