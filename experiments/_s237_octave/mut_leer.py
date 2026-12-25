import json,sys; import numpy as np; from scipy.io import loadmat
ind=json.load(open('port_resultados.json'))
for m in ('k1','dia','pase2','halo','reflejo'):
    r={}
    for l in ('VIIRS750_0','MODIS_0','VIIRS375_0'):
        s=loadmat(f'mut/{m}/sal/{l}_sal.mat'); a=v=0
        for x in ind:
            if x['lote']!=l: continue
            k=x['k']; q=sorted({int(i) for i in np.asarray(s['ALE'][k,0]).ravel()})
            if q!=x['alertas']: a+=1
            elif q and s['MASC_IGUAL'][k,0]!=1: v+=1
        r[l]=(a,v)
    print(m,'escenas con alertas distintas, con máscara de fondo distinta:',r)
