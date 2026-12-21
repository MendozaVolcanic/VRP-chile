# -*- coding: utf-8 -*-
"""Capa SWIR diurna de VRP Chile (S216): lectores de Sentinel-2 L1C y Landsat 8/9, y detectores aparte.

POR QUÉ un paquete propio fuera de `pipeline/`: la capa SWIR (20 a 30 m, de día) no debe poder mover la detección
térmica nocturna MODIS/VIIRS de producción. `pipeline/` no importa `swir` (guarda en
tests/test_swir_separacion_pipeline_s216.py). Diseño y contrato: D:/vrp-trabajo/temporales/s216-swir/DISENO.md.
"""
import os as _os

# POR QUÉ: GDAL escribe por su manejador de errores en C (no por logging) los avisos que nacen en sus hilos de trabajo
# (decodificación JP2 en paralelo, descargas por rangos): «Warning 1: HTTP error code: 503 - <URL completa>.
# Retrying...». Ahí no llega el manejador de rasterio ni el filtro de swir.recorte.sin_urls_en_registros, y la URL
# de M2M puede llevar firma en registros públicos de Actions (validación real de S216: aviso nativo con la URL de
# un QUALIT de S2). CPL_LOG manda esa salida nativa al dispositivo nulo. GDAL lo lee la primera vez que usa su
# manejador por defecto, así que se fija al importar el paquete, antes de cualquier lectura; también va en
# swir.recorte.OPCIONES_GDAL. Lo que pasa por el hilo principal sigue llegando a logging (filtrado) y los errores
# reales siguen levantando excepciones.
_os.environ["CPL_LOG"] = _os.devnull
