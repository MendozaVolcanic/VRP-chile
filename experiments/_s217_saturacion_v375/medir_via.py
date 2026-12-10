# FICHA (SDA, CPLT 372): medición de sólo lectura (A116). Baja gránulos L1B de VIIRS 375, corre la vía «código MIROVA»
# con enable_v375_saturadas_al_techo apagado y encendido en cada volcán Tier A con record de ese gránulo, y borra el L1B.
# No es detección de producción; no escribe en data/, no commitea, no hace push.
"""Uso (con EARTHDATA_TOKEN; lo corre .github/workflows/probe-s217-saturacion-v375.yml, modo «medicion»):
    python experiments/_s217_saturacion_v375/medir_via.py --parte I --partes N --out out

POR QUÉ (S217, A116): antes de publicar el cambio hay que saber cuántas pasadas mueve y que el instrumento puede dar
distinto de cero. El manifiesto (manifiesto_medicion.json) trae los gránulos V375 de los 11 Tier A desde el 2026-11-10
cuyo record tiene t_max >= 330 K o px_saturados_crater > 0 (46 candidatos) y 24 controles al azar (semilla 217). Por
cada gránulo se miden TODOS los Tier A con record de ese gránulo: así entran también pasadas sin saturadas, que no deben
cambiar. Por pasada: VRP con el flag apagado (lo que publica main) y encendido, alertados, t_max, saturadas en el recorte
de 45 km y en la caja del cráter. Si el gránulo exacto del record ya no existe, usa el de la misma pasada y lo anota.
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

PRODUCTOS = {"VNP": ("VIIRS_SNPP_L1B", "VIIRS_SNPP_GEO"), "VJ1": ("VIIRS_NOAA20_L1B", "VIIRS_NOAA20_GEO"),
             "VJ2": ("VIIRS_NOAA21_L1B", "VIIRS_NOAA21_GEO")}


def gname(g):
    try:
        return g["umm"]["DataGranule"]["Identifiers"][0]["Identifier"]
    except Exception:
        return str(g.get("umm", {}).get("GranuleUR", g))[:160]


def sello(nombre):
    return ".".join(nombre.split(".")[1:3])


def bajar(clave, nombre, lat, lon, destino, nrt_pref):
    from pipeline.fetch import download_granules, search_granules
    st = sello(nombre)
    dt = datetime.strptime(st[1:], "%Y%j.%H%M")
    grs = [g for g in search_granules(clave, lat, lon, 25, dt) if st in gname(g)]
    exactos = [g for g in grs if gname(g) == nombre]
    mismo_tipo = [g for g in grs if ("_NRT" in gname(g)) == nrt_pref]
    elegidos = exactos or mismo_tipo or grs
    if not elegidos:
        return None, f"sin gránulo {clave} {st}"
    got = [Path(p) for p in download_granules(elegidos[:1], destino) if st in Path(p).name]
    if not got:
        return None, f"descarga fallida {clave} {st}"
    return got[0], (None if got[0].name == nombre else f"otro gránulo: {got[0].name}")


def correr(MV, PERFIL, rad, lat, lon, ang, v, sensor, flag):
    PERFIL.ENABLE_V375_SATURADAS_AL_TECHO = flag
    vl = v.get("vent_lat", v["lat"])
    vn = v.get("vent_lon", v["lon"])
    r = MV.calcular_vrp_granulo(rad, lat, lon, ang, v["name"], vl, vn, v.get("inner_radius_km"), sensor,
                                familia="VIIRS375")
    if r is None:
        return None
    d = r.get("diag_codigo_mirova") or {}
    return {"vrp_mw": r.get("vrp_mw"), "n": r.get("n_anomalous_pixels"), "t_max_k": r.get("t_max_k"),
            "motivo_vacio": d.get("motivo_vacio"), "px_saturados_crater": d.get("px_saturados_crater"),
            "px_saturados_al_techo": d.get("px_saturados_al_techo"), "px_saturados_radio_km": d.get("px_saturados_radio_km"),
            "distance_class": r.get("distance_class"), "solar_zenith_deg": r.get("solar_zenith_deg"),
            "sensor_zenith_deg": r.get("sensor_zenith_deg")}


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--parte", type=int, required=True)
    ap.add_argument("--partes", type=int, required=True)
    ap.add_argument("--out", default="out")
    ap.add_argument("--tmp", default=os.environ.get("VRP_TMP_DIR", str(ROOT / "granulos_tmp")))
    a = ap.parse_args()
    if not (os.environ.get("EARTHDATA_TOKEN") or "").strip():
        print("EARTHDATA_TOKEN vacio: no se corre (A71)")
        return 2
    import yaml
    from pipeline import mirova_v750_codigo as MV
    from pipeline import profile as PERFIL
    from pipeline.fetch import auth
    from pipeline.process_viirs import _sensor_label_from_filename
    print("perfil:", PERFIL._cfg["_name"], "| flag del perfil:", PERFIL.ENABLE_V375_SATURADAS_AL_TECHO, flush=True)
    vols = {x["name"]: x for x in yaml.safe_load(open(ROOT / "volcanoes.yaml", encoding="utf-8"))["volcanoes"]}
    man = json.load(open(AQUI / "manifiesto_medicion.json", encoding="utf-8"))[a.parte::a.partes]
    auth()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res, faltan = [], 0
    for m in man:
        nombre = m["granule"]
        print("\n==", m["rol"], nombre, [x["volcan"] for x in m["volcanes"]], flush=True)
        item = {"granule": nombre, "rol": m["rol"], "pasadas": []}
        tmp = Path(a.tmp) / f"p{a.parte}"
        try:
            tmp.mkdir(parents=True, exist_ok=True)
            k1, k2 = PRODUCTOS[nombre[:3]]
            v0 = vols[m["volcanes"][0]["volcan"]]
            nrt = "_NRT" in nombre
            rl, nota = bajar(k1, nombre, v0["lat"], v0["lon"], tmp, nrt)
            if rl is None:
                raise RuntimeError(nota)
            geo_nombre = nombre.replace("02IMG", "03IMG")
            rg, nota_g = bajar(k2, geo_nombre, v0["lat"], v0["lon"], tmp, "_NRT" in rl.name)
            if rg is None:
                raise RuntimeError(nota_g)
            item.update({"l1b_usado": rl.name, "geo_usado": rg.name, "nota": nota})
            rad = MV.leer_radiancia_l1b(rl, bandas=MV.FAMILIAS["VIIRS375"]["bandas"])
            lat, lon, ang = MV.leer_geo_l1b(rg)
            sat = rad.get("saturado_mir")
            item["saturadas_granulo"] = None if sat is None else int(np.asarray(sat).sum())
            sensor = _sensor_label_from_filename(rl.name)
            for pv in m["volcanes"]:
                v = vols[pv["volcan"]]
                p = dict(pv)
                p["apagado"] = correr(MV, PERFIL, rad, lat, lon, ang, v, sensor, False)
                p["encendido"] = correr(MV, PERFIL, rad, lat, lon, ang, v, sensor, True)
                item["pasadas"].append(p)
                print("  ", pv["volcan"], pv["dt"], "publicado", pv["vrp_publicado"], "| apagado",
                      (p["apagado"] or {}).get("vrp_mw"), "| encendido", (p["encendido"] or {}).get("vrp_mw"),
                      "| al techo", (p["encendido"] or {}).get("px_saturados_al_techo"),
                      "| sat caja", (p["encendido"] or {}).get("px_saturados_crater"), flush=True)
        except Exception as e:
            item["error"] = f"{type(e).__name__}: {e}"
            traceback.print_exc()
            faltan += 1
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        res.append(item)
        json.dump(res, open(out / f"medicion_{a.parte}.json", "w", encoding="utf-8"), indent=1, default=str,
                  ensure_ascii=False)
    print(f"\ngránulos medidos: {len(res) - faltan} de {len(res)}")
    return 2 if faltan else 0


if __name__ == "__main__":
    sys.exit(main())
