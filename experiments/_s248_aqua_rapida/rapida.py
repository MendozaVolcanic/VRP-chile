import os,sys,glob,re,csv,datetime as D
os.environ["VRP_PROFILE"]="mirova_equivalent";W='C:/vrp-trabajo/worktrees/s248-modis/';sys.path.insert(0,W)
import numpy as np,yaml
import pipeline.mirova_v750_codigo as MV
from pipeline.process_modis import merge_mir_bands
V={v['name']:v for v in yaml.safe_load(open(W+'volcanoes.yaml',encoding='utf-8'))['volcanoes']};N={}
for f in glob.glob('C:/vrp-trabajo/temporales/s248/aqua/rec/**/a_*.npz',recursive=True):
    m=re.search(r'a_(\w+?)_A(\d{7})\.(\d{4})_(\w+)\.npz',f);N.setdefault((m[1],D.datetime.strptime(m[2]+m[3],'%Y%j%H%M')),{})[m[4]]=f
T=list(csv.DictReader(open('C:/vrp-trabajo/temporales/s248/aqua/tabla_viva.csv',encoding='utf-8-sig')))
nor=lambda s:re.sub(r'[^a-z]','',s.lower().replace('á','a').replace('é','e'));AL={'puyehuecordoncaulle':'PuyehueCordonCaulle','planchonpeteroa':'PlanchonPeteroa','nevadosdechillan':'NevadosDeChillan'}
C=T[0].keys();cf=next(c for c in C if 'fecha' in c.lower() and 'utc' in c.lower() or c.lower().startswith('fecha_sat'));cv=next(c for c in C if 'volcan' in c.lower());cs=next(c for c in C if 'sensor' in c.lower());cw=next(c for c in C if 'vrp' in c.lower());print(cf,cv,cs,cw)
I={}
for r in T:
    if r[cs].upper().startswith('MODIS'):I.setdefault(nor(r[cv]),[]).append((D.datetime.fromisoformat(r[cf][:19]),float(r[cw] or 0)))
def medir(f,v):
    z=np.load(f);o=V[v];r=MV.calcular_vrp_granulo({"MIR":merge_mir_bands(z['b21'],z['b22'],True),"TIR":z['b31']},z['lat_mxd03'],z['lon_mxd03'],{k:z[k] for k in('sensor_zenith','sensor_azimuth','solar_zenith','solar_azimuth')},v,o['vent_lat'],o['vent_lon'],o['inner_radius_km'],'MODIS_AQUA',familia='MODIS',linea0=int(z['linea'][0,0])) or {};return r.get('vrp_mw') or 0.
ok=lambda a,m:abs(a-m)<=max(.01*m,.01)
R=[]
for (v,t),d in sorted(N.items(),key=lambda x:x[0][1]):
    q=[w for h,w in I.get(nor(v),[]) if abs((h-t).total_seconds())<=240];x={k:medir(f,v) for k,f in d.items()};cor=rad=None
    if len(d)==2:
        a,b=np.load(d['rapida']),np.load(d['definitiva'])
        if a['b22'].shape==b['b22'].shape and a['fila0']==b['fila0'] and a['col0']==b['col0']:
            cor=np.nanmedian(MV._haversine(a['lat_mxd03'],a['lon_mxd03'],0,0)*0+1000*6371*np.hypot(np.radians(a['lat_mxd03']-b['lat_mxd03']),np.radians(a['lon_mxd03']-b['lon_mxd03'])*np.cos(np.radians(b['lat_mxd03']))));rad=np.nanmax(abs(a['b22']/b['b22']-1))
        else:cor='otro recorte'
    R.append((v,t,q[0] if q else None,x,cor,rad))
    if max(x.values())>0 or (q and q[0]>0):print(v[:12],t,'MIROVA',q[0] if q else '-',{k:round(w,2) for k,w in x.items()},'corrida m',cor if isinstance(cor,str) or cor is None else round(float(cor),1),'radiancia dif max',None if rad is None else f'{rad:.1e}')
A=[r for r in R if r[2] and len(r[3])==2];print('ALERTAS con las dos',len(A),'calza rapida',sum(ok(r[3]['rapida'],r[2]) for r in A),'definitiva',sum(ok(r[3]['definitiva'],r[2]) for r in A))
A=[r for r in R if r[2] and 'rapida' in r[3]];print('ALERTAS con rapida',len(A),'calza',sum(ok(r[3]['rapida'],r[2]) for r in A))
B=[r for r in R if len(r[3])==2 and isinstance(r[4],np.floating)];print('pares',len(B),'corrimiento m mediana y rango',np.round(np.percentile([r[4] for r in B],[0,50,100]),1),'radiancia dif max',max(r[5] for r in B) if B else None)
