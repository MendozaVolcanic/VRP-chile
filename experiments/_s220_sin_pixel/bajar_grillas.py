# FICHA (SDA, CPLT 372): driver de solo lectura de la sonda S220 «sin píxel 46». Baja el L1B Standard publicado y su GEO
# de cada pasada del manifiesto, corre la vía de producción (calcular_vrp_granulo, perfil mirova_equivalent) y guarda la
# GRILLA que recibe el detector (M-I MIR y TIR remuestreadas, caja, dayflag, reflejo, posición del cráter y del centro)
# capturada en la llamada a procesar_grilla, sin copiar su armado. Borra los gránulos. No es detección de producción: no
# escribe en data/, no commitea, no hace push.
# POR QUÉ: en 46 pasadas MIROVA alerta y nuestra escena no tiene ningún píxel alertado; en otras 8 alertamos un píxel
# lejano que MIROVA no alerta. Para medir, píxel por píxel, cuánto le falta (o le sobra) a cada prueba del .m frente a su
# umbral hace falta la grilla entera; con ella el resto se rehace en local, término a término.
# Uso (Actions, con EARTHDATA_TOKEN): python experiments/_s220_sin_pixel/bajar_grillas.py --parte 0 --partes 5 --out out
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

VER = {"021": "2.1", "002": "2", "061": "6.1"}


def sello(nombre):
    return ".".join(nombre.split(".")[1:3])


def gname(g):
    try:
        return g["umm"]["DataGranule"]["Identifiers"][0]["Identifier"]
    except Exception:  # noqa: BLE001
        return str(g.get("umm", {}).get("GranuleUR", g))


def bajar(nombre, destino):
    """Busca en CMR el gránulo EXACTO por nombre y lo baja. (ruta, motivo)."""
    import earthaccess
    from pipeline.fetch import download_granules
    sn, st, v = nombre.split(".")[0], sello(nombre), VER[nombre.split(".")[3]]
    dt = datetime.strptime(st[1:], "%Y%j.%H%M")
    for intento in range(3):
        try:
            grs = earthaccess.search_data(short_name=sn, version=v, temporal=(
                (dt - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                (dt + timedelta(minutes=6)).strftime("%Y-%m-%dT%H:%M:%SZ")))
            break
        except Exception as e:  # noqa: BLE001
            err = e
    else:
        return None, f"busqueda fallida {nombre}: {type(err).__name__}"
    grs = [g for g in grs if gname(g).startswith(nombre.rsplit(".", 1)[0][:30]) and gname(g) == nombre] or \
          [g for g in grs if st in gname(g)]
    if not grs:
        return None, f"sin granulo {nombre}"
    got = [Path(x) for x in download_granules(grs[:1], destino) if st in Path(x).name]
    return (got[0], got[0].name) if got else (None, f"descarga fallida {nombre}")


def medir(items, tmp, outd):
    d = tmp / sello(items[0]["l1b"])
    d.mkdir(parents=True, exist_ok=True)
    res = []
    try:
        l1b, n1 = bajar(items[0]["l1b"], d)
        geo, n2 = bajar(items[0]["geo"], d)
        if l1b is None or geo is None:
            return [{**it, "estado": "sin_granulo", "motivo": n1 if l1b is None else n2} for it in items]
        for it in items:
            fam = it["familia"]
            out = {**it, "granulo_bajado": n1, "geo_bajado": n2}
            try:
                rad = MV.leer_radiancia_l1b(l1b, bandas=MV.FAMILIAS[fam]["bandas"])
                lat, lon, ang = MV.leer_geo_l1b(geo)
                cap = {}
                orig = MV.procesar_grilla

                def espia(m13g, m15g, grilla, box, dayflag, sunglint, pos_crater, inner_km, sensor, **kw):
                    cap.update({"m13g": np.asarray(m13g, float), "m15g": np.asarray(m15g, float), "box": np.asarray(box, float),
                                "dayflag": -1 if dayflag is None else int(dayflag), "sunglint": float(sunglint),
                                "pos_crater": np.array(pos_crater, float),
                                "pos_clase": np.array(kw.get("pos_clase") if kw.get("pos_clase") is not None else (np.nan, np.nan), float),
                                "grilla": json.dumps({k: v for k, v in grilla.items() if isinstance(v, (int, float, str))}),
                                "roi": str(kw.get("roi"))})
                    return orig(m13g, m15g, grilla, box, dayflag, sunglint, pos_crater, inner_km, sensor, **kw)

                MV.procesar_grilla = espia
                try:
                    rec = MV.calcular_vrp_granulo(rad, lat, lon, ang, it["vol"], it["vent_lat"], it["vent_lon"], it["inner_km"],
                                                  it["sensor"], familia=fam)
                finally:
                    MV.procesar_grilla = orig
                if rec is None or not cap:
                    out["estado"] = "sin_record"
                else:
                    dg = rec.get("diag_codigo_mirova") or {}
                    out["rec"] = {"n_pix": rec.get("n_anomalous_pixels"), "vrp_mw": rec.get("vrp_mw"),
                                  "celda_decisiva": (dg.get("s1") or {}).get("celda_decisiva"), "motivo_vacio": dg.get("motivo_vacio"),
                                  "pixeles": [{k: p.get(k) for k in ("fila", "col", "dist_km", "bt_k")} for p in rec.get("anomaly_pixels") or []],
                                  "celdas_sin_dato": dg.get("celdas_sin_dato")}
                    nombre = f"{it['vol']}_{fam}_{it['dt'].replace(' ', 'T').replace(':', '')}.npz"
                    np.savez_compressed(outd / "grillas" / nombre, **cap)
                    out["npz"] = nombre
                    out["estado"] = "ok"
            except Exception as e:  # noqa: BLE001
                out["estado"] = "error"
                out["error"] = f"{type(e).__name__}: {e}"
                out["traza"] = traceback.format_exc()[-1500:]
            res.append(out)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return res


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
    from pipeline.fetch import auth
    auth()
    man = json.load(open(AQUI / "manifiesto_s220.json", encoding="utf-8"))["items"]
    por = {}
    for it in man:
        por.setdefault(it["l1b"], []).append(it)
    grs = sorted(por)[a.parte::a.partes]
    tmp, outd = Path(a.tmp), Path(a.out)
    tmp.mkdir(parents=True, exist_ok=True)
    (outd / "grillas").mkdir(parents=True, exist_ok=True)
    todo = []
    for i, g in enumerate(grs, 1):
        r = medir(por[g], tmp, outd)
        todo += r
        for x in r:
            print(f"[{i}/{len(grs)}] {x['vol']} {x['familia']} {x['dt']}: {x['estado']} "
                  f"{(x.get('rec') or {}).get('n_pix')} px {(x.get('rec') or {}).get('vrp_mw')} MW {x.get('error', '')}", flush=True)
        json.dump({"pasadas": todo}, open(outd / f"s220_parte{a.parte}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1,
                  default=str)
    malas = sum(1 for x in todo if x["estado"] != "ok")
    print(f"pasadas sin grilla: {malas} de {len(todo)}")
    return 2 if malas > len(todo) // 2 else 0


if __name__ == "__main__":
    sys.exit(main())
