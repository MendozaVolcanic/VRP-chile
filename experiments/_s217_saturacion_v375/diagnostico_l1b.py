# FICHA (SDA, CPLT 372): diagnóstico de sólo lectura. Baja dos L1B de VIIRS 375 (NOAA-21) sobre Nevados de Chillán, lee el
# valor crudo de las muestras I04 saturadas y cómo lo transforma el lector de la vía, guarda un recorte chico y borra el L1B.
# No es detección de producción; no escribe en data/, no commitea, no hace push.
"""Uso (con EARTHDATA_TOKEN; lo corre .github/workflows/probe-s217-saturacion-v375.yml):
    python experiments/_s217_saturacion_v375/diagnostico_l1b.py --out out

POR QUÉ (S217). En la pasada del 2026-12-03 19:42 UTC dos muestras I04 sobre el cráter de Chillán estaban saturadas. Con
el SDR de NOAA (saturadas guardadas en 4,651 W m-2 sr-1 um-1, 367 K) la vía da 113,2 MW, como MIROVA (113,55); con el L1B
de NASA damos 43,66. Un ajuste indirecto dice que nuestro L1B trae esas muestras a unos 358 K. Este script lo mide
directo: DN crudo, atributos (scale_factor, add_offset, valid_max, _FillValue), quality flags, la tabla de temperatura de
brillo del propio archivo y la radiancia que entrega pipeline.mirova_v750_codigo.leer_radiancia_l1b.
"""
import argparse
import json
import os
import shutil
import sys
import traceback
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402

VENT = (-36.8636, -71.3778)   # se reemplaza por el de volcanoes.yaml al arrancar
PASADAS = [("A2026337.1942", "VIIRS_NOAA21_L1B", "VIIRS_NOAA21_GEO"),
           ("A2026343.1930", "VIIRS_NOAA21_L1B", "VIIRS_NOAA21_GEO")]
RADIO_TABLA_KM = 3.0      # muestras listadas una por una
RADIO_RECORTE_KM = 47.0   # recorte guardado (la vía usa 45 km)


def gname(g):
    try:
        return g["umm"]["DataGranule"]["Identifiers"][0]["Identifier"]
    except Exception:
        return str(g.get("umm", {}).get("GranuleUR", g))[:160]


def attrs(ds):
    out = {}
    for k, v in ds.attrs.items():
        try:
            a = np.asarray(v)
            out[k] = a.tolist() if a.dtype.kind in "iufb" else (v.decode() if isinstance(v, bytes) else str(v))
        except Exception:
            out[k] = str(v)
    return out


def bits(q):
    return [b for b in (1, 2, 4, 8, 16, 256, 512, 1024, 2048, 4096) if int(q) & b]


def medir(rl, rg, out, sello):
    import h5py
    from pipeline import mirova_v750_codigo as MV
    res = {"l1b": rl.name, "geo": rg.name}
    with h5py.File(rl, "r") as f:
        res["atributos_globales"] = {k: v for k, v in attrs(f).items()
                                     if any(s in k.lower() for s in ("version", "lut", "product", "processing", "time_coverage"))}
        obs = f["observation_data"]
        res["variables_observation_data"] = sorted(obs.keys())
        info = {}
        crudos = {}
        for b in ("I04", "I05", "I04_quality_flags", "I05_quality_flags", "I04_brightness_temperature_lut"):
            if b in obs:
                ds = obs[b]
                info[b] = {"dtype": str(ds.dtype), "shape": list(ds.shape), "attrs": attrs(ds)}
                crudos[b] = ds[:]
        res["variables"] = info
    lut = crudos.get("I04_brightness_temperature_lut")
    if lut is not None:
        res["lut_i04"] = {"n": int(lut.size), "ultimos": [float(x) for x in lut[-5:]], "max": float(np.nanmax(lut))}
    rad = MV.leer_radiancia_l1b(rl, bandas=("I04", "I05"))
    lat, lon, ang = MV.leer_geo_l1b(rg)
    d = MV._haversine(lat, lon, *VENT)
    q4 = crudos["I04_quality_flags"]
    dn4 = crudos["I04"]
    sat = (q4 & 4) != 0
    # censo de saturadas en todo el gránulo: qué DN y qué radiancia les queda
    res["granulo_saturadas"] = {
        "n": int(sat.sum()),
        "dn_unicos": [int(x) for x in np.unique(dn4[sat])[:20]],
        "rad_lector_unicos": [round(float(x), 6) for x in np.unique(rad["I04"][sat][np.isfinite(rad["I04"][sat])])[:20]],
        "n_rad_nan": int((~np.isfinite(rad["I04"][sat])).sum()),
        "dn_max_no_bandera": int(dn4[dn4 <= 65527].max()),
        "n_dn_65527": int((dn4 == 65527).sum()),
    }
    if res["granulo_saturadas"]["n"]:
        dsat = d[sat]
        res["granulo_saturadas"]["dist_km_min"] = round(float(np.nanmin(dsat)), 3)
    filas = []
    sel = np.argwhere(np.isfinite(d) & (d < RADIO_TABLA_KM))
    for i, j in sel:
        L = float(rad["I04"][i, j])
        fila = {"fila": int(i), "col": int(j), "dist_km": round(float(d[i, j]), 3),
                "dn_i04": int(dn4[i, j]), "qf_i04": int(q4[i, j]), "bits_i04": bits(q4[i, j]),
                "rad_i04_lector": None if not np.isfinite(L) else round(L, 6),
                "bt_i04_via": None if not np.isfinite(L) else round(float(MV.radiancia_a_temperatura(np.array([L]), MV.LAMBDA_I4)[0]), 3),
                "bt_i04_lut_archivo": None if lut is None or dn4[i, j] >= lut.size else round(float(lut[dn4[i, j]]), 3),
                "dn_i05": int(crudos["I05"][i, j]), "qf_i05": int(crudos["I05_quality_flags"][i, j]),
                "sensor_zenith": round(float(ang["sensor_zenith"][i, j]), 2)}
        filas.append(fila)
    filas.sort(key=lambda x: x["dist_km"])
    res["muestras_3km"] = filas
    res["muestras_saturadas_3km"] = [x for x in filas if 4 in x["bits_i04"]]
    # recorte chico para la prueba con valores reales (sin el L1B entero)
    m = np.isfinite(d) & (d < RADIO_RECORTE_KM)
    ii, jj = np.nonzero(m)
    r0, r1, c0, c1 = ii.min(), ii.max() + 1, jj.min(), jj.max() + 1
    with h5py.File(rg, "r") as g:
        gd = g["geolocation_data"]
        geo = {k: gd[k][r0:r1, c0:c1] for k in ("latitude", "longitude", "sensor_zenith", "sensor_azimuth",
                                                "solar_zenith", "solar_azimuth")}
        geo_attrs = {k: attrs(gd[k]) for k in geo}
    rec = {"I04": dn4[r0:r1, c0:c1], "I05": crudos["I05"][r0:r1, c0:c1],
           "I04_quality_flags": q4[r0:r1, c0:c1], "I05_quality_flags": crudos["I05_quality_flags"][r0:r1, c0:c1]}
    rec.update({"geo_" + k: v for k, v in geo.items()})
    meta = {"l1b": rl.name, "geo": rg.name, "ventana": [int(r0), int(r1), int(c0), int(c1)],
            "attrs_obs": {k: info[k]["attrs"] for k in ("I04", "I05", "I04_quality_flags", "I05_quality_flags")},
            "dtype_obs": {k: info[k]["dtype"] for k in ("I04", "I05", "I04_quality_flags", "I05_quality_flags")},
            "attrs_geo": geo_attrs, "dtype_geo": {k: str(v.dtype) for k, v in geo.items()}}
    (out / "recortes").mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "recortes" / f"{sello}_{rl.stem[:8]}.npz", meta=json.dumps(meta), **rec)
    res["recorte"] = meta["ventana"]
    # la vía tal cual (lo que publica main) sobre el gránulo entero
    nombre = MV.volcan_por_coordenadas(*VENT_CAT) if VENT_CAT else None
    try:
        r = MV.calcular_vrp_granulo(rad, lat, lon, ang, nombre, VENT[0], VENT[1], INNER, "VIIRS_NOAA21", familia="VIIRS375")
        res["via_main"] = {k: (r or {}).get(k) for k in ("vrp_mw", "n_anomalous_pixels", "t_max_k")}
        res["via_main"]["diag"] = {k: ((r or {}).get("diag_codigo_mirova") or {}).get(k)
                                   for k in ("px_saturados_crater", "px_mir_invalido_crater", "px_bowtie_crater")}
    except Exception as e:
        res["via_main"] = {"error": f"{type(e).__name__}: {e}"}
    return res


VENT_CAT = None
INNER = None


def main():
    global VENT, VENT_CAT, INNER
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--tmp", default=os.environ.get("VRP_TMP_DIR", str(ROOT / "granulos_tmp")))
    a = ap.parse_args()
    if not (os.environ.get("EARTHDATA_TOKEN") or "").strip():
        print("EARTHDATA_TOKEN vacio: no se corre (A71)")
        return 2
    import yaml
    vy = yaml.safe_load(open(ROOT / "volcanoes.yaml", encoding="utf-8"))
    vols = vy["volcanoes"] if isinstance(vy, dict) and "volcanoes" in vy else vy
    v = next(x for x in vols if x["name"] == "NevadosDeChillan")
    VENT_CAT = (float(v["lat"]), float(v["lon"]))
    VENT = (float(v.get("vent_lat", v["lat"])), float(v.get("vent_lon", v["lon"])))
    INNER = v.get("inner_radius_km")
    print("vent", VENT, "catalogo", VENT_CAT, "inner", INNER)
    from pipeline.fetch import auth, download_granules, search_granules
    auth()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    todo, faltan = [], 0
    for sello, kl, kg in PASADAS:
        dt = datetime.strptime(sello[1:], "%Y%j.%H%M")
        grl = [g for g in search_granules(kl, VENT[0], VENT[1], 25, dt) if sello in gname(g)]
        grg = [g for g in search_granules(kg, VENT[0], VENT[1], 25, dt) if sello in gname(g)]
        print(sello, "L1B:", [gname(g) for g in grl], "GEO:", [gname(g) for g in grg], flush=True)
        for gl in grl:   # Standard y NRT si CMR o LANCE traen las dos
            nrt = "_NRT" in gname(gl)
            gg = [g for g in grg if ("_NRT" in gname(g)) == nrt] or grg
            tmp = Path(a.tmp) / sello
            item = {"sello": sello, "l1b_pedido": gname(gl)}
            try:
                tmp.mkdir(parents=True, exist_ok=True)
                rl = [Path(p) for p in download_granules([gl], tmp)][0]
                rg = [Path(p) for p in download_granules(gg[:1], tmp)][0]
                item.update(medir(rl, rg, out, sello))
                print(json.dumps({k: item.get(k) for k in ("l1b", "granulo_saturadas", "muestras_saturadas_3km", "via_main")},
                                 ensure_ascii=False, default=str), flush=True)
            except Exception as e:
                item["error"] = f"{type(e).__name__}: {e}"
                traceback.print_exc()
                faltan += 1
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            todo.append(item)
            json.dump(todo, open(out / "diagnostico.json", "w", encoding="utf-8"), indent=1, default=str, ensure_ascii=False)
    return 2 if faltan or not todo else 0


if __name__ == "__main__":
    sys.exit(main())
