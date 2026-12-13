# Verificador: guarda BT_I04-I05, BT_I05 y metadatos por pasada (ventana del preregistro) para diagnosticos propios.
import glob, importlib.util, os, sys, io
import numpy as np
from datetime import datetime, timedelta
SV = "D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs"
spec = importlib.util.spec_from_file_location("v3", os.path.join(SV, "v3_apilar.py"))
V3 = importlib.util.module_from_spec(spec); sys.argv=[sys.argv[0]]; spec.loader.exec_module(V3)
out = os.path.dirname(os.path.abspath(__file__))
arch = sorted(glob.glob(os.path.join(SV, "recortes", "*.npz")))
X=[];I5=[];I4=[];meta=[]
for a in arch:
    z=np.load(a)
    t=str(z["t"])
    n=(datetime.strptime(t[:16], "%Y-%m-%dT%H:%M")-timedelta(hours=12)).date().isoformat()
    meta.append((os.path.basename(a), t, n, str(z["plat"]), float(np.nanmedian(z["sensor_zenith"]))))
    C=V3.campos(z)
    X.append(C["BT_I04-I05"].astype(np.float32)); I5.append(C["BT_I05"].astype(np.float32)); I4.append(C["BT_I04"].astype(np.float32))
np.savez_compressed(os.path.join(out,"campos_todos.npz"), X=np.array(X), I5=np.array(I5), I4=np.array(I4),
    arch=np.array([m[0] for m in meta]), t=np.array([m[1] for m in meta]), noche=np.array([m[2] for m in meta]),
    plat=np.array([m[3] for m in meta]), cenit=np.array([m[4] for m in meta]))
print("listo", len(meta), file=sys.stderr)
