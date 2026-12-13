import json,glob,os,pandas as pd
D='D:/vrp-trabajo/temporales/s222/preliminares/datos/data/'
rows=[]
for sub in ['historia_34','sombra_34']:
    for f in sorted(glob.glob(D+sub+'/*.json')):
        vol=os.path.basename(f)[:-5]
        for r in json.load(open(f,encoding='utf-8'))['records']:
            d=r.get('diag_codigo_mirova') or {}
            pc=r.get('primary_cluster') or {}
            rows.append(dict(vol=vol,origen=sub,sensor=r['sensor'],dt=r['datetime_utc'],vrp=r.get('vrp_mw'),
              npix=r.get('n_anomalous_pixels'),pcv=pc.get('vrp_mw'),pcn=pc.get('n_pixels'),pcd=pc.get('centroid_dist_km'),
              pclat=pc.get('centroid_lat'),pclon=pc.get('centroid_lon'),has_pc=bool(pc),
              tbg=r.get('t_bg_k'),tmax=r.get('t_max_k'),vza=r.get('sensor_zenith_deg'),sza=r.get('solar_zenith_deg'),
              motivo=d.get('motivo_vacio'),dayflag=d.get('dayflag'),nabs=d.get('n_abs'),sg=d.get('sunglint'),sin_dato=d.get('celdas_sin_dato'),
              regimen=(r.get('regimen') or {}).get('perfil'),gran=r.get('granule'),fh_lat=r.get('final_hotspot_lat'),fh_lon=r.get('final_hotspot_lon'),
              pix=json.dumps([(p['lat'],p['lon'],p.get('bt_k')) for p in (r.get('anomaly_pixels') or [])])))
df=pd.DataFrame(rows)
df.to_pickle('D:/vrp-trabajo/temporales/s222/preliminares/verificador/v01_todos.pkl')
print(len(df)); print(df.groupby('origen').size())
print(df.dayflag.value_counts(dropna=False)); print(df.motivo.value_counts(dropna=False))
print(df.regimen.value_counts(dropna=False))
print(pd.crosstab(df.dayflag, pd.cut(df.sza,[0,90,95,100,180])))
print(df.dup if 'dup' in df else df.duplicated(['vol','sensor','dt']).sum())
print(df.groupby('origen').dt.agg(['min','max']))
