# ════════════════════════════════════════════════════════════════════
# FICHA SDA · recortes_via.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Guardar, durante un reproceso de la historia, el pedazo de imagen que usa el detector en cada volcán y
#                 pasada, para volver a medir sin bajar de nuevo la imagen de NASA.
# Lógica        : Al pasar por el detector copia lo que recibe, recortado a RADIO_KM del centro de la grilla. No cambia lo que
#                 el detector recibe ni lo que entrega.
# Modelo/método : Copia de datos. No detecta ni mide nada. Sin aprendizaje automatico.
# Datos entrada : Lo que reciben las funciones de pipeline/mirova_v750_codigo.py. SIN datos personales.
# Limitaciones  : Guarda en precisión simple (la de NASA); la cifra vuelve a menos de 0,002 MW. Sólo reprocesos, nunca el NRT.
# Refs/datos    : tests/test_recortes_via_s250.py. Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""S250: recortes de la vía «código MIROVA» para volver a medir la historia sin NASA.

POR QUÉ. Cada regla nueva de MIROVA obliga a medir de nuevo la historia, y casi todo el tiempo se va en bajar imágenes de un
satélite que ve cientos de kilómetros para usar un cuadro de 50. El recorte pesa unas mil veces menos. Con él, la próxima
regla se aplica en minutos y no ocupa el permiso de NASA que usa el monitoreo en vivo.

Si un recorte no se puede guardar, la medición sigue igual y queda contado: lo que importa es la medición."""
from __future__ import annotations

import contextlib
from collections import Counter
from pathlib import Path

import numpy as np

RADIO_KM = 48.0          # el detector usa 45 km (RADIO_RECORTE_KM); el resto es margen
MARGEN_FILAS = 20        # dos barridos de MODIS: una fila repetida se reconoce comparando con el barrido anterior
_MV = None


def _via():
    global _MV
    if _MV is None:
        import pipeline.mirova_v750_codigo as m
        _MV = m
    return _MV


def recortar(rad, lat, lon, angulos, volcan, familia, linea0=0):
    """dict de arreglos listo para guardar, o None si la imagen no cubre el volcán."""
    MV = _via()
    cfg = MV.FAMILIAS[familia]
    g = MV.grilla_del_volcan(volcan, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
    if g is None:
        return None
    la, lo = np.asarray(lat), np.asarray(lon)
    with np.errstate(invalid="ignore"):
        f, c = np.nonzero(MV._haversine(la.astype(float), lo.astype(float), g["centro_lat"], g["centro_lon"]) < RADIO_KM)
    if len(f) < 100:
        return None
    f0, f1 = max(f.min() - MARGEN_FILAS, 0), f.max() + 1 + MARGEN_FILAS
    w = (slice(f0, f1), slice(c.min(), c.max() + 1))
    simple = lambda x: np.asarray(x)[w].astype("f4")  # noqa: E731
    out = {"lat": simple(la), "lon": simple(lo), "linea0": np.int32(int(linea0) + f0), "col0": np.int32(c.min())}
    for k, v in rad.items():
        a = np.asarray(v) if v is not None else None
        if a is not None and a.shape == la.shape:
            out["rad_" + k] = a[w] if a.dtype == bool else a[w].astype("f4")
    for k, v in (angulos or {}).items():
        if v is not None:
            out["ang_" + k] = simple(v)
    return out


@contextlib.contextmanager
def guardando(carpeta):
    """Mientras dura, cada llamada al detector deja su recorte en carpeta/VOLCAN/. Entrega un Counter: guardados, sin_cubrir, fallidos."""
    MV, cuenta, ultima = _via(), Counter(), {"ruta": None, "extra": {}}
    base = Path(carpeta)
    originales = {n: getattr(MV, n) for n in ("calcular_vrp_granulo", "leer_radiancia_l1b", "leer_radiancia_modis")}

    def lector(nombre):
        def leer(ruta, *a, **k):
            ultima["ruta"] = Path(str(ruta)).name
            ultima["extra"] = {}
            d = originales[nombre](ruta, *a, **k)
            if nombre == "leer_radiancia_modis" and "TIR32" not in d:
                try:      # la banda 32 se guarda aunque el perfil no la use; al detector no se le pasa
                    from pipeline.process_modis import leer_banda_emisiva
                    ultima["extra"] = {"TIR32": leer_banda_emisiva(ruta, "32")}
                except Exception as e:  # noqa: BLE001
                    print(f"  recorte sin banda 32 en {ultima['ruta']}: {type(e).__name__}", flush=True)
            return d
        return leer

    def calcular(rad, lat, lon, angulos, nombre_volcan, *a, **k):
        familia = k.get("familia", "VIIRS750")
        try:
            z = recortar({**rad, **ultima["extra"]}, lat, lon, angulos, nombre_volcan, familia, k.get("linea0", 0))
            if z is None:
                cuenta["sin_cubrir"] += 1
            elif ultima["ruta"] is None:
                raise RuntimeError("no se sabe de qué archivo viene")
            else:
                d = base / nombre_volcan
                d.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(d / f"{familia}__{ultima['ruta']}.npz", **z)
                cuenta["guardados"] += 1
        except Exception as e:  # noqa: BLE001
            cuenta["fallidos"] += 1
            print(f"::warning::recorte no guardado {nombre_volcan} {ultima['ruta']}: {type(e).__name__}: {str(e)[:120]}", flush=True)
        return originales["calcular_vrp_granulo"](rad, lat, lon, angulos, nombre_volcan, *a, **k)

    MV.calcular_vrp_granulo = calcular
    for n in ("leer_radiancia_l1b", "leer_radiancia_modis"):
        setattr(MV, n, lector(n))
    try:
        yield cuenta
    finally:
        for n, f in originales.items():
            setattr(MV, n, f)


def medir(ruta, volcan, sensor):
    """El record de la vía desde un recorte guardado, con el perfil activo. volcan: la ficha de volcanoes.yaml."""
    MV = _via()
    with np.load(ruta) as z:
        d = {k: z[k] for k in z.files}
    familia = Path(ruta).name.split("__")[0]
    return MV.calcular_vrp_granulo({k[4:]: v for k, v in d.items() if k.startswith("rad_")}, d["lat"], d["lon"],
                                   {k[4:]: v for k, v in d.items() if k.startswith("ang_")}, volcan["name"],
                                   volcan.get("vent_lat", volcan["lat"]), volcan.get("vent_lon", volcan["lon"]),
                                   volcan.get("inner_radius_km"), sensor, familia=familia, linea0=int(d["linea0"]))
