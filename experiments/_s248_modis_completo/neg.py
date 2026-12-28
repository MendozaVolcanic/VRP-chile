import os,sys,json,glob,re,pickle
os.environ["VRP_PROFILE"]="mirova_equivalent"
sys.path.insert(0,'C:/vrp-trabajo/temporales/s248/fondo')
import final,grillas as G,evaluar as E,numpy as np,pipeline.mirova_v750_codigo as MV
from concurrent.futures import ProcessPoolExecutor
UTM=MV.remuestrear_grilla
def una(a):
    f,o,v=a;z=np.load(f);c=MV.FAMILIAS["MODIS"];g=MV.grilla_del_volcan(o["volcan"],paso_m=c["paso_m"],clave_roi=c["clave_roi"]);mir=G.merge_mir_bands(z["b21"],z["b22"],True)
    ang={k:(z[k] if k in z.files else np.full(z["b31"].shape,150. if k=="solar_zenith" else 0.)) for k in("sensor_zenith","sensor_azimuth","solar_zenith","solar_azimuth")};q=E.quitar_por_latitud(z["lat_mxd03"],z["linea"])["lat_anterior"];r={}
    for n in('hoy','nuevo'):
        MV.remuestrear_grilla=UTM if n=='hoy' else (lambda la,lo,m,t,gg,**k:E.remuestrear_grados(la,lo,m,t,gg))
        VR=G.VRP
        def nv(m,al,coef=None,**k):
            d=VR(m,al,coef=coef)
            if al.any():b=final.bk(np.asarray(m,float),np.asarray(al,bool));d=dict(d,VRP_MW=coef*(d['L_hot']-b),L_bk=b)
            return d
        MV.vrp_mirova=VR if n=='hoy' else nv
        x=MV.calcular_vrp_granulo({"MIR":mir,"TIR":z["b31"]},np.where(q,np.nan,z["lat_mxd03"]) if n=='nuevo' else z["lat_mxd03"],z["lon_mxd03"],ang,o["volcan"],v["vent_lat"],v["vent_lon"],v["inner_radius_km"],o["sensor"],grilla=g,familia="MODIS") or {}
        r[n]=(round(x.get('vrp_mw') or 0.,3),x.get('distance_class'))
    MV.remuestrear_grilla=UTM;MV.vrp_mirova=G.VRP
    return o['id'],r
if __name__=='__main__':
    import yaml
    V={v["name"]:v for v in yaml.safe_load(open(final.W+"volcanoes.yaml",encoding="utf-8"))["volcanoes"]}
    M=json.load(open('C:/vrp-trabajo/temporales/s247/f2_imagen/manifiesto.json'));print(np.load(M[0]['npz']).files[:14])
    A=[(e['npz'],dict(id=e['id'],volcan=e['volcan'],sensor=e['sensor']),V[e['volcan']]) for e in M if int(e['hora'][11:13])<12]
    with ProcessPoolExecutor(4) as ex:R=dict(ex.map(una,A,chunksize=6))
    D={e['id']:e for e in M};s=lambda x:x[0]>0 and x[1]=='summit'
    print('negativas',len(R),'alertan en el crater: hoy',sum(s(r['hoy']) for r in R.values()),'nuevo',sum(s(r['nuevo']) for r in R.values()),'| cualquiera: hoy',sum(r['hoy'][0]>0 for r in R.values()),'nuevo',sum(r['nuevo'][0]>0 for r in R.values()))
    for i,r in R.items():
        if (r['hoy'][0]>0)!=(r['nuevo'][0]>0):print('  ',D[i]['volcan'],D[i]['hora'],D[i]['sensor'][6:],round(D[i]['z']),r)
