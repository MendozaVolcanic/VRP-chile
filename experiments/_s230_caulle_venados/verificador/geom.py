import numpy as np, glob, math
B='D:/vrp-trabajo/temporales/s230/caulle/rec_corr/'
PT=(-40.495410,-72.160323); KX=111.2*math.cos(math.radians(PT[0])); KY=111.2
def dist(lat,lon,la,lo): return np.hypot((lat-la)*KY,(lon-lo)*KX)
fs=sorted(glob.glob(B+'*.npz'))
print(len(fs))
areas={'venados':(-40.47244,-72.19473,0.6),'trahuilco':(-40.45191,-72.25504,0.3),'sopas':(-40.4954,-72.1608,0.5),'azufral':(-40.5456,-72.1710,0.85)}
res={k:[] for k in areas}; ring={k:[] for k in areas}
for f in fs:
    z=np.load(f); lat=z['lat'].astype(float); lon=z['lon'].astype(float); L=z['I04_rad']
    ok=np.isfinite(lat)&np.isfinite(lon)&np.isfinite(L)
    for k,(la,lo,R) in areas.items():
        d=dist(lat,lon,la,lo)
        res[k].append(int((ok&(d<=R)).sum())); ring[k].append(int((ok&(d>=R+0.75)&(d<=R+3.0)).sum()))
for k in areas:
    a=np.array(res[k]); r=np.array(ring[k])
    print(k,'pasadas con 0 pix en disco:',(a==0).sum(),'media pix',a.mean().round(2),'min/max',a.min(),a.max(),'| anillo min/med',r.min(),np.median(r), 'anillo<15:',(r<15).sum())
