import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import json,sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
D=_B+'datos/'
seen={};tot=0
rows=[]
for f in ('historia_34','sombra_34'):
    j=json.load(open(D+f+'_Callaqui.json',encoding='utf-8'))
    print(f,type(j),list(j.keys()) if isinstance(j,dict) else '',len(j['records']))
    for r in j['records']:
        tot+=1
        k=(r['sensor'],r['datetime_utc'][:16])
        if k in seen:
            seen[k]+=1; continue
        seen[k]=1
        pc=r.get('primary_cluster') or {}
        d=r.get('diag_codigo_mirova') or {}
        if pc.get('vrp_mw') and pc['vrp_mw']>0 and pc.get('centroid_dist_km') is not None and pc['centroid_dist_km']<=5 and d.get('dayflag')==0:
            rows.append((r['datetime_utc'][:16],r['sensor'],pc['vrp_mw'],pc.get('n_pixels'),pc['centroid_dist_km'],r.get('final_hotspot_lat'),r.get('final_hotspot_lon'),r.get('hotspot_lat'),r.get('hotspot_lon'),f))
print('total',tot,'dups',sum(1 for v in seen.values() if v>1))
import math
F=(-37.92974,-71.44814)
def hav(a1,o1,a2,o2):
    r=math.pi/180
    x=math.sin((a2-a1)*r/2)**2+math.cos(a1*r)*math.cos(a2*r)*math.sin((o2-o1)*r/2)**2
    return 2*6371*math.asin(math.sqrt(x))
rows.sort()
print(len(rows))
for x in rows:
    print(x[0],x[1],x[2],x[3],x[4],'fh',x[5],x[6],'dF %.3f'%hav(x[5],x[6],*F),'hs',x[7],x[8],x[9])
print('K<=1',sum(hav(x[5],x[6],*F)<=1 for x in rows))
# also check when duplicate: are dups differing?
