# -*- coding: utf-8 -*-
"""S223, VRP por área en Cordón Caulle: geometría común (áreas, calor conocido, agua, controles). Ver METODO.md."""
import json, math
import numpy as np
from matplotlib.path import Path as MP

PT = (-40.495410, -72.160323)               # centro de los recortes (Las Sopas, lector v1_leer.py)
KX = 111.2 * math.cos(math.radians(PT[0]))  # km por grado de longitud
KY = 111.2
AREAS = [  # (clave, nombre, lat, lon, radio_km); config/areas_laboratorio.yaml y vent de volcanoes.yaml
    ("crater", "Cráter 2011-2012", -40.525499, -72.146137, 2.2),
    ("azufral", "El Azufral", -40.5456, -72.1710, 0.85),
    ("sopas", "Las Sopas", -40.4954, -72.1608, 0.5),
]
OTROS_CALOR = [  # calor conocido que no es área de la lámina (ciega2.py, CONF PuyehueCordonCaulle "conocidos")
    ("Los Venados", -40.47244, -72.19473, 0.6), ("Trahuilco", -40.45191, -72.25504, 0.3),
    ("Dorsch4", -40.5359, -72.1493, 0.5), ("Foco1", -40.53, -72.145, 0.4), ("Foco2", -40.55, -72.17, 0.4),
]
CALOR = [(a[1], a[2], a[3], a[4]) for a in AREAS] + OTROS_CALOR
COEF_MW = 1.80e7 * 0.140625 / 1e6   # = COEF_VRP_V375 de pipeline/mirova_v750_codigo.py (18,0 x A_pix nadir 0,140625 km²)
TECHO_I04 = 4.65933                 # TECHO_I04_W, D38
SAT_BIT = 0b100                     # SAT_BIT_MASK de pipeline/process_viirs.py
MARGEN_FONDO_KM, ANILLO_INT_KM, ANILLO_EXT_KM, MIN_ANILLO = 0.75, 0.75, 3.0, 15
MALLA_KM, SEP_CTRL_KM, LIM_COBERTURA_KM = 1.0, 1.5, 12.0   # 12 y no 10: ver METODO.md, Cambios declarados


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


LAMBDA_I4_UM = 3.74   # LAMBDA_I4 de pipeline/mirova_v750_codigo.py


def planck_i4(T):
    """Radiancia espectral (W m-2 sr-1 um-1) a 3,74 um de un cuerpo negro a T (K): c1 = 1,191042e8 W um4 m-2 sr-1,
    c2 = 1,4387752e4 um K. Sólo se usa en diferencias contra el anillo, así que el ancho de banda de I4 se cancela casi
    entero."""
    T = np.asarray(T, float)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        return 1.191042e8 / (LAMBDA_I4_UM ** 5 * (np.exp(1.4387752e4 / (LAMBDA_I4_UM * T)) - 1.0))
