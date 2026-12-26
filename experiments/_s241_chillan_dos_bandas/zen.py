import json,collections,statistics as st
d=json.load(open('C:/vrp-trabajo/temporales/s241/chi.json',encoding='utf-8'));P=collections.defaultdict(dict)
for r in d['records']:
  if r['sensor'].startswith('VIIRS') and (r.get('solar_zenith_deg') or 0)>90: P[(r['datetime_utc'],r['sensor'].replace('_750',''))][r['sensor'].endswith('_750')]=r
Z=collections.defaultdict(list)
mir=json.load(open('C:/vrp-trabajo/temporales/s241/mir.json',encoding='utf-8'))
for (t,s),v in P.items():
  if len(v)<2 or t<'2026-09-15' or (v[True]['vrp_mw'] or 0)<5: continue
  z=v[True]['sensor_zenith_deg']; k='3 muestras (<36,6)' if z<36.6 else '2 muestras (36,6-53)' if z<53 else '1 muestra (>53)'
  Z[k].append((v[False]['vrp_mw'] or 0)/v[True]['vrp_mw'])
for k,x in Z.items(): print(k,'n',len(x),'mediana',round(st.median(x),2),'bajo 0,5:',sum(y<.5 for y in x))
print(type(mir),str(mir)[:300])
R=mir.get('records',mir) if isinstance(mir,dict) else mir
if isinstance(R,list): print([r for r in R if '2026-12-26' in str(r) and '06:06' in str(r)])
