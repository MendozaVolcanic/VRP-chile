# -*- coding: utf-8 -*-
"""S214, acta S213 decision 6: ¿desde donde se mide el lado del crater (summit/far)?

POR QUE. MIROVA decide si una anomalia es «del volcan» (ALERTA) o «fuera del limite» (FALSO_POSITIVO) con la
distancia medida desde el centro de SU grilla UTM fija (X0, Y0 de pipeline/grillas_mirova.yaml). Nuestra via «codigo
MIROVA» mide la misma distancia desde el vent (get_detection_anchor, decision S98; pipeline/mirova_v750_codigo.py,
procesar_grilla: dcen desde pos_crater). En 8 de los 11 volcanes los dos puntos casi coinciden; en Cordon Caulle,
Tupungatito y Planchon-Peteroa estan a kilometros. El verificador VD de S213 (hallazgo D-603) conto 14 pasadas que
cambian de lado. Este script mide, SIN tocar pipeline/, que cambiaria en lo que el tablero publica si el origen fuera
el centro de la grilla, sobre toda la historia publicada de los 11 Tier A.

QUE HACE. Para cada record con distance_class (summit/far) toma el centroide del cumulo (primary_cluster.centroid_*,
que es el final_hotspot de la via) y mide en UTM de la grilla de MIROVA (misma proyeccion y misma distancia plana
que procesar_grilla):
  * d_vent   : desde el vent de volcanoes.yaml (lo que hace produccion; brazo NULO, debe reproducir lo guardado);
  * d_centro : desde (X0, Y0) de grillas_mirova.yaml (brazo CENTRO);
  * d_mc     : haversine desde mirova_center_* de volcanoes.yaml (el origen del verificador VD, sensibilidad).
Con cada distancia rearma distance_class y primary_cluster.centroid_dist_km del record (los dos campos que salen de
dcen) y EJECUTA el predicado del tablero con node sobre frontend/index.html (banco_paridad.correr_node, A97).
Etiqueta cada pasada contra la tabla y el OCR de MIROVA con las funciones del banco (D-9 modo SN).

LAS DOS PREGUNTAS DEL INSTRUMENTO (A110).
  P1 (si lo medido estuviera roto, ¿se veria?): brazo nulo (origen = vent recalculado) da 0 cambios de clase y 0 de
     publicacion; si mi distancia no fuera la de produccion, el nulo daria != 0 y la diferencia con centroid_dist_km
     guardado se veria en la salida.
  P2 (si el instrumento estuviera muerto, ¿se veria distinto?): dos controles positivos: (i) un origen desplazado
     a proposito (vent + inner_radius_km hacia el este) tiene que mover cientos de pasadas; (ii) dos records
     sinteticos (uno a 4,9 km del vent y 5,1 del centro, otro al reves, inner 5) tienen que cambiar de clase y de
     publicacion en el sentido esperado. Y la identidad del predicado del banco ([0,1,1,1,0],[1,0]).

Uso: python medir_origen_centro.py BASE SALIDA_DIR [DATA_VERIFICADOR]
  BASE: arbol extraido de origin/main (git -c core.autocrlf=false archive). DATA_VERIFICADOR (opcional): la carpeta
  data/mirova_equivalent de la base del verificador (e956bd923) para reproducir sus 14.
"""
import collections
import copy
import csv
import io
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = Path(sys.argv[1])
OUT = Path(sys.argv[2])
DATA_VD = Path(sys.argv[3]) if len(sys.argv) > 3 else None
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "scripts"))

import yaml  # noqa: E402
from pyproj import Transformer  # noqa: E402

import banco_paridad as bp  # noqa: E402
from pipeline.store import _solar_elevation  # noqa: E402

DATA = BASE / "data" / "mirova_equivalent"
VOLS = bp.VOLS
INI, FIN = "2025-02-15", "2026-12-06"
REF_DESDE = "2026-03-01"   # A119: antes la tabla no tenia FALSO_POSITIVO (2026-01-16) y Tupungatito tenia 5 km (02-23)
VENTANAS = {"historia": (INI, FIN), "mar_dic_vd": ("2026-03-01", "2026-12-05"), "30d": ("2026-11-06", "2026-12-05")}

# ------------------------------------------------------------------ geometria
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
    GEO[v] = {"epsg": g["epsg"], "x0": float(g["x0"]), "y0": float(g["y0"]), "vx": vx, "vy": vy,
              "mc": (yv[v].get("mirova_center_lat"), yv[v].get("mirova_center_lon")),
              "sep_vent_centro_km": math.hypot(vx - g["x0"], vy - g["y0"]) / 1000.0}


def dist_km(v, lat, lon, origen):
    g = GEO[v]
    x, y = utm(g["epsg"], lat, lon)
    if origen == "vent":
        return math.hypot(x - g["vx"], y - g["vy"]) / 1000.0
    if origen == "centro":
        return math.hypot(x - g["x0"], y - g["y0"]) / 1000.0
    if origen == "desplazado":   # control positivo: vent corrido inner_radius_km al este
        return math.hypot(x - (g["vx"] + 1000.0 * INNER[v]), y - g["vy"]) / 1000.0
    raise ValueError(origen)


def clase(d, inner):
    """La regla de procesar_grilla: summit si dcen <= inner_km."""
    return "summit" if d <= inner else "far"


def slim(r):
    """El mismo recorte que banco_paridad.cargar_nuestros manda a node."""
    s = {k: copy.deepcopy(r.get(k)) for k in bp.CAMPOS_JS if k != "anomaly_pixels"}
    if r.get("f5_core_vrp_mw") is None:
        s["anomaly_pixels"] = [{k: p.get(k) for k in ("lat", "lon", "vrp_mw", "bt_k")}
                               for p in (r.get("anomaly_pixels") or [])]
    return s


def con_origen(s, d, inner):
    """Record como lo escribiria procesar_grilla con otro origen: distance_class y centroid_dist_km salen de dcen."""
    t = copy.deepcopy(s)
    t["distance_class"] = clase(d, inner)
    t["primary_cluster"]["centroid_dist_km"] = round(d, 3)
    return t


# ------------------------------------------------------------------ controles del predicado
print("BASE", BASE)
ident = bp.control_identidad_predicado()
print("identidad del predicado del banco", ident, "OK" if ident == ([0, 1, 1, 1, 0], [1, 0]) else "FALLA")
print("separacion vent a centro de la grilla (km):",
      {v: round(GEO[v]["sep_vent_centro_km"], 3) for v in VOLS})
print("inner_radius_km (index.html):", INNER)

# P2 (ii): sinteticos. Lascar (inner 5). Un punto sobre la recta vent-centro a 4,9 km del vent y 5,1 km del centro
# no existe en general; se fabrica el punto y se informa su distancia real a cada origen.
def sintetico(v, d_vent_obj, hacia_centro):
    """Punto a d_vent_obj km del vent, sobre la recta vent-centro, del lado opuesto al centro (hacia_centro=False:
    queda mas lejos del centro que del vent) o del lado del centro (True: queda mas cerca del centro)."""
    g = GEO[v]
    ux, uy = g["x0"] - g["vx"], g["y0"] - g["vy"]
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    sgn = 1 if hacia_centro else -1
    x, y = g["vx"] + sgn * ux * 1000 * d_vent_obj, g["vy"] + sgn * uy * 1000 * d_vent_obj
    lon, lat = Transformer.from_crs(f"EPSG:{g['epsg']}", "EPSG:4326", always_xy=True).transform(x, y)
    return lat, lon


sint = []
for v, dobj, hc in (("Tupungatito", 6.9, False), ("Tupungatito", 7.1, True)):
    lat, lon = sintetico(v, dobj, hc)
    dv, dcn = dist_km(v, lat, lon, "vent"), dist_km(v, lat, lon, "centro")
    rec = {"distance_class": clase(dv, INNER[v]), "vrp_mw": 1.0, "t_max_k": 320.0, "sensor": "VIIRS_NOAA20",
           "via_codigo_mirova": True, "triggered_test1": False, "vrp_vent_mw": 0.0, "anomaly_pixels": [],
           "primary_cluster": {"vrp_mw": 1.0, "n_pixels": 2, "centroid_lat": lat, "centroid_lon": lon,
                               "centroid_dist_km": round(dv, 3)}}
    sint.append((v, dv, dcn, rec))
pred_s = bp.correr_node([[r, INNER[v]] for v, _, _, r in sint] +
                        [[con_origen(r, dcn, INNER[v]), INNER[v]] for v, _, dcn, r in sint])
k = len(sint)
for i, (v, dv, dcn, r) in enumerate(sint):
    print(f"sintetico {v}: d_vent {dv:.3f} km clase {clase(dv, INNER[v])} pub {pred_s[i][4]} | d_centro {dcn:.3f} km "
          f"clase {clase(dcn, INNER[v])} pub {pred_s[k + i][4]}")
ok_sint = (pred_s[0][4], pred_s[k][4], pred_s[1][4], pred_s[k + 1][4])
print("control sintetico (esperado: 1,0 y 0,1):", ok_sint, "OK" if ok_sint == (1, 0, 0, 1) else "FALLA")

# ------------------------------------------------------------------ records
filas, casos = [], []
max_dif_nulo = 0.0
for v in VOLS:
    d = json.load(open(DATA / f"{v}.json", encoding="utf-8"))
    lat_v, lon_v = yv[v]["lat"], yv[v]["lon"]
    for r in d["records"]:
        dc = r.get("distance_class")
        pc = r.get("primary_cluster") or {}
        if dc not in ("summit", "far") or pc.get("centroid_lat") is None:
            continue
        dt = datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        la, lo = pc["centroid_lat"], pc["centroid_lon"]
        dv, dcn, dds = (dist_km(v, la, lo, o) for o in ("vent", "centro", "desplazado"))
        dmc = bp._hav_km(la, lo, *GEO[v]["mc"]) if GEO[v]["mc"][0] is not None else None
        if pc.get("centroid_dist_km") is not None:
            max_dif_nulo = max(max_dif_nulo, abs(dv - pc["centroid_dist_km"]))
        # distancia de MIROVA (Distancia_km) = la del pixel alertado mas lejano (hallazgo 608 del verificador VD):
        # se mide desde cada centro para ver cual de los dos reproduce la tabla (cual centro usa MIROVA).
        pxs = [p for p in (r.get("anomaly_pixels") or []) if p.get("lat") is not None]
        dmax_c = max((dist_km(v, p["lat"], p["lon"], "centro") for p in pxs), default=None)
        dmax_m = (max((bp._hav_km(p["lat"], p["lon"], *GEO[v]["mc"]) for p in pxs), default=None)
                  if GEO[v]["mc"][0] is not None else None)
        b = bp.bucket(r.get("sensor"))
        elev = _solar_elevation(lat_v, lon_v, dt)
        s = slim(r)
        inn = INNER[v]
        filas.append({"vol": v, "b": b, "sensor": r.get("sensor"), "dt": dt, "noche": dt.strftime("%Y-%m-%d"),
                      "fecha": r["datetime_utc"], "elev_sol": round(elev, 1), "dia": elev > 0,
                      "dc": dc, "cdk_guardado": pc.get("centroid_dist_km"), "d_vent": round(dv, 3),
                      "d_centro": round(dcn, 3), "d_mc": None if dmc is None else round(dmc, 3), "inner": inn,
                      "c_nulo": clase(dv, inn), "c_centro": clase(dcn, inn),
                      "c_mc": None if dmc is None else clase(dmc, inn), "c_despl": clase(dds, inn),
                      "dmax_centro": None if dmax_c is None else round(dmax_c, 3),
                      "dmax_mc": None if dmax_m is None else round(dmax_m, 3),
                      "pc_vrp": pc.get("vrp_mw"), "n_px": r.get("n_anomalous_pixels"),
                      "granule": r.get("granule")})
        assert dmc is not None, f"{v} sin mirova_center_*"
        casos += [[s, inn], [con_origen(s, dv, inn), inn], [con_origen(s, dcn, inn), inn],
                  [con_origen(s, dds, inn), inn], [con_origen(s, dmc, inn), inn]]
print("records con distance_class y centroide:", len(filas),
      "| max |d_vent recalculado - centroid_dist_km guardado| =", round(max_dif_nulo, 4), "km")
pred = bp.correr_node(casos)
for i, f in enumerate(filas):
    p0, pn, pc_, pd, pm = pred[5 * i: 5 * i + 5]
    f.update({"pub": p0[4], "disp": p0[3], "pub_nulo": pn[4], "disp_nulo": pn[3], "pub_centro": pc_[4],
              "disp_centro": pc_[3], "pub_despl": pd[4], "pub_mc": pm[4], "disp_mc": pm[3]})

# ------------------------------------------------------------------ referencia MIROVA (D-9 modo SN)
# La pasada diurna tambien se etiqueta (el tablero la muestra): se apaga el filtro diurno del indexador solo aqui.
coords = bp._coords_por_volcan()
ref = bp.cargar_referencia_unificada(bp.SNAP_CONS, bp.SNAP_OCR)
_orig = bp.es_pasada_diurna_descartada
bp.es_pasada_diurna_descartada = lambda *a, **k: False
por_vb, ns, nv, n_ref = bp.indexar_referencia(ref, coords, (INI, FIN), regla_minimas=bp.MODO_MINIMAS)
bp.es_pasada_diurna_descartada = _orig
print("filas de referencia en la ventana:", n_ref, "| MODO_MINIMAS", bp.MODO_MINIMAS)
bp.etiquetar(filas, por_vb, ns, nv)
for f in filas:
    dt_ = f.get("dist_ref_tabla")
    f["c_mirova_lab"] = {"pos": "summit", "far_ref": "far"}.get(f["lab"])
    f["c_mirova_tabla"] = None if dt_ is None else clase(dt_, f["inner"])

# ------------------------------------------------------------------ salida por pasada
cols = ["vol", "b", "sensor", "fecha", "elev_sol", "dia", "dc", "cdk_guardado", "d_vent", "d_centro", "d_mc", "inner",
        "c_nulo", "c_centro", "c_mc", "c_despl", "dmax_centro", "dmax_mc", "pub", "disp", "pub_nulo", "pub_centro", "disp_centro", "pub_despl", "pub_mc", "disp_mc",
        "pc_vrp", "n_px", "lab", "dist_ref_tabla", "dist_ref", "c_mirova_lab", "c_mirova_tabla", "granule"]
with open(OUT / "pasadas_con_clase.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(cols)
    for f in sorted(filas, key=lambda f: (f["vol"], f["fecha"], f["sensor"])):
        w.writerow([f.get(c) for c in cols])
# Las que cambian con cualquiera de los dos centros (grilla o mirova_center_*): la tabla chica que va al repo.
with open(OUT / "pasadas_que_cambian.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(cols)
    for f in sorted(filas, key=lambda f: (f["fecha"], f["vol"], f["sensor"])):
        if f["c_centro"] != f["dc"] or f["pub_centro"] != f["pub"] or f["c_mc"] != f["dc"] or f["pub_mc"] != f["pub"]:
            w.writerow([f.get(c) for c in cols])


# ------------------------------------------------------------------ resumen
def en(f, ventana):
    return ventana[0] <= f["noche"] <= ventana[1]


# Dos brazos de centro (S214, verificador de #1213): no esta resuelto cual de los dos usa MIROVA.
#   grilla: (X0, Y0) de pipeline/grillas_mirova.yaml (esquina de los GeoTIFF de 375 m), distancia plana UTM;
#   mc    : mirova_center_* de volcanoes.yaml (del KMZ), haversine (el origen de d_mc del banco y del verificador VD).
BRAZOS = {"grilla": ("c_centro", "pub_centro", "disp_centro", "d_centro"), "mc": ("c_mc", "pub_mc", "disp_mc", "d_mc")}
DOS_COL = collections.defaultdict(dict)


def acierto(f, pub, solo_tabla):
    """Acierta quien publica una alerta de MIROVA y calla un negativo limpio o un calor lejano. solo_tabla: una `pos`
    o `far_ref` cuenta solo si la TABLA trae su distancia (las alertas solo OCR no son vara de posicion: A119, y el
    trato tiene que ser el mismo para todas, gane quien gane). El negativo limpio es una fila RUTINA de la tabla."""
    if f["lab"] in ("pos", "far_ref") and solo_tabla and f["dist_ref_tabla"] is None:
        return None
    if f["lab"] == "pos":
        return pub == 1
    if f["lab"] in ("neg_limpio", "far_ref"):
        return pub == 0
    return None


def resumen(nombre, ventana):
    sel = [f for f in filas if en(f, ventana)]
    print(f"\n==================== VENTANA {nombre}: {ventana[0]} a {ventana[1]} | pasadas con clase: {len(sel)}")
    print("P1 nulo (origen = vent recalculado): cambios de clase",
          sum(f["c_nulo"] != f["dc"] for f in sel), "| cambios de publicacion",
          sum(f["pub_nulo"] != f["pub"] for f in sel), "(esperado 0 y 0)")
    print("P2 origen desplazado (vent + inner al este): cambios de clase", sum(f["c_despl"] != f["dc"] for f in sel),
          "| cambios de publicacion", sum(f["pub_despl"] != f["pub"] for f in sel), "(esperado >> 0)")
    selr = [f for f in sel if f["noche"] >= REF_DESDE]
    neg = [f for f in selr if f["lab"] == "neg_limpio"]
    pos = [f for f in selr if f["lab"] == "pos"]
    far = [f for f in selr if f["lab"] == "far_ref"]
    print(f"    brazo vent  : publica en negativos limpios {sum(f['pub'] for f in neg)} de {len(neg)} | en pos "
          f"{sum(f['pub'] for f in pos)} de {len(pos)} | en far_ref {sum(f['pub'] for f in far)} de {len(far)} (desde {REF_DESDE})")
    for brazo, (kc, kp, kd, kdist) in BRAZOS.items():
        dc_ = DOS_COL[(nombre, brazo)]
        print(f"\n  ---- BRAZO {brazo}")
        cam = [f for f in sel if f[kc] != f["dc"]]
        pc_ = [f for f in sel if f[kp] != f["pub"]]
        ap = [f for f in pc_ if f[kp] == 1]
        de = [f for f in pc_ if f["pub"] == 1]
        dc_.update(cambian=len(cam), aparecen=len(ap), desaparecen=len(de))
        print(f"  (a) cambian de clase: {len(cam)} de {len(sel)}")
        for clave in ("vol", "b", "dia"):
            c = collections.Counter((f[clave], f["dc"] + "->" + f[kc]) for f in cam)
            agr = collections.defaultdict(dict)
            for (kk, dirn), n in sorted(c.items(), key=lambda x: str(x)):
                agr[kk][dirn] = n
            print("      por", clave, ":", {("dia" if k is True else "noche" if k is False else k): v for k, v in agr.items()})
        print(f"  (b) cambian lo que el tablero publica: {len(pc_)} (aparecen {len(ap)}, desaparecen {len(de)})")
        print("      aparecen, MW:", sorted(round(f[kd], 3) for f in ap))
        print("      desaparecen, MW:", sorted(round(f["disp"], 3) for f in de))
        print("      cambian de clase sin cambiar publicacion:", len([f for f in cam if f[kp] == f["pub"]]),
              "| cambian publicacion sin cambiar clase:", len([f for f in pc_ if f[kc] == f["dc"]]))
        camr = [f for f in cam if f["noche"] >= REF_DESDE]
        print(f"  (c) contra MIROVA (desde {REF_DESDE}, A119): cambian de clase {len(camr)}, etiquetas",
              dict(collections.Counter(f["lab"] for f in camr)))
        cont = [f for f in camr if f["c_mirova_tabla"]]
        dc_.update(tabla_n=len(cont), tabla_centro=sum(f[kc] == f["c_mirova_tabla"] for f in cont),
                   tabla_vent=sum(f["dc"] == f["c_mirova_tabla"] for f in cont))
        print(f"      lado con distancia de la TABLA: {len(cont)}; coincide este centro en {dc_['tabla_centro']}, "
              f"el vent en {dc_['tabla_vent']}")
        con = [f for f in camr if f["c_mirova_lab"]]
        print(f"      lado con tabla u OCR (pos o far_ref): {len(con)}; este centro {sum(f[kc] == f['c_mirova_lab'] for f in con)}, "
              f"el vent {sum(f['dc'] == f['c_mirova_lab'] for f in con)}")
        pcr = [f for f in pc_ if f["noche"] >= REF_DESDE]
        for solo_tabla, rot in ((True, "solo TABLA (pos y far_ref con distancia de tabla; neg_limpio)"),
                                (False, "tabla u OCR")):
            juz = [f for f in pcr if acierto(f, f["pub"], solo_tabla) is not None]
            ac_c = sum(acierto(f, f[kp], solo_tabla) for f in juz)
            ac_v = sum(acierto(f, f["pub"], solo_tabla) for f in juz)
            if solo_tabla:
                dc_.update(pub_n=len(juz), pub_centro=ac_c, pub_vent=ac_v)
            print(f"      publicacion, {rot}: {len(juz)} juzgadas de {len(pcr)} que cambian; acierta este centro en {ac_c}, "
                  f"el vent en {ac_v}")
            for f in juz:
                if not acierto(f, f[kp], solo_tabla):
                    print(f"        falla este centro: {f['fecha']} {f['vol']} {f['sensor']} {f['lab']} a {f[kdist]:.3f} km, "
                          f"radio {f['inner']}, publica {f[kp]}")
        dc_.update(neg=sum(f[kp] for f in neg), neg_n=len(neg), farr=sum(f[kp] for f in far), far_n=len(far),
                   pos=sum(f[kp] for f in pos), pos_n=len(pos))
        print(f"      brazo {brazo}: publica en negativos limpios {dc_['neg']} de {len(neg)} | en pos {dc_['pos']} de "
              f"{len(pos)} | en far_ref {dc_['farr']} de {len(far)}")
        print("      detalle de las que cambian (clase o publicacion):")
        for f in sorted([x for x in sel if x[kc] != x["dc"] or x[kp] != x["pub"]], key=lambda x: x["fecha"]):
            print(f'        {f["fecha"]} {f["vol"]:20s} {f["sensor"]:17s} {"dia " if f["dia"] else "noche"} '
                  f'vent {f["d_vent"]:6.2f} km {f["dc"]:6s} pub {f["pub"]} ({f["disp"]:.3f}) | {brazo} {f[kdist]:6.2f} km '
                  f'{f[kc]:6s} pub {f[kp]} ({f[kd]:.3f}) | inner {f["inner"]:4.1f} | '
                  f'MIROVA {f["lab"]:13s} tabla {f["dist_ref_tabla"] if f["dist_ref_tabla"] is not None else "-"}')


for nombre, ventana in VENTANAS.items():
    resumen(nombre, ventana)

print("\nTABLA DE DOS COLUMNAS (centro de la grilla X0,Y0 | mirova_center_*):")
for etiqueta, fn in (
        ("historia: cambian (desaparecen / aparecen)",
         lambda d: f"{d['cambian']} ({d['desaparecen']} / {d['aparecen']})"),):
    print(f"  {etiqueta:58s} | {fn(DOS_COL[('historia', 'grilla')]):>22s} | {fn(DOS_COL[('historia', 'mc')]):>22s}")
for nv_, rot in (("mar_dic_vd", "marzo a diciembre: cambian"), ("30d", "30 dias: cambian")):
    print(f"  {rot:58s} | {DOS_COL[(nv_, 'grilla')]['cambian']:>22d} | {DOS_COL[(nv_, 'mc')]['cambian']:>22d}")
g, m = DOS_COL[("mar_dic_vd", "grilla")], DOS_COL[("mar_dic_vd", "mc")]
print(f"  {'lado con distancia de tabla: centro / vent':58s} | {str(g['tabla_centro']) + '/' + str(g['tabla_n']) + ' contra ' + str(g['tabla_vent']):>22s} | "
      f"{str(m['tabla_centro']) + '/' + str(m['tabla_n']) + ' contra ' + str(m['tabla_vent']):>22s}")
print(f"  {'publicacion, solo tabla: centro / vent':58s} | {str(g['pub_centro']) + '/' + str(g['pub_n']) + ' contra ' + str(g['pub_vent']):>22s} | "
      f"{str(m['pub_centro']) + '/' + str(m['pub_n']) + ' contra ' + str(m['pub_vent']):>22s}")
# Mismo denominador para los tres: la union de las pasadas (desde REF_DESDE) cuya publicacion cambia con cualquiera de
# los dos centros, juzgadas solo con la tabla. Por brazo, una pasada que un centro no cambia no entra en su cuenta y
# su error (si publica lo mismo que el vent) quedaria escondido.
uni = [f for f in filas if en(f, VENTANAS["mar_dic_vd"]) and f["noche"] >= REF_DESDE
       and (f["pub_centro"] != f["pub"] or f["pub_mc"] != f["pub"]) and acierto(f, f["pub"], True) is not None]
ac = {k: sum(acierto(f, f[k], True) for f in uni) for k in ("pub_centro", "pub_mc", "pub")}
print(f"  {'publicacion, solo tabla, union de ambos centros: centro / vent':58s} | "
      f"{str(ac['pub_centro']) + '/' + str(len(uni)) + ' contra ' + str(ac['pub']):>22s} | "
      f"{str(ac['pub_mc']) + '/' + str(len(uni)) + ' contra ' + str(ac['pub']):>22s}")
for f in uni:
    for k, rot in (("pub_centro", "grilla"), ("pub_mc", "mc")):
        if not acierto(f, f[k], True):
            print(f"    falla {rot}: {f['fecha']} {f['vol']} {f['lab']} a {f['d_centro' if rot == 'grilla' else 'd_mc']:.3f} km "
                  f"de ese centro, radio {f['inner']}, publica {f[k]}")
print(f"  {'negativos limpios publicados (vent: ver arriba)':58s} | {str(g['neg']) + ' de ' + str(g['neg_n']):>22s} | {str(m['neg']) + ' de ' + str(m['neg_n']):>22s}")
print(f"  {'far_ref publicados':58s} | {str(g['farr']) + ' de ' + str(g['far_n']):>22s} | {str(m['farr']) + ' de ' + str(m['far_n']):>22s}")
print(f"  {'pos publicados':58s} | {str(g['pos']) + ' de ' + str(g['pos_n']):>22s} | {str(m['pos']) + ' de ' + str(m['pos_n']):>22s}")


# ------------------------------------------------------------------ ¿cual centro usa MIROVA? (sub-pregunta del PR)
# La grilla (X0, Y0, del TIF) y mirova_center_* (del KMZ) difieren hasta ~0,4 km. Vara: la Distancia_km de la TABLA
# (CONS) contra la distancia de nuestro pixel alertado mas lejano medida desde cada centro, en pasadas `pos` o
# `far_ref` desde REF_DESDE. Gana el centro con menor mediana de |diferencia|.
import statistics  # noqa: E402
print("\nCUAL CENTRO REPRODUCE LA Distancia_km DE LA TABLA (pixel alertado mas lejano; pos y far_ref con tabla, "
      f"desde {REF_DESDE}):")
for v in VOLS:
    sel = [f for f in filas if f["vol"] == v and f["noche"] >= REF_DESDE and f["lab"] in ("pos", "far_ref")
           and f["dist_ref_tabla"] is not None and f["dmax_centro"] is not None and f["dmax_mc"] is not None]
    if not sel:
        continue
    ec = [abs(f["dmax_centro"] - f["dist_ref_tabla"]) for f in sel]
    em = [abs(f["dmax_mc"] - f["dist_ref_tabla"]) for f in sel]
    sep = bp._hav_km(*GEO[v]["mc"], *Transformer.from_crs(f"EPSG:{GEO[v]['epsg']}", "EPSG:4326",
                                                          always_xy=True).transform(GEO[v]["x0"], GEO[v]["y0"])[::-1])
    print(f"  {v:20s} n {len(sel):4d} | separacion grilla-mc {sep:.3f} km | mediana |dif| grilla {statistics.median(ec):.3f}"
          f" km, mc {statistics.median(em):.3f} km | a 0,5 km o menos: grilla {sum(e <= 0.5 for e in ec)}, "
          f"mc {sum(e <= 0.5 for e in em)} | gana la grilla en {sum(a < b for a, b in zip(ec, em))}, mc en "
          f"{sum(b < a for a, b in zip(ec, em))}")


# ------------------------------------------------------------------ reproduccion de los 14 del verificador
def reproducir(data, rotulo):
    recs = bp.cargar_nuestros(coords, INNER, VENTANAS["mar_dic_vd"], data=data)
    con = [r for r in recs if r["dc"] and r["d_mc"] is not None]
    cam = [r for r in con if ("summit" if r["d_mc"] <= INNER[r["vol"]] else "far") != r["dc"]]
    print(f"\nREPRODUCCION D-603 ({rotulo}): pasadas nocturnas con dc y d_mc {len(con)}; cambian de lado {len(cam)}; "
          f"por volcan {dict(collections.Counter(r['vol'] for r in cam))}")


reproducir(DATA, "datos de origin/main de hoy, metodo del verificador")
if DATA_VD is not None and DATA_VD.exists():
    reproducir(DATA_VD, f"datos de la base del verificador {DATA_VD}")
