# -*- coding: utf-8 -*-
"""S231: aplica las reglas 1 a 4 de PREREGISTRO_ASTER.md a aster_discos.csv. Uso: python -I decidir_aster.py <aster_discos.csv> <salida.json>"""
import csv, io, json, sys
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
f = [r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"))]
res, por = {}, {}
for r in f:
    por.setdefault((r["escena"], r["clave"]), []).append(r)
zonas = ["crater", "azufral", "sopas", "venados", "trahuilco", "villarrica"]
tabla = {}
for (esc, k), rs in sorted(por.items()):
    a = [r for r in rs if r["tipo"] == "area"][0]
    ctl = [r for r in rs if r["tipo"] == "control" and r["util"] == "True"]
    fila = {"escena": esc, "fecha": a["fecha_utc"], "util": a["util"] == "True" and len(ctl) >= 10, "n_ctrl": len(ctl)}
    if fila["util"]:
        for m in ("dT_medio", "dT_max"):
            v = np.array([float(r[m]) for r in ctl])
            fila[m] = float(a[m]); fila[m + "_ctrl_p95"] = float(np.percentile(v, 95)); fila[m + "_sobre"] = float(a[m]) > fila[m + "_ctrl_p95"]
            fila[m + "_frac_ctrl_bajo"] = float((v < float(a[m])).mean())
    tabla.setdefault(k, []).append(fila)
for k in zonas:
    u = [x for x in tabla.get(k, []) if x["util"]]
    sob = [x for x in u if x["dT_medio_sobre"] or x["dT_max_sobre"]]
    o = {"escenas": len(tabla.get(k, [])), "utilizables": len(u), "sobre_fondo_medio_o_max": len(sob),
         "sobre_medio": sum(x["dT_medio_sobre"] for x in u), "sobre_max": sum(x["dT_max_sobre"] for x in u),
         "mediana_dT_medio": float(np.median([x["dT_medio"] for x in u])) if u else None,
         "mediana_dT_max": float(np.median([x["dT_max"] for x in u])) if u else None,
         "dT_medio_positivo": sum(x["dT_medio"] > 0 for x in u)}
    o["se_ve"] = len(sob) >= 3 and len(sob) > len(u) / 3
    res[k] = o
    print(f"{k:10s}: {o['escenas']} escenas, {o['utilizables']} utilizables; sobre el fondo (medio o máximo) {o['sobre_fondo_medio_o_max']} "
          f"(medio {o['sobre_medio']}, máximo {o['sobre_max']}); mediana dT medio {o['mediana_dT_medio']}, dT máximo {o['mediana_dT_max']}; "
          f"dT medio > 0 en {o['dT_medio_positivo']} -> {'SE VE' if o['se_ve'] else 'NO SE VE'}")
    for x in tabla.get(k, []):
        if x["util"]:
            print(f"    {x['fecha']} dT medio {x['dT_medio']:+.2f} K (P95 ctrl {x['dT_medio_ctrl_p95']:+.2f}, sobre {100 * x['dT_medio_frac_ctrl_bajo']:.0f} %) | "
                  f"dT máx {x['dT_max']:+.2f} K (P95 ctrl {x['dT_max_ctrl_p95']:+.2f}, sobre {100 * x['dT_max_frac_ctrl_bajo']:.0f} %) | {x['n_ctrl']} ctrl")
        else:
            print(f"    {x['fecha']} no utilizable")
v = res["villarrica"]
res["control_positivo_villarrica"] = "PASA" if v["utilizables"] and v["sobre_max"] > v["utilizables"] / 2 else "FALLA"
c = res["crater"]
res["control_crater_dT_medio_positivo"] = "PASA" if c["utilizables"] and c["dT_medio_positivo"] > c["utilizables"] / 2 else "FALLA"
campos = [k for k in ("azufral", "sopas", "venados", "trahuilco")]
comunes = sorted(set.intersection(*[{x["escena"] for x in tabla[k] if x["util"]} for k in campos]))
gana = {k: 0 for k in campos}
for e in comunes:
    vals = {k: [x for x in tabla[k] if x["escena"] == e][0]["dT_medio"] for k in campos}
    gana[max(vals, key=vals.get)] += 1
res["orden"] = {"escenas_comunes_4_campos": len(comunes), "mayor_dT_medio_por_escena": gana}
res["venados_mas_caliente"] = (res["venados"]["se_ve"] and gana["venados"] > len(comunes) / 2 and
                               res["venados"]["mediana_dT_medio"] == max(res[k]["mediana_dT_medio"] for k in campos))
print("control positivo Villarrica:", res["control_positivo_villarrica"], "| cráter dT medio > 0 en la mayoría:", res["control_crater_dT_medio_positivo"])
print("escenas utilizables por los cuatro campos:", len(comunes), "; mayor dT medio por escena:", gana, "; Los Venados la más caliente (regla 3):", res["venados_mas_caliente"])
res["tabla"] = tabla
json.dump(res, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
