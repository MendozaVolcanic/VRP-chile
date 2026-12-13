import numpy as np, math, importlib.util, sys, os, json
OLD=sys.stdout
SV="D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs"
spec=importlib.util.spec_from_file_location("v3",os.path.join(SV,"v3_apilar.py")); V3=importlib.util.module_from_spec(spec); sys.argv=[sys.argv[0]]; spec.loader.exec_module(V3)
B="C:/Users/nmend/AppData/Local/Temp/claude/s/882520156819/scratchpad/busqueda_ciega/"
z=np.load(B+"ciega_celdas.npz")
G,ELEV,LATC,LONC=V3.G,V3.ELEV,V3.LATC,V3.LONC
print(G)
CEN=(-40.495410,-72.160323)
dlat=np.abs(LATC-CEN[0])*111.2; dlon=np.abs(LONC-CEN[1])*111.2*math.cos(math.radians(CEN[0]))
interior=(dlat<=11)&(dlon<=11)
idx=np.argwhere(interior&np.isfinite(ELEV)); print(len(idx))
flat=idx[:,0]*LATC.shape[1]+idx[:,1]
print("lat match",np.allclose(LATC.ravel()[flat],z["lat"]))
# sites
res=json.load(open(B+"ciega_resumen.json"))
for s in res["sitios"]:
    for (i,j) in s["celdas_ij"]:
        print(s["lat"],s["lon"],"cell",i,j,"dlat %.2f dlon %.2f"%((LATC[i,j]-CEN[0])*111.2,(LONC[i,j]-CEN[1])*111.2*math.cos(math.radians(CEN[0]))),"elev %.0f"%ELEV[i,j])
# controls for nulo sites
cubierta=(dlat<=12)&(dlon<=12)
lc=np.ones(LATC.shape,bool)
for q in V3.DORSCH+V3.FOCOS: lc&=V3.dist(LATC,LONC,q)>=1.5
lc&=V3.dist(LATC,LONC,V3.VENT)>=4
def ctrl(f,k):
    d=V3.dist(LATC,LONC,(LATC[f,k],LONC[f,k]))
    m=cubierta&lc&(np.abs(ELEV-ELEV[f,k])<=100)&(d>=4)&(d<=12)
    return np.argwhere(m)
for s in res["sitios"]:
    i,j=s["celdas_ij"][0]
    # peak cell
    c=ctrl(i,j)
    ang=np.degrees(np.arctan2((LONC[c[:,0],c[:,1]]-LONC[i,j])*math.cos(math.radians(40.5)),LATC[c[:,0],c[:,1]]-LATC[i,j]))
    cy=(LATC[c[:,0],c[:,1]]-LATC[i,j]).mean()*111.2; cx=(LONC[c[:,0],c[:,1]]-LONC[i,j]).mean()*111.2*0.76
    print("sitio",s["lat"],s["lon"],"n ctrl",len(c),"centroide ctrl dN %.1f dE %.1f km"%(cy,cx), "elev ctrl mean %.0f"%ELEV[c[:,0],c[:,1]].mean())
# global: elevation max near sites (Puyehue)
i,j=np.unravel_index(np.argmax(ELEV),ELEV.shape); print("max elev",ELEV[i,j],LATC[i,j],LONC[i,j])
