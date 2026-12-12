# FICHA (SDA, CPLT 372): cajas de los brazos del A/B S221 «fuera de caja» (Copahue VIIRS 750 y Chaitén VIIRS 375).
# Medición, no producción: ningún módulo de pipeline/ importa este archivo; la vía sigue con su caja (def en Copahue
# V750, C13 en el cráter en VIIRS 375).
# POR QUÉ: en S220, 2 de 46 pasadas con alerta MIROVA y sin píxel nuestro tenían el píxel de MIROVA fuera de nuestra
# región sensible (BOX 2). Para saber si ampliarla recupera esas alertas y cuánto enciende que MIROVA no publica, cada
# brazo SOLO AGREGA celdas sensibles a la caja de producción (np.maximum: 2 > 1 > 0), y corre sobre la misma grilla.
# Por qué basta con eso: en el .m la media y la desviación del umbral salen de TODA la grilla (no de la caja); la caja
# sólo decide qué multiplicador y piso rige en cada celda (sensible 5 y 0,003 de noche; resto 10 y 0,02). De día los
# dos son 15 y 0,02: la caja no cambia nada de día.
#   A   producción (caja que arma calcular_vrp_granulo).
#   B1  A más el círculo de inner_radius_km (KML de MIROVA, volcanoes.yaml) alrededor de (X0, Y0) exacto, el centro de la
#       grilla del .m. Regla sin mirar dónde cayó la alerta. En Copahue V750 se parece al brazo B3 «inner» de V750-B,
#       que centra el círculo en la celda n // 2 y no en (X0, Y0): difieren en el borde del círculo.
#   B2  A más el cuadro mínimo que contiene la celda de la alerta perdida (Copahue: 9 x 9 en el centro, como def con
#       lado 9; Chaitén: C21 en el cráter). Hecho a la medida de la celda perdida: sólo de sensibilidad.
import numpy as np

from pipeline import mirova_v750_codigo as MV

LADO_B2 = {"VIIRS750": 9, "VIIRS375": 21}   # V375: el lado impar mínimo que contiene la celda [63, 75] (g1_geometria, antes de ver datos)


def circulo_centro(grilla, inner_km):
    """Celdas cuyo centro está a <= inner_km de (X0, Y0)."""
    n, paso = int(grilla["n"]), float(grilla["paso"])
    f0, c0 = MV.posicion_centro_grilla(grilla)
    r, q = np.indices((n, n))
    return np.hypot(r - f0, q - c0) * paso / 1000.0 <= inner_km + 1e-9


def caja_b1(box_a, grilla, inner_km):
    b = np.array(box_a, float).copy()
    b[circulo_centro(grilla, inner_km)] = 2
    return np.maximum(np.array(box_a, float), b)


def caja_b2(box_a, grilla, familia, vent_lat, vent_lon, lado_v375=None):
    a = np.array(box_a, float)
    if familia == "VIIRS750":
        n = int(grilla["n"])
        extra = MV.caja_roi("def", n=n, lado_sensible=LADO_B2["VIIRS750"], lado_anillo=21, paso_m=float(grilla["paso"]))
    else:
        cfg = MV.FAMILIAS["VIIRS375"]
        lado = LADO_B2["VIIRS375"] if lado_v375 is None else lado_v375
        extra = MV.caja_v375(grilla, vent_lat, vent_lon, lado_sensible=lado, half_roi1_m=cfg["roi1_half_m"])
    return np.maximum(a, extra)
