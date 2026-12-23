# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/nhi_variantes.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Calcular, además del NHI Tool v1.5, variantes del índice NHI sobre la MISMA toma y la misma área,
#                 para compararlas contra v1.5 sin reemplazarlo. Es LABORATORIO: no decide alertas ni cambia el VRP.
# Lógica        : cada variante registrada declara sus sensores, las bandas que usa, su límite conocido y una función
#                 que devuelve tres clases exclusivas (media-baja, alta, extrema); se resume con nhi.resumen_area,
#                 igual que v1.5.
# Modelo/método : una variante, «junto a calor» (S234): las reglas de v1.5 sin `b800 > 10` en la clase alta y sin
#                 `b703 < 70` en la extrema, aceptadas sólo en cúmulos 8-conexos que contienen un píxel v1.5. Sale de un
#                 análisis propio de este proyecto, NO es el código del autor de la lámina de Villarrica: ése se agrega
#                 sólo cuando lo entregue, citado (plan S231, Tarea 15).
# Datos entrada : las radiancias TOA que ya lee swir/laboratorio_nhi.py. SIN datos personales.
# Limitaciones  : las de swir/nhi.py, más la de cada variante (campo `limite`, que el visor muestra al encenderla).
# Responsable   : laboratorio VRP Chile (S234). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Registro de variantes del NHI y su resumen por toma."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy import ndimage

from swir import nhi


@dataclass(frozen=True)
class Variante:
    id: str            # minúsculas y _; va en serie.json y en el nombre del PNG (<toma>__<id>.png)
    nombre: str        # rótulo del visor
    fuente: str        # de dónde sale la fórmula
    limite: str        # qué puede marcar mal; el visor lo muestra junto a la variante
    sensores: tuple    # valores de meta["sensor"] donde aplica: "S2", "L8", "L9"
    bandas: tuple      # claves de radiancia que usa; tienen que existir en lo que lee el lector
    clases: Callable   # rad -> (media, alta, extrema), arreglos booleanos exclusivos


# POR QUÉ crecer desde v1.5: la lava más caliente del lago también brilla a 0,7 um, y v1.5 la descarta como si fuera
# nube; la que emite en 1,6 um con poca luz a 0,86 um queda sin clase. Los dos filtros existen para sacar nube, nieve y
# errores de corregistro, así que quitarlos en todas partes es un riesgo: el píxel nuevo se acepta sólo si una cadena de
# píxeles vecinos (8-conexos) lo une a uno de v1.5. El costo está medido (S234, verificador con código propio): en 7 de 333
# tomas de Villarrica de 2022 a 2024 (tesela 18HYB) hay en el cráter un foco compacto en 1,6 y 2,2 um, compatible con lava (juicio visual,
# sin contrastar con reportes), entre nube o sobre nieve; v1.5 no marca ningún píxel y esta variante tampoco (150 píxeles).
def clases_junto_a_calor(rad):
    b703, b800, b1600, b2200 = (np.asarray(rad[k], dtype=np.float64) for k in ("b703", "b800", "b1600", "b2200"))
    # Un píxel sin dato en alguna banda no se clasifica ni une a otros.
    valido = np.isfinite(b703) & np.isfinite(b800) & np.isfinite(b1600) & np.isfinite(b2200)
    v15 = np.any(nhi.clases_nhi_s2(b703, b800, b1600, b2200), axis=0) & valido
    swir, swnir, miss = nhi._nd(b2200, b1600), nhi._nd(b1600, b800), nhi._nd(b2200, b800)
    with np.errstate(invalid="ignore"):
        alta = valido & (swnir > 0) & (b2200 > 2) & (b703 < 70) & (miss > -0.3)              # v1.5 pide además b800 > 10
        media = valido & (swir > 0) & ~alta & (b2200 > 2) & (b703 < 90) & (miss > -0.6)
        extrema = valido & ~alta & ~media & (b1600 >= 70)                                    # v1.5 pide además b703 < 70
    sel = ndimage.binary_propagation(v15, structure=np.ones((3, 3), bool), mask=media | alta | extrema)
    return media & sel, alta & sel, extrema & sel


REGISTRO: dict = {
    "junto_a_calor": Variante(
        id="junto_a_calor",
        nombre="«junto a calor» (variante de laboratorio, no es la fórmula del autor)",
        fuente="análisis propio de VRP Chile (2026-12-22): NHI Tool v1.5 sin b800 > 10 en la clase alta ni b703 < 70 en la "
               "extrema, sólo en cúmulos que contienen un píxel v1.5",
        limite="Sólo crece desde un píxel que v1.5 ya marcó: si v1.5 no marca nada en el recorte, la variante tampoco. En 7 "
               "de 333 tomas de Villarrica de 2022 a 2024 (medidas en la tesela vecina, 18HYB) eso dejó fuera 150 píxeles de un foco compacto en el cráter, compatible con lava "
               "(juicio visual, sin contrastar con reportes). Y una nube brillante pegada a un píxel caliente podría sumar "
               "píxeles que no son calor.",
        sensores=("S2",), bandas=("b703", "b800", "b1600", "b2200"), clases=clases_junto_a_calor),
}


def descripcion(activas):
    """{id: nombre, fuente y límite}: va en serie.json para que el visor nunca muestre una variante sin su límite."""
    return {v: {"nombre": REGISTRO[v].nombre, "fuente": REGISTRO[v].fuente, "limite": REGISTRO[v].limite} for v in activas}


def resumen_variantes(activas, sensor, rad, valido, mascara, registro=None):
    """{id: (resumen como nhi.resumen_area, (media, alta, extrema))} de las variantes activas que aplican al sensor."""
    reg = REGISTRO if registro is None else registro
    out = {}
    for vid in activas:
        if vid not in reg:
            raise KeyError(f"variante activa sin registrar: {vid}")
        v = reg[vid]
        if sensor not in v.sensores:
            continue
        faltan = [b for b in v.bandas if b not in rad]
        if faltan:
            raise KeyError(f"la variante {vid} usa bandas que el lector no lee: {faltan}")
        media, alta, extrema = (np.asarray(x, dtype=bool) for x in v.clases(rad))
        # POR QUÉ: las tres clases del NHI Tool son exclusivas; una variante que las cruza contaría dos veces un píxel.
        if ((media & alta) | (media & extrema) | (alta & extrema)).any():
            raise ValueError(f"la variante {vid} entrega clases que se solapan")
        out[vid] = (nhi.resumen_area(media, alta, extrema, rad["b1600"], rad["b2200"], valido, mascara),
                    (media, alta, extrema))
    return out
