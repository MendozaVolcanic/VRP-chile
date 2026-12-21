import sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from v02_clasificar import *
u=cargar_unidades()
print(u[u.cat.isin(['D1a','D1b'])].d9_cambiaria.value_counts().to_dict())
d=u[u.cat=='D1a'].reset_index(drop=True)
for _,x in d.iterrows():
    fam=FAM[x['b']]; G=geom(x.vol,fam); g=G['g']
    r=record_de(x.vol,x.sensor,x['dt'])[0]; pc=r['primary_cluster']
    print('\n==',x.vol,x.sensor,x['dt'],'MIROVA',x.mir_mw,'MW @',x.mir_dist,'km; nuestro vrp',r['vrp_mw'],'npix',len(r['anomaly_pixels']),'clase',r['distance_class'],'inner',G['inner'],'origen_dist_clase',r.get('origen_dist_clase'))
    print('  vent->X0Y0 km %.2f ; pc.n_pixels %s centroid_dist_km %s ; fh_dist %s'%(G['d_vent_X0'],pc['n_pixels'],pc['centroid_dist_km'],r['final_hotspot_dist_km']))
    # centroide del cumulo respecto de X0Y0
    f,k=M.posicion_de(g,pc['centroid_lat'],pc['centroid_lon'])
    dX=np.hypot(f-G['p0'][0],k-G['p0'][1])*G['paso']; dV=np.hypot(f-G['pv'][0],k-G['pv'][1])*G['paso']
    print('  centroide: dist crater %.2f km (record %s), dist X0Y0 %.2f km -> clase desde X0Y0: %s'%(dV,pc['centroid_dist_km'],dX,'summit' if dX<=G['inner'] else 'far'))
    for p in r['anomaly_pixels']:
        dd=np.hypot(p['fila']-G['p0'][0],p['col']-G['p0'][1])*G['paso']
        print('   px f,c=(%d,%d) bt %.1f dist_crater %.2f dist_X0Y0 %.2f  compat_MIROVA(±1paso)=%s'%(p['fila'],p['col'],p['bt_k'],p['dist_km'],dd,abs(dd-x.mir_dist)<=G['paso']+1e-9))
