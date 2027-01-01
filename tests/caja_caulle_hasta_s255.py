# -*- coding: utf-8 -*-
"""S255: la caja de Cordón Caulle que regía cuando se armaron los reemplazos de S252 a S254 (borde norte en 8750 m).

POR QUÉ. Esos paquetes ya se aplicaron y sus records llevan la caja de entonces en la marca. Sus pruebas miran que el paquete sea
completo y de un solo método, y eso se juzga con la regla de su fecha. Con la de hoy se rehúsan, que es lo correcto: aplicarlos otra
vez devolvería la fila que sobraba."""
import copy

CAULLE, ANTES, HOY = "PuyehueCordonCaulle", [-4000, -250, 5000, 8750], [-4000, -250, 5000, 8375]


def poner(monkeypatch, RG):
    c = copy.deepcopy(RG.cajas())
    suya = c["VIIRS375"]["enable_v375_caja_caulle"][CAULLE]
    assert suya["rectangulo_m"] == HOY
    suya["rectangulo_m"] = ANTES
    monkeypatch.setattr(RG, "cajas", lambda: c)
