import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import sys,io,json,math
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
import numpy as np
from pyproj import Transformer
B=_B+''
sys.path.insert(0,B+'datos/repo')
from pipeline import mirova_v750_codigo as via
F=(-37.92974,-71.44814)
def hav(a1,o1,a2,o2):
    r=np.pi/180;a1,o1,a2,o2=map(np.asarray,(a1,o1,a2,o2))
    x=np.sin((a2-a1)*r/2)**2+np.cos(a1*r)*np.cos(a2*r)*np.sin((o2-o1)*r/2)**2
    return 2*6371*np.arcsin(np.sqrt(x))
# observadas
seen=set();P=[]
for f in ('historia_34','sombra_34'):
    for r in json.load(open(B+f'datos/{f}_Callaqui.json',encoding='utf-8'))['records']:
        k=(r['sensor'],r['datetime_utc'][:16])
        if k in seen: continue
        seen.add(k)
        pc=r.get('primary_cluster') or {}; d=r.get('diag_codigo_mirova') or {}
        if pc.get('vrp_mw',0)>0 and pc.get('centroid_dist_km') is not None and pc['centroid_dist_km']<=5 and d.get('dayflag')==0:
            s=r['sensor']; fam='MODIS' if s.startswith('MODIS') else ('V750' if s.endswith('_750') else 'V375')
            P.append((fam,r['final_hotspot_lat'],r['final_hotspot_lon']))
fams=[p[0] for p in P]; la=np.array([p[1] for p in P]); lo=np.array([p[2] for p in P])
dF=hav(la,lo,*F); obs_d=np.median(dF); obs_k=int((dF<=1).sum())
print('n',len(P),'obsD',obs_d,'K',obs_k)
tu=Transformer.from_crs(4326,32719,always_xy=True); ti=Transformer.from_crs(32719,4326,always_xy=True)
def cajas(ventlat):
    out={}
    for fam,paso,ls,la_ in (('V750',750.,7,21),('MODIS',1000.,5,15),('V375',375.,13,None)):
        g=via.grilla_del_volcan('Callaqui',paso_m=paso)
        b=via.caja_v375(g,ventlat,-71.45) if fam=='V375' else via.caja_roi('def',n=g['n'],lado_sensible=ls,lado_anillo=la_,paso_m=paso)
        f,c=np.where(b==2)
        out[fam]=(g['ul_x']+paso*(c+.5),g['ul_y']-paso*(f+.5),paso)
    return out
rng=np.random.default_rng(1)
NS=10000
def sim(cj,cuant,sitios=None):
    Ds=[];Ks=[]
    for _ in range(NS):
        if sitios is None: unidades=fams
        else: unidades=sitios
        xs=[];ys=[]
        for fam in unidades:
            cx,cy,p=cj[fam]
            if cuant:
                i=rng.integers(len(cx)); xs.append(cx[i]); ys.append(cy[i])
            else:
                i=rng.integers(len(cx)); xs.append(cx[i]+rng.uniform(-p/2,p/2)); ys.append(cy[i]+rng.uniform(-p/2,p/2))
        l_o,l_a=ti.transform(np.array(xs),np.array(ys))
        d=hav(l_a,l_o,*F); Ds.append(np.median(d)); Ks.append(int((d<=1).sum()))
    return np.array(Ds),np.array(Ks)
def rep(nom,D,K,od,ok):
    print(f'{nom}: D mediana sim {np.median(D):.3f} p_D {(np.sum(D<=od)+1)/(NS+1):.4f}; K mediana {np.median(K):.0f} p99 {np.percentile(K,99):.0f} p_K(>=obs {ok}) {(np.sum(K>=ok)+1)/(NS+1):.4f}')
for etq,vl in (('caja yaml -37.92 (autor)',-37.92),('caja yaml -37.93 (vigente al procesar)',-37.93)):
    cj=cajas(vl)
    D,K=sim(cj,False); rep('N1 por pasada continuo, '+etq,D,K,obs_d,obs_k)
    D,K=sim(cj,True); rep('N1 por pasada cuantizado a centros, '+etq,D,K,obs_d,obs_k)
    # sitios distintos: agrupa posiciones iguales (redondeo 4 decimales)
    sit={}
    for f_,a,o in zip(fams,la,lo): sit.setdefault((f_,round(a,3),round(o,3)),(f_,a,o))
    sl=list(sit.values()); sf=[s[0] for s in sl]; sd=hav(np.array([s[1] for s in sl]),np.array([s[2] for s in sl]),*F)
    od=np.median(sd); ok=int((sd<=1).sum())
    print('  sitios distintos',len(sl),'dF',np.round(sorted(sd),3),'obsD',round(float(od),3),'K',ok)
    D,K=sim(cj,True,sf); rep('N1 por SITIO distinto cuantizado, '+etq,D,K,od,ok)
    D,K=sim(cj,False,sf); rep('N1 por SITIO distinto continuo, '+etq,D,K,od,ok)
    # solo V375
    s375=[s for s in sl if s[0]=='V375']; d375=hav(np.array([s[1] for s in s375]),np.array([s[2] for s in s375]),*F)
    cx,cy,p=cj['V375']; l_o,l_a=ti.transform(cx,cy); dd=hav(l_a,l_o,*F)
    from math import comb
    q=float((dd<=1).mean()); n=len(s375); k=int((d375<=1).sum())
    print('  V375 sitios',n,'a<=1km',k,'q celdas<=1km',round(q,3),'P(binom>=k)',sum(comb(n,j)*q**j*(1-q)**(n-j) for j in range(k,n+1)))
