"""Frente C, medición C08: pasadas MODIS Aqua por noche y hora UTC en los JSON de producción de la base e956bd923
(11 Tier A, copiados a D:/vrp-trabajo/temporales/s213-audit/c/me_base). Cuenta horas de pasada distintas (no records:
un record por volcán y pasada). Noche = 00 a 12 UTC.
Pregunta 1: si Aqua hubiera perdido pasadas nocturnas, las noches del 4 y 5 de diciembre tendrían menos horas que las
anteriores: se vería. Pregunta 2: sin records, todo saldría 0; control positivo: Terra tiene que dar 0 después del
2026-12-01 16:00 y >0 antes; si no, código 2.
"""
import json, sys, os
from collections import defaultdict
sys.stdout.reconfigure(encoding='utf-8')
D = "D:/vrp-trabajo/temporales/s213-audit/c/me_base/"
por = defaultdict(lambda: defaultdict(set))
for f in os.listdir(D):
    for r in json.load(open(D + f, encoding='utf-8'))['records']:
        t = r.get('datetime_utc') or ''
        if r.get('sensor') in ('MODIS_AQUA', 'MODIS_TERRA') and t >= '2026-11-25':
            noche = 'noche' if int(t[11:13]) < 12 else 'dia'
            por[r['sensor']][(t[:10], noche)].add(t[11:16])
for s in ('MODIS_AQUA', 'MODIS_TERRA'):
    print('==', s)
    for k in sorted(por[s]):
        print('  ', k[0], k[1], len(por[s][k]), 'horas de pasada:', sorted(por[s][k]))
terra_post = [k for k in por['MODIS_TERRA'] if k[0] >= '2026-12-02']
terra_pre = [k for k in por['MODIS_TERRA'] if k[0] < '2026-12-01']
if terra_post or not terra_pre:
    print('CONTROL POSITIVO FALLIDO'); sys.exit(2)
print('CONTROL POSITIVO OK')
