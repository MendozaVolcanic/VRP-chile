# FICHA (SDA, CPLT 372): driver de solo lectura de la sonda S214 (decisión 2 del acta de la auditoría S213, aprobada por
# Nicolás el 2026-12-07). Baja el MxD021KM y su MxD03 de las 28 pasadas MODIS diurnas de Nevados de Chillán del
# manifiesto S208 (Standard y, si CMR todavía lo tiene, NRT), corre la vía de producción y guarda la GRILLA remuestreada
# (MIR, TIR, caja, dayflag, reflejo) y un recorte nativo de +-30 km. Borra los gránulos. No es detección de producción:
# no escribe en data/, no commitea, no hace push.
# POR QUÉ: la sonda S208 sólo guardó la celda decisiva. Para saber en qué etapa se pierde cada pasada hay que rehacer
# el detector del .m en local, término a término (media y sigma de la escena, qué celdas pesan en la sigma, NTI y ETI,
# pase 1 y 2), y eso pide la grilla entera. Con la grilla guardada el resto es local y reproducible.
# Uso (Actions, con EARTHDATA_TOKEN): python experiments/_s214_chillan_dia/bajar_grillas.py --out out
import argparse
import json
import os
import shutil
import sys
import traceback
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from pipeline import mirova_v750_codigo as MV  # noqa: E402

sys.path.insert(0, str(ROOT / "experiments" / "_s208_l1b_chillan"))
import bajar_y_medir as S208  # noqa: E402  (buscar_y_bajar, sello, resumen, VOLCAN, VENT, INNER_KM, CORTO)

RECORTE_KM = 30.0


def grillas(rad, lat, lon, ang):
    """Lo mismo que calcular_vrp_granulo antes de procesar_grilla, devuelto en vez de consumido."""
    cfg = MV.FAMILIAS["MODIS"]
    g = MV.grilla_del_volcan(S208.VOLCAN, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
    dist = MV._haversine(lat, lon, g["centro_lat"], g["centro_lon"])
    sel = np.isfinite(dist) & (dist < MV.RADIO_RECORTE_KM)
    i0 = np.unravel_index(np.nanargmin(np.where(sel, dist, np.inf)), dist.shape)
    geom = {k: float(np.asarray(v)[i0]) for k, v in ang.items()}
    dayflag = 0 if geom["solar_zenith"] > 90 else 1
    sg = MV.sunglint_deg(geom["sensor_zenith"], geom["solar_zenith"], geom["sensor_azimuth"], geom["solar_azimuth"])
    m13g, m15g = MV.remuestrear_grilla(lat, lon, rad["MIR"], rad["TIR"], g)
    celda = MV.celda_de(g, S208.VENT[0], S208.VENT[1])
    box = MV.caja_roi(g.get("roi", "def"), n=g["n"], celda_crater=celda, inner_km=S208.INNER_KM,
                      lado_sensible=cfg["lado_sensible"], lado_anillo=cfg["lado_anillo"], paso_m=g["paso"])
    pos = MV.posicion_de(g, S208.VENT[0], S208.VENT[1])
    nat = dist < RECORTE_KM
    return {"m13g": m13g, "m15g": m15g, "box": box, "dayflag": dayflag, "sunglint": sg,
            "pos_crater": np.array(pos, float), "celda_crater": np.array(celda), "geom": json.dumps(geom),
            "grilla": json.dumps({k: v for k, v in g.items() if isinstance(v, (int, float, str))}),
            "nat_lat": lat[nat], "nat_lon": lon[nat], "nat_mir": np.asarray(rad["MIR"], float)[nat],
            "nat_tir": np.asarray(rad["TIR"], float)[nat],
            "nat_szen": np.asarray(ang["solar_zenith"], float)[nat],
            "nat_vzen": np.asarray(ang["sensor_zenith"], float)[nat],
            "nat_idx": np.argwhere(nat)}


def medir(p, version, tmp, outd):
    st = S208.sello(p["l1b"])
    pre = p["l1b"][:3]
    sensor = S208.CORTO[pre]
    d = tmp / f"{st}_{version}"
    d.mkdir(parents=True, exist_ok=True)
    out = {"version": version}
    try:
        l1b, n1 = S208.buscar_y_bajar(f"{pre}021KM", version, st, d)
        geo, n2 = S208.buscar_y_bajar(f"{pre}03", version, st, d)
        out["granulo"], out["geo"] = n1, n2
        if l1b is None or geo is None:
            out["estado"] = "sin_granulo"
            return out
        rad = MV.leer_radiancia_modis(l1b)
        lat, lon, ang = MV.leer_geo_mxd03(geo)
        rec = MV.calcular_vrp_granulo(rad, lat, lon, ang, S208.VOLCAN, S208.VENT[0], S208.VENT[1], S208.INNER_KM,
                                      sensor, familia="MODIS")
        out["A"] = S208.resumen(rec)
        out["celdas_sin_dato"] = (rec.get("diag_codigo_mirova") or {}).get("celdas_sin_dato")
        gr = grillas(rad, lat, lon, ang)
        nombre = f"{p['dt'].replace(' ', 'T').replace(':', '')}_{version.replace('.', '')}.npz"
        np.savez_compressed(outd / "grillas" / nombre, **gr)
        out["npz"] = nombre
        out["estado"] = "ok"
    except Exception as e:  # noqa: BLE001
        out["estado"] = "error"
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
    a = ap.parse_args()
    if not (os.environ.get("EARTHDATA_TOKEN") or "").strip():
        print("EARTHDATA_TOKEN vacio: no se corre (A71)")
        return 2
    from pipeline.fetch import auth
    auth()
    man = json.load(open(ROOT / "experiments" / "_s208_l1b_chillan" / "manifiesto_s208.json",
                         encoding="utf-8"))["pasadas"]
    tmp, outd = Path(a.tmp), Path(a.out)
    tmp.mkdir(parents=True, exist_ok=True)
    (outd / "grillas").mkdir(parents=True, exist_ok=True)
    res = []
    for i, p in enumerate(man, 1):
        r = {"dt": p["dt"], "sensor": p["sensor"], "cat": p["cat"], "l1b_manifiesto": p["l1b"], "ref": p["ref"],
             "versiones": [medir(p, v, tmp, outd) for v in ("6.1", "6.1NRT")]}
        res.append(r)
        for v in r["versiones"]:
            cd = ((v.get("A") or {}).get("celda_decisiva") or {})
            print(f"[{i}/{len(man)}] {p['dt']} {p['cat']} {v['version']}: {v['estado']} margen={cd.get('margen')} "
                  f"pub={p['ref']['publicado_celda_decisiva'].get('margen')} {v.get('error', '')}", flush=True)
        json.dump({"pasadas": res}, open(outd / "s214_grillas.json", "w", encoding="utf-8"), ensure_ascii=False,
                  indent=1, default=str)
    sin = sum(1 for r in res if not any(v["estado"] == "ok" for v in r["versiones"]))
    print(f"pasadas sin ninguna version: {sin}")
    return 2 if sin > len(res) // 2 else 0


if __name__ == "__main__":
    sys.exit(main())
