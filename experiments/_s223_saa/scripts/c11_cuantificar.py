# -*- coding: utf-8 -*-
"""S223 SAA: validación de la regla de destello (enmienda 2) y cuantificación sobre el censo completo de la ventana NODD.

Ventana: alertas nocturnas VIIRS 375 de la vía desde 2026-09-15 00:00 UTC hasta 2026-12-13 (records de origin/main
copiados el 2026-12-14). Censo = censo/ (U, R, S, D y 60 P) + validacion/ (las M restantes): todas las alertas.
Regla de destello (enmienda 2): dT4 >= 5 K Y dT4min > 0 Y r < 0,3 (r de c10_consistencia_m13.py).
Filtro de NASA (Schroeder 2014, p. PDF 7): sólo a píxeles aislados (una alerta de 1 píxel) y quita si dM13 < 1 K.
«Publicada en el tablero» (11 volcanes): distance_class «summit» (las «far» no se publican; comprobado contra
comparacion_via_k.json: de 113 aisladas de lugar único desde marzo, ninguna far quedó publicada). En los 32 (sombra, no
operacional) se informa aparte, con la distancia final <= 5 km como aproximación (radius_km de volcanoes.yaml).
Uso: python -I c11_cuantificar.py <carpeta ruido_saa>
"""
import collections, io, json, math, os, sys

B = sys.argv[1]
sys.path.insert(0, os.path.join(B, "scripts"))
import c1_candidatas as C  # noqa: E402  (deja la consola en utf-8; no envolver dos veces)
VENTANA = "2026-09-15 00:00"
al = {(a["vol"], a["sat"], a["t"]): a for a in json.load(open(os.path.join(B, "candidatas.json"), encoding="utf-8"))["alertas"]}


def cargar(sub):
    m = json.load(open(os.path.join(B, sub, "crudo_medidas.json"), encoding="utf-8"))["filas"]
    c = {x["id"]: x for x in json.load(open(os.path.join(B, sub, "consistencia_m13.json"), encoding="utf-8"))}
    out = []
    for f in m:
        x = dict(f)
        x["r"] = c[f["id"]]["r"] if f["id"] in c else None
        _, vol, sat, t = f["id"].split("_")
        a = al[(vol, "VIIRS_" + sat, t[:10] + " " + t[11:13] + ":" + t[13:15])]
        x["a"] = a
        out.append(x)
    return out


def destello(x):
    if x.get("dT4") is None or x["dT4"] < 5 or x["dT4min"] <= 0 or x.get("r") is None:
        return False
    return x["r"] < 0.3


def dist(a):
    return a["final_dist_km"] if a.get("final_dist_km") is not None else a["dist_km"]


def wilson(k, n, z=1.96):
    if n == 0:
        return "(sin datos)"
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return f"{k}/{n} = {100 * p:.1f} % [IC95 {100 * (c - h):.1f} a {100 * (c + h):.1f}]"


res = {}
val = cargar("validacion")
print("== VALIDACIÓN de la regla en datos no vistos (495 alertas de 3 píxeles o más)")
d = [x for x in val if destello(x)]
p1 = [x for x in d if dist(x["a"]) > 3 and x["a"]["n_vec_alerta"] == 0]
print("  P1: de las que la regla llama destello, a más de 3 km y sin alerta en pasadas vecinas:", wilson(len(p1), len(d)),
      "(predicción: 90 % o más)")
pers = [x for x in val if dist(x["a"]) <= 1 and x["a"]["n_vec_alerta"] >= 1 and x.get("r") is not None]
p2 = [x for x in pers if destello(x)]
print("  P2: de las de calor persistente (<= 1 km y con alerta vecina), destello:", wilson(len(p2), len(pers)),
      "(predicción: 10 % o menos)")
print("  medibles (con r):", sum(1 for x in val if x.get("r") is not None), "de", len(val))
res["validacion"] = {"P1": [len(p1), len(d)], "P2": [len(p2), len(pers)]}
for x in d:
    if not (dist(x["a"]) > 3 and x["a"]["n_vec_alerta"] == 0):
        print("    excepción P1:", x["id"], "dist", dist(x["a"]), "vecinas con alerta", x["a"]["n_vec_alerta"], "r", round(x["r"], 2))
for x in p2:
    print("    excepción P2:", x["id"], "dist", dist(x["a"]), "r", round(x["r"], 2), "dT4", round(x["dT4"], 1))

todo = cargar("censo") + val
ids = [x["id"][2:] for x in todo]
print("\n== CENSO de la ventana: alertas medidas", len(todo), "(repetidas:", len(ids) - len(set(ids)), ")")
venta = [a for a in al.values() if a["t"] >= VENTANA]
print("   alertas nocturnas V375 de la vía en la ventana:", len(venta))


def pub(x):
    a = x["a"]
    return a["distance_class"] == "summit" if a["grupo"] == "11" else dist(a) <= 5


def tabla(nom, xs):
    n = len(xs)
    nd = sum(destello(x) for x in xs)
    sola = [x for x in xs if x["a"]["n_px"] == 1]
    nasa = [x for x in sola if x.get("dM13") is not None and x["dM13"] < 1.0]
    nasa_d = [x for x in nasa if destello(x)]
    print(f"  {nom:44s} n={n:5d} | destellos {wilson(nd, n)} | NASA quitaría {len(nasa)} (de ellas destello {len(nasa_d)}, "
          f"no destello {len(nasa) - len(nasa_d)})")
    return {"n": n, "destellos": nd, "nasa_quita": len(nasa), "nasa_quita_destello": len(nasa_d)}


for g in ("11", "32"):
    xs = [x for x in todo if x["a"]["grupo"] == g]
    print(f"-- grupo {g}")
    res[f"{g}_todas"] = tabla("todas", xs)
    res[f"{g}_publicadas"] = tabla("publicadas (11: summit; 32: <= 5 km)", [x for x in xs if pub(x)])
    res[f"{g}_no_publicadas"] = tabla("no publicadas (far)", [x for x in xs if not pub(x)])
    res[f"{g}_protegidas"] = tabla("1 MW o más", [x for x in xs if (x["a"]["vrp_mw"] or 0) >= 1])
    res[f"{g}_protegidas_publicadas"] = tabla("1 MW o más y publicadas", [x for x in xs if (x["a"]["vrp_mw"] or 0) >= 1 and pub(x)])
    res[f"{g}_un_pixel"] = tabla("de un píxel", [x for x in xs if x["a"]["n_px"] == 1])

print("\n== Destellos publicados o de 1 MW o más (lista)")
for x in sorted(todo, key=lambda x: x["id"]):
    if destello(x) and (pub(x) or (x["a"]["vrp_mw"] or 0) >= 1):
        a = x["a"]
        print(f"   {x['id']:46s} vrp {a['vrp_mw']:6.2f} n_px {a['n_px']:3d} dist {dist(a)} clase {a['distance_class']} "
              f"dT4 {x['dT4']:5.1f} dT5 {x['dT5']:5.2f} r {x['r']:5.2f}")

print("\n== «Sólo nosotros» de la ventana (11 volcanes, tabla de MIROVA)")
cv = json.load(open(os.path.join(B, "comparacion_via_k_main.json"), encoding="utf-8"))
rows = [dict(zip(cv["noches"]["campos"], f)) for f in cv["noches"]["filas"]]
rows = [r for r in rows if r["b"] == "VIIRS375" and r["noche"] >= VENTANA[:10] and r["via_pub"] == 1]
por_ns = collections.defaultdict(list)
for x in todo:
    por_ns[(x["a"]["vol"], x["a"]["sat"], x["a"]["t"][:10])].append(x)
for lab in ("lab_tabla", "lab_comb"):
    solo = [r for r in rows if r[lab] == "neg"]
    todas_d = [r for r in solo if por_ns.get((r["vol"], r["sat"], r["noche"])) and
               all(destello(x) for x in por_ns[(r["vol"], r["sat"], r["noche"])] if pub(x))
               and any(pub(x) for x in por_ns[(r["vol"], r["sat"], r["noche"])])]
    print(f"  {lab}: publicadas {len(rows)}, sólo nosotros {len(solo)}, de ellas explicadas sólo por destellos {len(todas_d)}:",
          [(r["vol"], r["sat"][6:], r["noche"]) for r in todas_d])
    res["solo_nosotros_" + lab] = [len(rows), len(solo), len(todas_d)]

print("\n== Destellos por volcán (todas las alertas, publicadas o no) y tasa por 1000 pasadas nocturnas en la ventana")
pas = collections.Counter()
vols_json = {}
for vol, (g, R) in C.cargar().items():
    for r in R:
        if r.get("sensor") in C.V375 and C.noche(r) and r["datetime_utc"][:16] >= VENTANA:
            pas[(vol, r["sensor"])] += 1
dv = collections.Counter(x["a"]["vol"] for x in todo if destello(x))
ds = collections.Counter(x["a"]["sat"] for x in todo if destello(x))
pv = collections.Counter()
for (v, s), n in pas.items():
    pv[v] += n
lat = {}
import re
for m in re.finditer(r"^\s+(\w+):\s+\{.*?centro_lat:\s*([-\d.]+)", open(os.path.join(B, "grillas_mirova_main.yaml"), encoding="utf-8").read(), re.M):
    lat[m.group(1)] = float(m.group(2))
filas = []
for v in sorted(pv, key=lambda v: -lat.get(v, 0)):
    filas.append({"vol": v, "lat": lat.get(v), "pasadas": pv[v], "destellos": dv[v], "tasa_1000": 1000 * dv[v] / pv[v]})
    print(f"   {v:22s} lat {lat.get(v)} pasadas {pv[v]:4d} destellos {dv[v]:3d} tasa {1000 * dv[v] / pv[v]:6.1f}")
ps = collections.Counter()
for (v, s), n in pas.items():
    ps[s] += n
print("   por satélite:", {s: (ds[s], ps[s], round(1000 * ds[s] / ps[s], 1)) for s in sorted(ps)})
res["por_volcan"] = filas
res["por_satelite"] = {s: [ds[s], ps[s]] for s in ps}
json.dump(res, open(os.path.join(B, "cuantificacion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump([{k: v for k, v in x.items() if k != "a"} | {"destello": destello(x), "publicada": pub(x),
           "vrp_mw": x["a"]["vrp_mw"], "n_px": x["a"]["n_px"], "dist_final_km": dist(x["a"]),
           "distance_class": x["a"]["distance_class"], "n_vec_alerta": x["a"]["n_vec_alerta"]} for x in todo],
          open(os.path.join(B, "censo_clasificado.json"), "w", encoding="utf-8"), ensure_ascii=False)
