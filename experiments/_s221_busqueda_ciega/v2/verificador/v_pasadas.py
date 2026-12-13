import glob, numpy as np, collections, sys
from datetime import datetime, timedelta
for v in ["Lastarria", "Copahue"]:
    fs = sorted(glob.glob(f"C:/Users/nmend/vrp-recortes/ciega_v2/{v}/*.npz"))
    rows = []
    for f in fs:
        z = np.load(f); rows.append((str(z["t"]), str(z["plat"]), z["lat"].shape, float(np.nanmedian(z["sensor_zenith"]))))
    t = [datetime.strptime(r[0][:16], "%Y-%m-%dT%H:%M") for r in rows]
    noche = [(x - timedelta(hours=12)).date() for x in t]
    c = collections.Counter(noche)
    print(v, "pasadas", len(rows), "plat", collections.Counter(r[1] for r in rows), "noches distintas", len(c), "primera", min(noche), "ultima", max(noche))
    print("  pasadas por noche:", dict(collections.Counter(c.values())))
    horas = [x.hour + x.minute / 60 for x in t]; print("  hora UTC min/max", round(min(horas), 2), round(max(horas), 2))
    # duplicados: misma plataforma con menos de 20 min de diferencia
    dup = 0
    for p in ("VJ1", "VJ2"):
        tt = sorted(x for x, r in zip(t, rows) if r[1] == p)
        dup += sum(1 for a, b in zip(tt, tt[1:]) if (b - a).total_seconds() < 20 * 60)
    print("  pares de la misma plataforma a menos de 20 min:", dup)
    zs = np.array([r[3] for r in rows]); print("  cenit mediano del recorte: min %.1f, mediana %.1f, max %.1f; fraccion <=40: %.2f" % (zs.min(), np.median(zs), zs.max(), (zs <= 40).mean()))
    print("  meses:", dict(sorted(collections.Counter(str(x)[:7] for x in noche).items())))
