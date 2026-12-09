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

import math
from functools import lru_cache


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


def limites_latlon(lat: float, lon: float, semilado_km: float) -> tuple[float, float, float, float]:
    """Rectángulo (lon_min, lat_min, lon_max, lat_max) que contiene la caja, para buscar en catálogos.

    Aproximación esférica con 10 % de margen: sólo sirve para filtrar escenas, no para recortar.
    """
    dlat = semilado_km * 1.1 / 111.32
    dlon = semilado_km * 1.1 / (111.32 * math.cos(math.radians(lat)))
    return lon - dlon, lat - dlat, lon + dlon, lat + dlat
