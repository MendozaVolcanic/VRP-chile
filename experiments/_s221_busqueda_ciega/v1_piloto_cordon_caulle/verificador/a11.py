import numpy as np, math
d=np.load("D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/dem_grilla375.npz"); E=d["elev"]; LAT=d["lat"]; LON=d["lon"]
gfila,gx=np.gradient(E,375.0); gn=-gfila
asp=(np.degrees(np.arctan2(-gx,-gn))+360)%360; sl=np.degrees(np.arctan(np.hypot(gx,gn)))
for (i,j) in [(67,63),(66,62),(52,55),(66,54),(38,58),(46,61)]:
    print((i,j),"elev %.0f slope %.1f aspect %.0f"%(E[i,j],sl[i,j],asp[i,j]),"E[i,j+1]-E[i,j-1] %.0f  E[i-1,j]-E[i+1,j](norte-sur) %.0f"%(E[i,j+1]-E[i,j-1],E[i-1,j]-E[i+1,j]))
# sanity: cima Puyehue al este: dE
print("lat/lon (67,63)",LAT[67,63],LON[67,63],"cima",LAT[np.unravel_index(E.argmax(),E.shape)],LON[np.unravel_index(E.argmax(),E.shape)])
# paso real del grid en m (UTM)
print("paso lat entre filas km",(LAT[0,0]-LAT[1,0])*111.2,"paso lon entre cols km",(LON[0,1]-LON[0,0])*111.2*math.cos(math.radians(40.5)))
