# -*- coding: utf-8 -*-
"""La escena recortada: contrato entre los lectores (Sentinel-2 L1C, Landsat 8/9) y los detectores SWIR.

POR QUÉ un contrato único: los detectores (piso A, Massimetti et al. 2020; piso B, Layana et al. 2020 adaptado) se
prueban con matrices sintéticas y no saben de qué satélite vienen. Todo lo que depende del proveedor (escala de los
DN, offset del baseline, ángulo solar, bits de calidad) queda resuelto aquí antes de llegar a ellos, y lo que llega
es siempre reflectancia de techo de atmósfera (TOA) ya corregida por el ángulo solar, radiancia espectral TOA en
W m-2 sr-1 um-1 y, sólo en Landsat, la temperatura de brillo de la banda 10. Contrato completo:
D:/vrp-trabajo/temporales/s216-swir/DISENO.md §2.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np


@lru_cache(maxsize=16)
def _a_latlon(crs: str):
    from pyproj import Transformer
    return Transformer.from_crs(crs, "EPSG:4326", always_xy=True)


@dataclass
class EscenaRecortada:
    id_escena: str          # S2: nombre del producto (sin .SAFE); Landsat: LANDSAT_PRODUCT_ID
    plataforma: str         # "Sentinel-2A/B/C", "Landsat-8", "Landsat-9"
    sensor: str             # "MSI" u "OLI"
    fuente: str             # "earth-search", "usgs-m2m"
    nivel: str              # "L1C" (S2), "L1TP" / "L1GT" (Landsat)
    categoria: str | None   # Landsat: "T1", "T2", "RT"; S2: None
    fecha_utc: str          # ISO 8601 con Z, hora de adquisición, al segundo
    volcan: str             # nombre de volcanoes.yaml
    crs: str                # el de la escena: "EPSG:327xx" en S2; Landsat C2 usa UTM norte "EPSG:326xx"
    transform: tuple        # orden GDAL (x0, dx, 0, y0, 0, dy) de la caja recortada
    pixel_m: float          # 20 (S2) o 30 (Landsat)
    nir: np.ndarray         # reflectancia TOA, float32, NaN fuera del dato válido
    swir1: np.ndarray
    swir2: np.ndarray
    rad_nir: np.ndarray | None      # radiancia espectral TOA, W m-2 sr-1 um-1
    rad_swir1: np.ndarray | None
    rad_swir2: np.ndarray | None
    tir_rad: np.ndarray | None      # sólo Landsat B10
    tir_tb_k: np.ndarray | None
    # Máscaras booleanas del mismo tamaño. Un píxel saturado sigue siendo `valido` y conserva su reflectancia (en S2 un
    # DN de saturación 32767 da 3,18): el detector decide con saturado_* (verificador del PR #1263, hallazgo 12).
    saturado_nir: np.ndarray
    saturado_swir1: np.ndarray
    saturado_swir2: np.ndarray
    nube: np.ndarray | None
    valido: np.ndarray
    meta: dict = field(default_factory=dict)
    # Máscara del rótulo de la caja (`calidad.frac_nube_caja`), si difiere de `nube`: en Landsat, nube o cirro del
    # QA_PIXEL (R14FAB-105). None: el rótulo usa `nube`. Los detectores no la leen.
    nube_rotulo: np.ndarray | None = None

    def pixel_a_latlon(self, fila, col) -> tuple[float, float]:
        """Latitud y longitud (WGS84) del centro del píxel (fila, col) de la caja.

        Acepta escalares o arreglos (devuelve arreglos en ese caso).
        """
        x0, dx, _, y0, _, dy = self.transform
        x = x0 + (np.asarray(col, dtype=float) + 0.5) * dx
        y = y0 + (np.asarray(fila, dtype=float) + 0.5) * dy
        lon, lat = _a_latlon(self.crs).transform(x, y)
        if np.ndim(lat) == 0:
            return float(lat), float(lon)
        return np.asarray(lat), np.asarray(lon)
