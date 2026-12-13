import pandas as pd,numpy as np
S='D:/vrp-trabajo/temporales/s222/preliminares/salidas/'
R=pd.read_csv(S+'resumen_volcan.csv');R=R[R.grupo=='preliminar'].set_index('volcan')
M=pd.read_csv('v10_noches.csv').set_index('vol')
c=pd.DataFrame({'mi_pub':M.pub_records,'au_pub':R.publicadas,'mi_noches_pub':M.pub_noches,'au_noches_pub':R.noches_pub,'mi_noches_val':M.noches_validas,'au_noches_val':R.noches_validas,'mi_pas':M.pasadas_validas,'au_pas':R.pasadas_validas}).fillna(0)
c['dif']=(c.mi_pub!=c.au_pub)|(c.mi_noches_pub!=c.au_noches_pub)|(c.mi_noches_val!=c.au_noches_val)|(c.mi_pas!=c.au_pas)
print(c[c.dif].to_string() if c.dif.any() else 'resumen por volcan: pasadas validas, noches validas, publicadas y noches publicadas IGUALES en los 42')
# agua
D=pd.read_csv(S+'det_publicadas.csv');D=D[D.grupo=='preliminar']
print('autor agua:',int(D.sobre_agua.sum()),'mi:',int(pd.read_pickle('v09_P.pkl').sobre_agua.sum()))
a=D.groupby('volcan').sobre_agua.sum(); m=pd.read_pickle('v09_P.pkl').groupby('vol').sobre_agua.sum()
print(pd.concat([a,m],axis=1).query('sobre_agua>0 or `0`>0') if False else (a[a>0]).to_dict(), (m[m>0]).to_dict())
# fuentes
F=pd.read_csv(S+'fuentes.csv');F=F[F.grupo=='preliminar']
mf=pd.read_csv('v07_fuentes_agua.csv')
x=F.groupby('volcan').noches.max().rename('autor_max_noches').to_frame().join(mf.groupby('vol').noches.max().rename('mio_max_noches'),how='outer').fillna(0)
x['dif']=x.autor_max_noches-x.mio_max_noches
print(x[x.dif!=0].to_string())
# cenit: mi tabla vs autor, ver coherencia
