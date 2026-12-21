# -*- coding: utf-8 -*-
"""POST HOC (S230 fn69): separa las K2 en (a) un píxel lejano nuestro que MIROVA no alertó decide la clase por la regla
de posición radiante y (b) origen de la distancia: el cúmulo más radiante queda dentro del inner medido desde (X0, Y0)
(regla vigente desde S216, 2026-12-09) y fuera medido desde el cráter (como se procesó el record)."""
import sys, io, os, json, csv, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
MAIN, CSV = sys.argv[1:3]
sys.path[:0] = [MAIN]
from pipeline import mirova_v750_codigo as MV
FAM = {"VIIRS375": "VIIRS375", "VIIRS750": "VIIRS750", "MODIS": "MODIS"}
for x in csv.DictReader(open(CSV, encoding='utf-8')):
    if x['cat'] != 'K2':
        continue
    b = 'VIIRS750' if x['sensor'].endswith('750') else ('MODIS' if 'MODIS' in x['sensor'] else 'VIIRS375')
    cfg = MV.FAMILIAS[b]
    g = MV.grilla_del_volcan(x['vol'], paso_m=cfg['paso_m'], clave_roi=cfg['clave_roi'])
    p0 = MV.posicion_centro_grilla(g); paso = g['paso'] / 1000
    r = {(q['sensor'], q['datetime_utc']): q for q in json.load(open(os.path.join(MAIN, 'data/mirova_equivalent', x['vol'] + '.json'), encoding='utf-8'))['records']}[(x['sensor'], x['dt'])]
    pc = r['primary_cluster']
    # píxeles del cúmulo más radiante: los que están a <= 1 paso del centroide (medido desde el cráter, dist_km)
    cl = [p for p in r['anomaly_pixels'] if abs(p['dist_km'] - pc['centroid_dist_km']) <= paso * 1.5]
    def dc(p):
        pp = MV.posicion_de(g, p['lat'], p['lon']); return math.hypot(pp[0] - p0[0], pp[1] - p0[1]) * paso
    d_cl = sum(dc(p) for p in cl) / len(cl)
    inner = float(r.get('inner_radius_km') or 0) or None
    dmir = float(x['mir_dist'])
    otros = sorted(round(dc(p), 2) for p in r['anomaly_pixels'] if p not in cl)
    mir_alerto_cumulo = abs(d_cl - dmir) <= paso
    print(x['vol'], x['sensor'], x['dt'], 'mir', x['mir_mw'], 'dmir', dmir, '| cumulo radiante desde cráter',
          pc['centroid_dist_km'], 'desde (X0,Y0)', round(d_cl, 2), '| otros px desde (X0,Y0)', otros,
          '| MIROVA compatible con el cumulo radiante:', mir_alerto_cumulo)
