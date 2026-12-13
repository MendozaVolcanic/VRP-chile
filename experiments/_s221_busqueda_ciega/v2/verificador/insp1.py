import numpy as np, glob, os
for v in ["Lastarria","Copahue"]:
    fs = sorted(glob.glob(f"C:/Users/nmend/vrp-recortes/ciega_v2/{v}/*.npz"))
    print(v, len(fs))
    z = np.load(fs[0])
    for k in z.files:
        a = z[k]; print("  ", k, a.dtype, a.shape, (a.ravel()[:3] if a.size>1 else a))
