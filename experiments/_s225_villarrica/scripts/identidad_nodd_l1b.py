# -*- coding: utf-8 -*-
"""S225 Villarrica: prueba de identidad NODD (SDR de NOAA) contra L1B de NASA (el que usa el laboratorio), en 6 pasadas
de Nevados de Chillán que ya tienen recorte L1B (D:/vrp-trabajo/temporales/s224/areas_mas_meses/recortes/v375/
NevadosDeChillan, sólo lectura).

POR QUÉ. Los SDR de NOAA y el L1B de NASA salen de la misma cuenta digital con otra calibración y otra geolocalización.
Si la suma del área cambiara con la fuente, un resultado de Villarrica con NODD no sería comparable con lo de Chillán y
Cordón Caulle (L1B). La medida es diferencial (área menos la mediana de su anillo), así que un sesgo parejo de
calibración se cancela; lo que puede no cancelarse es una ganancia distinta o una geolocalización corrida.

Qué se compara (criterio fijado al escribir este archivo, antes de correrlo):
1. Píxel a píxel (vecino más cercano en lat y lon, a 12 km o menos del centro): distancia del pareo, diferencia de
   radiancia I04 y de temperatura de brillo I04 e I05.
2. La medida misma: medir_r.py (copia sin cambios de S224) con la geometría Chillan_set1 de S224 (cráter Nicanor
   0,9 km y sus controles) sobre las 6 pasadas, una vez con el L1B y otra con NODD; se comparan fila a fila (área y
   cada control) las cuatro lecturas.
   NODD SIRVE si, en cada lectura, el P95 de |diferencia| en todas las filas es menor que el 10 % del piso P95 de esa
   lectura en S224 (vrp_mw 1,078 MW; vrp_corr_mw 0,316 MW; las lecturas del píxel más caliente se comparan contra los
   mismos pisos), y si la decisión «sobre el piso de S224 / bajo» coincide en al menos 95 % de las filas.
Uso: python -I identidad_nodd_l1b.py
"""
import glob, io, json, os, shutil, subprocess, sys
import numpy as np, pandas as pd
from scipy.spatial import cKDTree

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
B = "C:/vrp-trabajo/temporales/s225/villarrica"
L1B = "D:/vrp-trabajo/temporales/s224/areas_mas_meses/recortes/v375/NevadosDeChillan"
NODD = f"{B}/identidad/recortes_nodd_actions"
PT = (-36.863, -71.377)
PISO = {"vrp_mw": 1.078, "vrp_corr_mw": 0.316, "vrp_max1_mw": 1.078, "vrp_corr_max1_mw": 0.316}
ids = sorted(os.path.basename(f)[:-4] for f in glob.glob(f"{NODD}/*.npz"))
print(f"pasadas: {ids}")

# 1. píxel a píxel
kx = 111.2 * np.cos(np.radians(PT[0]))
filas = []
for i in ids:
    a, b = np.load(f"{L1B}/{i}.npz"), np.load(f"{NODD}/{i}.npz")
    def xy(z):
        return np.column_stack([((z["lon"].ravel() - PT[1]) * kx), ((z["lat"].ravel() - PT[0]) * 111.2)])
    pa, pb = xy(a), xy(b)
    oka = np.isfinite(pa).all(1) & (np.hypot(pa[:, 0], pa[:, 1]) <= 12)
    okb = np.isfinite(pb).all(1)
    t = cKDTree(pb[okb])
    dist, j = t.query(pa[oka])
    jb = np.where(okb)[0][j]
    dv = pb[jb] - pa[oka]
    r = {"pasada": i, "n": int(oka.sum()), "dist_pareo_km_med": float(np.median(dist)), "dist_pareo_km_p95": float(np.percentile(dist, 95)),
         "corrimiento_este_km": float(np.median(dv[:, 0])), "corrimiento_norte_km": float(np.median(dv[:, 1]))}
    for v in ("I04_rad", "I04_bt", "I05_bt"):
        x, y = a[v].ravel()[oka], b[v].ravel()[jb]
        ok = np.isfinite(x) & np.isfinite(y) & (dist < 0.15)   # cambio tras la 1a corrida: el pareo NASA-NOAA da 50 a 100 m (ver salida)
        dd = y[ok] - x[ok]
        r[f"{v}_dif_med"] = float(np.median(dd))
        r[f"{v}_dif_p95abs"] = float(np.percentile(np.abs(dd), 95))
        r[f"{v}_n"] = int(ok.sum())
        if v == "I04_rad":
            r["I04_rad_cociente_med"] = float(np.median(y[ok] / x[ok]))
    filas.append(r)
pix = pd.DataFrame(filas)
print(pix.to_string(index=False, float_format=lambda v: f"{v:.4f}"))

# 2. la medida
M = f"{B}/medir"
res = {}
for fuente, rec in (("l1b", L1B), ("nodd", NODD)):
    carp = f"{B}/identidad/rec_{fuente}"
    os.makedirs(carp, exist_ok=True)
    for i in ids:
        shutil.copy(f"{rec}/{i}.npz", f"{carp}/{i}.npz")
    out = f"{B}/identidad/medir_{fuente}"
    env = dict(os.environ, VRP_GEOM=f"{M}/geom/candidatos_s224.json", VRP_INS=f"{M}/insumos", VRP_SIN_COMPARAR="1",
               VRP_REC=carp, VRP_OUT=out, VRP_NOCHE_INI="2026-11-06", VRP_NOCHE_FIN="2026-12-09")
    p = subprocess.run([sys.executable, "-I", f"{M}/scripts/medir_r.py", "v375", "Chillan_set1"], env=env,
                       capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        print(p.stdout[-2000:], p.stderr[-2000:])
        raise SystemExit(1)
    res[fuente] = pd.read_csv(f"{out}/pasadas.csv")
k = ["t_utc", "id"]
m = res["l1b"].merge(res["nodd"], on=k, suffixes=("_l1b", "_nodd"))
print(f"\nfilas L1B {len(res['l1b'])}, NODD {len(res['nodd'])}, pareadas {len(m)}")
veredicto = {}
for v in PISO:
    x = m[[f"{v}_l1b", f"{v}_nodd"]].dropna()
    dd = (x[f"{v}_nodd"] - x[f"{v}_l1b"]).abs()
    coincide = ((x[f"{v}_l1b"] > PISO[v]) == (x[f"{v}_nodd"] > PISO[v])).mean()
    p95 = float(np.percentile(dd, 95))
    ok = p95 < 0.1 * PISO[v] and coincide >= 0.95
    veredicto[v] = bool(ok)
    print(f"[{v}] filas {len(x)}; |dif| mediana {dd.median():.4f}, P95 {p95:.4f}, máx {dd.max():.4f} MW "
          f"(10 % del piso: {0.1 * PISO[v]:.4f}); decisión igual en {coincide:.3f}; {'PASA' if ok else 'NO PASA'}")
    ar = m[m["id"] == "crater"]
    for _, r in ar.iterrows():
        print(f"     cráter {r['t_utc']}: L1B {r[f'{v}_l1b']:.4f}  NODD {r[f'{v}_nodd']:.4f}")
print(f"\nVEREDICTO: NODD {'SIRVE' if all(veredicto.values()) else 'NO SIRVE'} ({veredicto})")
json.dump({"pixel": filas, "veredicto": veredicto}, open(f"{B}/identidad/identidad.json", "w", encoding="utf-8"), indent=1)
