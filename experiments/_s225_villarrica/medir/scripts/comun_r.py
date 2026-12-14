# -*- coding: utf-8 -*-
"""S224 radios térmicos: copia de comun_v.py de S223 (vrp-areas-otros) con dos cambios declarados: la geometría
(centro, áreas, calor conocido) se lee de un JSON (variable VRP_GEOM), y un calor conocido «sólo para controles»
(calor_solo_ctrl) aleja los discos de control sin vaciar el anillo de las áreas (por ejemplo, el disco viejo del
cráter de 2,2 km alrededor de un cráter nuevo más chico). Lo demás, idéntico. Texto original: S223, vrp-areas-otros: geometría y sensores para Lastarria y Nevados de Chillán. Generaliza comun.py de
pcc-vrp-areas (D:/vrp-trabajo/worktrees/s223-pcc-areas/experiments/_s223_pcc_vrp_areas/comun.py) a otro centro, a áreas
con un hueco (el campo 1 de Lastarria sin la parte del cráter) y a tres sensores. Ver ../METODO.md."""
import json, math
import numpy as np
from matplotlib.path import Path as MP

# (clave, nombre, lat, lon, radio_km, hueco) ; hueco = (lat, lon, radio) de un área que manda sobre ésta, o None.
# Fuente: config/areas_laboratorio.yaml de origin/main (copia en ../insumos) y vent_lat/vent_lon de volcanoes.yaml.
VOLCANES = {
    "Lastarria": {
        "nombre": "Lastarria", "pt": (-25.168, -68.507), "mirova_centro": (-25.16837, -68.50807),
        "areas": [("crater", "Cráter", -25.168, -68.507, 1.6, None),
                  ("campo1", "Campo fumarólico 1 (flanco NW)", -25.15477, -68.52147, 0.9, (-25.168, -68.507, 1.6))],
    },
    # Sólo para la prueba de identidad contra pcc-vrp-areas (prueba_identidad_pcc.py): mismo centro, áreas y calor
    # conocido que su comun.py. No se usa en las láminas.
    "PCCprueba": {
        "nombre": "Cordón Caulle (prueba)", "pt": (-40.495410, -72.160323), "mirova_centro": (-40.59, -72.12),
        "areas": [("crater", "Cráter 2011-2012", -40.525499, -72.146137, 2.2, None),
                  ("azufral", "El Azufral", -40.5456, -72.1710, 0.85, None),
                  ("sopas", "Las Sopas", -40.4954, -72.1608, 0.5, None)],
        "otros_calor": [("Los Venados", -40.47244, -72.19473, 0.6), ("Trahuilco", -40.45191, -72.25504, 0.3),
                        ("Dorsch4", -40.5359, -72.1493, 0.5), ("Foco1", -40.53, -72.145, 0.4),
                        ("Foco2", -40.55, -72.17, 0.4)],
    },
    "NevadosDeChillan": {
        "nombre": "Nevados de Chillán", "pt": (-36.863, -71.377), "mirova_centro": (-36.86483, -71.38068),
        "areas": [("crater", "Cráter", -36.863, -71.377, 4.0, None),
                  ("termas", "Termas de Chillán", -36.90389, -71.40149, 0.45, None),
                  ("aguascal", "Aguas Calientes", -36.90555, -71.37222, 0.5, None)],
    },
}

# Coeficientes y bandas de la vía (pipeline/mirova_v750_codigo.py: COEF_VRP_*, LAMBDA_*).
SENSORES = {
    "v375": {"nombre": "VIIRS 375 m", "coef": 1.80e7 * 0.140625 / 1e6, "lam_mir": 3.74, "a_pix": 0.140625},
    "v750": {"nombre": "VIIRS 750 m", "coef": 1.97e7 * 0.5625 / 1e6, "lam_mir": 4.05, "a_pix": 0.5625},
    "modis": {"nombre": "MODIS 1 km", "coef": 1.89e7 * 1.0 / 1e6, "lam_mir": 3.959, "a_pix": 1.0},
}
TECHO_I04 = 4.65933   # TECHO_I04_W, D38
SAT_BIT = 0b100
MIN_ANILLO = 15
MALLA_KM, LIM_COBERTURA_KM = 1.0, 18.0
ALCANCE_ALERTA_KM = 0.75   # atribución de una alerta a un área: R + 0,75 km (METODO.md 8), igual en los tres sensores
PIX_KM = {"v375": 0.375, "v750": 0.75, "modis": 1.0}
# Margen del anillo, exclusión del calor conocido y separación de controles: 2 píxeles de nadir, con anillo de 2,25 km
# de ancho (cambio 7 de la base de Cordón Caulle, commit e9fe69cf3; en V375 da los 0,75 / 0,75 a 3,0 / 1,5 km
# originales). Aquí lo aplica configurar(sensor) (METODO.md, cambio declarado 2, tras el verificador limpio).
MARGEN_FONDO_KM, ANILLO_INT_KM, ANILLO_EXT_KM, SEP_CTRL_KM = 0.75, 0.75, 3.0, 1.5


def configurar(sensor):
    global MARGEN_FONDO_KM, ANILLO_INT_KM, ANILLO_EXT_KM, SEP_CTRL_KM, LIM_COBERTURA_KM
    MARGEN_FONDO_KM = ANILLO_INT_KM = max(0.75, 2 * PIX_KM[sensor])
    ANILLO_EXT_KM = ANILLO_INT_KM + 2.25
    SEP_CTRL_KM = max(1.5, 2 * PIX_KM[sensor])
    # Con anillo de 2 km en MODIS el cráter de Chillán (R 4 km) no tiene ningún control a menos de 18 km; los recortes
    # cubren 25 km o más en el 95 % de las pasadas de los tres sensores, así que V750 y MODIS ponen controles hasta 25 km
    # (V375 sigue en 18 km: su anillo no cambia). El chequeo de cobertura por pasada sigue igual.
    LIM_COBERTURA_KM = 18.0 if sensor == "v375" else 25.0
    import os as _o
    if _o.environ.get("VRP_LIM_KM"):   # S224: Cordón Caulle usa 12 km en V375 (comun.py de pcc-vrp-areas, lim_km)
        LIM_COBERTURA_KM = float(_o.environ["VRP_LIM_KM"])
MIN_PIX_RESUELVE = 3


import os as _os
if _os.environ.get("VRP_GEOM"):
    _g = json.load(open(_os.environ["VRP_GEOM"], encoding="utf-8"))
    for _k, _v in _g["volcanes"].items():
        VOLCANES[_k] = {"nombre": _v["nombre"], "pt": tuple(_v["pt"]), "mirova_centro": tuple(_v["pt"]),
                        # ENMIENDA_1: un sexto elemento [lat, lon, radio] es un hueco (área = disco menos disco); sus
                        # controles tienen la misma forma (Geo.controles ya lo hace con hueco_relativo).
                        "areas": [tuple(a[:5]) + ((tuple(a[5]) if len(a) > 5 and a[5] else None),) for a in _v["areas"]],
                        "otros_calor": [tuple(c) for c in _v.get("otros_calor", [])],
                        "calor_solo_ctrl": [tuple(c) for c in _v.get("calor_solo_ctrl", [])]}


class Geo:
    def __init__(self, volcan):
        self.v = VOLCANES[volcan]
        self.pt = self.v["pt"]
        self.kx = 111.2 * math.cos(math.radians(self.pt[0]))
        self.ky = 111.2
        self.areas = self.v["areas"]
        self.calor = [(a[1], a[2], a[3], a[4]) for a in self.areas] + list(self.v.get("otros_calor", []))
        self.calor_ctrl = self.calor + list(self.v.get("calor_solo_ctrl", []))

    def dist(self, lat, lon, la, lo):
        return np.hypot((np.asarray(lat) - la) * self.ky, (np.asarray(lon) - lo) * self.kx)

    def a_latlon(self, x, y):
        return self.pt[0] + y / self.ky, self.pt[1] + x / self.kx

    def mascara(self, lat, lon, la, lo, R, hueco_rel):
        """Píxeles del área: centro a <= R de (la, lo), menos el hueco (desplazamiento relativo en grados y radio)."""
        m = self.dist(lat, lon, la, lo) <= R
        if hueco_rel is not None:
            dla, dlo, rh = hueco_rel
            m &= ~(self.dist(lat, lon, la + dla, lo + dlo) <= rh)
        return m

    def controles(self, polis, R, hueco_rel):
        out = []
        g = np.arange(-LIM_COBERTURA_KM, LIM_COBERTURA_KM + 1e-9, MALLA_KM)
        for x in g:
            for y in g:
                if math.hypot(x, y) + R + ANILLO_EXT_KM > LIM_COBERTURA_KM:
                    continue
                la, lo = self.a_latlon(x, y)
                if any(self.dist(la, lo, c[1], c[2]) - R - c[3] < SEP_CTRL_KM for c in self.calor_ctrl):
                    continue
                s = np.arange(-R, R + 1e-9, 0.1)
                sx, sy = np.meshgrid(s, s)
                k = np.hypot(sx, sy) <= R
                pla, plo = self.a_latlon(x + sx[k], y + sy[k])
                if en_agua(polis, pla, plo).any():
                    continue
                # el hueco (si existe) tampoco puede tocar calor conocido: el disco completo ya está a >= 1,5 km
                out.append((round(float(la), 5), round(float(lo), 5)))
        return out


def hueco_relativo(area):
    """(dlat, dlon, radio) del hueco respecto del centro del área, o None."""
    clave, nom, la, lo, R, h = area
    return None if h is None else (h[0] - la, h[1] - lo, h[2])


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


def planck(T, lam_um):
    """Radiancia espectral (W m-2 sr-1 um-1) de un cuerpo negro a T (K) y lam (um); c1, c2 como comun.planck_i4."""
    T = np.asarray(T, float)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        return 1.191042e8 / (lam_um ** 5 * (np.exp(1.4387752e4 / (lam_um * T)) - 1.0))


def bt_inv(L, lam_um):
    """Temperatura de brillo (K) a partir de la radiancia espectral L a lam (um); inversa de planck()."""
    L = np.asarray(L, float)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        return 1.4387752e4 / (lam_um * np.log(1.0 + 1.191042e8 / (lam_um ** 5 * L)))
