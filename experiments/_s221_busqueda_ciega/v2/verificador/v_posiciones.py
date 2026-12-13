import json, math, collections, importlib.util
import numpy as np
spec = importlib.util.spec_from_file_location("mvc", "D:/vrp-trabajo/temporales/s220/senal_persistente/datos/mirova_v750_codigo.py")
mvc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mvc)
G = mvc.grilla_del_volcan("Lastarria", paso_m=375.0)
d = json.load(open("prod_Lastarria.json", encoding="utf-8"))["records"]
rr = [r for r in d if r["sensor"] in ("VIIRS_NOAA20", "VIIRS_NOAA21") and (r.get("vrp_mw") or 0) > 0 and r.get("final_hotspot_lat") is not None and "2025-12-15" <= r["datetime_utc"][:10] <= "2026-06-01"]
print("records VIIRS375 NOAA-20/21 con vrp>0 en la ventana:", len(rr))
la = np.array([r["final_hotspot_lat"] for r in rr]); lo = np.array([r["final_hotspot_lon"] for r in rr])
def dk(a, b, p): return np.hypot((a - p[0]) * 111.2, (b - p[1]) * 111.2 * math.cos(math.radians(p[0])))
for nom, p in (("Campo1", (-25.1548, -68.5215)), ("CeldaSinFuente", (-25.160, -68.515)), ("Crater", (-25.168, -68.507))):
    dd = dk(la, lo, p); print(f"  distancia a {nom}: mediana {np.median(dd):.2f} km, <0.6 km: {int((dd<0.6).sum())}, <1.2 km: {int((dd<1.2).sum())}")
print("  posicion mediana de los records:", np.median(la), np.median(lo))
cel = collections.Counter(mvc.celda_de(G, a, b) for a, b in zip(la, lo))
print("  celdas (fila,col) mas frecuentes:", cel.most_common(8))
print("  celda de Campo1:", mvc.celda_de(G, -25.1548, -68.5215), " celda sin fuente:", mvc.celda_de(G, -25.160, -68.515), " crater:", mvc.celda_de(G, -25.168, -68.507))
