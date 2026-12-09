# -*- coding: utf-8 -*-
"""S216, decisión 6 (A118, pedido del verificador de #1251): ¿la vigilancia de la guardia K cambia porque producción
mide la clase desde (X0, Y0) y la guardia K sigue midiendo desde el vent?

POR QUÉ. La guardia K (data/guardia_k_viirs, data/guardia_k_modis) corre el detector K, que no lee el flag nuevo, y
scripts/vigilancia_guardia_modis.py la compara con producción pasada por pasada con el predicado del tablero. Si
producción pasa una pasada de cumbre a lejana (o al revés) sólo por el origen, la vigilancia podría contar una diferencia
que no es del detector. Los disparadores son tres (vigilancia_guardia_modis.disparadores): (1) alerta protegida de MIROVA
(1 MW o más) que la guardia publica y producción calla; (2) «muy bajo»: alerta de MIROVA de 0,05 a 1 MW que la guardia
publica y producción calla; (3) sobrepublicación: negativo limpio de MIROVA que producción publica y la guardia no.

QUÉ HACE. Para cada record de producción con clase en la vida de la guardia, recalcula la clase y la publicación con
(X0, Y0) (como medir_cambio_x0y0.py), parea el record de la guardia del mismo volcán y sensor a 120 s o menos y cuenta:
  * pareos cuya clase coincide con la guardia desde el vent y deja de coincidir desde (X0, Y0) (y al revés);
  * entre las pasadas cuya publicación de producción cambia, cuáles caen en uno de los tres disparadores.

Uso: python -I medir_guardia.py BASE SALIDA_DIR   (BASE como en medir_cambio_x0y0.py, más data/guardia_k_*)
"""
import collections
import copy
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

VOLS = bp.VOLS
yv = {v["name"]: v for v in yaml.safe_load(open(BASE / "volcanoes.yaml", encoding="utf-8"))["volcanoes"]}
yg = yaml.safe_load(open(BASE / "pipeline" / "grillas_mirova.yaml", encoding="utf-8"))["volcanes"]
INNER = bp.inner_desde_html()
TR = {v: Transformer.from_crs("EPSG:4326", f"EPSG:{yg[v]['epsg']}", always_xy=True) for v in VOLS}


def d_centro(v, lat, lon):
    x, y = TR[v].transform(lon, lat)
    return math.hypot(x - float(yg[v]["x0"]), y - float(yg[v]["y0"])) / 1000.0


def slim(r):
    s = {k: copy.deepcopy(r.get(k)) for k in bp.CAMPOS_JS if k != "anomaly_pixels"}
    if r.get("f5_core_vrp_mw") is None:
        s["anomaly_pixels"] = [{k: p.get(k) for k in ("lat", "lon", "vrp_mw", "bt_k")}
                               for p in (r.get("anomaly_pixels") or [])]
    return s


def dt_de(r):
    return datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)


guardia = collections.defaultdict(list)
inicio = {}
for carpeta in ("guardia_k_viirs", "guardia_k_modis"):
    for v in VOLS:
        for r in json.load(open(BASE / "data" / carpeta / f"{v}.json", encoding="utf-8"))["records"]:
            guardia[(v, r.get("sensor"))].append(r)
            inicio[carpeta] = min(inicio.get(carpeta, "9999"), r["datetime_utc"])
print("inicio de la guardia:", inicio)
DESDE = min(inicio.values())[:10]

filas, casos = [], []
ultima = ""
for v in VOLS:
    for r in json.load(open(BASE / "data" / "mirova_equivalent" / f"{v}.json", encoding="utf-8"))["records"]:
        ultima = max(ultima, r["datetime_utc"])
        pc = r.get("primary_cluster") or {}
        if r["datetime_utc"][:10] < DESDE or r.get("distance_class") not in ("summit", "far") \
                or pc.get("centroid_lat") is None:
            continue
        t = dt_de(r)
        g = [x for x in guardia.get((v, r.get("sensor")), []) if abs((dt_de(x) - t).total_seconds()) <= 120]
        inn = INNER[v]
        dc_n = d_centro(v, pc["centroid_lat"], pc["centroid_lon"])
        nuevo = copy.deepcopy(slim(r))
        nuevo["distance_class"] = "summit" if dc_n <= inn else "far"
        nuevo["primary_cluster"]["centroid_dist_km"] = round(dc_n, 3)
        f = {"vol": v, "b": bp.bucket(r.get("sensor")), "sensor": r.get("sensor"), "fecha": r["datetime_utc"],
             "noche": r["datetime_utc"][:10], "dt": t, "dc": r["distance_class"], "dc_nuevo": nuevo["distance_class"],
             "n_g": len(g), "g_dc": [x.get("distance_class") for x in g]}
        filas.append(f)
        casos += [[slim(r), inn], [nuevo, inn]] + [[slim(x), inn] for x in g]
pred = bp.correr_node(casos)
i = 0
for f in filas:
    f["pub"], f["pub_nuevo"] = pred[i][4], pred[i + 1][4]
    f["g_pub"] = [pred[i + 2 + k][4] for k in range(f["n_g"])]
    f["disp_nuevo"], f["disp"] = pred[i + 1][3], pred[i][3]
    i += 2 + f["n_g"]

coords = bp._coords_por_volcan()
ref = bp.cargar_referencia_unificada(bp.SNAP_CONS, bp.SNAP_OCR)
por_vb, ns, nv, _ = bp.indexar_referencia(ref, coords, (DESDE, ultima[:10]), regla_minimas="SN")
bp.etiquetar(filas, por_vb, ns, nv)

FIN = ultima[:10]
INI30 = (datetime.strptime(FIN, "%Y-%m-%d") - timedelta(days=29)).strftime("%Y-%m-%d")
for nombre, (a, b) in {"30d": (INI30, FIN), "vida_guardia": (DESDE, FIN)}.items():
    sel = [f for f in filas if a <= f["noche"] <= b]
    par = [f for f in sel if f["n_g"]]
    pierde = [f for f in par if f["dc"] in f["g_dc"] and f["dc_nuevo"] not in f["g_dc"]]
    gana = [f for f in par if f["dc"] not in f["g_dc"] and f["dc_nuevo"] in f["g_dc"]]
    cam = [f for f in sel if f["pub"] != f["pub_nuevo"]]
    print(f"\n==== {nombre}: {a} a {b} | records de produccion con clase {len(sel)}, con record de la guardia {len(par)}")
    print(f"clase igual a la guardia desde el vent y distinta desde (X0, Y0): {len(pierde)} | al reves: {len(gana)}")
    for f in pierde + gana:
        print(f"   {f['fecha']} {f['vol']} {f['sensor']} prod {f['dc']}->{f['dc_nuevo']} guardia {f['g_dc']} "
              f"pub guardia {f['g_pub']} MIROVA {f.get('lab')}")
    disp = collections.Counter()
    for f in cam:
        g_pub = any(f["g_pub"]) if f["n_g"] else None
        if f.get("lab") == "pos" and f["pub"] and not f["pub_nuevo"] and g_pub:
            disp["alerta_mirova_callada_protegida_o_muy_bajo"] += 1
        elif f.get("lab") == "neg_limpio" and f["pub_nuevo"] and not f["pub"] and g_pub is False:
            disp["sobrepublicacion"] += 1
        else:
            disp["ninguno"] += 1
        print(f"   cambia publicacion: {f['fecha']} {f['vol']} {f['sensor']} pub {f['pub']}->{f['pub_nuevo']} "
              f"guardia {f['g_pub'] if f['n_g'] else 'sin record'} MIROVA {f.get('lab')}")
    print(f"pasadas cuya publicacion cambia: {len(cam)} | caen en un disparador de la vigilancia: {dict(disp)}")
