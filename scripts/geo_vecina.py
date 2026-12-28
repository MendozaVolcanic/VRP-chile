# ════════════════════════════════════════════════════════════════════
# FICHA SDA · geo_vecina.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Bajar la geolocalizacion del archivo anterior y del siguiente de una pasada, para saber si el satelite
#                 paso de lado cuando el volcan quedo en la juntura de dos archivos.
# Lógica        : Pide a NASA el producto de posiciones del mismo satelite por su minuto (5 antes y despues en MODIS, 6 en
#                 VIIRS) y baja los dos. Si falta uno, error: quien llama no puede decir «borde».
# Modelo/método : Busqueda por hora. Sin aprendizaje automatico.
# Datos entrada : Catalogo y archivos publicos de NASA. SIN datos personales.
# Limitaciones  : Un solo intento. No mide nada ni cambia ningun record.
# Refs/datos    : scripts/borde_pasada.py. Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""S245 (decisión 1 del acta de la ronda 19; aprobado por Nicolás el 2026-12-27).

POR QUÉ se busca por hora y no por lugar: el catálogo ofrece los archivos cuya huella toca el volcán, y el vecino que hace falta
es justo uno que no lo toca (Michinmahuida, 2026-12-16: ofreció el de 09:10 y no el de 09:05).
Un solo intento, y sus errores no se anotan como falla de cobertura: la pasada no está pendiente, sólo queda sin explicar y
avisa. Por eso no usa fetch.download_granules, que ante un corte espera minutos y da por caído el servidor para el resto."""
from datetime import datetime, timedelta
from pathlib import Path

from pipeline import fetch

MINUTOS = {"MODIS": 5, "VIIRS": 6}       # largo de cada archivo


def producto_geo(plataforma: str) -> str:
    """Clave de fetch.PRODUCTS: VIIRS_NOAA21_750 -> VIIRS_NOAA21_MOD_GEO."""
    return plataforma.removesuffix("_750") + ("_MOD_GEO" if plataforma.endswith("_750") else "_GEO")


def _buscar(producto: str, minuto: str):
    t = datetime.strptime(minuto, "%Y-%m-%d %H:%M")
    for nombre, version in fetch._intentos(producto):            # primero el definitivo, después el rápido
        for g in fetch.earthaccess.search_data(short_name=nombre, version=version, count=20,
                                               temporal=(t.strftime("%Y-%m-%dT%H:%M:%S"), (t + timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%S"))):
            if fetch._minuto_granulo(g) == minuto:
                return g
    raise LookupError(f"NASA no ofrece {producto} de {minuto}")


def bajar(plataforma: str, minuto: str, destino: Path) -> list:
    """[anterior, siguiente]: las dos rutas, en orden de paso. LookupError si falta alguna."""
    t = datetime.strptime(minuto, "%Y-%m-%d %H:%M")
    paso = timedelta(minutes=MINUTOS[plataforma.split("_")[0]])
    granulos = [_buscar(producto_geo(plataforma), (t + s * paso).strftime("%Y-%m-%d %H:%M")) for s in (-1, 1)]
    almacen = getattr(fetch.earthaccess, "__store__", None)
    if almacen is not None and getattr(almacen, "in_region", False):
        almacen.in_region = False        # por HTTPS también en AWS us-west-2 (S182, ver fetch.download_granules)
    destino.mkdir(parents=True, exist_ok=True)
    rutas = []
    for g in granulos:                   # de a uno: así cada ruta es la de su archivo
        r = [Path(p) for p in fetch.earthaccess.download([g], local_path=str(destino))]
        if len(r) != 1 or not r[0].is_file():
            raise LookupError(f"no bajó {g['umm'].get('GranuleUR')}")
        rutas += r
    return rutas
