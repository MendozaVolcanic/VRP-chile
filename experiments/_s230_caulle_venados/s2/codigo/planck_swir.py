# -*- coding: utf-8 -*-
"""S230: ¿cuánto emite a 1,61 y 2,19 µm un suelo a 96 °C frente a la luz solar que refleja? Planck con c1 y c2 de
comun.py; luz reflejada típica L = rho * ESUN * cos(cenit) / pi con ESUN de B11 y B12 del metadato de una escena real
(ESUN = SOLAR_IRRADIANCE del metadato de S2B_MSIL1C_20250102T143739_N0511_R096_T19GBR_20250102T211456, leído con
swir/lector_s2.parsear_metadato_producto: B11 247,08 y B12 87,75 W m-2 um-1). Uso: python -I planck_swir.py"""
import math
C1, C2 = 1.191042e8, 1.4387752e4
B = lambda lam, T: C1 / (lam ** 5 * (math.exp(C2 / (lam * T)) - 1))
for T in (273.15 + 96, 273.15 + 200, 273.15 + 400, 273.15 + 800):
    print(f"T {T - 273.15:5.0f} °C: B(1,61 um) {B(1.61, T):.4g}, B(2,19 um) {B(2.19, T):.4g} W m-2 sr-1 um-1")
for lam, esun in ((1.61, 247.08), (2.19, 87.75)):
    for rho in (0.1, 0.3):
        print(f"reflejada a {lam} um con rho {rho}, cenit 40°: {rho * esun * math.cos(math.radians(40)) / math.pi:.3g} W m-2 sr-1 um-1")
