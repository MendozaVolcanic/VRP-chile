# -*- coding: utf-8 -*-
"""S225 Villarrica: resume las escenas SWIR publicadas (data/swir/Villarrica/escenas.json de origin/main, copia en
../insumos): escenas, cuáles tienen píxeles calientes (piso A, Massimetti et al. 2020), centroide de cada cúmulo,
píxel más lejano del centroide común y distancia a la referencia de volcanoes.yaml. Copia de la lógica de
swir_resumen.py de S224 radios térmicos. Uso: python -I swir_resumen_v.py <escenas.json> [<más escenas.json>...]"""
import json, math, io, sys
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REF = (-39.42055, -71.93075)   # centro de la grilla MIROVA (pipeline/grillas_mirova.yaml)
def d(a, b):
    return math.hypot((a[0] - b[0]) * 111.2, (a[1] - b[1]) * 111.2 * math.cos(math.radians(b[0])))
todas = []
for f in sys.argv[1:]:
    e = json.load(open(f, encoding="utf-8"))["escenas"]
    print(f"{f}: {len(e)} escenas del {e[0]['fecha_utc'][:10]} al {e[-1]['fecha_utc'][:10]}")
    for x in e:
        p = x.get("piso_a") or {}
        n = p.get("n_pix_alerta") or 0
        nube = (x.get("calidad") or {}).get("frac_nube_caja")
        if not n:
            print(f"  {x['fecha_utc'][:16]} {x['plataforma']}: sin píxeles calientes (nube en la caja {nube})")
            continue
        pix = [(q[0], q[1]) for q in p.get("pixeles", []) if q[0] is not None]
        todas.append((x["fecha_utc"], x["plataforma"], pix, (p["centroide_lat"], p["centroide_lon"]), n, x.get("pixel_m")))
        print(f"  {x['fecha_utc'][:16]} {x['plataforma']}: {n} píxeles calientes ({x.get('pixel_m')} m), centroide "
              f"{p['centroide_lat']:.5f}, {p['centroide_lon']:.5f}, a {d((p['centroide_lat'], p['centroide_lon']), REF):.3f} km "
              f"del centro de la grilla; área caliente {p.get('area_caliente_m2')} m2")
if todas:
    cen = np.array([c for _, _, _, c, _, _ in todas])
    med = (float(np.median(cen[:, 0])), float(np.median(cen[:, 1])))
    print(f"\nescenas con píxeles calientes: {len(todas)}; mediana de los centroides {med[0]:.5f}, {med[1]:.5f} "
          f"(a {d(med, REF):.3f} km del centro de la grilla)")
    dist_pix = [d(q, med) for _, _, pix, _, _, _ in todas for q in pix]
    dist_cen = [d(tuple(c), med) for c in cen]
    print(f"distancia de cada centroide a la mediana: máx {max(dist_cen):.3f} km, mediana {np.median(dist_cen):.3f} km")
    print(f"distancia de cada píxel caliente a la mediana: n {len(dist_pix)}, máx {max(dist_pix):.3f} km, "
          f"P90 {np.percentile(dist_pix, 90):.3f} km, mediana {np.median(dist_pix):.3f} km")
    for t, pl, pix, c, n, pm in todas:
        dm = max(d(q, med) for q in pix) if pix else float('nan')
        print(f"  {t[:10]} {pl}: píxel más lejano de la mediana a {dm:.3f} km")
