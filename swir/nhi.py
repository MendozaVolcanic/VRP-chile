# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/nhi.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Contar los píxeles calientes de 20 m (Sentinel-2 MSI) o 30 m (Landsat OLI) dentro de un área
#                 chica sobre el cráter (un círculo o una caja) y clasificarlos en tres intensidades: media-baja,
#                 alta y extrema; y sumar la radiancia SWIR de esos píxeles. Es LABORATORIO: muestra la
#                 superficie caliente que MIROVA y VRP Chile promedian en un píxel de 375 a 1000 m. No decide
#                 alertas, no entra al VRP ni a ningún valor publicado del tablero operacional.
# Lógica        : (1) radiancia espectral TOA de cada banda desde el DN de nivel 1; (2) dos índices normalizados,
#                 NHI_SWIR = (L2.2 - L1.6)/(L2.2 + L1.6) y NHI_SWNIR = (L1.6 - L0.8)/(L1.6 + L0.8); (3) tres
#                 clases EXCLUSIVAS con los umbrales del NHI Tool v1.5; (4) conteo y suma dentro del área.
# Modelo/método : Reglas físicas determinísticas, sin ML (punto 5.5 Res. 372). Port del código público del NHI
#                 Tool de Google Earth Engine (copia en nhi_tool_source.js del repo MendozaVolcanic/NHI-v1,
#                 líneas 134-252) y de Genzano, Pergola y Marchese 2020, Remote Sensing 12:3232, DOI
#                 10.3390/rs12193232, Ec. 1 y 2 y Tabla 1. Marchese et al. 2019, Remote Sensing 11:2876 (Ec. 1-2).
#                 El NHI es de CNR-IMAA (Potenza), no de MIROVA (regla A9): es un producto paralelo.
# Datos entrada : DN de nivel 1 de S2 B5, B8A, B11, B12 (o Landsat B1, B5, B6, B7 en radiancia), con su
#                 irradiancia solar, U, offset y ángulo cenital del metadato del producto y de la tesela.
#                 SIN datos personales.
# Variables     : umbrales del NHI Tool (b2200 > 2; b703 < 90 y < 70; ND(2200, 800) > -0,6 y > -0,3;
#                 b800 > 10; extrema con b1600 >= 70 en S2 y >= 74 en Landsat). Salidas: n_media_baja, n_alta,
#                 n_extrema, n_total, suma_b1600, suma_b2200, n_pix_area, area_completa.
# Limitaciones  : de día y con luz solar reflejada sumada a la emisión; la suma de radiancia no es potencia; B11 y
#                 B12 saturan sobre lava expuesta (un píxel saturado en las dos puede quedar sin clase); con nube o
#                 pluma sobre el cráter un cero es «no observable», no «frío».
# Responsable   : laboratorio VRP Chile (S230). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Funciones puras del NHI para el laboratorio: radiancia, clases, áreas y resumen.

Reutilizables: reciben arreglos de una escena ya recortada (cualquier lector) y una máscara de área hecha con
`mascara_circulo` o `mascara_caja`. No bajan nada: eso lo hace `swir/laboratorio_nhi.py`.
"""
from __future__ import annotations

import re

import numpy as np

EPS = 1e-12


# POR QUÉ radiancia TOA y no reflectancia: los umbrales absolutos del NHI Tool (b2200 > 2, b703 < 90, b1600 >= 70)
# están en W m-2 sr-1 um-1 de techo de atmósfera. La conversión es la de las líneas 172-183 del código GEE:
# b = DN_armonizado * ESUN * cos(cenit medio) / (pi * 10000 / U). Desde la línea base 04.00 el DN trae un offset de
# -1000 (RADIO_ADD_OFFSET); GEE lo resta en su colección armonizada. DN 0 es «sin dato».
def radiancia_toa_s2(dn, offset, cuantificacion, esun, u, zenit_deg):
    dn = np.asarray(dn, dtype=np.float64)
    out = np.maximum(dn + offset, 0.0) * esun * np.cos(np.radians(zenit_deg)) / (np.pi * cuantificacion / u)
    return np.where(dn > 0, out, np.nan)


def _nd(a, b):
    return (a - b) / (a + b + EPS)


# POR QUÉ tres clases exclusivas: el NHI Tool pinta en amarillo lo que sólo marca NHI_SWIR (fuente caliente de
# intensidad media o baja: 2,2 um supera a 1,6 um), en rojo lo que marca NHI_SWNIR (más caliente: 1,6 um supera
# además a 0,86 um) y en violeta los píxeles «extremos», donde 1,6 um satura y los dos índices fallan. La regla
# media-baja excluye a la alta (línea 193 del código GEE: NHI_SWNIR_S2 == 0). Los filtros de b703 (705 nm) sacan
# nubes y nieve iluminadas; ND(2200, 800) saca el error de corregistro entre bandas de MSI.
def clases_nhi_s2(b703, b800, b1600, b2200):
    b703, b800, b1600, b2200 = (np.asarray(x, dtype=np.float64) for x in (b703, b800, b1600, b2200))
    swir, swnir, miss = _nd(b2200, b1600), _nd(b1600, b800), _nd(b2200, b800)
    with np.errstate(invalid="ignore"):
        alta = (swnir > 0) & (b800 > 10) & (b2200 > 2) & (b703 < 70) & (miss > -0.3)
        media = (swir > 0) & ~alta & (b2200 > 2) & (b703 < 90) & (miss > -0.6)
        extrema = ~alta & ~media & (b1600 >= 70) & (b703 < 70)
    return media, alta, extrema


# Landsat 8/9 OLI (líneas 149-162): sin filtro de corregistro; el extremo usa b1600 >= 74 y la banda costera (b400)
# < 70. La Tabla 1 de Genzano 2020 dice 71,3; se sigue el código, que es lo que corre la herramienta.
def clases_nhi_landsat(b400, b800, b1600, b2200):
    b400, b800, b1600, b2200 = (np.asarray(x, dtype=np.float64) for x in (b400, b800, b1600, b2200))
    swir, swnir = _nd(b2200, b1600), _nd(b1600, b800)
    with np.errstate(invalid="ignore"):
        alta = (b2200 > 2) & (swnir > 0)
        media = (b2200 > 2) & ~alta & (swir > 0)
        extrema = ~alta & ~media & (b1600 >= 74) & (b400 < 70)
    return media, alta, extrema


def _transformador(src, dst):
    from pyproj import Transformer
    return Transformer.from_crs(src, dst, always_xy=True)


def xy_a_latlon(crs, x, y):
    lon, lat = _transformador(crs, "EPSG:4326").transform(x, y)
    return lat, lon


def _centros_xy(forma, transform):
    """Centros de píxel en el CRS de la escena; transform en orden GDAL (x0, dx, rx, y0, ry, dy) o Affine."""
    t = tuple(transform)[:6]
    if len(t) == 6 and abs(t[1]) > 0 and t[2] == 0 and t[4] == 0:      # GDAL (x0, dx, 0, y0, 0, dy)
        x0, dx, _, y0, _, dy = t
    else:                                                               # Affine (a, b, c, d, e, f)
        dx, _, x0, _, dy, y0 = t
    filas, cols = np.mgrid[0:forma[0], 0:forma[1]]
    return x0 + (cols + 0.5) * dx, y0 + (filas + 0.5) * dy


# POR QUÉ el área se mide en el plano UTM de la escena: los píxeles de nivel 1 están en esa grilla y la distancia
# en metros es exacta ahí; el centro (lat, lon) se proyecta una sola vez.
def mascara_circulo(forma, transform, crs, lat, lon, radio_m):
    x, y = _centros_xy(forma, transform)
    cx, cy = _transformador("EPSG:4326", crs).transform(lon, lat)
    return (x - cx) ** 2 + (y - cy) ** 2 <= radio_m ** 2


def mascara_caja(forma, transform, crs, lat, lon, semilado_m):
    x, y = _centros_xy(forma, transform)
    cx, cy = _transformador("EPSG:4326", crs).transform(lon, lat)
    return (np.abs(x - cx) <= semilado_m) & (np.abs(y - cy) <= semilado_m)


def distancia_m(forma, transform, crs, lat, lon):
    x, y = _centros_xy(forma, transform)
    cx, cy = _transformador("EPSG:4326", crs).transform(lon, lat)
    return np.hypot(x - cx, y - cy)


# POR QUÉ la suma sin pesos sobre los píxeles NHI: es lo que grafica el NHI Tool (reduceRegion sum unweighted de
# b1600nm y b2200nm, líneas 233-252). Escala con el tamaño y con la intensidad de la superficie caliente.
def resumen_area(media, alta, extrema, b1600, b2200, valido, area):
    sel_valido = valido & area
    nhi = (media | alta | extrema) & sel_valido
    return {
        "n_pix_area": int(area.sum()),
        "area_completa": bool(valido[area].all()) if area.any() else False,
        "n_media_baja": int((media & sel_valido).sum()),
        "n_alta": int((alta & sel_valido).sum()),
        "n_extrema": int((extrema & sel_valido).sum()),
        "n_total": int(nhi.sum()),
        "suma_b1600": float(np.nansum(np.asarray(b1600)[nhi])),
        "suma_b2200": float(np.nansum(np.asarray(b2200)[nhi])),
    }


# POR QUÉ: un cero con el área tapada no es un cero térmico. El NHI Tool descarta como nube o nieve iluminada los
# píxeles con b703 >= 70 (705 nm brillante, umbral de la regla alta y de la extrema); la fracción del área válida en
# esa condición dice si la toma vio el cráter.
def fraccion_705_brillante(b703, area, valido):
    sel = area & valido
    with np.errstate(invalid="ignore"):
        brillante = (np.asarray(b703) >= 70) & sel
    return round(float(brillante.sum()) / max(int(sel.sum()), 1), 3)


# POR QUÉ esta corrección: en Earth Search, los ítems de la colección sentinel-2-l1c de septiembre de 2022 a julio
# de 2023 apuntan al bucket de L2A (222 de 636 en Villarrica, medido en S230). Leerlos como L1C mezclaría
# reflectancia de superficie con radiancia TOA. El L1C existe en la misma ruta de tesela del bucket sentinel-s2-l1c.
def href_l1c(href):
    if href.startswith("s3://sentinel-s2-l1c/"):
        return href, False
    if href.startswith("s3://sentinel-s2-l2a/"):
        return href.replace("s3://sentinel-s2-l2a/", "s3://sentinel-s2-l1c/", 1), True
    raise ValueError(f"bucket inesperado en {href}")


def parsear_producto(xml):
    """Irradiancia solar por banda, offset radiométrico, U y cuantificación del metadata.xml del producto L1C."""
    irr = {int(b): float(v) for b, v in re.findall(r'<SOLAR_IRRADIANCE bandId="(\d+)"[^>]*>([\d.]+)<', xml)}
    off = {int(b): float(v) for b, v in re.findall(r'<RADIO_ADD_OFFSET band_id="(\d+)">(-?[\d.]+)<', xml)}
    u = float(re.search(r"<U>([\d.]+)</U>", xml).group(1))
    q = float(re.search(r"<QUANTIFICATION_VALUE[^>]*>([\d.]+)<", xml).group(1))
    return {"irradiancia": irr, "offset": off, "U": u, "cuantificacion": q}


def parsear_cenit_tesela(xml):
    """Ángulo cenital solar medio de la tesela (el MEAN_SOLAR_ZENITH_ANGLE que usa GEE)."""
    return float(re.search(r"<Mean_Sun_Angle>\s*<ZENITH_ANGLE[^>]*>([\d.]+)<", xml).group(1))
