import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import json,sys,io
from datetime import datetime,timedelta
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from scipy.stats import fisher_exact
B=_B+'datos/'
def noche(s): return (datetime.strptime(s[:16],"%Y-%m-%d %H:%M")-timedelta(hours=12)).date()
val=set();seen=set();det=set();allnoches=set()
for f in ('historia_34','sombra_34'):
    for r in json.load(open(B+f+'_Callaqui.json',encoding='utf-8'))['records']:
        k=(r['sensor'],r['datetime_utc'][:16])
        if k in seen: continue
        seen.add(k)
        s=r['sensor']
        if s.startswith('MODIS') or s.endswith('_750'): continue
        d=r.get('diag_codigo_mirova') or {}
        if d.get('dayflag')==0:
            allnoches.add(noche(r['datetime_utc']))
            if d.get('motivo_vacio') is None: val.add(noche(r['datetime_utc']))
print('noches V375 nocturnas con record',len(allnoches),'validas',len(val))
V={12,1,2,3}
vv=sum(n.month in V for n in val);vr=len(val)-vv
D=[date for date in [datetime.strptime(x,'%Y-%m-%d').date() for x in ['2025-04-03','2025-12-06','2026-01-19','2026-01-20','2026-01-23','2026-01-27','2026-01-30','2026-08-28']]]
print('verano',vv,'resto',vr,'detveran',sum(n.month in V for n in D))
print('Fisher 8 det',fisher_exact([[6,vv-6],[2,vr-2]]))
print('Fisher episodios (4)',fisher_exact([[2,vv-2],[2,vr-2]]))
# noches validas por mes
from collections import Counter
c=Counter((n.year,n.month) for n in val); print(sorted(c.items()))
# detecciones en las 8 noches: ¿todas las noches válidas en 19-30 ene 2026 y cuántas?
ene=[n for n in val if datetime(2026,1,19).date()<=n<=datetime(2026,1,30).date()]
print('noches validas 19-30 ene 2026',len(ene))
