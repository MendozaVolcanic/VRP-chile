# -*- coding: utf-8 -*-
"""Control: ¿cambió alguno de los 69 records entre b66b3d78 (estudio) y origin/main 487a6e1e (hoy)?"""
import sys, io, json, csv
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
MAIN, HOY, CSV = sys.argv[1:4]
u = list(csv.DictReader(open(CSV, encoding='utf-8')))
c = {}
def rec(base, v, s, dt):
    k = (base, v)
    if k not in c:
        c[k] = {(r['sensor'], r['datetime_utc']): r for r in json.load(open(base + '/' + v + '.json', encoding='utf-8'))['records']}
    return c[k].get((s, dt))
cambia = 0
for x in u:
    a = rec(MAIN + '/data/mirova_equivalent', x['vol'], x['sensor'], x['dt'])
    b = rec(HOY, x['vol'], x['sensor'], x['dt'])
    if b is None or json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True):
        cambia += 1
        print('CAMBIA', x['vol'], x['sensor'], x['dt'], 'falta hoy' if b is None else
              {k: (a.get(k), b.get(k)) for k in ('vrp_mw', 'n_anomalous_pixels', 'distance_class', 'processed_utc') if a.get(k) != b.get(k)})
print('records de las 69 que cambiaron entre el estudio y hoy:', cambia, 'de', len(u))
