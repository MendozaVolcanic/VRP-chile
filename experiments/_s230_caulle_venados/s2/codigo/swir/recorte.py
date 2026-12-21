# -*- coding: utf-8 -*-
"""Ventana de recorte: la caja de 10 km centrada en el volcán, sobre la grilla nativa de la escena.

POR QUÉ sobre la grilla nativa y sin remuestrear: un píxel caliente de 20 a 30 m que se promedia con sus vecinos al
remuestrear pierde la señal (en NHI-v1 el remuestreo bilineal a 400 x 400 la borraba). La caja se arma con el píxel
que contiene al volcán en el centro y n píxeles a cada lado, n = round(semilado / tamaño de píxel): en Sentinel-2
(20 m) y 5 km da 501 x 501, el tamaño que cita Massimetti et al. 2020 §2.2 («cropped in a mask of 10 km size
(501×501 pixel), centered on the coordinates of each volcano summit»); en Landsat (30 m) da 335 x 335 (10,05 km).
Si la caja se sale de la escena, el lector rellena con «sin dato» (boundless) y lo marca en `valido`.
"""
from __future__ import annotations

import logging
import math
import os
import re
from contextlib import contextmanager
from functools import lru_cache


# POR QUÉ: al leer por rangos HTTP, GDAL no lista la carpeta remota en cada apertura (más lento) y tiene tope de tiempo
# y reintentos, para que una conexión colgada haga fallar la lectura en vez de agotar el tiempo del workflow.
# CPL_LOG: la salida nativa de GDAL (avisos de sus hilos de trabajo, con la URL) va al dispositivo nulo (ver swir/__init__).
OPCIONES_GDAL = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_TIMEOUT": "60", "GDAL_HTTP_MAX_RETRY": "3",
                 "GDAL_HTTP_RETRY_DELAY": "5", "CPL_DEBUG": False, "CPL_LOG": os.devnull}


# POR QUÉ: las URL de descarga de M2M pueden llevar firma o token, y el repo y los registros de GitHub Actions son
# públicos. GDAL, al reintentar un 503 o 429, avisa «HTTP error code: 503 - <URL completa>. Retrying...» y rasterio lo
# pasa a logging como WARNING; urllib3 en DEBUG registra la ruta con su query. Mientras se lee, esos registros
# suben a ERROR y, por si algo pasa igual, un filtro cambia toda URL por «<url>» (re-verificación del PR #1263).
REGISTROS_CON_URL = ("rasterio", "rasterio._env", "urllib3", "urllib3.connectionpool")
_URL = re.compile(r"(?:https?|s3|gs|/vsi\w+)://?\S+|/vsicurl/\S+|\?[^\s]*(?:token|sig|signature|X-Amz)[^\s]*",
                  re.IGNORECASE)


class _FiltroSinUrl(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        texto = record.getMessage()
        if _URL.search(texto):
            record.msg, record.args = _URL.sub("<url>", texto), ()
        return True


def sin_url(texto: str) -> str:
    """El texto con cada URL (y cada query con token o firma) reemplazada por «<url>»."""
    return _URL.sub("<url>", texto)


@contextmanager
def sin_urls_en_registros():
    """Durante el bloque, rasterio, GDAL y urllib3 no registran nada bajo ERROR y no dejan URL en lo que registran."""
    filtro = _FiltroSinUrl()
    previos = {}
    for nombre in REGISTROS_CON_URL:
        registro = logging.getLogger(nombre)
        previos[nombre] = registro.level
        if registro.getEffectiveLevel() < logging.ERROR:
            registro.setLevel(logging.ERROR)
        registro.addFilter(filtro)
    try:
        yield
    finally:
        for nombre, nivel in previos.items():
            registro = logging.getLogger(nombre)
            registro.setLevel(nivel)
            registro.removeFilter(filtro)


@lru_cache(maxsize=16)
def _desde_latlon(crs: str):
    from pyproj import Transformer
    return Transformer.from_crs("EPSG:4326", crs, always_xy=True)


def ventana_caja(transform: tuple, crs: str, lat: float, lon: float, semilado_km: float) -> dict:
    """Ventana entera de la caja en la grilla de la escena.

    transform: geotransform GDAL (x0, dx, 0, y0, 0, dy) de la banda completa, sin rotación.
    Devuelve {col_off, fila_off, ancho, alto, transform} con el transform GDAL de la caja.
    """
    x0, dx, r1, y0, r2, dy = (float(v) for v in transform)
    if r1 != 0 or r2 != 0:
        raise ValueError("la escena tiene rotación; el recorte supone grilla norte arriba")
    x, y = _desde_latlon(crs).transform(lon, lat)
    col = math.floor((x - x0) / dx)
    fila = math.floor((y - y0) / dy)
    n = round(semilado_km * 1000.0 / abs(dx))
    if round(semilado_km * 1000.0 / abs(dy)) != n:
        raise ValueError("píxel no cuadrado")
    col_off, fila_off = col - n, fila - n
    lado = 2 * n + 1
    return {"col_off": col_off, "fila_off": fila_off, "ancho": lado, "alto": lado,
            "transform": (x0 + col_off * dx, dx, 0.0, y0 + fila_off * dy, 0.0, dy)}


def _dentro(lon: float, lat: float, anillo: list) -> bool:
    """Punto en polígono por cruce de rayos (lon/lat; basta para huellas de 110 a 185 km lejos de la línea de fecha)."""
    adentro = False
    n = len(anillo)
    for i in range(n):
        x1, y1 = anillo[i][:2]
        x2, y2 = anillo[(i + 1) % n][:2]
        if (y1 > lat) != (y2 > lat):
            xc = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
            if lon < xc:
                adentro = not adentro
    return adentro


def contiene(geom: dict, lon: float, lat: float) -> bool:
    """¿La huella GeoJSON (Polygon o MultiPolygon, lon/lat) contiene al punto?"""
    if geom["type"] == "Polygon":
        anillos = [geom["coordinates"][0]]
    elif geom["type"] == "MultiPolygon":
        anillos = [p[0] for p in geom["coordinates"]]
    else:
        raise ValueError(f"geometría {geom['type']} no esperada")
    return any(_dentro(lon, lat, a) for a in anillos)


def caja_completa(geom: dict, lat: float, lon: float, semilado_km: float) -> bool:
    """¿La huella contiene las cuatro esquinas del rectángulo de `limites_latlon` (y por lo tanto la caja)?"""
    lon0, lat0, lon1, lat1 = limites_latlon(lat, lon, semilado_km)
    return all(contiene(geom, x, y) for x, y in ((lon0, lat0), (lon1, lat0), (lon1, lat1), (lon0, lat1)))


def limites_latlon(lat: float, lon: float, semilado_km: float) -> tuple[float, float, float, float]:
    """Rectángulo (lon_min, lat_min, lon_max, lat_max) que contiene la caja, para buscar en catálogos.

    Aproximación esférica con 10 % de margen: sólo sirve para filtrar escenas, no para recortar.
    """
    dlat = semilado_km * 1.1 / 111.32
    dlon = semilado_km * 1.1 / (111.32 * math.cos(math.radians(lat)))
    return lon - dlon, lat - dlat, lon + dlon, lat + dlat
