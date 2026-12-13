import numpy as np, sys, json, math
volcan = sys.argv[1]; AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
Z = np.load(f"{AQ}/ciega2_{volcan}_celdas.npz"); M = np.load(f"{AQ}/verificador/v_masks_{volcan}.npz")
C = json.load(open(f"{AQ}/verificador/v_conf.json"))[volcan]
lat, lon = Z["lat"], Z["lon"]
def flat(p): return np.hypot((lat - p[0]) * 111.2, (lon - p[1]) * 111.2 * math.cos(math.radians(p[0])))
db = np.full(lat.shape, np.inf)
for nom, la, lo, r in C["conocidos"]: db = np.minimum(db, flat((la, lo)) - r)
dc = flat((C["crater"][1], C["crater"][2]))
eleg = np.isfinite(Z["elev"]) & ~M["AGM"] & (db >= 1.5) & (dc >= C["crater"][3] + 1.0)
print("eleg con distancia plana", int(eleg.sum()), "propio geodesico", int(M["eleg"].sum()), "difieren", int((eleg != M["eleg"]).sum()))
d = np.flatnonzero(eleg != M["eleg"]); print([(int(x), float(db[x]), float(dc[x])) for x in d])
