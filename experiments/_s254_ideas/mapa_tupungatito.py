import sys,json,os
from pathlib import Path
import numpy as np, yaml, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=Path('.').resolve(); sys.path[:0]=[str(R),str(R/'experiments/_s244_landsat_termico')]
a='tupungatito_crater'; os.environ['S244_TMP']=f'C:/vrp-trabajo/temporales/s254_ideas/termico_{a}'
import comun
comun.AREAS={x['id']:x for x in yaml.safe_load((R/'config/laboratorio_nhi.yaml').read_text(encoding='utf-8'))['areas'] if x['id']==a}; comun.EPSG[a]=32619
from swir.lector_landsat import temperatura_brillo
from swir.termico_landsat import radiancia_trad
geo=comun.geometria(a)
use=[t for t in json.load(open(f'experiments/_s254_ideas/termico_{a}.json',encoding='utf-8'))['tomas'] if t['util'] and t['despejada']]
S=[]
for t in use:
    z=np.load(comun.TMP/'dia'/a/f"{t['id']}.npz"); tb=temperatura_brillo(radiancia_trad(z['trad']),*z['k'])-273.15
    m=np.isfinite(tb)&geo.anillo
    A=np.c_[np.ones(m.sum()),geo.z[m]/1000,geo.iluminacion(*z['sol'])[m]]
    c=np.linalg.lstsq(A,tb[m],rcond=None)[0]
    S.append(tb-(c[0]+c[1]*geo.z/1000+c[2]*geo.iluminacion(*z['sol'])))
S=np.array(S); med=np.nanmedian(S,0)
cy,cx=[int(round(v.mean())) for v in np.nonzero(geo.crater)]; h=33
w=med[cy-h:cy+h,cx-h:cx+h]
fig,ax=plt.subplots(figsize=(6,5)); im=ax.imshow(w,cmap='RdBu_r',vmin=-15,vmax=15,extent=[-h*30,h*30,-h*30,h*30])
ax.add_patch(plt.Circle((0,0),geo.radio_m,fill=False,lw=1.5,color='k')); fig.colorbar(im,label='°C sobre lo esperado (mediana de 15 tomas)')
ax.set_title('Tupungatito, Landsat térmico de día'); ax.set_xlabel('m al este del centro'); ax.set_ylabel('m al norte')
fig.tight_layout(); fig.savefig('experiments/_s254_ideas/tupungatito_termico.png',dpi=130)
yy,xx=np.unravel_index(np.nanargmax(np.where(geo.crater,med,-1e9)),med.shape); print('max en crater',round(float(med[yy,xx]),1),'px',(xx-cx)*30,'E',(cy-yy)*30,'N')
big=med[cy-h:cy+h,cx-h:cx+h]; print('píxeles de la ventana sobre 8 C:',int((big>8).sum()),'de',big.size,'; en el círculo:',int((med[geo.crater]>8).sum()),'de',int(geo.crater.sum()))
