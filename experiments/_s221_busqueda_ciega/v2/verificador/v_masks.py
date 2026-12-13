# Verificador: reconstruye mascaras, controles por nivel y ubicacion de controles positivos, y los compara con celdas.npz del autor.
import sys, json, math, importlib.util, os
import numpy as np
from pyproj import Transformer, Geod
import shapely
from shapely.geometry import shape
from scipy import ndimage
volcan = sys.argv[1]
AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
spec = importlib.util.spec_from_file_location("mvc", "D:/vrp-trabajo/temporales/s220/senal_persistente/datos/mirova_v750_codigo.py")
mvc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mvc)
G = mvc.grilla_del_volcan(volcan, paso_m=375.0); n = G["n"]
Z = np.load(f"{AQ}/ciega2_{volcan}_celdas.npz"); DEM = np.load(f"{AQ}/dem_{volcan}.npz")
ELEV, LAT, LON = DEM["elev"], DEM["lat"], DEM["lon"]
print("grilla", G["epsg"], n, "paso", G["paso"], "ul", G["ul_x"], G["ul_y"], "centro", G["centro_lat"], G["centro_lon"])
# 1) centros de celda propios desde la grilla de produccion
inv = Transformer.from_crs(f"EPSG:{G['epsg']}", "EPSG:4326", always_xy=True)
jj, ii = np.meshgrid(np.arange(n), np.arange(n))
lo2, la2 = inv.transform(G["ul_x"] + 375.0 * (jj + 0.5), G["ul_y"] - 375.0 * (ii + 0.5))
print("DEM lat/lon vs centros propios: max |dlat|", np.abs(la2 - LAT).max(), "max |dlon|", np.abs(lo2 - LON).max())
print("celdas.npz lat/lon vs DEM:", np.abs(Z["lat"] - LAT.ravel()).max(), np.abs(Z["lon"] - LON.ravel()).max(), " elev:", np.nanmax(np.abs(Z["elev"] - ELEV.ravel())))
print("lat disminuye con la fila (norte arriba):", LAT[0, 0] > LAT[-1, 0], " lon aumenta con la columna:", LON[0, 0] < LON[0, -1])
# 2) pendiente y orientacion: prueba sintetica de signo y comparacion
def asp(E):
    gf, gx = np.gradient(E, 375.0); gn = -gf
    return np.degrees(np.arctan(np.hypot(gx, gn))), (np.degrees(np.arctan2(-gx, -gn)) + 360) % 360
r = np.arange(10)[:, None] * np.ones((1, 10)); c = np.ones((10, 1)) * np.arange(10)[None, :]
print("sintetico: elev sube al norte -> ladera mira al sur (180):", asp(-r * 375.0)[1][5, 5], "; sube al este -> mira al oeste (270):", asp(c * 375.0)[1][5, 5])
P, O = asp(ELEV)
print("pend/orient vs celdas.npz: max|dP|", np.nanmax(np.abs(P.ravel() - Z["pend"])), "max|dO|", np.nanmax(np.abs(((O.ravel() - Z["orient"] + 180) % 360) - 180)))
# 3) agua y bosque con shapely
def mask_poly(ruta):
    gj = json.load(open(ruta, encoding="utf-8")); gs = [shape(f["geometry"]) for f in gj["features"]]
    u = shapely.union_all(gs) if gs else None
    if u is None or u.is_empty: return np.zeros((n, n), bool)
    shapely.prepare(u)
    return shapely.contains_xy(u, LON.ravel(), LAT.ravel()).reshape(n, n)
AG = mask_poly(f"{AQ}/agua_{volcan}.geojson")
BQ = mask_poly(f"D:/vrp-trabajo/temporales/s221/areas/vegetacion/{volcan}.geojson")
AGM = ndimage.maximum_filter(AG.astype(np.uint8), size=5) > 0
print("agua propio", int(AG.sum()), "autor", int(Z["agua"].sum()), "difieren", int((AG.ravel() != Z["agua"]).sum()))
print("margen propio", int(AGM.sum()), "autor", int(Z["agua_m"].sum()), "difieren", int((AGM.ravel() != Z["agua_m"]).sum()))
print("bosque propio", int(BQ.sum()), "autor", int(Z["bosque"].sum()), "difieren", int((BQ.ravel() != Z["bosque"]).sum()))
# 4) calor conocido, distancias geodesicas
CONF = json.load(open(f"{AQ}/verificador/v_conf.json"))[volcan]
geod = Geod(ellps="WGS84")
def dkm(lat0, lon0):
    _, _, d = geod.inv(np.full(LAT.size, lon0), np.full(LAT.size, lat0), LON.ravel(), LAT.ravel())
    return (d / 1000.0).reshape(n, n)
dborde = np.full((n, n), np.inf)
for nom, la, lo, rr in CONF["conocidos"]:
    dborde = np.minimum(dborde, dkm(la, lo) - rr)
cn, cla, clo, cR = CONF["crater"]
dcr = dkm(cla, clo)
eleg = np.isfinite(ELEV) & ~AGM & (dborde >= 1.5) & (dcr >= cR + 1.0)
nulogeo = (dborde >= 3.0) & (dcr >= cR + 3.0) & ~AGM
print("nulo_geo propio", int(nulogeo.sum()))
# 5) controles por nivel (implementacion propia)
NIV = [(4, 12, 100, 5, 45), (4, 16, 200, 8, 67.5), (3, 20, 300, 12, 90), (3, 25, 500, 15, None)]
fi, fj = ii.ravel(), jj.ravel(); E, Pf, Of, Bf = ELEV.ravel(), P.ravel(), O.ravel(), BQ.ravel(); EL = eleg.ravel()
nivel = np.zeros(n * n, int); nctrl = np.zeros(n * n, int); sets = {}
rng = np.random.default_rng(2026)
for cidx in range(n * n):
    if not np.isfinite(E[cidx]): continue
    d = 0.375 * np.hypot(fi - fi[cidx], fj - fj[cidx])
    for lv, (dmin, dmax, dz, dp, dor) in enumerate(NIV, 1):
        m = EL & (Bf == Bf[cidx]) & (d >= dmin) & (d <= dmax) & (np.abs(E - E[cidx]) <= dz) & (np.abs(Pf - Pf[cidx]) <= dp)
        if dor is not None and Pf[cidx] >= 5:
            da = np.abs(Of - Of[cidx]); da = np.minimum(da, 360 - da); m &= da <= dor
        idx = np.flatnonzero(m)
        if len(idx) >= 20:
            tot = len(idx)
            if len(idx) > 300: idx = np.sort(rng.choice(idx, 300, replace=False))
            nivel[cidx] = lv; nctrl[cidx] = len(idx); sets[cidx] = idx; break
print("nivel propio", [int((nivel == k).sum()) for k in range(5)], " autor", [int((Z["nivel"] == k).sum()) for k in range(5)])
print("difieren nivel:", int((nivel != Z["nivel"]).sum()), " difieren nctrl:", int((nctrl != Z["nctrl"]).sum()))
dif = np.flatnonzero(nivel != Z["nivel"])
print("   celdas con nivel distinto (primeras 10):", [(int(x), int(nivel[x]), int(Z["nivel"][x])) for x in dif[:10]])
np.savez_compressed(f"{AQ}/verificador/v_masks_{volcan}.npz", nivel=nivel, nctrl=nctrl, AG=AG.ravel(), AGM=AGM.ravel(), BQ=BQ.ravel(), nulogeo=nulogeo.ravel(), eleg=EL, pend=Pf, orient=Of)
import pickle; pickle.dump(sets, open(f"{AQ}/verificador/v_ctrlsets_{volcan}.pkl", "wb"))
# 6) nulo propio
an = Z["analiz"]
nulo_p = an & nulogeo.ravel() & ~AG.ravel()
print("nulo propio", int(nulo_p.sum()), "autor", int(Z["nulo"].sum()), "difieren", int((nulo_p != Z["nulo"]).sum()))
pr_p = an & ~nulogeo.ravel() & ~AG.ravel()
print("prueba propia", int(pr_p.sum()), "autor", int(Z["prueba"].sum()), "difieren", int((pr_p != Z["prueba"]).sum()))
