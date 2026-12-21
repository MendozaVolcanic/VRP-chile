"""Clasificacion K1..K7 reimplementada por el verificador. No usa ni lee los guiones de fn69/scripts."""
import sys, io, math, json
sys.path.insert(0, r'C:\vrp-trabajo\temporales\s230\discrepancias\main')
import numpy as np, pandas as pd, yaml
from v00_cargar import *
import pipeline.mirova_v750_codigo as M

Y=yaml.safe_load(open(MAIN+r'\volcanoes.yaml',encoding='utf-8'))['volcanoes']
VENT={v['name']:(v['vent_lat'],v['vent_lon'],v.get('inner_radius_km')) for v in Y if 'vent_lat' in v}
FAM={'MODIS':'MODIS','VIIRS375':'VIIRS375','VIIRS750':'VIIRS750'}
_g={}
def grilla(vol,fam):
    k=(vol,fam)
    if k not in _g:
        cfg=M.FAMILIAS[fam]
        _g[k]=M.grilla_del_volcan(vol,paso_m=cfg['paso_m'],clave_roi=cfg['clave_roi'])
    return _g[k]

def geom(vol,fam):
    g=grilla(vol,fam); vl,vo,inner=VENT[vol]
    pv=M.posicion_de(g,vl,vo); p0=M.posicion_centro_grilla(g)
    c=(int(round(pv[0])),int(round(pv[1])))
    paso=g['paso']/1000.0
    n=g['n']
    ff,kk=np.indices((n,n))
    d0=np.hypot(ff-p0[0],kk-p0[1])*paso            # dist. desde (X0,Y0) de todas las celdas
    dv=np.hypot(ff-pv[0],kk-pv[1])*paso            # dist. desde el crater
    w=np.zeros((n,n),bool); w[max(c[0]-3,0):c[0]+4,max(c[1]-3,0):c[1]+4]=True
    return dict(g=g,pv=pv,p0=p0,c=c,paso=paso,n=n,d0=d0,dv=dv,w7=w,inner=inner,
                d_vent_X0=float(np.hypot(pv[0]-p0[0],pv[1]-p0[1])*paso))

def clasificar(x, umbral_hi=0.75, umbral_lo=0.40):
    fam=FAM[x['b']]; G=geom(x.vol,fam)
    r=record_de(x.vol,x.sensor,x['dt'])[0]; dg=r['diag_codigo_mirova']
    paso=G['paso']; dm=float(x.mir_dist)
    cd=dg.get('s1',{}).get('celda_decisiva')
    out=dict(vol=x.vol,sensor=x.sensor,b=x['b'],dt=x['dt'],mw=x.mir_mw,mir_dist=dm,npix=int(x.npix),
             margen=None if cd is None else cd['margen'])
    w=G['w7']; d7=G['d0'][w]
    out.update(d7_min=float(d7.min()),d7_max=float(d7.max()),paso=paso,d_vent_X0=G['d_vent_X0'])
    ann=(np.abs(G['d0']-dm)<=paso+1e-9)
    out['ann_total']=int(ann.sum()); out['ann_en7x7']=int((ann&w).sum())
    ann_ext=ann&(~np.isnan(G['d0']))
    # celda decisiva
    if cd:
        dcd=float(np.hypot(cd['fila']-G['p0'][0],cd['col']-G['p0'][1])*paso)
        out['d_dec_X0']=dcd; out['dec_compat']=abs(dcd-dm)<=paso+1e-9
        out['dec_en_celda_crater_win']=bool(w[cd['fila'],cd['col']])
    else:
        out['d_dec_X0']=None; out['dec_compat']=None
    # K2
    compat_px=False; dpx=[]
    for p in r['anomaly_pixels']:
        dd=float(np.hypot(p['fila']-G['p0'][0],p['col']-G['p0'][1])*paso); dpx.append(round(dd,2))
        if abs(dd-dm)<=paso+1e-9: compat_px=True
    out['px_d0']=dpx; out['k2_compat']=compat_px
    # K3
    k3=[]
    if dg.get('motivo_vacio'): k3.append('motivo:'+str(dg['motivo_vacio']))
    if cd is None: k3.append('sin_celda_decisiva')
    for k in ('px_saturados_crater','px_mir_invalido_crater','px_mir_hueco_crater','px_tir_hueco_crater','px_bowtie_crater'):
        v=dg.get(k)
        if v: k3.append(f'{k}={v}')
    if dg.get('crater_sin_posicion'): k3.append('crater_sin_posicion')
    out['k3']=';'.join(k3)
    out['contadores_presentes']='crater_sin_posicion' in dg
    out['csd']=dg.get('celdas_sin_dato'); out['perfil']=r['regimen'].get('perfil')
    # clase
    mw=float(x.mir_mw)
    if x.b=='VIIRS375' and mw<=0.05+1e-12: k='K1'
    elif x['cat']=='D1a' and compat_px: k='K2'
    elif k3: k='K3'
    elif not (d7.min()-paso-1e-9 <= dm <= d7.max()+paso+1e-9): k='K4'
    else:
        m=cd['margen']
        if m>=umbral_hi: k='K5'
        elif m>=umbral_lo: k='K6'
        else: k='K7'
        if k=='K5':
            # K5z: celda decisiva en zona 1 y margen contra u2 >=1
            if cd['zona']==1:
                p=dg['s1']['pasada%d'%cd['pase']]
                m2=min(cd['c_nti']/p['u_nti2'],cd['c_eti']/p['u_eti2'])
                out['k5z_m2']=m2
                if m2>=1: k='K5z'
    out['K']=k; out['cat']=x['cat']
    return out

if __name__=='__main__':
    sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
    u=cargar_unidades(); d=u[u.cat.isin(['D1a','D1b'])].reset_index(drop=True)
    res=pd.DataFrame([clasificar(x) for _,x in d.iterrows()])
    res.to_pickle('v02.pkl')
    pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
    print(res.K.value_counts().sort_index())
    print(res[['vol','sensor','dt','cat','mw','mir_dist','margen','K','d7_min','d7_max','ann_total','ann_en7x7','d_dec_X0','dec_compat','k2_compat','k3']].to_string())
    res.drop(columns=['px_d0']).to_csv('v02_clasificacion.csv',index=False)
