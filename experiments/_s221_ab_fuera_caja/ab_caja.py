# FICHA (SDA, CPLT 372): driver de solo lectura del A/B S221 «fuera de caja». Baja el L1B Standard publicado y su GEO de
# cada pasada del manifiesto (Copahue VIIRS 750 y Chaitén VIIRS 375, noches del 2026-07-20 al 2026-08-23, más Chaitén
# V375 2026-10-11 06:36), corre la vía de producción (calcular_vrp_granulo, perfil mirova_equivalent) y, sobre la MISMA
# grilla que recibe el detector, repite procesar_grilla con la caja de producción (control sellado A0) y con las cajas
# ampliadas B1 y B2 (cajas.py). Guarda los cuatro resúmenes y la grilla. Borra los gránulos. No es producción: no
# escribe en data/, no commitea, no hace push.
# POR QUÉ así y no con dos perfiles: la caja de VIIRS 375 no es un flag de perfil y la de VIIRS 750 vive en
# pipeline/grillas_mirova.yaml, que lee producción; cambiarlas pediría tocar código de la vía. Sobre la misma grilla la
# única diferencia entre brazos es la caja, sin otra fuente de variación (mismo gránulo, mismo remuestreo).
# Pre-registro: D:\vrp-trabajo\temporales\s221\ab_fuera_de_caja\PREREGISTRO.md (fuera del repo).
# Uso (Actions, con EARTHDATA_TOKEN): python experiments/_s221_ab_fuera_caja/ab_caja.py --parte 0 --partes 12 --out out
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
for p in (str(ROOT), str(AQUI)):
    if p not in sys.path:
        sys.path.insert(0, p)
from pipeline import mirova_v750_codigo as MV  # noqa: E402
import cajas as C  # noqa: E402

VER = {"021": "2.1", "002": "2", "061": "6.1"}


def sello(nombre):
    return ".".join(nombre.split(".")[1:3])


def gname(g):
    try:
        return g["umm"]["DataGranule"]["Identifiers"][0]["Identifier"]
    except Exception:  # noqa: BLE001
        return str(g.get("umm", {}).get("GranuleUR", g))


def bajar(corto, version, st, destino, exacto=None):
    """Busca en CMR el gránulo de short_name `corto` con sello `st` (AYYYYDDD.HHMM) y lo baja. (ruta, nombre o motivo)."""
    import earthaccess
    from pipeline.fetch import download_granules
    dt = datetime.strptime(st[1:], "%Y%j.%H%M")
    err = None
    for _ in range(3):
        try:
            grs = earthaccess.search_data(short_name=corto, version=version, temporal=(
                (dt - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                (dt + timedelta(minutes=6)).strftime("%Y-%m-%dT%H:%M:%SZ")))
            break
        except Exception as e:  # noqa: BLE001
            err = e
    else:
        return None, f"busqueda fallida {corto} {st}: {type(err).__name__}"
    cand = [g for g in grs if exacto and gname(g) == exacto] or [g for g in grs if st in gname(g)]
    if not cand:
        return None, f"sin granulo {corto} {st}"
    got = [Path(x) for x in download_granules(cand[:1], destino) if st in Path(x).name]
    return (got[0], got[0].name) if got else (None, f"descarga fallida {corto} {st}")


def resumen(rec):
    dg = rec.get("diag_codigo_mirova") or {}
    pc = rec.get("primary_cluster") or {}
    return {"n_pix": rec.get("n_anomalous_pixels"), "vrp_mw": rec.get("vrp_mw"), "motivo_vacio": dg.get("motivo_vacio"),
            "n_abs": dg.get("n_abs"), "n_p1": dg.get("n_p1"), "n_p2": dg.get("n_p2"),
            "celda_decisiva": (dg.get("s1") or {}).get("celda_decisiva"), "distance_class": rec.get("distance_class"),
            "centroid_dist_km": pc.get("centroid_dist_km"), "final_hotspot_dist_km": rec.get("final_hotspot_dist_km"),
            "pixeles": [{k: p.get(k) for k in ("fila", "col", "dist_km", "dist_clase_km", "bt_k")}
                        for p in rec.get("anomaly_pixels") or []]}


def medir(it, tmp, outd):
    l1b = it["l1b"]
    st = sello(l1b)
    ver = VER[l1b.split(".")[3]]
    d = tmp / st
    d.mkdir(parents=True, exist_ok=True)
    out = dict(it)
    try:
        f1, n1 = bajar(l1b.split(".")[0], ver, st, d, exacto=l1b)
        f2, n2 = bajar(it["geo_corto"], ver, st, d) if f1 is not None else (None, None)
        if f1 is None or f2 is None:
            out.update({"estado": "sin_granulo", "motivo": n1 if f1 is None else n2})
            return out
        out.update({"granulo_bajado": n1, "geo_bajado": n2})
        fam = it["familia"]
        la, lo, ik = it["vent"]
        rad = MV.leer_radiancia_l1b(f1, bandas=MV.FAMILIAS[fam]["bandas"])
        lat, lon, ang = MV.leer_geo_l1b(f2)
        cap = {}
        orig = MV.procesar_grilla

        def espia(m13g, m15g, grilla, box, dayflag, sunglint, pos_crater, inner_km, sensor, **kw):
            box = np.asarray(box, float)
            b1 = C.caja_b1(box, grilla, ik)
            b2 = C.caja_b2(box, grilla, fam, la, lo)
            brazos = {}
            for nom, b in (("A0", box.copy()), ("B1", b1), ("B2", b2)):
                kw2 = dict(kw)
                kw2["roi"] = f"s221_{nom}"
                brazos[nom] = resumen(orig(np.array(m13g, float), np.array(m15g, float), grilla, b, dayflag, sunglint,
                                           pos_crater, inner_km, sensor, **kw2))
            brazos["celdas_box2"] = {"A": int((box == 2).sum()), "B1": int((b1 == 2).sum()), "B2": int((b2 == 2).sum())}
            cap.update({"m13g": np.asarray(m13g, float), "m15g": np.asarray(m15g, float), "box": box,
                        "dayflag": -1 if dayflag is None else int(dayflag), "sunglint": float(sunglint),
                        "pos_crater": np.array(pos_crater, float),
                        "pos_clase": np.array(kw.get("pos_clase") if kw.get("pos_clase") is not None else (np.nan, np.nan), float),
                        "grilla": json.dumps({k: v for k, v in grilla.items() if isinstance(v, (int, float, str))}),
                        "roi": str(kw.get("roi")), "brazos": json.dumps(brazos, default=str)})
            return orig(m13g, m15g, grilla, box, dayflag, sunglint, pos_crater, inner_km, sensor, **kw)

        MV.procesar_grilla = espia
        try:
            rec = MV.calcular_vrp_granulo(rad, lat, lon, ang, it["vol"], la, lo, ik, it["sensor"], familia=fam)
        finally:
            MV.procesar_grilla = orig
        if rec is None or not cap:
            out["estado"] = "sin_record"
            return out
        out["A"] = resumen(rec)
        out.update(json.loads(str(cap["brazos"])))
        nombre = f"{it['vol']}_{fam}_{it['dt'].replace(' ', 'T').replace(':', '')}.npz"
        np.savez_compressed(outd / "grillas" / nombre, **cap)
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
    ap.add_argument("--parte", type=int, default=0)
    ap.add_argument("--partes", type=int, default=1)
    ap.add_argument("--out", default="out")
    ap.add_argument("--tmp", default=os.environ.get("VRP_TMP_DIR", str(ROOT / "granulos_tmp")))
    a = ap.parse_args()
    if not (os.environ.get("EARTHDATA_TOKEN") or "").strip():
        print("EARTHDATA_TOKEN vacio: no se corre (A71)")
        return 2
    from pipeline import profile as P
    print("perfil", os.environ.get("VRP_PROFILE"), "clase_desde_centro", getattr(P, "ENABLE_VIA_CLASE_DESDE_CENTRO_GRILLA", None),
          "saturadas_al_techo", getattr(P, "ENABLE_V375_SATURADAS_AL_TECHO", None), flush=True)
    from pipeline.fetch import auth
    auth()
    man = json.load(open(AQUI / "manifiesto.json", encoding="utf-8"))
    vent = man["vent"]
    items = sorted(man["items"], key=lambda x: x["l1b"])[a.parte::a.partes]
    tmp, outd = Path(a.tmp), Path(a.out)
    tmp.mkdir(parents=True, exist_ok=True)
    (outd / "grillas").mkdir(parents=True, exist_ok=True)
    todo = []
    for i, it in enumerate(items, 1):
        x = medir({**it, "vent": vent[it["vol"]]}, tmp, outd)
        todo.append(x)
        print(f"[{i}/{len(items)}] {x['vol']} {x['familia']} {x['dt']}: {x['estado']} "
              f"A {(x.get('A') or {}).get('n_pix')} px | B1 {(x.get('B1') or {}).get('n_pix')} | B2 {(x.get('B2') or {}).get('n_pix')} "
              f"{x.get('error', '')}{x.get('motivo', '')}", flush=True)
        json.dump({"pasadas": todo}, open(outd / f"s221_parte{a.parte}.json", "w", encoding="utf-8"), ensure_ascii=False,
                  indent=1, default=str)
    malas = sum(1 for x in todo if x["estado"] != "ok")
    print(f"pasadas sin resultado: {malas} de {len(todo)}")
    return 2 if malas > len(todo) // 2 else 0


if __name__ == "__main__":
    sys.exit(main())
