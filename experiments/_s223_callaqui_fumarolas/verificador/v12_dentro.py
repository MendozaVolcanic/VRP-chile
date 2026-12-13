import os as _os; _B = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))).replace('\\', '/') + '/'  # al subir al repo: ruta relativa a esta carpeta
import sys,io,csv,numpy as np
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from pyproj import Transformer
B=_B+''
sys.path.insert(0,B+'datos/repo')
from pipeline import mirova_v750_codigo as via
tu=Transformer.from_crs(4326,32719,always_xy=True)
box={}
for fam,paso,ls,la_ in (('V750',750.,7,21),('MODIS',1000.,5,15),('V375',375.,13,None)):
    g=via.grilla_del_volcan('Callaqui',paso_m=paso)
    b=via.caja_v375(g,-37.93,-71.45) if fam=='V375' else via.caja_roi('def',n=g['n'],lado_sensible=ls,lado_anillo=la_,paso_m=paso)
    box[fam]=(g,b)
for r in csv.DictReader(open(B+'salidas/pasadas_callaqui.csv',encoding='utf-8')):
    if r['publicada']!='1': continue
    fam=r['familia']; g,b=box[fam]; x,y=tu.transform(float(r['lon']),float(r['lat']))
    j=int(np.floor((x-g['ul_x'])/g['paso'])); i=int(np.floor((g['ul_y']-y)/g['paso']))
    print(r['datetime_utc'],fam,'celda',i,j,'zona',b[i,j])
