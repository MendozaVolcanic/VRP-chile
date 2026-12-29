"""D43 sin NASA, en 7 volcanes que no se usaron para hallarla. Uso: python caja_ajena.py VRP_GLOBAL_ARCHIVE_2025.csv (archivo publico, OSF zm62w)
Prediccion escrita antes de contar: las alertas debiles de una celda de MIROVA de noche
caen en columnas y filas 60 a 73 (fila contada desde el norte) y casi ninguna en 59 o 74. La caja de los 42 hoy es 61 a 73 por 60 a 72: si fuera la de
MIROVA, la columna 60 y la fila 73 estarian tan vacias como la 59 y la 74."""
import pandas as pd,numpy as np,collections as C,sys
from pyproj import Transformer
F=sys.argv[1]
d=pd.read_csv(F,encoding='latin-1',usecols=['Dayflag','Resolution','Npix','Tot_Lmir_hot','Tot_Lmir_bk','VRP','LAT','LON','Volc_Name','Volc_LAT','Volc_LON'])
d=d[(d.Dayflag==0)&(d.Npix==1)]
AJ=('Ubinas','Misti, El','Sabancaya','Cotopaxi','Tungurahua','Sangay','Reventador');ON=('Isluga','Lastarria','Copahue','Villarrica','Llaima')
def celdas(a,paso):
    la,lo=a.Volc_LAT.iloc[0],a.Volc_LON.iloc[0];ep=(32700 if la<0 else 32600)+int((lo+180)//6)+1
    t=Transformer.from_crs(4326,ep,always_xy=True);x0,y0=t.transform(lo,la);y0-=1;X,Y=t.transform(a.LON.to_numpy(),a.LAT.to_numpy())
    n=int(50000//paso)+1;c=np.rint((X-x0+25000)/paso).astype(int);k=np.rint((Y-y0+25000)/paso).astype(int);return n-1-k,c,n
def ver(vols,res,lado,tope):
    H=np.zeros((2,24),int);tot=0;dentro=C.Counter()
    for v in vols:
        a=d[(d.Volc_Name==v)&(d.Resolution==res)&(d.VRP<tope*1e6)]
        if not len(a):continue
        f,c,n=celdas(a,float(res));i,j=lado;m=(np.abs(f-(i+j)/2)<9)&(np.abs(c-(i+j)/2)<9);f,c=f[m],c[m];tot+=m.sum()
        for z,(u,w) in enumerate(((c,f),(f,c))):
            ok=(w>=i)&(w<=j)                      # la otra coordenada dentro de la caja
            for q in u[ok]:
                if i-5<=q<=j+5:H[z,q-(i-5)]+=1
        dentro[v]=(int(((f>=i)&(f<=j)&(c>=i)&(c<=j)).sum()),len(f))
    r=range(lado[0]-5,lado[1]+6);print(f'{res} m, una celda, menos de {tope} MW, total cerca {tot}',dict(dentro))
    print('   indice  ',' '.join(f'{q:4d}' for q in r));print('   columnas',' '.join(f'{x:4d}' for x in H[0][:len(r)]));print('   filas   ',' '.join(f'{x:4d}' for x in H[1][:len(r)]))
print('AJENOS');ver(AJ,375,(60,73),.1);ver(AJ,375,(60,73),.05)
for v in AJ:ver((v,),375,(60,73),.1)
ver(AJ,1000,(23,27),2)
print('CONTROL, los de aqui');ver(ON,375,(60,73),.1)
