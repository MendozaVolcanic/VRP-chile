"""Las tres reglas candidatas de VIIRS 375 (S249), con los números congelados de PREREGISTRO.md. No toca producción.

POR QUÉ: un foco de lava llena el canal de 3,74 um y su valor se pone a mano (techo); cerca del cráter MIROVA mira con más
sensibilidad que lejos (caja), y de día exige más lejos porque el suelo asoleado es desparejo (día).
Cada brazo es un subconjunto de {techo, caja, dia}. El remuestreo, el detector y el fondo son los de pipeline/mirova_v750_codigo.py."""
import os
import sys
from functools import lru_cache
from pathlib import Path

os.environ.setdefault("VRP_PROFILE", "mirova_equivalent")
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
import numpy as np  # noqa: E402
import yaml  # noqa: E402
from scipy.ndimage import binary_dilation, label  # noqa: E402
from scipy.spatial import Delaunay  # noqa: E402

import pipeline.mirova_v750_codigo as MV  # noqa: E402

TECHO_NUEVO = float(MV.temperatura_a_radiancia(np.array([367.0]), MV.LAMBDA_I4)[0])   # 4,54325
S_DIA_LEJOS, S_DIA_CERCA = 20, 15
CAJA_NUEVA = (60, 60, 14)            # fila norte, columna oeste y lado: 14 x 14 celdas centradas en (X0, Y0)
CENTRADOS = {"NevadosDeChillan", "Lascar", "Lastarria", "Copahue", "Isluga", "Villarrica", "PlanchonPeteroa", "Llaima", "Chaiten"}
# Sólo se informan: cajas candidatas ajustadas mirando la cohorte anterior
INFORMA = {"PuyehueCordonCaulle": (44, 56, 21), "Chaiten": (58, 58, 18)}
BRAZOS = {"hoy": "", "techo": "t", "caja": "c", "dia": "d", "techo_caja": "tc", "techo_dia": "td", "caja_dia": "cd", "tres": "tcd", "tres_informa": "tcdi"}
FAM = MV.FAMILIAS["VIIRS375"]
VOLC = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}


@lru_cache(None)
def geometria(volcan):
    from pyproj import Transformer
    g = MV.grilla_del_volcan(volcan, paso_m=FAM["paso_m"], clave_roi=FAM["clave_roi"])
    v = VOLC[volcan]
    hoy = MV.caja_v375(g, v.get("vent_lat", v["lat"]), v.get("vent_lon", v["lon"]), lado_sensible=FAM["lado_sensible"], half_roi1_m=FAM["roi1_half_m"])
    c = (np.arange(g["n"]) + 0.5) * g["paso"]
    X, Y = np.meshgrid(g["ul_x"] + c, g["ul_y"] - c)
    return g, hoy, Transformer.from_crs(f"EPSG:{g['epsg']}", "EPSG:4326", always_xy=True).transform(X, Y)


def caja(volcan, letras):
    hoy = geometria(volcan)[1]
    r = INFORMA.get(volcan) if "i" in letras else None
    if r is None and "c" in letras and volcan in CENTRADOS:
        r = CAJA_NUEVA
    if r is None:
        return hoy
    b = np.where(hoy > 0, 1.0, 0.0)
    b[r[0]:r[0] + r[2], r[1]:r[1] + r[2]] = 2
    return b


class Malla:
    """El Delaunay en grados de remuestrear_grilla, sólo con los píxeles cerca de la grilla; se reusa para varias radiancias."""
    def __init__(self, lat, lon, ok, volcan, margen=0.05):
        LO, LA = geometria(volcan)[2]
        w = ok & (lat > LA.min() - margen) & (lat < LA.max() + margen) & (lon > LO.min() - margen) & (lon < LO.max() + margen)
        idx = np.flatnonzero(w.ravel())
        T = Delaunay(np.column_stack([lon.ravel()[idx], lat.ravel()[idx]]))
        q = np.column_stack([LO.ravel(), LA.ravel()])
        t = T.find_simplex(q)
        M = T.transform[t]
        d = np.einsum("nij,nj->ni", M[:, :2], q - M[:, 2])
        self.pesos, self.vert, self.fuera, self.forma = np.column_stack([d, 1 - d.sum(1)]), idx[T.simplices[t]], t < 0, LO.shape

    def __call__(self, v):
        x = (v.ravel()[self.vert] * self.pesos).sum(1)
        x[self.fuera] = np.nan
        return x.reshape(self.forma)


def detectar(m13, m15, box, dayflag, sunglint, s_lejos=15, s_cerca=15):
    """detectar_mirova; de día, con s propio para lejos y cerca (con 15 y 15 es el de producción)."""
    if dayflag == 0 or (s_lejos, s_cerca) == (15, 15):
        return MV.detectar_mirova(m13, m15, box, dayflag, sunglint, lam_mir=FAM["lam_mir"], lam_tir=FAM["lam_tir"])
    vacio = np.zeros(m13.shape, bool)
    if not np.isfinite(sunglint) or sunglint < 12:
        return vacio
    m15, box = m15.copy(), box.copy()
    box[:, [0, -1]] = np.nan
    box[[0, -1], :] = np.nan
    zonas = [np.where(box == k, 1.0, np.nan) for k in (0, 1, 2)]
    excl = np.isnan(box)
    bt = MV.radiancia_a_temperatura(m15, FAM["lam_tir"])
    with np.errstate(invalid="ignore", divide="ignore"):
        frio = bt <= 200
        bt[frio] = np.nan
        m15[frio] = np.nan
        nti = (m13 - m15) / (m13 + m15)
        if np.isnan(nti).sum() >= nti.size // 2:
            return vacio
        nti[excl] = np.nan
        absol = nti > -0.5
    k = (s_lejos, s_cerca, 0.02, 0.02, 0.02, 0.02)
    p = MV._pasada_contextual(nti, bt, m15, excl, *zonas, absol, *k, lam_mir=FAM["lam_mir"])
    ctx = p[0] | p[1] | p[2]
    q = MV._pasada_contextual(nti, bt, m15, excl, *zonas, absol | ctx, *k, lam_mir=FAM["lam_mir"])
    return absol | ctx | q[0] | q[1] | q[2]


def potencia(m13, m):
    """vrp_mirova con el relleno resuelto sólo alrededor de los huecos. Devuelve (MW, L_hot, L_bk)."""
    n = int(m.sum())
    if n == 0:
        return 0.0, 0.0, 0.0
    e = m13.copy()
    e[m] = np.nan
    k = 3 if n <= 4 else (5 if n <= 30 else 7)
    h = binary_dilation(np.isnan(e), structure=np.ones((k, k), bool))
    e[h] = np.nan
    fondo = np.full(e.shape, np.nan)
    L, _ = label(binary_dilation(h, structure=np.ones((3, 3))), structure=np.ones((3, 3)))
    for q in np.unique(L[m]):
        r, c = np.nonzero(L == q)
        w = (slice(max(r.min() - 3, 0), r.max() + 4), slice(max(c.min() - 3, 0), c.max() + 4))
        s = (L[w] == q) & m[w]
        if np.isfinite(e[w]).sum() >= 3:
            fondo[w][s] = MV._fillmissing2_lineal(e[w])[s]
    a, b = float(np.nansum(m13[m])), float(np.nansum(fondo[m]))
    return max(FAM["coef"] * (a - b), 0.0), a, b


def medir(rad, lat, lon, ang, volcan):
    """Todos los brazos de una pasada. None si la vía no la procesaría (volcán fuera de la franja)."""
    g = geometria(volcan)[0]
    d = MV._haversine(lat, lon, g["centro_lat"], g["centro_lon"])
    if (d < MV.RADIO_RECORTE_KM).sum() < 100 or np.nanmin(d) > FAM["dist_max_centro_km"]:
        return None
    i0 = np.unravel_index(np.nanargmin(d), d.shape)
    geo = {k: float(v[i0]) for k, v in ang.items()}
    if MV.angulos_invalidos_de(geo):
        return None
    dia = 0 if geo["solar_zenith"] > 90 else 1
    sg = MV.sunglint_deg(geo["sensor_zenith"], geo["solar_zenith"], geo["sensor_azimuth"], geo["solar_azimuth"])
    mir, tir = rad["I04"], rad["I05"]
    ok, ok5 = np.isfinite(mir) & np.isfinite(lat), np.isfinite(tir) & np.isfinite(lat)
    if min(ok.sum(), ok5.sum()) < 100:
        return None
    M = Malla(lat, lon, ok, volcan)
    m15 = (M if (ok == ok5).all() else Malla(lat, lon, ok5, volcan))(tir)
    n_sat = int((np.asarray(rad["saturado_mir"], bool) & ok & (d < MV.RADIO_RECORTE_KM)).sum())
    viejo = M(MV.saturadas_al_techo(mir, rad["saturado_mir"])[0])
    im = {"": viejo, "t": M(MV.saturadas_al_techo(mir, rad["saturado_mir"], TECHO_NUEVO)[0]) if n_sat else viejo}
    memo, out = {}, {}
    for b, letras in BRAZOS.items():
        k = "t" if "t" in letras and n_sat else ""
        m = detectar(im[k], m15, caja(volcan, letras), dia, sg, *((S_DIA_LEJOS, S_DIA_CERCA) if "d" in letras else (15, 15)))
        c = (k, m.tobytes())
        if c not in memo:
            memo[c] = potencia(im[k], m)
        mw, a, f = memo[c]
        out[b] = {"mw": round(mw, 4), "npix": int(m.sum()), "l_hot": round(a, 6), "l_bk": round(f, 6)}
    return {"z": round(geo["sensor_zenith"], 2), "dia": dia, "sunglint": round(sg, 2), "n_sat": n_sat, "brazos": out}


def produccion(rad, lat, lon, ang, volcan, sensor):
    v = VOLC[volcan]
    r = MV.calcular_vrp_granulo(rad, lat, lon, ang, volcan, v.get("vent_lat", v["lat"]), v.get("vent_lon", v["lon"]), v["inner_radius_km"], sensor, familia="VIIRS375")
    return None if r is None else float(r.get("vrp_mw") or 0.0)
