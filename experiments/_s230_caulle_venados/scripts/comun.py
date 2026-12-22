# -*- coding: utf-8 -*-
"""S223, VRP por área en Cordón Caulle: geometría común (áreas, calor conocido, agua, controles). Ver METODO.md."""
import json, math, os
import numpy as np
from matplotlib.path import Path as MP

PT = (-40.495410, -72.160323)               # centro de los recortes (Las Sopas, lector v1_leer.py)
KX = 111.2 * math.cos(math.radians(PT[0]))  # km por grado de longitud
KY = 111.2
AREAS = [  # (clave, nombre, lat, lon, radio_km); config/areas_laboratorio.yaml y vent de volcanoes.yaml
    ("crater", "Cráter 2011-2012", -40.525499, -72.146137, 2.2),
    ("azufral", "El Azufral", -40.5456, -72.1710, 0.85),
    ("sopas", "Las Sopas", -40.4954, -72.1608, 0.5),
    # S230: Los Venados y Trahuilco pasan de calor excluido a áreas medidas (config/areas_laboratorio.yaml, geotermia de
    # PuyehueCordonCaulle, aprobados el 2026-12-13). El conjunto CALOR no cambia, así que los controles de los radios
    # 2,2, 0,85 y 0,5 km son los mismos de S223; los radios 0,6 y 0,3 km salen de la misma malla y las mismas reglas.
    ("venados", "Los Venados", -40.47244, -72.19473, 0.6),
    ("trahuilco", "Trahuilco", -40.45191, -72.25504, 0.3),
]
OTROS_CALOR = [  # calor conocido que no es área de la lámina (ciega2.py, CONF PuyehueCordonCaulle "conocidos")
    ("Dorsch4", -40.5359, -72.1493, 0.5), ("Foco1", -40.53, -72.145, 0.4), ("Foco2", -40.55, -72.17, 0.4),
]
CALOR = [(a[1], a[2], a[3], a[4]) for a in AREAS] + OTROS_CALOR
TECHO_I04 = 4.65933                 # TECHO_I04_W, D38
SAT_BIT = 0b100                     # SAT_BIT_MASK de pipeline/process_viirs.py
MIN_ANILLO, MALLA_KM = 15, 1.0
# Por sensor (METODO.md, cambio 7). Coeficiente y A_pix de nadir fija como la vía (pipeline/mirova_v750_codigo.py:
# COEF_VRP_V375, COEF_VRP_V750, COEF_VRP_MODIS); longitudes de onda MIR y TIR de ese mismo archivo. El margen del
# anillo y la separación de los controles crecen con el píxel: 2 píxeles de nadir (en V375 da los 0,75 km originales),
# con anillo de 2,25 km de ancho; la cobertura sale del tamaño del recorte de cada lector.
SENSORES = {
    "V375": {"coef": 1.80e7 * 0.140625 / 1e6, "pix_km": 0.375, "lam_mir": 3.74, "lam_tir": 11.45, "lim_km": 12.0},
    "V750": {"coef": 1.97e7 * 0.5625 / 1e6, "pix_km": 0.75, "lam_mir": 4.05, "lam_tir": 10.763, "lim_km": 12.0},
    "MODIS": {"coef": 1.89e7 * 1.0 / 1e6, "pix_km": 1.0, "lam_mir": 3.959, "lam_tir": 11.03, "lim_km": 15.0},
}
SENSOR = os.environ.get("VRP_SENSOR", "V375")
_S = SENSORES[SENSOR]
COEF_MW = _S["coef"]
MARGEN_FONDO_KM = ANILLO_INT_KM = max(0.75, 2 * _S["pix_km"])
ANILLO_EXT_KM = ANILLO_INT_KM + 2.25
SEP_CTRL_KM = max(1.5, 2 * _S["pix_km"])
LIM_COBERTURA_KM = _S["lim_km"]   # V375: 12 y no 10, ver METODO.md, Cambios declarados


def xy(lat, lon):
    return (np.asarray(lon) - PT[1]) * KX, (np.asarray(lat) - PT[0]) * KY


def a_latlon(x, y):
    return PT[0] + y / KY, PT[1] + x / KX


def dist(lat, lon, la, lo):
    return np.hypot((np.asarray(lat) - la) * KY, (np.asarray(lon) - lo) * KX)


def poligonos_agua(ruta):
    gj = json.load(open(ruta, encoding="utf-8"))
    out = []
    for f in gj["features"]:
        g = f["geometry"]
        for an in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            out.append((MP(np.asarray(an[0])), [MP(np.asarray(h)) for h in an[1:]]))
    return out


def en_agua(polis, lat, lon):
    lat, lon = np.asarray(lat), np.asarray(lon)
    pts = np.column_stack([lon.ravel(), lat.ravel()])
    m = np.zeros(len(pts), bool)
    for ext, hs in polis:
        mm = ext.contains_points(pts)
        for h in hs:
            mm &= ~h.contains_points(pts)
        m |= mm
    return m.reshape(lat.shape)


def controles(polis, R):
    """Centros de control del radio R en la malla fija (METODO.md, Piso de ruido). Sólo geometría."""
    out = []
    g = np.arange(-LIM_COBERTURA_KM, LIM_COBERTURA_KM + 1e-9, MALLA_KM)
    for x in g:
        for y in g:
            if math.hypot(x, y) + R + ANILLO_EXT_KM > LIM_COBERTURA_KM:
                continue
            la, lo = a_latlon(x, y)
            if any(dist(la, lo, c[1], c[2]) - R - c[3] < SEP_CTRL_KM for c in CALOR):
                continue
            s = np.arange(-R, R + 1e-9, 0.1)
            sx, sy = np.meshgrid(s, s)
            k = np.hypot(sx, sy) <= R
            pla, plo = a_latlon(x + sx[k], y + sy[k])
            if en_agua(polis, pla, plo).any():
                continue
            out.append((round(float(la), 5), round(float(lo), 5)))
    return out


LAMBDA_I4_UM = _S["lam_mir"]   # LAMBDA_I4 (V375), LAMBDA_M13 (V750) o LAMBDA_MODIS_B22 de pipeline/mirova_v750_codigo.py


def planck_inv(L, lam):
    """Temperatura de brillo (K) de una radiancia espectral L (W m-2 sr-1 um-1) a la longitud de onda lam (um)."""
    L = np.asarray(L, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return 1.4387752e4 / (lam * np.log1p(1.191042e8 / (lam ** 5 * L)))


def planck_i4(T):
    """Radiancia espectral (W m-2 sr-1 um-1) en la banda MIR del sensor (3,74 um en V375) de un cuerpo negro a T (K): c1 = 1,191042e8 W um4 m-2 sr-1,
    c2 = 1,4387752e4 um K. Sólo se usa en diferencias contra el anillo, así que el ancho de banda de I4 se cancela casi
    entero."""
    T = np.asarray(T, float)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        return 1.191042e8 / (LAMBDA_I4_UM ** 5 * (np.exp(1.4387752e4 / (LAMBDA_I4_UM * T)) - 1.0))


def bandas(d):
    """Radiancia MIR (W m-2 sr-1 um-1), máscara de saturadas y temperaturas de brillo MIR y TIR según el sensor."""
    if SENSOR == "V375":
        L = d["I04_rad"].astype(float)
        sat = (d["I04_qf"].astype(np.int64) & SAT_BIT) != 0
        L[sat] = TECHO_I04                     # D38
        return L, sat, d["I04_bt"].astype(float), d["I05_bt"].astype(float)
    if SENSOR == "V750":
        # M13 es de doble ganancia y no satura con focos como éste; se guarda la máscara vacía (sin dato de bit).
        L = d["M13_rad"].astype(float)
        return L, np.zeros(L.shape, bool), d["M13_bt"].astype(float), d["M15_bt"].astype(float)
    # MODIS: banda 22 primaria y 21 donde la 22 satura (D21; 65533 = saturada, A37). Temperaturas por Planck inverso
    # a la longitud central (3,959 y 11,03 um), como pipeline/mirova_v750_codigo.py.
    L = d["B22_rad"].astype(float)
    sat = d["B22_dn"].astype(np.int64) == 65533
    usar21 = ~np.isfinite(L) & np.isfinite(d["B21_rad"].astype(float))   # como merge_mir_bands de la vía: B21 donde B22 no vale
    L[usar21] = d["B21_rad"].astype(float)[usar21]
    return L, sat, planck_inv(L, LAMBDA_I4_UM), planck_inv(d["B31_rad"].astype(float), SENSORES["MODIS"]["lam_tir"])


def dirs_recortes(base):
    """Carpetas de recortes del sensor activo (V375 y V750 comparten nombres de archivo: nunca mezclar carpetas)."""
    return {"V375": [os.path.join(base, "recortes375_dic"), "D:/vrp-trabajo/temporales/s220/senal_persistente/sopas_viirs/recortes"],
            "V750": [os.path.join(base, "recortes750")],
            "MODIS": [os.path.join(base, "recortes_modis")]}[SENSOR]
