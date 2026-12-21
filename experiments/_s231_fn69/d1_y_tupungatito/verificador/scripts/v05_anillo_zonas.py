import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v02_clasificar import *
res=pd.read_pickle('v02.pkl')
rows=[]
for _,x in res.iterrows():
    fam=FAM[x['b']]; G=geom(x.vol,fam); g=G['g']; cfg=M.FAMILIAS[fam]
    vl,vo,inner=VENT[x.vol]
    r=record_de(x.vol,x.sensor,x['dt'])[0]; roi=r['diag_codigo_mirova']['roi']
    if fam=='VIIRS375': box=M.caja_v375(g,vl,vo,lado_sensible=cfg['lado_lado'] if False else cfg['lado_sensible'],half_roi1_m=cfg['roi1_half_m'])
    else:
        box=M.caja_roi(roi if roi!='def' or True else 'def',n=g['n'],celda_crater=G['c'],inner_km=inner,lado_sensible=cfg['lado_sensible'],lado_anillo=cfg['lado_anillo'],paso_m=g['paso'],pos_centro=G['p0'])
    ann=(np.abs(G['d0']-x.mir_dist)<=G['paso']+1e-9)
    z=box[ann]; 
    rows.append(dict(vol=x.vol,b=x['b'],dt=x['dt'],K=x.K,cat=x['cat'],mw=x.mw,d=x.mir_dist,roi=roi,ann=int(ann.sum()),z2=int((z==2).sum()),z1=int((z==1).sum()),z0=int((z==0).sum()),
        z2_en7=int(((box==2)&ann&G['w7']).sum()),en7=int((ann&G['w7']).sum()),box2=int((box==2).sum()),box2_dentro7=int(((box==2)&G['w7']).sum()),margen=x.margen,dec_compat=x.dec_compat))
df=pd.DataFrame(rows); pd.set_option('display.width',250)
print(df.to_string())
df.to_pickle('v05.pkl')
