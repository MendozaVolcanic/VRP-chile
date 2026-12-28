"""EXPLORA (2026, no decide): fondo de MODIS con otra banda. Noche, z<35, MIROVA>=0.5, triangulos en grados."""
import os,sys,json,glob,re
os.environ["VRP_PROFILE"]="mirova_equivalent"
W='C:/vrp-trabajo/worktrees/s247-probe-bowtie/';sys.path[:0]=[W,W+'experiments/_s247_bowtie_modis']
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import evaluar as E,pipeline.mirova_v750_codigo as MV
from pipeline.process_modis import merge_mir_bands
O={o['id']:o for o in json.load(open(W+'experiments/_s247_bowtie_modis/objetivos.json',encoding='utf-8'))}
def una(a):
    f,o,v=a;z=np.load(f);c=MV.FAMILIAS["MODIS"];g=MV.grilla_del_volcan(o["volcan"],paso_m=c["paso_m"],clave_roi=c["clave_roi"])
    q=E.quitar_por_latitud(z["lat_mxd03"],z["linea"])["lat_anterior"];lat=np.where(q,np.nan,z["lat_mxd03"]);lon=z["lon_mxd03"]
    b22=merge_mir_bands(z["b21"],z["b22"],True);ang={k:z[k] for k in("sensor_zenith","sensor_azimuth","solar_zenith","solar_azimuth")}
    M22,T=E.remuestrear_grados(lat,lon,b22,z["b31"],g);M21,_=E.remuestrear_grados(lat,lon,z["b21"],z["b31"],g)
    cap={}
    orig=MV.vrp_mirova
    def esp(m,al,*k,**kw):
        cap['al']=np.asarray(al,bool).copy();return orig(m,al,*k,**kw)
    MV.vrp_mirova=esp;MV.remuestrear_grilla=lambda *a,**k:(M22,T)
    MV.calcular_vrp_granulo({"MIR":b22,"TIR":z["b31"]},lat,lon,ang,o["volcan"],v["vent_lat"],v["vent_lon"],v["inner_radius_km"],o["sensor"],grilla=g,familia="MODIS")
    al=cap.get('al')
    if al is None or not al.any():return None
    H22,H21=M22[al].sum(),M21[al].sum();r={}
    B22,B21=orig(M22,al)["L_bk"],orig(M21,al)["L_bk"]
    for n,(h,b) in {'H22-B22 hoy':(H22,B22),'H22-B21':(H22,B21),'H21-B21':(H21,B21),'H21-B22':(H21,B22),'H22-B(21+22)/2':(H22,(B21+B22)/2)}.items():r[n]=18.9*(h-b)
    return o['id'],int(al.sum()),r
if __name__=='__main__':
    import yaml
    V={v["name"]:v for v in yaml.safe_load(open(W+"volcanoes.yaml",encoding="utf-8"))["volcanoes"]}
    F={int(re.search(r'n_(\d+)',f)[1]):f for f in glob.glob('C:/vrp-trabajo/temporales/s248/modis/**/n_*.npz',recursive=True)}
    S=[(F[i],O[i],V[O[i]["volcan"]]) for i in F if O[i]['luz']=='noche' and O[i]['mirova_mw']>=.5 and O[i]['z']<35]
    with ProcessPoolExecutor(3) as ex:R=[r for r in ex.map(una,S,chunksize=4) if r]
    for sat in('MODIS_TERRA','MODIS_AQUA'):
        X=[r for r in R if O[r[0]]['sensor']==sat];print(sat,'n',len(X))
        for k in X[0][2]:
            q=np.array([r[2][k]/O[r[0]]['mirova_mw'] for r in X]);print(f'   {k:16s} a 1 % {np.mean(abs(q-1)<.01):.2f} a 3 % {np.mean(abs(q-1)<.03):.2f} |ln| {np.median(abs(np.log(np.clip(q,.01,None)))):.3f} razon {np.median(q):.3f}')
