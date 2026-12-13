import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import sys,io,os,json,csv,math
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
tu=Transformer.from_crs(4326,32719,always_xy=True); ti=Transformer.from_crs(32719,4326,always_xy=True)
g=via.grilla_del_volcan('Callaqui',paso_m=375.0)
print({k:g[k] for k in g})
res={}
for etq,pt in (('yaml_-37.92',(-37.92,-71.45)),('yaml_-37.93',(-37.93,-71.45))):
    b=via.caja_v375(g,pt[0],pt[1])
    f,c=np.where(b==2)
    xs=g['ul_x']+375*(c+.5); ys=g['ul_y']-375*(f+.5)
    lo,la=ti.transform(xs,ys)
    d=hav(la,lo,*F)
    print(etq,'celdas',len(xs),'centro caja lat/lon',la.mean(),lo.mean(),'F a centro caja km',float(hav(la.mean(),lo.mean(),*F)),'celdas a <=1 km de F',int((d<=1).sum()),'min d',d.min())
    res[etq]=(xs,ys,la,lo,d)
# observed cell centers: map each observed pos to cell index
obs=[(-37.9289,-71.44854),(-37.92882,-71.4528),(-37.93739,-71.44669)]
for o in obs:
    x,y=tu.transform(o[1],o[0])
    j=(x-g['ul_x'])/375-0.5; i=(g['ul_y']-y)/375-0.5
    print('obs',o,'frac cell idx col %.3f row %.3f'%(j,i))
    for etq in res:
        xs,ys,la,lo,d=res[etq]
        print('  en caja',etq, bool(np.any(np.hypot(xs-x,ys-y)<1)))
