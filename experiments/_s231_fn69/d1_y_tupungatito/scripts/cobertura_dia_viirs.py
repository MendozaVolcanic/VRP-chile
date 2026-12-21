# -*- coding: utf-8 -*-
"""Records VIIRS diurnos (sol sobre el horizonte) por volcán y día, del 2026-11-20 al 2026-12-04, y su perfil de origen.
Sirve para decidir si la frontera del día de VIIRS puede ir al 26-nov sin contar como pérdida lo que no se procesó."""
import sys, io, os, json, collections, math
from datetime import datetime, timezone, timedelta
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
D = sys.argv[1]
def elev(lat, lon, dt):
    # elevación solar aproximada (NOAA), suficiente para separar día de noche
    n = dt.timetuple().tm_yday; h = dt.hour + dt.minute / 60
    g = 2 * math.pi / 365 * (n - 1 + (h - 12) / 24)
    dec = 0.006918 - 0.399912*math.cos(g) + 0.070257*math.sin(g) - 0.006758*math.cos(2*g) + 0.000907*math.sin(2*g)
    eq = 229.18*(0.000075 + 0.001868*math.cos(g) - 0.032077*math.sin(g) - 0.014615*math.cos(2*g) - 0.040849*math.sin(2*g))
    ha = math.radians((h*60 + eq + 4*lon) / 4 - 180)
    la = math.radians(lat)
    return math.degrees(math.asin(math.sin(la)*math.sin(dec) + math.cos(la)*math.cos(dec)*math.cos(ha)))
tabla = collections.defaultdict(collections.Counter); perf = collections.Counter()
for f in sorted(os.listdir(D)):
    if not f.endswith('.json'): continue
    d = json.load(open(os.path.join(D, f), encoding='utf-8'))
    for r in d['records']:
        s = r.get('sensor', ''); t = r.get('datetime_utc', '')
        if not s.startswith('VIIRS') or not ('2026-11-20' <= t[:10] <= '2026-12-04'): continue
        sz = r.get('solar_zenith_deg')
        if sz is None or sz >= 90: continue
        tabla[f[:-5]][t[:10]] += 1
        perf[((r.get('regimen') or {}).get('perfil'), t[:10] < '2026-12-02')] += 1
dias = ['2026-11-%02d' % i for i in range(20, 31)] + ['2026-12-%02d' % i for i in range(1, 5)]
print('volcan'.ljust(22) + ' '.join(x[8:] for x in dias))
for v in sorted(tabla):
    print(v.ljust(22) + ' '.join(str(tabla[v][x]).rjust(2) for x in dias))
print('perfil de origen (perfil, antes del 2-dic):', dict(perf))
