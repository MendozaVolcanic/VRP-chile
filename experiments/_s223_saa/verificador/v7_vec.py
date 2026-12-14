import sys,collections
sys.stdout.reconfigure(encoding='utf-8')
B=r'D:\vrp-trabajo\temporales\s223\ruido_saa'
exec(open(B+r'\verificador\v2_conteos.py',encoding='utf-8').read().split('# duplicados en el 11')[0])
def T(s): return datetime.strptime(s[:16],'%Y-%m-%d %H:%M')
def noche(r): return (r.get('solar_zenith_deg') or 0)>90 and r['datetime_utc'][:10]>='2025-02-15'
def run(filtro):
    c=collections.Counter()
    for n,(g,R) in vols.items():
        Rn=[(T(r['datetime_utc']),r) for r in R if noche(r)]
        for t,r in Rn:
            if r['sensor'] not in V375 or (r.get('vrp_mw') or 0)<=0 or r.get('n_anomalous_pixels')!=1: continue
            sat=r['sensor']
            m=any(x['sensor']==sat+'_750' and abs((tt-t).total_seconds())<=300 and (x.get('vrp_mw') or 0)>0 for tt,x in Rn)
            v=any(filtro(x,sat) and 20<=abs((tt-t).total_seconds())/60<=180 and (x.get('vrp_mw') or 0)>0 for tt,x in Rn)
            c[g]+= (not m and not v)
    return dict(c)
print('todas las otras fuentes (incl MODIS y V750):',run(lambda x,s: not x['sensor'].startswith(s)))
print('sólo V375 de otro satélite:',run(lambda x,s: x['sensor'] in V375 and x['sensor']!=s))
print('sólo V375 y V750 de otro satélite:',run(lambda x,s: x['sensor'].startswith('VIIRS') and not x['sensor'].startswith(s)))
