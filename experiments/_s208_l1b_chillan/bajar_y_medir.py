# FICHA (SDA, CPLT 372): driver de solo lectura de la sonda L1B del issue #1166 (S208, PREREGISTRO.md). Baja cada
# MxD021KM y su MxD03 (versión publicada y la otra), corre la vía con los 6 brazos del pre-registro y borra los
# gránulos. No es detección de producción: no escribe en data/, no commitea, no hace push.
# POR QUÉ: separar si las 6 discrepancias diurnas con MIROVA en Chillán vienen de un insumo distinto (versión del
# gránulo, geolocalización, fase de la grilla, banda MIR primaria) o del ruido del borde del umbral.
# Uso (Actions, con EARTHDATA_TOKEN): python experiments/_s208_l1b_chillan/bajar_y_medir.py --out out [--solo N]
import argparse
import json
import os
import shutil
import sys
import traceback
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from pipeline import mirova_v750_codigo as MV  # noqa: E402

VOLCAN = "NevadosDeChillan"
VENT = (-36.863, -71.377)      # volcanoes.yaml lat/lon de NevadosDeChillan (lo que recibe la vía en producción)
INNER_KM = 5
CORTO = {"MOD": "MODIS_TERRA", "MYD": "MODIS_AQUA"}


def sello(nombre):
    """'MYD021KM.A2026334.2050.061.2026334215235.NRT.hdf' -> 'A2026334.2050'."""
    return ".".join(nombre.split(".")[1:3])


def gname(g):
    try:
        return g["umm"]["DataGranule"]["Identifiers"][0]["Identifier"]
    except Exception:
        return str(g.get("umm", {}).get("GranuleUR", g))[:160]


def buscar_y_bajar(short_name, version, st, destino):
    """Busca en CMR por short_name y versión el gránulo de la pasada `st` y lo baja. (ruta, nombre) o (None, motivo)."""
    import earthaccess
    from pipeline.fetch import download_granules
    dt = datetime.strptime(st[1:], "%Y%j.%H%M")
    lat, lon = VENT
    try:
        grs = earthaccess.search_data(short_name=short_name, version=version,
                                      temporal=((dt - timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                                (dt + timedelta(minutes=7)).strftime("%Y-%m-%dT%H:%M:%SZ")),
                                      bounding_box=(lon - 0.3, lat - 0.3, lon + 0.3, lat + 0.3))
    except Exception as e:  # noqa: BLE001
        return None, f"busqueda fallida {short_name} {version}: {type(e).__name__}"
    grs = [g for g in grs if st in gname(g)]
    if not grs:
        return None, f"sin granulo {short_name} {version} {st}"
    got = [Path(x) for x in download_granules(grs[:1], destino) if st in Path(x).name]
    if not got:
        return None, f"descarga fallida {short_name} {version} {st}"
    return got[0], got[0].name


def grilla_corrida(g, de, dn):
    g2 = dict(g)
    g2["ul_x"] = g["ul_x"] + de * g["paso"]
    g2["ul_y"] = g["ul_y"] + dn * g["paso"]
    return g2


def resumen(rec):
    if rec is None:
        return {"estado": "sin_record"}
    diag = rec.get("diag_codigo_mirova") or {}
    s1 = diag.get("s1") or {}
    return {"n_pix": rec.get("n_anomalous_pixels"), "vrp_mw": rec.get("vrp_mw"),
            "celda_decisiva": s1.get("celda_decisiva"), "sd_nti": (s1.get("pasada1") or {}).get("sd_nti"),
            "motivo_vacio": diag.get("motivo_vacio"), "dayflag": diag.get("dayflag"),
            "lat": rec.get("final_hotspot_lat"), "lon": rec.get("final_hotspot_lon"),
            "dist_km": rec.get("final_hotspot_dist_km")}


def correr(rad, lat, lon, ang, sensor, grilla=None):
    return resumen(MV.calcular_vrp_granulo(rad, lat, lon, ang, VOLCAN, VENT[0], VENT[1], INNER_KM, sensor,
                                           grilla=grilla, familia="MODIS"))


def medir_pasada(p, tmp):
    from pipeline.process_modis import merge_mir_bands, read_modis_l1b
    st = sello(p["l1b"])
    pre = p["l1b"][:3]
    sensor = CORTO[pre]
    ver_pub = "6.1NRT" if p["version_publicada"] == "nrt" else "6.1"
    ver_otra = "6.1" if ver_pub == "6.1NRT" else "6.1NRT"
    out = {"dt": p["dt"], "sensor": sensor, "cat": p["cat"], "notas": []}
    d = tmp / st
    d.mkdir(parents=True, exist_ok=True)
    try:
        l1b, n1 = buscar_y_bajar(f"{pre}021KM", ver_pub, st, d)
        geo, n2 = buscar_y_bajar(f"{pre}03", ver_pub, st, d)
        out["granulo_publicado"], out["geo_publicado"] = n1, n2
        if l1b is None or geo is None:
            out["notas"].append("sin granulo publicado")
        else:
            if n1 != p["l1b"]:
                out["notas"].append(f"granulo distinto del publicado: {n1}")
            rad = MV.leer_radiancia_modis(l1b)
            lat, lon, ang = MV.leer_geo_mxd03(geo)
            g0 = MV.grilla_del_volcan(VOLCAN, paso_m=MV.FAMILIAS["MODIS"]["paso_m"],
                                      clave_roi=MV.FAMILIAS["MODIS"]["clave_roi"])
            out["A"] = correr(rad, lat, lon, ang, sensor)
            out["GN"] = correr(rad, lat, lon, ang, sensor, grilla_corrida(g0, 0.0, 0.5))
            out["GE"] = correr(rad, lat, lon, ang, sensor, grilla_corrida(g0, 0.5, 0.0))
            dat = read_modis_l1b(l1b)
            la5, lo5 = np.asarray(dat["lat"], np.float64), np.asarray(dat["lon"], np.float64)
            out["G5"] = (correr(rad, la5, lo5, ang, sensor) if la5.shape == rad["MIR"].shape
                         else {"estado": f"forma distinta {la5.shape} {rad['MIR'].shape}"})
            b21, b22, b31 = (np.asarray(dat[k], np.float64) for k in ("band21", "band22", "band31"))
            out["B21"] = correr({"MIR": merge_mir_bands(b21, b22, False), "TIR": b31}, lat, lon, ang, sensor)
        for f in list(d.iterdir()):
            f.unlink()
        l1b2, n3 = buscar_y_bajar(f"{pre}021KM", ver_otra, st, d)
        geo2, n4 = buscar_y_bajar(f"{pre}03", ver_otra, st, d)
        out["granulo_otra"], out["geo_otra"] = n3, n4
        if l1b2 is None or geo2 is None:
            out["X"] = {"estado": "sin_granulo", "motivo": n3 if l1b2 is None else n4}
        else:
            rad2 = MV.leer_radiancia_modis(l1b2)
            lat2, lon2, ang2 = MV.leer_geo_mxd03(geo2)
            out["X"] = correr(rad2, lat2, lon2, ang2, sensor)
            out["X"]["version"] = ver_otra
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"
        out["traza"] = traceback.format_exc()[-1500:]
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return out


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--tmp", default=os.environ.get("VRP_TMP_DIR", str(ROOT / "granulos_tmp")))
    ap.add_argument("--solo", type=int, default=0)
    a = ap.parse_args()
    if not (os.environ.get("EARTHDATA_TOKEN") or "").strip():
        print("EARTHDATA_TOKEN vacio: no se corre (A71)")
        return 2
    from pipeline.fetch import auth
    auth()
    man = json.load(open(AQUI / "manifiesto_s208.json", encoding="utf-8"))["pasadas"]
    if a.solo:
        man = man[:a.solo]
    tmp = Path(a.tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    outd = Path(a.out)
    outd.mkdir(parents=True, exist_ok=True)
    res = []
    for i, p in enumerate(man, 1):
        r = medir_pasada(p, tmp)
        r["ref"] = p["ref"]
        res.append(r)
        a_ = r.get("A") or {}
        cd = a_.get("celda_decisiva") or {}
        print(f"[{i}/{len(man)}] {p['dt']} {p['cat']}: A n_pix={a_.get('n_pix')} margen={cd.get('margen')} "
              f"pub={p['ref']['publicado_celda_decisiva'].get('margen')} notas={r['notas']} error={r.get('error')}",
              flush=True)
        json.dump({"pasadas": res}, open(outd / "s208_l1b_chillan.json", "w", encoding="utf-8"), ensure_ascii=False,
                  indent=1, default=str)
    faltan = sum(1 for r in res if "A" not in r)
    print(f"pasadas sin brazo A: {faltan}")
    return 2 if faltan > len(res) // 2 else 0


if __name__ == "__main__":
    sys.exit(main())
