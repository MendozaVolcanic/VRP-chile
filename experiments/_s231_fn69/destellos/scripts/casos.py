# -*- coding: utf-8 -*-
"""Arma casos.json con las 8 K2 de posición radiante: píxel lejano (centroide del cúmulo más radiante) y píxel del cráter."""
import sys, io, json, csv
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
MAIN, CSV, OUT = sys.argv[1:4]
ORIGEN = {("Lascar", "VIIRS_NOAA21", "2026-09-04 05:24"), ("PlanchonPeteroa", "VIIRS_NOAA21_750", "2026-08-15 05:06")}
casos = []
for x in csv.DictReader(open(CSV, encoding='utf-8')):
    if x['cat'] != 'K2' or (x['vol'], x['sensor'], x['dt']) in ORIGEN:
        continue
    r = {(q['sensor'], q['datetime_utc']): q for q in json.load(open('%s/data/mirova_equivalent/%s.json' % (MAIN, x['vol']), encoding='utf-8'))['records']}[(x['sensor'], x['dt'])]
    pc = r['primary_cluster']; px = r['anomaly_pixels']
    cr = min(px, key=lambda p: p['dist_km'])
    casos.append({"id": "%s_%s_%s" % (x['vol'], x['sensor'], x['dt'].replace(' ', 'T').replace(':', '')), "vol": x['vol'],
                  "sensor": x['sensor'], "sat": x['sensor'].split('_')[1], "dt": x['dt'], "mir_mw": float(x['mir_mw']),
                  "lat_lejano": pc['centroid_lat'], "lon_lejano": pc['centroid_lon'], "dist_lejano_km": pc['centroid_dist_km'],
                  "vrp_cumulo": pc['vrp_mw'], "n_px_cumulo": pc['n_pixels'], "lat_crater": cr['lat'], "lon_crater": cr['lon'], "dist_crater_km": cr['dist_km']})
json.dump(casos, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for c in casos: print(c['id'], c['dist_lejano_km'], c['vrp_cumulo'], c['n_px_cumulo'])
