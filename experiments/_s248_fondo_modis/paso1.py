"""Paso 1: que grilla da la radiancia caliente de MIROVA. SOLO meses impares, noche."""
import json,pickle,numpy as np
O={o['id']:o for o in json.load(open('C:/vrp-trabajo/worktrees/s247-probe-bowtie/experiments/_s248_fondo_modis/objetivos.json',encoding='utf-8'))}
R=pickle.load(open('C:/vrp-trabajo/temporales/s248/fondo/grillas.pkl','rb'))
for sat in('MODIS_TERRA','MODIS_AQUA'):
  for lo,hi in((0,35),(35,90)):
    S=[i for i in R if O[i]['mes']%2 and O[i]['luz']=='noche' and O[i]['sensor']==sat and lo<=O[i]['z']<hi];print(sat,lo,hi,'n',len(S))
    for n in R[S[0]]:
        N=[len(R[i][n]['al'])==O[i]['N'] for i in S];q=[]
        for i in S:
            d=R[i][n];h=d['M'][tuple(d['al'].T)].sum();q.append(abs(h/O[i]['H']-1))
        q=np.array(q);N=np.array(N);print(f"   {n:8s} mismo N {N.mean():.2f} | caliente igual 0,1 % {np.mean(N&(q<.001)):.2f}  0,5 % {np.mean(N&(q<.005)):.2f}  2 % {np.mean(N&(q<.02)):.2f}")
