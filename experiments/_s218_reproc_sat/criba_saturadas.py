# FICHA (SDA, CPLT 372): criba de sólo lectura (S218). Lee el bit Saturation de I04_quality_flags en el L1B de VIIRS 375
# de cada gránulo del manifiesto y, si hay alguna muestra saturada, su posición en el GEO; cuenta las que caen dentro del
# recorte de 45 km de cada volcán Tier A con record de ese gránulo. No corre detección, no escribe en data/, no commitea,
# no hace push.
"""Uso (con EARTHDATA_TOKEN; lo corre .github/workflows/criba-s218-saturadas.yml):
    python experiments/_s218_reproc_sat/criba_saturadas.py --manifiesto M.json --parte I --partes N --out out

POR QUÉ (S218): con enable_v375_saturadas_al_techo (#1279) una pasada VIIRS 375 cambia si y sólo si alguna muestra I04
del recorte de 45 km (desde el centro de la grilla de MIROVA, RADIO_RECORTE_KM, la misma selección `sel` de
calcular_vrp_granulo) trae el bit 4 de I04_quality_flags. Los records viejos no lo dicen (px_saturados_crater sólo mira
0,75 km y sólo existe desde S190), así que hay que leer el L1B. Bajar 6.000 gránulos de ~250 MB es 1,5 TB: en cambio se
abre cada archivo por HTTPS con lecturas parciales (earthaccess.open, h5py sobre fsspec) y se lee sólo la variable de
banderas; el GEO sólo se abre si hay alguna saturada en el gránulo, y sólo en esas posiciones.
Si la autenticación falla (401 o 403) se detiene en el acto y sale con 4 (A71: no insistir con credenciales).
"""
import argparse
import json
import os
import sys
import time
import traceback
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402

TIER_A = ["Lascar", "PuyehueCordonCaulle", "Lastarria", "Isluga", "Tupungatito", "PlanchonPeteroa", "Chaiten",
          "Villarrica", "NevadosDeChillan", "Llaima", "Copahue"]
MAX_PUNTOS = 3000   # sobre esto se lee lat y lon enteros en vez de punto a punto


class AuthError(Exception):
    pass


def es_auth(e):
    t = f"{type(e).__name__} {e}"
    return any(s in t for s in ("401", "403", "Unauthorized", "Forbidden"))


def buscar(ea, short, sello):
    """Gránulos de short con el sello AAAADDD.HHMM (sin _NRT primero; si no hay, el _NRT)."""
    r = ea.search_data(short_name=short, granule_name=f"{short}.{sello}.*", count=5)
    if not r and not short.endswith("_NRT"):
        r = ea.search_data(short_name=short + "_NRT", granule_name=f"{short}_NRT.{sello}.*", count=5)
    return r


def nombre(g):
    try:
        return g["umm"]["DataGranule"]["Identifiers"][0]["Identifier"]
    except Exception:
        return str(g["umm"].get("GranuleUR"))


def abrir(ea, g):
    fs = ea.open([g], show_progress=False)
    if not fs:
        raise RuntimeError("earthaccess.open no devolvió archivo")
    return fs[0]


def leer_puntos(ds, rr, cc):
    if len(rr) > MAX_PUNTOS:
        a = ds[:]
        return a[rr, cc].astype(np.float64)
    out = np.empty(len(rr))
    for i, (r, c) in enumerate(zip(rr, cc)):
        out[i] = float(ds[int(r), int(c)])
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifiesto", required=True)
    ap.add_argument("--parte", type=int, required=True)
    ap.add_argument("--partes", type=int, required=True)
    ap.add_argument("--out", default="out")
    a = ap.parse_args()
    if not (os.environ.get("EARTHDATA_TOKEN") or "").strip():
        print("EARTHDATA_TOKEN vacio: no se corre (A71)")
        return 2
    import h5py
    import earthaccess as ea
    from pipeline import mirova_v750_codigo as MV
    from pipeline.fetch import auth
    cfg = MV.FAMILIAS["VIIRS375"]
    centros = {}
    for v in TIER_A:
        g = MV.grilla_del_volcan(v, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
        centros[v] = (g["centro_lat"], g["centro_lon"])
    print("radio del recorte km:", MV.RADIO_RECORTE_KM, "| bit:", MV.BIT_SATURACION_VIIRS, flush=True)
    man = json.load(open(a.manifiesto, encoding="utf-8"))[a.parte::a.partes]
    auth()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res, errores = [], 0
    t0 = time.time()
    for k, m in enumerate(man):
        nom = m["granule"]
        short = nom.split(".")[0]
        base = short.replace("_NRT", "")
        sello = ".".join(nom.split(".")[1:3])
        item = {"granule": nom, "volcanes": [x["volcan"] for x in m["volcanes"]]}
        ti = time.time()
        try:
            gl = buscar(ea, base, sello)
            exactos = [g for g in gl if nombre(g) == nom]
            gl = exactos or gl
            if not gl:
                raise RuntimeError(f"sin gránulo L1B {base} {sello}")
            item["l1b_usado"] = nombre(gl[0])
            with h5py.File(abrir(ea, gl[0]), "r") as f:
                q = f["observation_data"]["I04_quality_flags"][:]
            sat = (q & MV.BIT_SATURACION_VIIRS) != 0
            rr, cc = np.nonzero(sat)
            item["sat_granulo"] = int(len(rr))
            item["dims"] = list(q.shape)
            if len(rr):
                geo_short = base.replace("02IMG", "03IMG")
                gg = buscar(ea, geo_short, sello)
                nrt_l1b = "_NRT" in item["l1b_usado"]
                gg = [g for g in gg if ("_NRT" in nombre(g)) == nrt_l1b] or gg
                if not gg:
                    raise RuntimeError(f"sin gránulo GEO {geo_short} {sello}")
                item["geo_usado"] = nombre(gg[0])
                with h5py.File(abrir(ea, gg[0]), "r", rdcc_nbytes=64 * 1024 * 1024) as f:
                    geo = f["geolocation_data"]
                    la = leer_puntos(geo["latitude"], rr, cc)
                    lo = leer_puntos(geo["longitude"], rr, cc)
                la[la < -90] = np.nan
                lo[lo < -180] = np.nan
                por = {}
                for v in TIER_A:
                    d = MV._haversine(la, lo, *centros[v])
                    dentro = np.isfinite(d) & (d < MV.RADIO_RECORTE_KM)
                    if dentro.any():
                        por[v] = {"n": int(dentro.sum()), "dist_min_km": round(float(np.nanmin(d[dentro])), 3),
                                  "puntos": [[int(r), int(c), round(float(x), 3)]
                                             for r, c, x in zip(rr[dentro][:50], cc[dentro][:50], d[dentro][:50])]}
                item["sat_recorte"] = por
            else:
                item["sat_recorte"] = {}
        except Exception as e:
            if es_auth(e):
                print("AUTENTICACION FALLIDA: me detengo (A71):", type(e).__name__, e, flush=True)
                item["error"] = f"AUTH {type(e).__name__}: {e}"
                res.append(item)
                json.dump(res, open(out / f"criba_{a.parte}.json", "w", encoding="utf-8"), indent=0)
                return 4
            item["error"] = f"{type(e).__name__}: {e}"
            traceback.print_exc()
            errores += 1
        item["seg"] = round(time.time() - ti, 1)
        res.append(item)
        sr = item.get("sat_recorte") or {}
        print(f"[{k + 1}/{len(man)}] {nom} sat_granulo={item.get('sat_granulo')} recorte="
              f"{ {v: x['n'] for v, x in sr.items()} } seg={item['seg']} err={item.get('error', '')[:120]}", flush=True)
        if (k + 1) % 20 == 0 or k + 1 == len(man):
            json.dump(res, open(out / f"criba_{a.parte}.json", "w", encoding="utf-8"), indent=0)
    print(f"\ngránulos: {len(res)} | con error: {errores} | minutos: {(time.time() - t0) / 60:.1f}")
    return 3 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
