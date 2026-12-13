import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import numpy as np,sys,io
from PIL import Image
from scipy import ndimage as ndi
from pyproj import Transformer
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
im=np.array(Image.open('p4_300.png').convert('L'))<128   # 300 dpi
s=1.5
# símbolo: ventana alrededor de (800,1040)@200dpi
x0,x1,y0,y1=[int(v*s) for v in (770,835,1015,1065)]
reg=im[y0:y1,x0:x1]
for k in (1,3,5):
    op=ndi.binary_opening(reg,structure=np.ones((k,k))) if k>1 else reg
    lab,n=ndi.label(op)
    big=max(range(1,n+1),key=lambda i:(lab==i).sum())
    ys,xs=np.where(lab==big)
    print('opening',k,'px',len(ys),'centroide(200dpi) x %.1f y %.1f'%((xs.mean()+x0)/s,(ys.mean()+y0)/s),'bbox centro x %.1f y %.1f'%(((xs.min()+xs.max())/2+x0)/s,((ys.min()+ys.max())/2+y0)/s))
# calibración con mis etiquetas (200dpi)
lat_x={55:717.6,60:1291.8}
lon_y={20:416.1,25:879.7,30:1340.1,35:1802.3}
def conv(x,y):
    px_min=(lat_x[60]-lat_x[55])/5
    lat=-(37+(55+(x-lat_x[55])/px_min)/60)
    yl=np.array(list(lon_y.values()));ml=np.array(list(lon_y.keys()),float)
    b,c=np.polyfit(yl,ml,1)
    lon=-(71+(b*y+c)/60)
    res=ml-(b*yl+c)
    return lat,lon,res
for etq,(x,y) in (('centroide k5',None),) if False else ():
    pass
import itertools
print('---')
from pyproj import Transformer
p56=Transformer.from_crs(4248,4326,always_xy=True)
for nom,(x,y) in (('centroide opening5',(798.7,1036.9)),('bbox',(797.7,1037.7)),('autor',(799.8,1040.3))):
    la,lo,res=conv(x,y)
    lo2,la2=p56.transform(lo,la)
    print(nom,'G_WGS84 %.5f %.5f'%(la,lo),'G_PSAD56->WGS84 %.5f %.5f'%(la2,lo2),'res lon etiquetas (min)',np.round(res,3))
# distancia entre mis G y G del autor
def hav(a1,o1,a2,o2):
    r=np.pi/180;x=np.sin((a2-a1)*r/2)**2+np.cos(a1*r)*np.cos(a2*r)*np.sin((o2-o1)*r/2)**2
    return 2*6371*np.arcsin(np.sqrt(x))
la,lo,_=conv(798.7,1036.9)
print('mi G_WGS84 vs autor G_WGS84 km',hav(la,lo,-37.92899,-71.44611))
# Efecto del "residuo" de etiquetas: usar solo las 2 etiquetas de lon más cercanas (25' y 30')
yl=[879.7,1340.1]; b=5/(yl[1]-yl[0]); 
lo=-(71+(25+ b*(1036.9-879.7))/60); print('lon con solo 25 y 30:',lo)
# grilla: línea de gridline E=285000 en y_pix? la línea horizontal junto al símbolo
