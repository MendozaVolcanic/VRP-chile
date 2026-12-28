"""Paso 0/1: rehace las grillas de cada pasada con 6 formas de armarla y guarda MIR, B21, TIR y las celdas alertadas."""
import os,sys,json,glob,re,pickle
os.environ["VRP_PROFILE"]="mirova_equivalent"
W='C:/vrp-trabajo/worktrees/s247-probe-bowtie/';sys.path[:0]=[W,W+'experiments/_s247_bowtie_modis']
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import evaluar as E,pipeline.mirova_v750_codigo as MV
from pipeline.process_modis import merge_mir_bands
UTM=MV.remuestrear_grilla;VRP=MV.vrp_mirova
FORMAS={'todos_m':('todos',0),'todos_g':('todos',1),'lat_g':('lat_anterior',1),'lat_m':('lat_anterior',0),'esp_g':('lat_siguiente',1),'ant_g':('anterior',1)}
def una(a):
    f,o,v=a;z=np.load(f);c=MV.FAMILIAS["MODIS"];g=MV.grilla_del_volcan(o["volcan"],paso_m=c["paso_m"],clave_roi=c["clave_roi"])
    q=E.quitar(z["lat_mxd03"],z["lon_mxd03"],z["linea"],g["epsg"]);q.update(E.quitar_por_latitud(z["lat_mxd03"],z["linea"]))
    mir=merge_mir_bands(z["b21"],z["b22"],True);ang={k:z[k] for k in("sensor_zenith","sensor_azimuth","solar_zenith","solar_azimuth")};out={}
    for n,(m,gr) in FORMAS.items():
        R=E.remuestrear_grados if gr else UTM;lat=np.where(q[m],np.nan,z["lat_mxd03"]);lon=z["lon_mxd03"]
        M,T=R(lat,lon,mir,z["b31"],g);M21,_=R(lat,lon,z["b21"],z["b31"],g);cap={}
        def esp(mm,al,*k,**kw):cap['al']=np.asarray(al,bool).copy();return VRP(mm,al,*k,**kw)
        MV.vrp_mirova=esp;MV.remuestrear_grilla=lambda *a,**k:(M,T)
        MV.calcular_vrp_granulo({"MIR":mir,"TIR":z["b31"]},lat,lon,ang,o["volcan"],v["vent_lat"],v["vent_lon"],v["inner_radius_km"],o["sensor"],grilla=g,familia="MODIS")
        al=cap.get('al');out[n]=dict(M=M.astype('f4'),M21=M21.astype('f4'),T=T.astype('f4'),al=np.argwhere(al) if al is not None else np.zeros((0,2),int))
    return o['id'],out
if __name__=='__main__':
    import yaml
    V={v["name"]:v for v in yaml.safe_load(open(W+"volcanoes.yaml",encoding="utf-8"))["volcanoes"]}
    O={o['id']:o for o in json.load(open(W+'experiments/_s248_fondo_modis/objetivos.json',encoding='utf-8'))}
    F={int(re.search(r'n_(\d+)',f)[1]):f for f in glob.glob('C:/vrp-trabajo/temporales/s248/m2025/**/n_*.npz',recursive=True)}
    with ProcessPoolExecutor(3) as ex:R=dict(ex.map(una,[(F[i],O[i],V[O[i]['volcan']]) for i in sorted(F)],chunksize=4))
    pickle.dump(R,open('C:/vrp-trabajo/temporales/s248/fondo/grillas.pkl','wb'));print('grillas',len(R),'de',len(O))
