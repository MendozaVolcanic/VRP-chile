# -*- coding: utf-8 -*-
"""Capa SWIR diurna de VRP Chile (S216): lectores de Sentinel-2 L1C y Landsat 8/9, y detectores aparte.

POR QUÉ un paquete propio fuera de `pipeline/`: la capa SWIR (20 a 30 m, de día) no debe poder mover la detección
térmica nocturna MODIS/VIIRS de producción. `pipeline/` no importa `swir` (guarda en
tests/test_swir_separacion_pipeline_s216.py). Diseño y contrato: D:/vrp-trabajo/temporales/s216-swir/DISENO.md.
"""
