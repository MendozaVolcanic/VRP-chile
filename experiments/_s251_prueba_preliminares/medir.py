"""Mide un recorte con y sin cada regla. Los volcanes ajenos entran como un preliminar: grilla propia, caja de siempre, crater en el centro de la grilla.
Necesita VRP_PROFILE=_s172_retro_prelim_s251 (el de los 42 con las reglas); el brazo «hoy» las apaga y queda igual a sombra_34."""
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1]))
import pipeline.mirova_v750_codigo as MV  # noqa: E402
import pipeline.profile as P  # noqa: E402

assert P.PROFILE_NAME == "_s172_retro_prelim_s251", P.PROFILE_NAME
MV.GENERAR_MINIATURA = False
_memoria: dict = {}


def _sin_repetir(f):
    """Los brazos comparten la interpolación y casi siempre el relleno del fondo, que es lo caro: la misma entrada no se calcula dos veces."""
    def g(*a, **k):
        clave = (f.__name__, tuple(x.tobytes() if isinstance(x, np.ndarray) else repr(x) for x in a), repr(sorted(k.items())))
        if clave not in _memoria:
            _memoria[clave] = f(*a, **k)
        r = _memoria[clave]
        return tuple(x.copy() for x in r) if isinstance(r, tuple) else r.copy()
    return g


MV.remuestrear_grilla, MV._fillmissing2_lineal = _sin_repetir(MV.remuestrear_grilla), _sin_repetir(MV._fillmissing2_lineal)
CAJA, FONDO, B32 = "ENABLE_V375_CAJA_CENTRO", "ENABLE_VIIRS_FONDO_DESDE_SUR", "MODIS_BANDA32_NOCHE"
TECHO = ("ENABLE_V375_SATURADAS_AL_TECHO", "ENABLE_V375_TECHO_367K")
RESTO = ("MODIS_BANDA32_DIA", "ENABLE_V375_DIA_20_15", "ENABLE_V375_PISO_DIA_004", "ENABLE_V375_CAJA_CAULLE", "ENABLE_MODIS_CAJA_PROPIA")
REGLAS = (CAJA, FONDO, B32, *TECHO, *RESTO)   # todo lo que separa al perfil de prueba de sombra_34
NUEVO = {k: getattr(P, k) for k in REGLAS}
VIEJO = {k: "apagada" if "BANDA32" in k else False for k in REGLAS}
BRAZOS = {"VIIRS375": {"hoy": (), "caja": (CAJA,), "caja_fondo": (CAJA, FONDO), "todo": REGLAS},
          "VIIRS750": {"hoy": (), "todo": REGLAS}, "MODIS": {"hoy": (), "todo": REGLAS}}


def agregar_grillas(objetivos):
    for o in objetivos:
        MV._referencias().setdefault(o["volcan"], {**{k: o[k] for k in ("epsg", "x0", "y0", "centro_lat", "centro_lon")},
                                                   "roi_v750": "def"})


def medir(rad, lat, lon, ang, volcan, familia, linea0=0):
    """{brazo: {mw, npix, l_hot, l_bk, dist, celdas}} o None si la imagen no cubre el volcán."""
    g, out = MV.grilla_del_volcan(volcan, paso_m=MV.FAMILIAS[familia]["paso_m"], clave_roi=MV.FAMILIAS[familia]["clave_roi"]), {}
    _memoria.clear()
    for b, puestas in BRAZOS[familia].items():
        for k in REGLAS:
            setattr(P, k, NUEVO[k] if k in puestas else VIEJO[k])
        r = MV.calcular_vrp_granulo(rad, lat, lon, ang, volcan, g["centro_lat"], g["centro_lon"], None, familia, familia=familia, linea0=linea0)
        if r is None:
            return None
        d = r["diag_codigo_mirova"]
        out[b] = {"mw": r["vrp_mw"], "npix": r["n_anomalous_pixels"], "l_hot": d.get("L_hot"), "l_bk": d.get("L_bk"),
                  "motivo": d.get("motivo_vacio"), "dia": d.get("dayflag"), "techo": d.get("px_saturados_al_techo"),
                  "dist": (r.get("primary_cluster") or {}).get("centroid_dist_km"),
                  "celdas": [[p["fila"], p["col"]] for p in r["anomaly_pixels"]]}
    return out


def objetivos():
    return json.loads((AQUI / "objetivos.json").read_text(encoding="utf-8"))
