import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v02_clasificar import *
res=pd.read_pickle('v02.pkl')
rows=[]
for _,x in res.iterrows():
    fam=FAM[x['b']]; G=geom(x.vol,fam); g=G['g']; cfg=M.FAMILIAS[fam]; vl,vo,inner=VENT[x.vol]
    r=record_de(x.vol,x.sensor,x['dt'])[0]; roi=r['diag_codigo_mirova']['roi']
    if fam=='VIIRS375': mine=M.caja_v375(g,vl,vo,lado_sensible=cfg['lado_sensible'],half_roi1_m=cfg['roi1_half_m']); defb=M.caja_roi('def',n=g['n'],lado_sensible=7,lado_anillo=21,paso_m=g['paso'])
    else:
        mine=M.caja_roi(roi,n=g['n'],celda_crater=G['c'],inner_km=inner,lado_sensible=cfg['lado_sensible'],lado_anillo=cfg['lado_anillo'],paso_m=g['paso'],pos_centro=G['p0'])
        defb=M.caja_roi('def',n=g['n'],celda_crater=G['c'],inner_km=inner,lado_sensible=cfg['lado_sensible'],lado_anillo=cfg['lado_anillo'],paso_m=g['paso'])
    ann=(np.abs(G['d0']-x.mir_dist)<=G['paso']+1e-9)
    rows.append(dict(vol=x.vol,b=x['b'],dt=x['dt'],K=x.K,mw=x.mw,d=x.mir_dist,roi=roi,ring=int(ann.sum()),ring_en_mia2=int((ann&(mine==2)).sum()),ring_en_def2=int((ann&(defb==2)).sum()),ring_solo_def2=int((ann&(defb==2)&(mine!=2)).sum())))
o=pd.DataFrame(rows); pd.set_option('display.width',200)
print(o[(o.K=='K4')].to_string())
print(o[(o.ring_en_mia2==0)&(o.K!='K1')].to_string())
print('Cajas: (def 7x7 en celda n//2 =',33,'V750). V375 "def" aqui no se usa en produccion; solo comparacion.')
