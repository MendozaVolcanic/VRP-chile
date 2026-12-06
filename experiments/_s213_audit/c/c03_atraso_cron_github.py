"""Frente C, medición C03: atraso del cron de GitHub en tres workflows diarios y huecos de más de 26 h entre
disparos programados (la regla de ausencia de scripts/nrt_monitor_decision.js::decidirSombra, maxHoras=26, base
e956bd923).

Insumo: tres llamadas a la API de GitHub hechas en esta sesión el 2026-12-06 11:27 UTC (hora del servidor en el
encabezado Date), guardadas en D:\vrp-trabajo\temporales\s213-audit\c\gh\<workflow>.raw (100 corridas por página).
Pregunta 1: si el cron de GitHub fuera puntual, el atraso mediano daría ~0 h y no habría huecos >26 h: se vería.
Pregunta 2: si el instrumento estuviera muerto (no leyera corridas), n=0 y el script sale con código 2.
Control positivo: nrt-healthcheck tiene 2 corridas programadas fallidas conocidas en la página; el conteo de
conclusiones tiene que mostrarlas.
Denominador y ventana: las corridas con event=schedule de la primera página de cada workflow (ver salida).
"""
import json, sys
from datetime import datetime, timedelta
sys.stdout.reconfigure(encoding='utf-8')
DIR = r"D:\vrp-trabajo\temporales\s213-audit\c\gh"
P = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00'))
nominal = {'sombra-34.yml': (13, 7), 'sombra-codigo-mirova.yml': (15, 0), 'nrt-healthcheck.yml': (12, 0)}
total = 0
for w, (h, m) in nominal.items():
    raw = open(DIR + '/' + w + '.raw', encoding='utf-8').read()
    fecha = [l for l in raw.splitlines() if l.lower().startswith('date:')][0]
    d = json.loads(raw[raw.index('\n{') + 1:])
    runs = sorted([r for r in d['workflow_runs'] if r['event'] == 'schedule'], key=lambda r: r['created_at'])
    total += len(runs)
    print('==', w, fecha, '| total_count', d['total_count'], '| programadas en la página', len(runs),
          runs[0]['created_at'], '->', runs[-1]['created_at'])
    atr, huecos, prev = [], [], None
    for r in runs:
        c = P(r['created_at']); nom = c.replace(hour=h, minute=m, second=0)
        if c < nom: nom -= timedelta(days=1)
        atr.append((c - nom).total_seconds() / 3600)
        if prev: huecos.append(((c - prev).total_seconds() / 3600, r['created_at'], r['conclusion']))
        prev = c
    atr.sort(); n = len(atr)
    print(f'  atraso del disparo (h): mediana {atr[n//2]:.2f}  p90 {atr[int(n*.9)]:.2f}  máx {atr[-1]:.2f}  n={n}')
    g = [x for x in huecos if x[0] > 26]
    print(f'  huecos entre disparos programados >26 h: {len(g)} de {len(huecos)}')
    for x in g: print('    ', round(x[0], 1), x[1], P(x[1]).strftime('%A'), x[2])
    dias = set(P(r['created_at']).date() for r in runs)
    d0, d1 = P(runs[0]['created_at']).date(), P(runs[-1]['created_at']).date()
    print('  días sin disparo programado:', [str(d0 + timedelta(days=i)) + ' ' + (d0 + timedelta(days=i)).strftime('%A')
          for i in range((d1 - d0).days + 1) if d0 + timedelta(days=i) not in dias])
    print('  conclusiones:', {c: sum(1 for r in runs if r['conclusion'] == c) for c in set(r['conclusion'] for r in runs)})
if total == 0:
    sys.exit(2)
