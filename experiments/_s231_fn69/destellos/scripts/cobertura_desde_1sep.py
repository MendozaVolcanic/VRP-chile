# -*- coding: utf-8 -*-
"""Días sin ningún record VIIRS diurno (cenit solar < 90) por volcán, del 2026-09-01 al 2026-12-19, y mínimo y máximo
de records diurnos por volcán y día. Datos: los JSON de origin/main que se pasen."""
import sys, io, os, json, collections
from datetime import date, timedelta
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
D = sys.argv[1]
dias = [(date(2026, 9, 1) + timedelta(days=i)).isoformat() for i in range((date(2026, 12, 19) - date(2026, 9, 1)).days + 1)]
for f in sorted(os.listdir(D)):
    if not f.endswith('.json'): continue
    c = collections.Counter()
    for r in json.load(open(os.path.join(D, f), encoding='utf-8'))['records']:
        if str(r.get('sensor', '')).startswith('VIIRS') and (r.get('solar_zenith_deg') or 180) < 90:
            c[r['datetime_utc'][:10]] += 1
    v = [c[d] for d in dias]
    print(f[:-5].ljust(22), 'días sin record diurno:', sum(1 for x in v if x == 0), 'de', len(dias), '| min', min(v), 'max', max(v),
          '| días en cero:', [d for d in dias if c[d] == 0][:6])
