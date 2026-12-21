# -*- coding: utf-8 -*-
r"""S230 fn69: causa de las 69 D1 según C:\vrp-trabajo\temporales\s230\fn69\PREREGISTRO_sellado.md.

Sólo lectura. Uso:
  python -I clasificar.py <carpeta_main> <unidades.csv> <salida_dir>
"""
import sys, io, os, json, csv, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
MAIN, UNI, OUT = sys.argv[1:4]
sys.path[:0] = [MAIN]
import yaml
import numpy as np
from pipeline import mirova_v750_codigo as MV

FAM = {"MODIS": "MODIS", "VIIRS375": "VIIRS375", "VIIRS750": "VIIRS750"}
vols = {v["name"]: v for v in yaml.safe_load(open(os.path.join(MAIN, "volcanoes.yaml"), encoding="utf-8"))["volcanoes"]}

crudo = {}
def record(vol, sensor, dt):
    if vol not in crudo:
        d = json.load(open(os.path.join(MAIN, "data", "mirova_equivalent", vol + ".json"), encoding="utf-8"))
        crudo[vol] = {(r.get("sensor"), r.get("datetime_utc")): r for r in d["records"]}
    return crudo[vol][(sensor, dt)]

filas = [u for u in csv.DictReader(open(UNI, encoding="utf-8")) if u["cat"] in ("D1a", "D1b")]
out = []
for u in filas:
    vol, b, sensor, dt = u["vol"], u["b"], u["sensor"], u["dt"]
    r = record(vol, sensor, dt)
    dg = r.get("diag_codigo_mirova") or {}
    s1 = dg.get("s1") or {}
    cd = s1.get("celda_decisiva")
    cfg = MV.FAMILIAS[FAM[b]]
    g = MV.grilla_del_volcan(vol, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
    paso = g["paso"] / 1000.0
    v = vols[vol]
    vlat = v.get("vent_lat", v["lat"]); vlon = v.get("vent_lon", v["lon"])
    pc = MV.posicion_de(g, vlat, vlon)
    cc = (int(round(pc[0])), int(round(pc[1])))
    p0 = MV.posicion_centro_grilla(g)
    ds = [math.hypot(f - p0[0], k - p0[1]) * paso for f in range(cc[0] - 3, cc[0] + 4)
          for k in range(cc[1] - 3, cc[1] + 4)]
    dmin, dmax = min(ds), max(ds)
    d_mir = float(u["mir_dist"]) if u["mir_dist"] else None
    mir = float(u["mir_mw"])
    d_cd = None if cd is None else math.hypot(cd["fila"] - p0[0], cd["col"] - p0[1]) * paso
    # margen contra los umbrales sensibles del mismo pase (subrótulo K5z)
    m_sens = None
    if cd is not None:
        ps = s1.get("pasada%d" % cd["pase"]) or {}
        if ps.get("u_nti2") and ps.get("u_eti2"):
            m_sens = min(cd["c_nti"] / ps["u_nti2"], cd["c_eti"] / ps["u_eti2"])
    # píxeles nuestros (D1a): distancia desde (X0, Y0)
    pix = r.get("anomaly_pixels") or []
    dpx = []
    for p in pix:
        pp = MV.posicion_de(g, p["lat"], p["lon"])
        dpx.append(round(math.hypot(pp[0] - p0[0], pp[1] - p0[1]) * paso, 2))
    crater_cont = {k: dg.get(k) for k in ("px_saturados_crater", "px_mir_invalido_crater", "px_mir_hueco_crater",
                                          "px_tir_hueco_crater", "px_bowtie_crater")}
    no_medido = (dg.get("motivo_vacio") is not None or ("pasada1" in s1 and cd is None) or "pasada1" not in s1
                 or any((x or 0) > 0 for x in crater_cont.values()) or bool(dg.get("crater_sin_posicion")))
    if b == "VIIRS375" and mir <= 0.05:
        cat = "K1"
    elif pix and d_mir is not None and any(abs(x - d_mir) <= paso for x in dpx):
        cat = "K2"
    elif no_medido:
        cat = "K3"
    elif d_mir is None or not (dmin - paso <= d_mir <= dmax + paso):
        cat = "K4"
    elif cd["margen"] >= 0.75:
        cat = "K5z" if (cd["zona"] == 1 and m_sens is not None and m_sens >= 1) else "K5"
    elif cd["margen"] >= 0.40:
        cat = "K6"
    else:
        cat = "K7"
    dsec = [abs(int(x.split("|")[-1])) for x in u["filas_min"].split(";") if x]
    out.append({
        "cat": cat, "d1": u["cat"], "vol": vol, "sensor": sensor, "dt": dt, "dia": u["dia"], "mir_mw": mir,
        "mir_dist": d_mir, "npix": len(pix), "dpx_desde_centro": ";".join(map(str, sorted(dpx))),
        "dc": u["dc"], "margen": None if cd is None else round(cd["margen"], 3),
        "zona": None if cd is None else cd["zona"], "m_sens": None if m_sens is None else round(m_sens, 3),
        "d_celda": None if d_cd is None else round(d_cd, 2), "rango7x7": "%.2f-%.2f" % (dmin, dmax),
        "celdas_sin_dato": dg.get("celdas_sin_dato"), "motivo_vacio": dg.get("motivo_vacio"),
        "crater_cont": ";".join("%s=%s" % (k, x) for k, x in crater_cont.items() if x),
        "z": r.get("sensor_zenith_deg"), "version": r.get("product_version"), "roi": dg.get("roi"),
        "perfil": (r.get("regimen") or {}).get("perfil"), "proc": r.get("processed_utc"),
        "dsec_fila_max": max(dsec) if dsec else None, "ocr": u["ocr"], "granulo": r.get("granule")})

out.sort(key=lambda x: -x["mir_mw"])
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "d1_clasificadas.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0]))
    w.writeheader(); w.writerows(out)
import collections
print("n", len(out))
print("por categoria", dict(sorted(collections.Counter(x["cat"] for x in out).items())))
print("por categoria y sensor", dict(sorted(collections.Counter((x["cat"], x["sensor"].split("_")[0] + ("_750" if x["sensor"].endswith("750") else "")) for x in out).items())))
print(">=1 MW", [(x["vol"], x["sensor"], x["dt"], x["mir_mw"], x["cat"]) for x in out if x["mir_mw"] >= 1])
print("fila de MIROVA a mas de 120 s:", sum(1 for x in out if (x["dsec_fila_max"] or 0) > 120))
print("grilla incompleta:", sum(1 for x in out if (x["celdas_sin_dato"] or 0) > 0),
      "| cenit > 50:", sum(1 for x in out if (x["z"] or 0) > 50),
      "| version:", dict(collections.Counter(x["version"] for x in out)))
for x in out:
    print(x["cat"], x["vol"], x["sensor"], x["dt"], x["mir_mw"], "dmir", x["mir_dist"], "margen", x["margen"],
          "zona", x["zona"], "msens", x["m_sens"], "dcelda", x["d_celda"], "7x7", x["rango7x7"], "px", x["dpx_desde_centro"],
          "sin_dato", x["celdas_sin_dato"], "z", x["z"], x["version"], x["crater_cont"], x["motivo_vacio"])
