# -*- coding: utf-8 -*-
"""S216, decisión 6 del acta S213 (D-603): cuántas pasadas publicadas cambian si la vía clasifica cumbre o lejana
desde (X0, Y0) en vez de desde el vent (A116), sobre los datos publicados de los 11 Tier A.

POR QUÉ este script y no un reproceso: el cambio sólo toca el origen de la distancia del centroide del cúmulo (la
detección, el VRP y la posición radiante no cambian), así que la clase nueva se recalcula desde los campos del record:
primary_cluster.centroid_lat/lon proyectados a la UTM de la grilla de MIROVA y medidos contra (X0, Y0) de
pipeline/grillas_mirova.yaml, que es lo que hace procesar_grilla con pos_clase (posición fraccionaria en la grilla por el
paso = distancia plana UTM). «Publica» es el predicado del tablero ejecutado con node sobre frontend/index.html de la
base (banco_paridad.correr_node, A97), con distance_class y centroid_dist_km reescritos como los escribiría la vía.
Es la misma medición de experiments/_s214_acta6/medir_origen_centro.py (brazo «grilla»), sobre datos de hoy y con la
ventana de los últimos 30 días; la ventana de la historia reproduce aquel número como control.

Controles (A110): P1 nulo, recalcular desde el vent da 0 cambios; P2, un origen corrido (vent más el radio al este)
mueve muchas; identidad del predicado del banco.

Uso: python -I medir_cambio_x0y0.py BASE SALIDA_DIR
  BASE: árbol extraído de origin/main (git -c core.autocrlf=false archive), con los 11 JSON de data/mirova_equivalent.
"""
import collections
import copy
import csv
import io
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "scripts"))

import yaml  # noqa: E402
from pyproj import Transformer  # noqa: E402

import banco_paridad as bp  # noqa: E402

DATA = BASE / "data" / "mirova_equivalent"
VOLS = bp.VOLS
yv = {v["name"]: v for v in yaml.safe_load(open(BASE / "volcanoes.yaml", encoding="utf-8"))["volcanoes"]}
yg = yaml.safe_load(open(BASE / "pipeline" / "grillas_mirova.yaml", encoding="utf-8"))["volcanes"]
INNER = bp.inner_desde_html()
_TR = {}


def utm(epsg, lat, lon):
    if epsg not in _TR:
        _TR[epsg] = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return _TR[epsg].transform(lon, lat)


GEO = {}
for v in VOLS:
    g = yg[v]
    vx, vy = utm(g["epsg"], yv[v]["vent_lat"], yv[v]["vent_lon"])
    GEO[v] = {"epsg": g["epsg"], "x0": float(g["x0"]), "y0": float(g["y0"]), "vx": vx, "vy": vy}


def dist_km(v, lat, lon, origen):
    g = GEO[v]
    x, y = utm(g["epsg"], lat, lon)
    ox, oy = {"vent": (g["vx"], g["vy"]), "centro": (g["x0"], g["y0"]),
              "desplazado": (g["vx"] + 1000.0 * INNER[v], g["vy"])}[origen]
    return math.hypot(x - ox, y - oy) / 1000.0


def clase(d, inner):
    return "summit" if d <= inner else "far"


def slim(r):
    s = {k: copy.deepcopy(r.get(k)) for k in bp.CAMPOS_JS if k != "anomaly_pixels"}
    if r.get("f5_core_vrp_mw") is None:
        s["anomaly_pixels"] = [{k: p.get(k) for k in ("lat", "lon", "vrp_mw", "bt_k")}
                               for p in (r.get("anomaly_pixels") or [])]
    return s


def con_origen(s, d, inner):
    t = copy.deepcopy(s)
    t["distance_class"] = clase(d, inner)
    t["primary_cluster"]["centroid_dist_km"] = round(d, 3)
    return t


print("BASE", BASE, "| sha", (BASE.parent / "base_sha.txt").read_text().strip() if (BASE.parent / "base_sha.txt").exists() else "?")
ident = bp.control_identidad_predicado()
print("identidad del predicado del banco", ident, "OK" if ident == ([0, 1, 1, 1, 0], [1, 0]) else "FALLA")
print("separacion vent a (X0, Y0) (km):",
      {v: round(math.hypot(GEO[v]["vx"] - GEO[v]["x0"], GEO[v]["vy"] - GEO[v]["y0"]) / 1000.0, 3) for v in VOLS})

filas, casos = [], []
ultima = ""
max_dif_nulo = 0.0
for v in VOLS:
    d = json.load(open(DATA / f"{v}.json", encoding="utf-8"))
    for r in d["records"]:
        ultima = max(ultima, r.get("datetime_utc") or "")
        dc = r.get("distance_class")
        pc = r.get("primary_cluster") or {}
        if dc not in ("summit", "far") or pc.get("centroid_lat") is None:
            continue
        la, lo = pc["centroid_lat"], pc["centroid_lon"]
        dv, dcn, dds = (dist_km(v, la, lo, o) for o in ("vent", "centro", "desplazado"))
        if pc.get("centroid_dist_km") is not None and r.get("via_codigo_mirova"):
            max_dif_nulo = max(max_dif_nulo, abs(dv - pc["centroid_dist_km"]))
        inn = INNER[v]
        s = slim(r)
        filas.append({"vol": v, "b": bp.bucket(r.get("sensor")), "sensor": r.get("sensor"), "fecha": r["datetime_utc"],
                      "noche": r["datetime_utc"][:10],
                      "dt": datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc), "via": bool(r.get("via_codigo_mirova")), "dc": dc,
                      "d_vent": round(dv, 3), "d_centro": round(dcn, 3), "inner": inn, "c_nulo": clase(dv, inn),
                      "c_centro": clase(dcn, inn), "c_despl": clase(dds, inn), "pc_vrp": pc.get("vrp_mw"),
                      "granule": r.get("granule")})
        casos += [[s, inn], [con_origen(s, dv, inn), inn], [con_origen(s, dcn, inn), inn], [con_origen(s, dds, inn), inn]]
print("records con clase y centroide:", len(filas), "| ultimo record:", ultima,
      "| max |d_vent recalculado - centroid_dist_km guardado| (records de la via) =", round(max_dif_nulo, 4), "km")
pred = bp.correr_node(casos)
for i, f in enumerate(filas):
    p0, pn, pc_, pd = pred[4 * i: 4 * i + 4]
    f.update({"pub": p0[4], "disp": p0[3], "pub_nulo": pn[4], "pub_centro": pc_[4], "disp_centro": pc_[3],
              "pub_despl": pd[4]})

# referencia de MIROVA (D-9 modo SN), sólo para etiquetar las que cambian
FIN = ultima[:10]
INI30 = (datetime.strptime(FIN, "%Y-%m-%d") - timedelta(days=29)).strftime("%Y-%m-%d")
coords = bp._coords_por_volcan()
ref = bp.cargar_referencia_unificada(bp.SNAP_CONS, bp.SNAP_OCR)
_orig = bp.es_pasada_diurna_descartada
bp.es_pasada_diurna_descartada = lambda *a, **k: False
por_vb, ns, nv, n_ref = bp.indexar_referencia(ref, coords, ("2025-02-15", FIN), regla_minimas=bp.MODO_MINIMAS)
bp.es_pasada_diurna_descartada = _orig
bp.etiquetar(filas, por_vb, ns, nv)

VENTANAS = {"30d": (INI30, FIN), "s214_historia": ("2025-02-15", "2026-12-06"), "historia_hoy": ("2025-02-15", FIN)}
cols = ["vol", "b", "sensor", "fecha", "via", "dc", "d_vent", "d_centro", "inner", "c_centro", "pub", "pub_centro",
        "disp", "disp_centro", "pc_vrp", "lab", "dist_ref_tabla", "granule"]
for nombre, (a, b) in VENTANAS.items():
    sel = [f for f in filas if a <= f["noche"] <= b]
    nulo_c = sum(f["c_nulo"] != f["dc"] for f in sel)
    nulo_p = sum(f["pub_nulo"] != f["pub"] for f in sel)
    despl = sum(f["pub_despl"] != f["pub"] for f in sel)
    cam_c = [f for f in sel if f["c_centro"] != f["dc"]]
    cam_p = [f for f in sel if f["pub_centro"] != f["pub"]]
    ganan = [f for f in cam_p if f["pub_centro"] and not f["pub"]]
    pierden = [f for f in cam_p if f["pub"] and not f["pub_centro"]]
    print(f"\n==== VENTANA {nombre}: {a} a {b} | pasadas con clase {len(sel)} (de la via {sum(f['via'] for f in sel)})")
    print(f"P1 nulo (desde el vent recalculado): cambian clase {nulo_c}, publicacion {nulo_p} (esperado 0 y 0)")
    print(f"P2 origen corrido (vent + inner al este): cambian publicacion {despl} (esperado >> 0)")
    print(f"cambian de clase: {len(cam_c)} | por volcan y sentido:",
          dict(collections.Counter(f"{f['vol']} {f['dc']}->{f['c_centro']}" for f in cam_c)))
    print(f"cambian lo publicado: {len(cam_p)} | se ganan (aparecen) {len(ganan)}, se pierden (desaparecen) {len(pierden)}")
    print("   ganan MW:", sorted(f["disp_centro"] for f in ganan), "| pierden MW:", sorted(f["disp"] for f in pierden))
    print("   cambian de clase sin cambiar publicacion:", sum(f["pub_centro"] == f["pub"] for f in cam_c),
          "| publicacion sin clase:", sum(f["c_centro"] == f["dc"] for f in cam_p))
    for f in sorted(cam_c + [x for x in cam_p if x not in cam_c], key=lambda f: f["fecha"]):
        print(f"   {f['fecha']} {f['vol']:20s} {f['sensor']:17s} vent {f['d_vent']:6.2f} km {f['dc']:6s} pub {f['pub']} "
              f"({f['disp']:.3f}) | X0Y0 {f['d_centro']:6.2f} km {f['c_centro']:6s} pub {f['pub_centro']} "
              f"({f['disp_centro']:.3f}) | inner {f['inner']} | MIROVA {f.get('lab')} tabla {f.get('dist_ref_tabla')}")
    with open(OUT / f"cambian_{nombre}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for f in sorted(cam_c + [x for x in cam_p if x not in cam_c], key=lambda f: f["fecha"]):
            w.writerow([f.get(c) for c in cols])
