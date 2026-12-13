# FICHA (SDA, CPLT 372): paso 1 de 2 del reproceso S220 de la cifra con el valor del archivo (reproceso aprobado por
# Nicolás el 2026-12-12). Sólo lectura: no escribe en data/, no commitea, no hace push.
# POR QUÉ: desde S217 la vía publica, en las pasadas VIIRS 375 con la I04 saturada, la cifra con el techo del sensor; la
# del valor del archivo no quedó en ningún record. Desde el PR de código S220, calcular_vrp_granulo la guarda en
# diag_codigo_mirova.vrp_mw_valor_archivo hacia adelante. Para los records ya publicados, este paso baja el gránulo
# EXACTO de cada record (su campo granule) y su GEO, corre el procesador de producción como run_pipeline (mismos
# argumentos de volcanoes.yaml) y guarda por record: lo recalculado, lo publicado y si coinciden. No se reemplaza el
# record (un reemplazo con el código de hoy cambiaría campos que rigen sólo hacia adelante); el paso 2
# (aplicar_valor_archivo.py) inserta sólo el número, y sólo donde lo recalculado coincide con lo publicado.
# Uso (Actions, con EARTHDATA_TOKEN y VRP_PROFILE=mirova_equivalent):
#   python experiments/_s220_cifra_archivo/medir_valor_archivo.py --out out
import argparse
import json
import os
import shutil
import sys
import traceback
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
for p in (ROOT, ROOT / "scripts", AQUI):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
from seleccion import CLAVE, firma, llave, seleccionar  # noqa: E402

VERSIONES = {"002": "2", "021": "2.1"}   # colección del nombre del gránulo -> versión de CMR (pipeline/fetch.py)


def partes(nombre):
    """VJ202IMG.A2026337.1942.021.2026338000554.nc -> (VJ202IMG, A2026337.1942, 2.1, VJ203IMG)."""
    sn, fecha, hora, col = nombre.split(".")[:4]
    return sn, f"{fecha}.{hora}", VERSIONES[col], sn.replace("02IMG", "03IMG")


def bajar(short_name, version, sello, exacto, destino, lat, lon):
    import earthaccess
    from pipeline.fetch import download_granules
    dt = datetime.strptime(sello[1:], "%Y%j.%H%M")
    grs = earthaccess.search_data(short_name=short_name, version=version,
                                  temporal=((dt - timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                            (dt + timedelta(minutes=7)).strftime("%Y-%m-%dT%H:%M:%SZ")),
                                  bounding_box=(lon - 0.3, lat - 0.3, lon + 0.3, lat + 0.3))
    def nom(g):
        return g["umm"]["DataGranule"]["Identifiers"][0]["Identifier"]
    grs = [g for g in grs if (nom(g) == exacto if exacto else sello in nom(g))]
    if not grs:
        return None
    got = [Path(x) for x in download_granules(grs[:1], destino) if sello in Path(x).name]
    return got[0] if got else None


def medir(volcan, r, v, tmp):
    from pipeline import process_viirs
    from pipeline.geo_utils import get_detection_anchor
    sn, sello, version, sn_geo = partes(r["granule"])
    d = tmp / sello
    d.mkdir(parents=True, exist_ok=True)
    out = {"llave": llave(volcan, r), "archivo": f"data/mirova_equivalent/{volcan}.json",
           "publicado": firma(r)}
    try:
        l1b = bajar(sn, version, sello, r["granule"], d, v["lat"], v["lon"])
        geo = bajar(sn_geo, version, sello, None, d, v["lat"], v["lon"])
        if l1b is None or geo is None:
            out["estado"] = "sin_granulo" if l1b is None else "sin_geo"
            return out
        vlat, vlon = get_detection_anchor(v)
        rec = process_viirs.calculate_vrp(
            l1b, geo, v["lat"], v["lon"], v["radius_km"], vent_lat=vlat, vent_lon=vlon,
            vent_radius_km=v.get("vent_radius_km", 4.0), inner_radius_km=v.get("inner_radius_km"),
            exclude_zones=v.get("exclude_zones"), active_water_bodies=v.get("active_water_bodies"),
            lbg_global_compatible=v.get("lbg_global_compatible", False),
            local_kernel_bg_compatible=v.get("local_kernel_bg", False),
            lava_lake_magmatic=v.get("lava_lake_magmatic", False))
        if not rec:
            out["estado"] = "sin_record"
            return out
        dg = rec.get("diag_codigo_mirova") or {}
        out["recalculado"] = firma(rec)
        out["granule_recalculado"] = rec.get("granule")
        out["px_saturados_al_techo"] = dg.get("px_saturados_al_techo")
        out[CLAVE] = dg.get(CLAVE)
        out["coincide"] = (out["recalculado"] == out["publicado"] and rec.get("granule") == r["granule"]
                           and dg.get(CLAVE) is not None)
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
    if os.environ.get("VRP_PROFILE", "mirova_equivalent") != "mirova_equivalent":
        print("VRP_PROFILE distinto de mirova_equivalent: no se corre")
        return 2
    if not (os.environ.get("EARTHDATA_TOKEN") or "").strip():
        print("EARTHDATA_TOKEN vacio: no se corre (A71)")
        return 2
    from pipeline import profile as perfil
    if not (perfil.ENABLE_V375_CODIGO_MIROVA and perfil.ENABLE_V375_SATURADAS_AL_TECHO):
        print("el perfil no corre la via de 375 con el techo: no se corre")
        return 2
    from pipeline.fetch import auth
    from run_pipeline import load_volcanoes
    auth()
    volcanes = {v["name"]: v for v in load_volcanoes()}
    tmp, outd = Path(a.tmp), Path(a.out)
    tmp.mkdir(parents=True, exist_ok=True)
    outd.mkdir(parents=True, exist_ok=True)
    sel = seleccionar(ROOT)
    print(f"records a medir: {len(sel)}")
    if not sel:
        # verificador de #1318 (C1): sin nada que medir no se sale en verde; el JSON vacío queda igual de artefacto
        json.dump({"records": []}, open(outd / "valores_valor_archivo.json", "w", encoding="utf-8"))
        print("no hay records que medir: nada que aplicar")
        return 1
    res = []
    for i, (p, r) in enumerate(sel, 1):
        res.append(medir(p.stem, r, volcanes[p.stem], tmp))
        x = res[-1]
        print(f"[{i}/{len(sel)}] {x['llave']}: {x['estado']} coincide={x.get('coincide')} "
              f"vrp={x['publicado']['vrp_mw']} archivo={x.get(CLAVE)} {x.get('error', '')}", flush=True)
        json.dump({"records": res}, open(outd / "valores_valor_archivo.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1, default=str)
    ok = sum(1 for x in res if x.get("coincide"))
    print(f"coinciden y tienen la cifra: {ok} de {len(res)}")
    return 0 if ok == len(res) else 1


if __name__ == "__main__":
    sys.exit(main())
