import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v02_clasificar import *
u=cargar_unidades(); d=u[u.cat.isin(['D1a','D1b'])&u.ocr.notna()].reset_index(drop=True)
print(len(d),'de 69 con fila OCR ademas de la tabla')
rows=[]
for _,x in d.iterrows():
    tipo,mw,dist=x.ocr.split('|'); dist=float(dist)
    y=x.copy(); y['mir_dist']=dist
    a=clasificar(x); b=clasificar(y)
    rows.append(dict(vol=x.vol,b=x['b'],dt=x['dt'],mw_tab=x.mir_mw,d_tab=x.mir_dist,mw_ocr=float(mw),d_ocr=dist,dif=round(abs(dist-x.mir_dist),2),paso=a['paso'],K_tabla=a['K'],K_ocr=b['K']))
r=pd.DataFrame(rows); pd.set_option('display.width',200)
print(r.to_string()); print('cambian de clase con la distancia OCR:',(r.K_tabla!=r.K_ocr).sum())
