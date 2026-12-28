# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/laboratorio_nhi.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Mantener al día, por área de config/laboratorio_nhi.yaml, la serie de píxeles calientes de
#                 Sentinel-2 (20 m) y Landsat 8/9 (30 m, S231) por intensidad NHI (swir/nhi.py), su radiancia SWIR
#                 y un recorte PNG por toma, junto al VRP nocturno de VRP Chile y de MIROVA del mismo volcán.
#                 Alimenta el visor de laboratorio frontend/experimental/nhi.html. No decide alertas ni cambia
#                 ningún valor publicado.
# Lógica        : agrupa las áreas del mismo volcán y tesela; por grupo busca en Earth Search (sentinel-2-l1c, sin
#                 credencial) y en USGS M2M (Landsat C2 L1, credencial USGS) las tomas que lo cubren, lee una sola
#                 ventana por toma por rangos HTTP (S2: B5, B8A, B11, B12; Landsat: B1, B5, B6, B7), pasa a radiancia
#                 TOA (metadato del producto y la tesela; en Landsat ML * DN + AL del MTL), recorta cada área,
#                 clasifica con las reglas de cada sensor de swir/nhi.py, deja una toma por paso (tesela preferida,
#                 T1 antes que RT, una fila WRS) y escribe data/laboratorio_nhi/<id>/serie.json y los PNG. S237: las
#                 tomas que no entran a la serie quedan en tomas_descartadas con su causa (y en tomas_fallidas las que
#                 no se pudieron leer), para que el visor no deje el día vacío sin explicación.
# Modelo/método : el de swir/nhi.py (NHI Tool v1.5; Genzano et al. 2020, Remote Sensing 12:3232).
# Datos entrada : Sentinel-2 L1C de ESA en el bucket público sentinel-s2-l1c; Landsat 8/9 OLI C2 L1 de USGS; VRP de data/mirova_equivalent/ (VRP
#                 Chile), latest_consolidado.csv (tabla de MIROVA del scraper) y, sólo en la carga histórica, el
#                 archivo OSF v2.5 de MIROVA (doi 10.17605/OSF.IO/ZM62W, CC BY 4.0). SIN datos personales.
# Responsable   : laboratorio VRP Chile (S230). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Serie de laboratorio NHI por área.

Uso:
  python -m swir.laboratorio_nhi --dias 15                         (diario, en Actions)
  python -m swir.laboratorio_nhi --area villarrica_crater --desde 2022-09-01 --hasta 2024-10-31   (historia, local)
  python -m swir.laboratorio_nhi --area PuyehueCordonCaulle --desde 2025-01-01 --sensores s2,landsat (las 5 áreas)
  python -m swir.laboratorio_nhi --solo-vrp --osf <VRP_GLOBAL_ARCHIVE_2025.csv>                   (VRP de MIROVA OSF)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import struct
import sys
import threading
import time
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import yaml

from swir import nhi, nhi_variantes

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config" / "laboratorio_nhi.yaml"
SALIDA = RAIZ / "data" / "laboratorio_nhi"
ESQUEMA = "lab-nhi-v1"
STAC = "https://earth-search.aws.element84.com/v1"
BUCKET_HTTP = "https://sentinel-s2-l1c.s3.eu-central-1.amazonaws.com/"
# banda NHI -> (asset de Earth Search, índice de banda en el metadato del producto L1C)
BANDAS = {"b703": ("rededge1", 4), "b800": ("nir08", 8), "b1600": ("swir16", 11), "b2200": ("swir22", 12)}
# Landsat 8/9 OLI: banda NHI -> número de banda del MTL y del archivo (B1 443 nm, B5 865 nm, B6 1610 nm, B7 2200 nm;
# las del NHI Tool, Genzano et al. 2020, Tabla 1).
BANDAS_LANDSAT = {"b400": 1, "b800": 5, "b1600": 6, "b2200": 7}
ARCHIVOS_LANDSAT = {**{n: f"_B{b}.TIF" for n, b in BANDAS_LANDSAT.items()}, "qa": "_QA_PIXEL.TIF", "mtl": "_MTL.txt"}
# QA_PIXEL de Landsat C2 (USGS, «Landsat Collection 2 Quality Assessment Bands»): bit 2 cirro, bit 3 nube, bit 5 nieve.
BITS_TAPADO_LANDSAT = (2, 3, 5)
MARGEN_M = 60.0
COLOR = {"media": (230, 194, 0), "alta": (232, 55, 27), "extrema": (155, 31, 168)}


def cargar_areas(ruta=CONFIG):
    with open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f)["areas"]


def variantes_activas(ruta=CONFIG):
    """Ids de variantes del NHI que se calculan además de v1.5 (config/laboratorio_nhi.yaml, variantes_activas)."""
    with open(ruta, encoding="utf-8") as f:
        return list(yaml.safe_load(f).get("variantes_activas") or [])


# ── PNG sin dependencias (zlib del estándar): el visor los agranda con image-rendering: pixelated ──
def png_rgb(rgb: np.ndarray) -> bytes:
    rgb = np.ascontiguousarray(rgb, dtype=np.uint8)
    h, w, _ = rgb.shape
    # POR QUÉ el filtro Up de PNG (cada fila menos la de arriba, módulo 256): sin pérdida, y en recortes grandes (el
    # cráter de Cordón Caulle, 240 x 240 px) el archivo queda unos 30 % más chico que sin filtro (S231).
    arriba = np.vstack([np.zeros((1, w, 3), np.uint8), rgb[:-1]])
    filas = (rgb - arriba).astype(np.uint8)
    crudo = b"".join(b"\x02" + filas[i].tobytes() for i in range(h))

    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(crudo, 9)) + trozo(b"IEND", b""))


# POR QUÉ falso color B12-B11-B8A: es la combinación en que la lava y los respiraderos se ven rojos o amarillos y la
# roca, la nieve y la nube se distinguen; el estiramiento es fijo (no por toma) para que el brillo se pueda comparar
# entre fechas: 0 a 40 W m-2 sr-1 um-1 en B12, 0 a 120 en B11 y 0 a 200 en B8A, raíz cuadrada.
def imagen_falso_color(b800, b1600, b2200):
    def est(x, tope):
        x = np.nan_to_num(np.asarray(x, dtype=np.float64), nan=0.0)
        return (np.sqrt(np.clip(x / tope, 0, 1)) * 255).astype(np.uint8)
    return np.dstack([est(b2200, 40.0), est(b1600, 120.0), est(b800, 200.0)])


def pintar_clases(fondo, media, alta, extrema):
    out = fondo.copy()
    for m, c in ((media, COLOR["media"]), (alta, COLOR["alta"]), (extrema, COLOR["extrema"])):
        out[m] = c
    return out


# ── Lectura ──
def _http(url, reintentos=4):
    for k in range(reintentos):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception:
            if k == reintentos - 1:
                raise
            time.sleep(2 * (k + 1))


def buscar(area, desde, hasta, intentos=4, espera_s=10):
    """Tomas de la tesela del área. POR QUÉ los reintentos: una falla pasajera de DNS o del catálogo no es «sin
    tomas»; sin ellos la corrida entera cae (pasó en S230 con el DNS local)."""
    import pystac_client
    for k in range(intentos):
        try:
            cat = pystac_client.Client.open(STAC)
            items = list(cat.search(collections=["sentinel-2-l1c"],
                                    intersects={"type": "Point", "coordinates": [area["lon"], area["lat"]]},
                                    datetime=f"{desde}/{hasta}").items())
            return [i for i in items if i.id.split("_")[1] == area["tesela"]]
        except Exception:
            if k == intentos - 1:
                raise
            time.sleep(espera_s * (k + 1))


def leer_toma(item, lugar, cache_prod):
    """Ventana de las 4 bandas de Sentinel-2 en radiancia TOA alrededor de `lugar` (lat, lon, recorte_m), con su grilla y
    metadatos. Un grupo de áreas del mismo volcán y tesela comparte una sola lectura (ver lugar_de_grupo)."""
    import rasterio
    from rasterio.warp import transform as warp_transform
    from rasterio.windows import from_bounds
    os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")
    os.environ.setdefault("AWS_REGION", "eu-central-1")
    os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
    hrefs, corregido = {}, False
    for n, (asset, _) in BANDAS.items():
        hrefs[n], c = nhi.href_l1c(item.assets[asset].href)
        corregido |= c
    prefijo = hrefs["b2200"].replace("s3://sentinel-s2-l1c/", "").rsplit("/", 1)[0] + "/"
    zen = nhi.parsear_cenit_tesela(_http(BUCKET_HTTP + prefijo + "metadata.xml"))
    info = json.loads(_http(BUCKET_HTTP + prefijo + "productInfo.json"))
    if info["path"] not in cache_prod:
        cache_prod[info["path"]] = nhi.parsear_producto(_http(BUCKET_HTTP + info["path"] + "/metadata.xml"))
    pm = cache_prod[info["path"]]
    s = lugar["recorte_m"]
    rad = {}
    for n, (_, ib) in BANDAS.items():
        with rasterio.open(hrefs[n]) as src:
            xs, ys = warp_transform("EPSG:4326", src.crs, [lugar["lon"]], [lugar["lat"]])
            win = from_bounds(xs[0] - s, ys[0] - s, xs[0] + s, ys[0] + s, src.transform).round_offsets().round_lengths()
            dn = src.read(1, window=win, boundless=True, fill_value=0)
            rad[n] = nhi.radiancia_toa_s2(dn, pm["offset"].get(ib, 0.0), pm["cuantificacion"], pm["irradiancia"][ib], pm["U"], zen)
            if n == "b2200":
                t = src.window_transform(win)
                transform = (t.c, t.a, t.b, t.f, t.d, t.e)       # orden GDAL
                crs = src.crs.to_string()
    return rad, transform, crs, {"producto": info["name"], "cenit_solar_deg": zen, "href_l2a_corregido": corregido,
                                 "pixel_m": abs(transform[1]), "sensor": "S2"}


# POR QUÉ una función pura: el grupo lee una ventana grande una vez y cada área toma de ahí su recorte, en la misma
# grilla de la escena y con el mismo redondeo que una lectura propia (rasterio from_bounds + round_offsets).
def recortar(rad, transform, crs, lat, lon, recorte_m):
    """Sub-ventana de semilado recorte_m centrada en (lat, lon). Devuelve (rad, transform GDAL, centro_px) o None si
    la sub-ventana se sale de la ventana leída."""
    from pyproj import Transformer
    x0, dx, _, y0, _, dy = transform
    cx, cy = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform(lon, lat)
    col = int(round((cx - recorte_m - x0) / dx)); fila = int(round((cy + recorte_m - y0) / dy))
    n = int(round(2 * recorte_m / abs(dx)))
    forma = next(iter(rad.values())).shape
    if col < 0 or fila < 0 or col + n > forma[1] or fila + n > forma[0]:
        return None
    sub = {b: v[fila:fila + n, col:col + n] for b, v in rad.items()}
    t = (x0 + col * dx, dx, 0.0, y0 + fila * dy, 0.0, dy)
    return sub, t, centro_en_pixeles(t, cx, cy)


def lugar_de_grupo(areas, margen_m=MARGEN_M):
    """Centro y semilado de la ventana que cubre todas las áreas de un grupo con su recorte (en metros, aproximado en
    grados locales). POR QUÉ el margen: el recorte de cada área se redondea a la grilla de la escena (2 píxeles de
    Landsat) y la grilla UTM está girada respecto de los meridianos (convergencia: unos 2 grados en Cordón Caulle,
    que cae al oeste del borde de la zona 19 en la tesela 19GBR); el giro corre un área lejana del centro hasta un 4 %
    de su distancia, y se le da el 10 %. Sin él, Trahuilco (a 6 km del centro del grupo) quedaba fuera de la ventana."""
    import math
    lat0 = sum(a["lat"] for a in areas) / len(areas); lon0 = sum(a["lon"] for a in areas) / len(areas)
    my = 111_320.0; mx = 111_320.0 * math.cos(math.radians(lat0))
    lejos = max(math.hypot((a["lat"] - lat0) * my, (a["lon"] - lon0) * mx) for a in areas)
    semi = max(max(abs(a["lat"] - lat0) * my, abs(a["lon"] - lon0) * mx) + a["recorte_m"] for a in areas) + margen_m + 0.1 * lejos
    return {"lat": lat0, "lon": lon0, "recorte_m": math.ceil(semi)}


def centro_en_pixeles(transform, x, y):
    """Centro del área en coordenadas de píxel del recorte (columna, fila; fraccionario, origen en la esquina
    noroeste). El visor dibuja ahí el círculo. transform en orden GDAL (x0, dx, 0, y0, 0, dy), dy negativo."""
    x0, dx, _, y0, _, dy = transform
    return [round((x - x0) / dx, 3), round((y - y0) / dy, 3)]


def armar_fila(item_id, props, meta, r, forma):
    """Fila de una toma en serie.json: lo que el visor lee (prueba test_campos_que_lee_el_visor...)."""
    return {
        "id": item_id, "fecha_utc": props["datetime"][:19] + "Z", "plataforma": props.get("platform"),
        "tesela": item_id.split("_")[1], "sensor": "S2", "nubes_escena_pct": props.get("eo:cloud_cover"),
        **meta, **r,
        "suma_b1600": round(r["suma_b1600"], 3), "suma_b2200": round(r["suma_b2200"], 3),
        "recorte_px": list(forma),
    }


_SESION_M2M = threading.Lock()
# Una sesión M2M dura 2 horas. Un 403 con la sesión abierta hace menos de esto no es vencimiento (es permiso, límite, o
# otro hilo la acaba de renovar).
EDAD_MIN_403_S = 3600
# Si USGS rechaza el ingreso, no se vuelve a intentar antes de esto: un ingreso por escena llevaría a RATE_LIMIT.
ESPERA_TRAS_FALLA_S = 300


def _renovar_sesion(cliente, error):
    """Abre otra sesión M2M sólo si el error es de la sesión (la clave vence a las 2 horas en una carga histórica).
    POR QUÉ no en cada reintento: la sesión es compartida entre hilos; renovarla por un 500 pasajero de un hilo
    corta las descargas de los otros y, en cadena, USGS responde RATE_LIMIT_USER_AUTH (S231: 278 de 378 escenas
    perdidas así en la primera carga de Villarrica)."""
    texto = str(error).upper()
    if cliente is None:
        return False
    vencida = any(k in texto for k in ("AUTH_INVALID", "AUTH_KEY", "UNAUTHORIZED", "EXPIRED", "HTTP 401"))
    # POR QUÉ también el 403, y sólo con sesión vieja (S234): tras una suspensión del computador USGS respondió HTTP 403 en
    # download-options con la sesión vencida, y la carga perdió 15 escenas de Tupungatito. Pero un 403 también puede ser
    # falta de permiso o un límite: renovar por cada uno llevaría otra vez a RATE_LIMIT_USER_AUTH. El 403 de una URL
    # firmada (MTL o banda) no es de la sesión: el reintento pide otra URL.
    prohibido = texto.startswith("M2M ") and "HTTP 403" in texto
    if not vencida and not prohibido:
        return False
    with _SESION_M2M:
        # Se mira dentro del candado: si otro hilo ya la renovó por el mismo vencimiento, la edad es de segundos.
        if not vencida and time.time() - getattr(cliente, "abierta_en", 0.0) < EDAD_MIN_403_S:
            return False
        if time.time() - getattr(cliente, "renovacion_fallida_en", 0.0) < ESPERA_TRAS_FALLA_S:
            return False
        try:
            cliente.salir(); cliente.entrar()
            return True
        except Exception:          # USGS no responde: el próximo intento falla con su propio error y se anota
            cliente.renovacion_fallida_en = time.time()
            return False


def procesar_toma_con_reintentos(item, areas, cache_prod, carpetas, cliente=None, intentos=3, espera_s=5):
    """POR QUÉ: una falla de red pasajera (DNS, lectura cortada, un 500 de USGS) no es una toma mala; se reintenta
    antes de anotarla. Una toma que falla igual queda fuera de ids_vistos, se anota en tomas_fallidas y se reintenta en la
    corrida siguiente mientras siga dentro de la ventana."""
    for k in range(intentos):
        try:
            return procesar_toma(item, areas, cache_prod, carpetas, cliente)
        except Exception as e:
            if k == intentos - 1:
                raise
            time.sleep(espera_s * (k + 1) * (3 if cliente is not None else 1))
            _renovar_sesion(cliente, e)


def es_landsat(item):
    return isinstance(item, dict) and "entity_id" in item


def leer_toma_landsat(item, lugar, cliente):
    """Ventana de B1, B5, B6 y B7 de Landsat 8/9 C2 L1 en radiancia TOA (ML * DN + AL del MTL, la radiancia calibrada
    que usa el NHI Tool) alrededor de `lugar`. Devuelve (rad, transform GDAL, crs, meta, props). Las URL de descarga
    llevan firma: nunca se registran (los errores de swir.lector_landsat sólo dicen banda y tipo)."""
    from swir import lector_landsat as ll
    urls = cliente.urls(item["entity_id"], item["id_escena"], ARCHIVOS_LANDSAT)
    faltan = sorted(set(ARCHIVOS_LANDSAT) - set(urls))
    if faltan:
        raise RuntimeError(f"{item['id_escena']}: USGS no entregó {faltan}")
    texto = ll._bajar_mtl(urls["mtl"], item["id_escena"])
    if item["id_escena"] not in texto:
        raise RuntimeError(f"{item['id_escena']}: el MTL bajado es de otra escena")
    mtl = ll.parsear_mtl(texto)
    elev = float(ll.valor_mtl(mtl, "SUN_ELEVATION"))
    if elev <= 0:
        raise ValueError(f"{item['id_escena']}: escena nocturna (SUN_ELEVATION {elev})")
    v, rad = None, {}
    for n, b in BANDAS_LANDSAT.items():
        dn, v, crs = ll._leer_ventana_url(urls[n], f"B{b}", v, lugar["lat"], lugar["lon"], lugar["recorte_m"] / 1000.0)
        rad[n] = ll.dn_a_radiancia_landsat(dn, ll.valor_mtl(mtl, f"RADIANCE_MULT_BAND_{b}"),
                                           ll.valor_mtl(mtl, f"RADIANCE_ADD_BAND_{b}"))
    rad["qa"], _, _ = ll._leer_ventana_url(urls["qa"], "QA_PIXEL", v)
    pid = str(ll.valor_mtl(mtl, "LANDSAT_PRODUCT_ID"))
    d = ll.describir_id(pid)
    partes = pid.split("_")
    meta = {"producto": pid, "cenit_solar_deg": round(90.0 - elev, 3), "href_l2a_corregido": False,
            "pixel_m": abs(v["transform"][1]), "sensor": "L8" if partes[0] == "LC08" else "L9",
            "tesela": partes[2], "categoria": d["categoria"]}
    props = {"datetime": ll.fecha_utc_mtl(mtl), "platform": d["plataforma"].lower(),
             "eo:cloud_cover": item.get("nubosidad_escena")}
    return rad, tuple(v["transform"]), crs, meta, props


def bandas_vacias(rad):
    """Bandas de radiancia sin ningún valor finito cuando alguna otra banda de la misma ventana sí tiene datos (la
    máscara QA de Landsat no cuenta). Lista vacía si todas tienen datos o si todas vienen vacías."""
    llenas = {b: bool(np.isfinite(v).any()) for b, v in rad.items() if b != "qa"}
    return sorted(b for b, ok in llenas.items() if not ok) if any(llenas.values()) else []


def procesar_toma(item, areas, cache_prod, carpetas, cliente=None):
    """Una lectura por toma para todas las áreas del grupo (mismo volcán y tesela) y un recorte por área. Devuelve
    {id de área: fila, o None si el recorte del área cae fuera de la ventana leída}."""
    lugar = lugar_de_grupo(areas)
    if es_landsat(item):
        rad, transform, crs, meta, props = leer_toma_landsat(item, lugar, cliente)
        item_id = item["id_escena"]
    else:
        rad, transform, crs, meta = leer_toma(item, lugar, cache_prod)
        item_id, props = item.id, item.properties
    # POR QUÉ: con la red inestable, un JP2 cortado se leyó como una banda entera en 0 sin error (8 de unos 120
    # recortes, informe de causas S231, §8d). DN 0 es «sin dato», el área quedaba incompleta y la toma pasaba a
    # ids_vistos: se perdía sin aviso. Las bandas de una misma tesela cubren la misma huella, así que una banda vacía
    # con las otras llenas es una lectura rota: se levanta un error para que procesar_toma_con_reintentos la repita y,
    # si sigue rota, quede como error y se intente en la corrida siguiente. Todas vacías a la vez es fuera de huella.
    vacias = bandas_vacias(rad)
    if vacias:
        raise RuntimeError(f"{item_id}: banda vacía con las otras con datos (lectura rota): {', '.join(vacias)}")
    out = {}
    for a in areas:
        rec = recortar(rad, transform, crs, a["lat"], a["lon"], a["recorte_m"])
        if rec is None:
            out[a["id"]] = None
            continue
        sub, t, centro = rec
        out[a["id"]] = procesar_radiancias(item_id, props, sub, t, crs, {**meta, "centro_px": centro}, a, carpetas[a["id"]])
    return out


def pct_con_dato(valido, mascara):
    """Porcentaje entero del área con dato en todas las bandas, hacia abajo: nunca dice 100 si falta un píxel."""
    return int(100 * int((valido & mascara).sum()) // max(int(mascara.sum()), 1))


def procesar_radiancias(item_id, props, rad, transform, crs, meta, area, carpeta):
    """Clases, resumen del área y PNG de una toma ya recortada al área. Sentinel-2 (meta["sensor"] == "S2"): radiancia
    TOA de b703, b800, b1600 y b2200. Landsat ("L8" o "L9"): b400, b800, b1600 y b2200."""
    landsat = meta.get("sensor", "S2") != "S2"
    brillo = "b400" if landsat else "b703"
    valido = np.all([np.isfinite(rad[n]) for n in (brillo, "b800", "b1600", "b2200")], axis=0)
    if landsat:
        media, alta, extrema = nhi.clases_nhi_landsat(rad["b400"], rad["b800"], rad["b1600"], rad["b2200"])
    else:
        media, alta, extrema = nhi.clases_nhi_s2(rad["b703"], rad["b800"], rad["b1600"], rad["b2200"])
    forma = rad["b2200"].shape
    if area["forma"] == "circulo":
        mascara = nhi.mascara_circulo(forma, transform, crs, area["lat"], area["lon"], area["radio_m"])
    else:
        mascara = nhi.mascara_caja(forma, transform, crs, area["lat"], area["lon"], area["semilado_m"])
    r = nhi.resumen_area(media, alta, extrema, rad["b1600"], rad["b2200"], valido, mascara)
    if not r["area_completa"]:
        r["pct_area_con_dato"] = pct_con_dato(valido, mascara)
    # POR QUÉ: un cero con el área tapada no es un cero térmico; la fracción del área tapada dice si la toma vio el
    # cráter. En Sentinel-2 se usa el filtro de nube y nieve iluminada del propio NHI Tool (b703 >= 70). En Landsat la
    # banda costera (b400 >= 70, que el NHI Tool usa sólo en el píxel extremo) pasa el umbral con cielo claro sobre la
    # cumbre nevada (Rayleigh y nieve; verificador S231, V5), así que se usa la máscara de USGS: QA_PIXEL nube, cirro o
    # nieve. Sin QA (tomas de prueba) queda la banda costera, rotulada como tal.
    if landsat and "qa" in rad:
        qa = np.asarray(rad["qa"]).astype(np.uint32)
        tapado = np.zeros(qa.shape, bool)
        for b in BITS_TAPADO_LANDSAT:
            tapado |= (qa >> b) & 1 == 1
        sel = mascara & valido
        r["frac_area_brillante"] = round(float((tapado & sel).sum()) / max(int(sel.sum()), 1), 3)
        r["banda_brillo"] = "QA_PIXEL nube, cirro o nieve"
    else:
        r["frac_area_brillante"] = nhi.fraccion_705_brillante(rad[brillo], mascara, valido)
        r["banda_brillo"] = "B1 443 nm" if landsat else "B5 705 nm"
    fondo = imagen_falso_color(rad["b800"], rad["b1600"], rad["b2200"])
    dentro = lambda m: m & mascara & valido
    (carpeta / "recortes").mkdir(parents=True, exist_ok=True)
    (carpeta / "recortes" / f"{item_id}.png").write_bytes(png_rgb(pintar_clases(fondo, dentro(media), dentro(alta), dentro(extrema))))
    # Sin píxeles NHI la imagen pintada es igual a la sin pintar: se guarda una sola (ahorra la mitad en áreas grandes).
    r["png_sin_pintar"] = r["n_total"] > 0
    if r["png_sin_pintar"]:
        (carpeta / "recortes" / f"{item_id}_img.png").write_bytes(png_rgb(fondo))
    # POR QUÉ un bloque aparte: la variante se compara contra v1.5 en la misma toma y la misma área, sin cambiar ningún
    # campo de v1.5 ni sus PNG. Su recorte (<toma>__<id>.png) se guarda sólo si se ve distinto del de v1.5; `png` le
    # dice al visor cuál mostrar.
    activas = variantes_activas()
    if activas:
        r["variantes"] = {}
        for vid, (rv, clases) in nhi_variantes.resumen_variantes(activas, meta.get("sensor", "S2"), rad, valido, mascara).items():
            distinta = any((dentro(a) != dentro(b)).any() for a, b in zip(clases, (media, alta, extrema)))
            png = carpeta / "recortes" / f"{item_id}__{vid}.png"
            if distinta:
                png.write_bytes(png_rgb(pintar_clases(fondo, *(dentro(m) for m in clases))))
            else:
                png.unlink(missing_ok=True)
            r["variantes"][vid] = {**{k: rv[k] for k in ("n_media_baja", "n_alta", "n_extrema", "n_total")},
                                   "suma_b1600": round(rv["suma_b1600"], 3), "suma_b2200": round(rv["suma_b2200"], 3),
                                   "png": distinta}
    return armar_fila(item_id, props, meta, r, forma)


# ── VRP del mismo volcán (noche, VRP > 0) ──
def cenit_solar(t_utc: dt.datetime, lat, lon):
    """Ángulo cenital solar aproximado (NOAA; error < 1 grado), para separar noche de día en tablas sin ese dato."""
    doy = t_utc.timetuple().tm_yday
    h = t_utc.hour + t_utc.minute / 60
    g = 2 * np.pi / 365 * (doy - 1 + (h - 12) / 24)
    decl = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g)
            + 0.000907 * np.sin(2 * g) - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g) - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    ha = np.radians((h * 60 + eqt + 4 * lon) / 4 - 180)
    la = np.radians(lat)
    return float(np.degrees(np.arccos(np.sin(la) * np.sin(decl) + np.cos(la) * np.cos(decl) * np.cos(ha))))


# POR QUÉ la clase (S245, ronda 19 de Codex, B-15): el satélite mira 25 km alrededor y lo más caliente de una pasada puede ser
# un salar o un incendio lejos del cráter. Va la clase que ya publica el record (distance_class: summit o far), sin
# recalcularla, para que el visor no dibuje ese calor como si fuera del volcán. Un record sin clase queda en None.
def vrp_vrp_chile(volcan, raiz=RAIZ):
    ruta = raiz / "data" / "mirova_equivalent" / f"{volcan}.json"
    if not ruta.exists():
        return None
    recs = json.loads(ruta.read_text(encoding="utf-8"))["records"]
    out = []
    for r in recs:
        mw = r.get("vrp_mw") or 0.0
        z = r.get("solar_zenith_deg")
        if mw > 0 and z is not None and z > 90:
            out.append([r["datetime_utc"], round(float(mw), 4), r.get("sensor"), r.get("distance_class")])
    return sorted(out, key=lambda f: f[:3])     # la clase no ordena: puede ser None


# POR QUÉ: latest_consolidado.csv (scraper de mirovaweb.it) escribe tres volcanes con otro nombre que volcanoes.yaml
# (regla A14); sin traducir, la tabla de MIROVA sale vacía y parece que MIROVA no vio nada (verificador S231, V3).
NOMBRE_TABLA_MIROVA = {"PuyehueCordonCaulle": "Puyehue-Cordon Caulle", "NevadosDeChillan": "Nevados de Chillan",
                       "PlanchonPeteroa": "PlanchonPeteroa"}


def vrp_mirova_tabla(volcan, lat, lon, raiz=RAIZ):
    import csv
    ruta = raiz / "latest_consolidado.csv"
    if not ruta.exists():
        return None
    out = []
    with open(ruta, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("Volcan") != NOMBRE_TABLA_MIROVA.get(volcan, volcan):
                continue
            try:
                mw = float(r["VRP_MW"]); t = dt.datetime.strptime(r["Fecha_Satelite_UTC"][:16], "%Y-%m-%d %H:%M")
            except (ValueError, KeyError):
                continue
            if mw > 0 and cenit_solar(t, lat, lon) > 90:
                out.append([t.strftime("%Y-%m-%d %H:%M"), round(mw, 4), r.get("Sensor")])
    return sorted(out)


# POR QUÉ se exige también sol bajo el horizonte en el OSF: 26 filas de Villarrica con Dayflag 0 son de día (13 a
# 19 UTC, MODIS 1000 m), medido en S230.
def vrp_mirova_osf(ruta_csv, volcan, lat, lon, desde="1900-01-01"):
    import pandas as pd
    d = pd.read_csv(ruta_csv, low_memory=False)
    # Nombres tal como los escribe el archivo v2.5 (S234: sin la tilde, Láscar salía vacío y sin aviso).
    nombre = {"PuyehueCordonCaulle": "Puyehue-Cordón Caulle", "Lascar": "Láscar", "PlanchonPeteroa": "Planchón-Peteroa",
              "NevadosDeChillan": "Chillán, Nevados de"}.get(volcan, volcan)
    if not (d.Volc_Name == nombre).any():
        print(f"::warning::el archivo de MIROVA no trae filas de {nombre}", flush=True)
    v = d[(d.Volc_Name == nombre) & (d.Dayflag == 0)].copy()
    v["t"] = pd.to_datetime(v.timeUTC, dayfirst=True)
    v = v[v.t >= pd.Timestamp(desde)]                     # sólo el período de la serie del área
    out = []
    for t, w, res in zip(v.t, v.VRP, v.Resolution):
        if cenit_solar(t.to_pydatetime(), lat, lon) > 90:
            out.append([t.strftime("%Y-%m-%d %H:%M"), round(float(w) / 1e6, 4), f"{int(res)} m"])
    return sorted(out)


# ── Serie ──
def unir_tomas(previas, nuevas, tesela):
    """Una fila por toma (fecha y plataforma); si una toma sale en dos teselas, gana la preferida del área. En Landsat
    gana el producto T1 (o T2) sobre el RT de tiempo casi real de la misma escena, que USGS reemplaza a las semanas."""
    por_id = {t["id"]: t for t in previas}
    por_id.update({t["id"]: t for t in nuevas})
    elegidas = {}
    for t in sorted(por_id.values(), key=lambda t: (t["tesela"] != tesela, t.get("categoria") == "RT", t["id"])):
        clave = (t["fecha_utc"][:10], t["plataforma"])
        elegidas.setdefault(clave, t)
    return sorted(elegidas.values(), key=lambda t: t["fecha_utc"])


def borrar_recortes_huerfanos(carpeta, ids):
    """Quita los PNG de tomas que no quedaron en la serie (descartadas por duplicado o área incompleta)."""
    d = carpeta / "recortes"
    if not d.exists():
        return 0
    n = 0
    for f in d.glob("*.png"):
        if f.stem.split("__")[0].removesuffix("_img") not in ids:      # <toma>__<variante>.png es de la toma
            f.unlink(); n += 1
    return n


def leer_serie(carpeta):
    ruta = carpeta / "serie.json"
    if ruta.exists():
        return json.loads(ruta.read_text(encoding="utf-8"))
    return {"esquema": ESQUEMA, "tomas": [], "vrp": {}}


def escribir_serie(carpeta, serie):
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "serie.json").write_text(json.dumps(serie, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _ids_ya(serie):
    return {t["id"] for t in serie["tomas"]} | set(serie.get("ids_vistos", []))


def buscar_landsat(lugar, desde, hasta, cliente):
    """Escenas diurnas Landsat 8/9 C2 L1 cuya huella contiene el centro del grupo (swir.lector_landsat.buscar)."""
    from swir import lector_landsat as ll
    volcan = {"nombre": "grupo", "lat": lugar["lat"], "lon": lugar["lon"], "semilado_km": lugar["recorte_m"] / 1000.0}
    return ll.buscar(volcan, desde, hasta, cliente)


def paso_de_id(item_id):
    """(fecha, plataforma) de un id de Sentinel-2 (S2A_19HBS_20240202_0_L1C) o Landsat (LC09_L1TP_..._20240122_..._RT)."""
    p = item_id.split("_")
    if p[0].startswith("S2"):
        f, plataforma = p[2], "sentinel-" + p[0][1:].lower()
    else:
        f, plataforma = p[3], f"landsat-{int(p[0][2:])}"
    return f"{f[:4]}-{f[4:6]}-{f[6:]}", plataforma


def _escena(item_id):
    """En Landsat, la escena sin su procesamiento (el T1 reemplaza al RT); en Sentinel-2, el id completo: _0 y _1 pueden
    cubrir partes distintas de la tesela."""
    p = item_id.split("_")
    return item_id if p[0].startswith("S2") else (p[0], p[2], p[3])


def actualizar_fallidas(serie, errores, leidas, ahora=None):
    """Rastro de las tomas que no se pudieron leer: {id: primera_utc, ultima_utc, dias (con falla), error}.

    POR QUÉ (S236): errores_ultima_corrida se sobrescribe y el flujo diario sólo mira los últimos días. Una toma que
    falla hasta salir de esa ventana se perdía sin dejar huella. Aquí queda anotada para siempre, salvo que ella o su
    T1 se lea bien después (`leidas`, los ids leídos en esta corrida) o que otra versión del mismo paso esté en la serie.
    Que un RT quede como repetido en ids_vistos no lo borra: nadie lo leyó. Se anota una vez por día, para que dos
    corridas con la misma falla no sean dos commits.
    swir/frescura_nhi.py avisa mientras todavía se está a tiempo de recuperarla."""
    ahora = ahora or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    f = dict(serie.get("tomas_fallidas", {}))
    for item_id, error in errores:
        if item_id == "busqueda-landsat":                         # no es una toma: ya deja la corrida en rojo
            continue
        previa = f.get(item_id, {"primera_utc": ahora, "ultima_utc": "", "dias": 0})
        if previa["ultima_utc"][:10] != ahora[:10]:
            f[item_id] = {"primera_utc": previa["primera_utc"], "ultima_utc": ahora, "dias": previa["dias"] + 1, "error": error}
    escenas, pasos = {_escena(i) for i in leidas}, {(t["fecha_utc"][:10], t["plataforma"]) for t in serie["tomas"]}
    serie["tomas_fallidas"] = {i: f[i] for i in sorted(f) if _escena(i) not in escenas and paso_de_id(i) not in pasos}


def actualizar_descartadas(serie, causas):
    """Rastro de las tomas vistas que no quedaron en la serie: {id: {causa, ...}}. Causas: area_incompleta (la escena no
    trae datos en toda el área; con fecha_utc y pct_area_con_dato), fuera_de_ventana (el recorte del área se sale de lo leído)
    y repetida (otra versión de la misma pasada; `queda` es el id de la que está en la serie). `causas` son las de esta corrida.

    POR QUÉ (S237): el satélite pasó y la toma se botó en silencio. Ese día quedaba vacío, igual que uno sin pasada, y se
    podía leer como calma. Se recalcula entero cada vez: si después llega una versión completa de la misma pasada, la
    incompleta pasa a repetida y deja de ser un hueco. De las tomas vistas antes de S237 no se guardó la causa y no se
    inventa: el visor las reconoce porque están en ids_vistos y su pasada no está en la serie."""
    quedan = {(t["fecha_utc"][:10], t["plataforma"]): t["id"] for t in serie["tomas"]}
    ids = set(quedan.values())
    d = dict(serie.get("tomas_descartadas", {}))
    # En un grupo, una toma puede darse por repetida porque otra área la tiene: no borra la causa propia de ésta.
    d.update({i: c for i, c in causas.items() if c["causa"] != "repetida" or i not in d})
    serie["tomas_descartadas"] = {i: {"causa": "repetida", "queda": quedan[paso_de_id(i)]} if paso_de_id(i) in quedan else d[i]
                                  for i in sorted(d) if i not in ids}


def elegir_escenas(escenas, tomas):
    """Una escena Landsat por paso (fecha y satélite): T1 o T2 antes que RT, la fila WRS menor. Se salta el paso que ya
    tiene una toma T1 o T2 en la serie. Devuelve (elegidas, ids que quedan vistos sin leer)."""
    ya = {(t["fecha_utc"][:10].replace("-", ""), t["plataforma"]) for t in tomas if t.get("categoria") in ("T1", "T2")}
    elegidas, repetidas = {}, set()
    for e in sorted(escenas, key=lambda e: (e["categoria"] == "RT", e["id_escena"].split("_")[2], e["id_escena"])):
        clave = (e["fecha"], "landsat-8" if e["id_escena"].startswith("LC08") else "landsat-9")
        if clave in elegidas or clave in ya:
            repetidas.add(e["id_escena"])
        else:
            elegidas[clave] = e
    return sorted(elegidas.values(), key=lambda e: e["id_escena"]), repetidas


def correr_grupo(areas, desde, hasta, raiz=RAIZ, osf=None, solo_vrp=False, hilos=8, sensores=("s2",), cliente=None,
                 desde_landsat=None, hilos_landsat=2, rehacer=False):
    """Áreas del mismo volcán y tesela: una búsqueda y una lectura por toma para todas, un recorte por área.
    Devuelve ({id: (serie, errores)}, intentadas, fallo_busqueda)."""
    carpetas = {a["id"]: raiz / "data" / "laboratorio_nhi" / a["id"] for a in areas}
    series = {a["id"]: leer_serie(carpetas[a["id"]]) for a in areas}
    errores = {a["id"]: [] for a in areas}
    intentadas, fallo_busqueda = 0, False
    if not solo_vrp:
        # POR QUÉ ids_vistos: una toma descartada (duplicado _1 de la misma tesela y día, o área incompleta) no está en
        # tomas; sin esta lista se volvería a bajar cada día de la ventana. Las tomas con error NO entran: se reintentan.
        # Una toma se lee si es nueva para alguna de las áreas del grupo.
        # POR QUÉ rehacer: al activar una variante, las tomas ya procesadas no tienen su bloque; para compararla con v1.5
        # en las mismas tomas hay que volver a leerlas (sólo en local, con --desde y --hasta acotados).
        ya = set() if rehacer else set.intersection(*(_ids_ya(series[a["id"]]) for a in areas))
        nuevas = {a["id"]: [] for a in areas}
        # Lo que ya estaba en la serie también puede salir de ella: el T1 reemplaza a su RT.
        causas = {a["id"]: {t["id"]: {"causa": "repetida"} for t in series[a["id"]]["tomas"]} for a in areas}
        vistos, fallidas, leidas = set(), set(), set()
        lugar = lugar_de_grupo(areas)

        def anotar(item_id, res):
            vistos.add(item_id); leidas.add(item_id)
            for aid, t in res.items():
                if t is None:
                    causas[aid][item_id] = {"causa": "fuera_de_ventana"}
                elif t["area_completa"]:
                    nuevas[aid].append(t)
                    causas[aid][item_id] = {"causa": "repetida"}          # sólo queda si otra versión le gana el lugar
                else:
                    causas[aid][item_id] = {"causa": "area_incompleta",
                                            **{k: t[k] for k in ("fecha_utc", "pct_area_con_dato") if k in t}}

        def fallo(item_id, e):
            fallidas.add(item_id)
            for aid in errores:                                   # una toma rota no frena la serie
                errores[aid].append([item_id, repr(e)[:200]])

        if "s2" in sensores:
            items = [i for i in buscar({**lugar, "tesela": areas[0]["tesela"]}, desde, hasta) if i.id not in ya]
            intentadas += len(items)
            print(f"{'+'.join(carpetas)}: {len(items)} tomas Sentinel-2 nuevas entre {desde} y {hasta}", flush=True)
            cache = {}
            with ThreadPoolExecutor(max_workers=hilos) as ex:
                fut = {ex.submit(procesar_toma_con_reintentos, i, areas, cache, carpetas): i.id for i in items}
                for f in as_completed(fut):
                    try:
                        anotar(fut[f], f.result())
                    except Exception as e:
                        fallo(fut[f], e)
        if "landsat" in sensores:
            # Una sola sesión M2M para el grupo; cada escena pide sus URL con download-request.
            dl = desde_landsat or desde
            # POR QUÉ dos intentos: en una carga de varios volcanes la sesión puede vencer entre un grupo y el siguiente, y
            # la búsqueda es lo primero que se pide; se repite sólo si la sesión se renovó.
            for intento in (1, 2):
                try:
                    escenas = [e for e in buscar_landsat(lugar, dl, hasta, cliente) if e["id_escena"] not in ya]
                    break
                except Exception as e:
                    if intento == 1 and _renovar_sesion(cliente, e):
                        continue
                    escenas, fallo_busqueda = [], True
                    fallo("busqueda-landsat", e)
                    break
            # POR QUÉ: un mismo paso sale en dos filas WRS que se traslapan (Villarrica, 087 y 088) y como RT y T1;
            # es la misma toma. Se lee una sola (T1 o T2 antes que RT, la fila menor) y la otra queda vista.
            escenas, repetidas = elegir_escenas(escenas, [t for s_ in series.values() for t in s_["tomas"]])
            vistos |= repetidas
            for c in causas.values():
                c.update({i: {"causa": "repetida"} for i in repetidas})
            intentadas += len(escenas)
            print(f"{'+'.join(carpetas)}: {len(escenas)} escenas Landsat nuevas entre {dl} y {hasta}", flush=True)
            # Pocas a la vez (hilos_landsat, 2): cada escena espera su download-request de USGS, y con 4 USGS
            # respondía HTTP 500 en download-request (S231).
            with ThreadPoolExecutor(max_workers=hilos_landsat) as ex:
                fut = {ex.submit(procesar_toma_con_reintentos, e, areas, None, carpetas, cliente): e["id_escena"] for e in escenas}
                for f in as_completed(fut):
                    try:
                        anotar(fut[f], f.result())
                    except Exception as e:
                        fallo(fut[f], e)
        for a in areas:
            serie = series[a["id"]]
            serie["tomas"] = unir_tomas(serie["tomas"], nuevas[a["id"]], a["tesela"])
            serie["ids_vistos"] = sorted(set(serie.get("ids_vistos", [])) | (vistos - fallidas))
            actualizar_fallidas(serie, errores[a["id"]], leidas)
            actualizar_descartadas(serie, causas[a["id"]])
            borrar_recortes_huerfanos(carpetas[a["id"]], {t["id"] for t in serie["tomas"]})
    for a in areas:
        cerrar_serie(a, series[a["id"]], carpetas[a["id"]], errores[a["id"]], raiz, osf)
    return {a["id"]: (series[a["id"]], errores[a["id"]]) for a in areas}, intentadas, fallo_busqueda


def correr_area(area, desde, hasta, raiz=RAIZ, osf=None, solo_vrp=False, hilos=8, sensores=("s2",), cliente=None):
    """Un área sola (grupo de uno)."""
    res, intentadas, _ = correr_grupo([area], desde, hasta, raiz, osf, solo_vrp, hilos, sensores, cliente)
    serie, errores = res[area["id"]]
    return serie, errores, intentadas


def cerrar_serie(area, serie, carpeta, errores, raiz=RAIZ, osf=None):
    vrp = serie.get("vrp", {})
    vc = vrp_vrp_chile(area["volcan"], raiz)
    if vc is not None:
        vrp["vrp_chile"] = vc
    mt = vrp_mirova_tabla(area["volcan"], area["lat"], area["lon"], raiz)
    if mt is not None:
        vrp["mirova_tabla"] = mt
    if osf:
        vrp["mirova_osf"] = vrp_mirova_osf(osf, area["volcan"], area["lat"], area["lon"], str(area["desde"]))
    previo = json.dumps({k: v for k, v in leer_serie(carpeta).items() if k != "generado_utc"}, sort_keys=True, ensure_ascii=False)
    serie.update({
        "esquema": ESQUEMA, "area": dict(area),
        "generado_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fuentes": {
            "sentinel2": "Sentinel-2 L1C (ESA Copernicus), Earth Search de Element84, sin credencial",
            "landsat": "Landsat 8/9 OLI Collection 2 nivel 1 (USGS), API M2M de USGS",
            "metodo": "NHI Tool v1.5, Genzano et al. 2020, Remote Sensing 12:3232",
            "vrp_chile": "data/mirova_equivalent (vía código MIROVA), noche, VRP > 0; cada fila: fecha, MW, sensor y distance_class",
            "mirova_tabla": "latest_consolidado.csv (scraper de mirovaweb.it), noche, VRP > 0",
            "mirova_osf": "MIROVA Global VRP Database v2.5, doi 10.17605/OSF.IO/ZM62W, CC BY 4.0; noche, VRP > 0",
        },
        "vrp": vrp, "errores_ultima_corrida": errores, "variantes": nhi_variantes.descripcion(variantes_activas()),
    })
    # POR QUÉ: sin tomas ni VRP nuevos, la serie no cambia y no hay commit (la hora sola no es un cambio).
    nuevo = json.dumps({k: v for k, v in serie.items() if k != "generado_utc"}, sort_keys=True, ensure_ascii=False)
    if nuevo == previo:
        serie["generado_utc"] = leer_serie(carpeta).get("generado_utc", serie["generado_utc"])
    escribir_serie(carpeta, serie)
    n_l = sum(1 for t in serie["tomas"] if t.get("sensor", "S2") != "S2")
    print(f"{area['id']}: {len(serie['tomas'])} tomas en la serie ({n_l} Landsat), {len(errores)} con error", flush=True)


def grupos(areas):
    """Áreas agrupadas por volcán y tesela, en el orden de la configuración."""
    out = {}
    for a in areas:
        out.setdefault((a["volcan"], a["tesela"]), []).append(a)
    return list(out.values())


def indice(raiz=RAIZ, areas=None):
    areas = areas or cargar_areas()
    filas = []
    for a in areas:
        # POR QUÉ: un área recién agregada no tiene serie.json hasta su primera corrida; listarla haría que el visor
        # pidiera un archivo que no existe (S231, Láscar y Chillán).
        if not (raiz / "data" / "laboratorio_nhi" / a["id"] / "serie.json").exists():
            continue
        s = leer_serie(raiz / "data" / "laboratorio_nhi" / a["id"])
        filas.append({"id": a["id"], "nombre": a["nombre"], "volcan": a["volcan"], "n_tomas": len(s["tomas"]),
                      "ultima": s["tomas"][-1]["fecha_utc"] if s["tomas"] else None})
    (raiz / "data" / "laboratorio_nhi").mkdir(parents=True, exist_ok=True)
    (raiz / "data" / "laboratorio_nhi" / "indice.json").write_text(json.dumps({"esquema": ESQUEMA, "areas": filas},
                                                                              ensure_ascii=False, indent=1), encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--area")
    p.add_argument("--dias", type=int, default=15)
    p.add_argument("--desde"); p.add_argument("--hasta")
    p.add_argument("--osf"); p.add_argument("--solo-vrp", action="store_true")
    p.add_argument("--sensores", default="s2,landsat", help="s2, landsat o ambos separados por coma")
    p.add_argument("--volcan", help="sólo las áreas de este volcán (nombre de volcanoes.yaml); lo usa la matriz")
    p.add_argument("--sin-indice", action="store_true", help="no reescribe indice.json (lo hace el job final)")
    p.add_argument("--solo-indice", action="store_true", help="sólo reescribe indice.json y la comparación de variantes")
    p.add_argument("--rehacer", action="store_true", help="vuelve a leer tomas ya vistas (local, para variantes)")
    a = p.parse_args(argv)
    if a.solo_indice:
        indice()
        # Con todas las series al día se rehace también la comparación de variantes contra v1.5.
        from swir import comparar_variantes_nhi
        return comparar_variantes_nhi.main([])
    sensores = tuple(x.strip() for x in a.sensores.split(",") if x.strip())
    if not set(sensores) <= {"s2", "landsat"}:
        print(f"sensor desconocido: {a.sensores}"); return 2
    hoy = dt.datetime.now(dt.timezone.utc).date()
    hasta = a.hasta or hoy.isoformat()
    desde = a.desde or (hoy - dt.timedelta(days=a.dias)).isoformat()
    # POR QUÉ 30 días en Landsat aunque la ventana sea más corta: USGS publica primero el producto RT y lo reemplaza por
    # el T1 a las dos o tres semanas; la ventana larga recoge el T1, que unir_tomas prefiere.
    desde_landsat = a.desde or (hoy - dt.timedelta(days=max(a.dias, 30))).isoformat()
    areas = [x for x in cargar_areas() if (not a.area or a.area in (x["id"], x["volcan"]))   # un área o un volcán
             and (not a.volcan or x["volcan"] == a.volcan)]
    if not areas:
        print(f"área o volcán sin áreas: {a.area or a.volcan}"); return 2
    cliente, caido = None, False
    if "landsat" in sensores and not a.solo_vrp:
        # Sin USGS_USERNAME o USGS_M2M_TOKEN (o vacías: un secret ausente en Actions llega vacío) ClienteM2M sale con
        # SystemExit: aquí se anota y la corrida termina en rojo, nunca verde sin Landsat.
        from swir.lector_landsat import ClienteM2M
        # POR QUÉ: USGS M2M tiene mantenciones programadas (el 2026-12-21 respondía 503 «Application Offline») y una
        # credencial puede faltar; en los dos casos Sentinel-2 sigue y la corrida termina en rojo al final, en vez de
        # quedarse sin ninguno de los dos (verificador S231, V4).
        try:
            cliente = ClienteM2M()
            cliente.entrar()
        except (Exception, SystemExit) as e:
            print(f"::warning::USGS M2M no responde ({str(e)[:80]}); esta corrida sigue sólo con Sentinel-2", flush=True)
            cliente, caido = None, True
            sensores = tuple(x for x in sensores if x != "landsat")
    # POR QUÉ: una toma rota (un 404 del bucket, un recorte truncado) no debe frenar la serie ni teñir de rojo la
    # corrida; queda en errores_ultima_corrida y en tomas_fallidas de su serie. Falla en voz alta sólo si se intentaron 3 o más tomas y
    # fallaron todas (el lector o la red están caídos), si no se pudo buscar en Landsat o si USGS no respondió.
    try:
        for g in grupos(areas):
            d0 = max(desde, min(str(x["desde"]) for x in g))
            res, intentadas, fallo_busqueda = correr_grupo(g, d0, hasta, osf=a.osf, solo_vrp=a.solo_vrp,
                                                           sensores=sensores, cliente=cliente,
                                                           desde_landsat=max(desde_landsat, min(str(x["desde"]) for x in g)),
                                                           rehacer=a.rehacer)
            err = {e[0] for _, (_, es) in res.items() for e in es}
            if err:
                print(f"::warning::{'+'.join(res)}: {len(err)} de {intentadas} tomas con error (ver errores_ultima_corrida)", flush=True)
            caido |= fallo_busqueda or (intentadas >= 3 and len(err) >= intentadas)
    finally:
        if cliente is not None:
            cliente.salir()
    if not a.sin_indice:
        indice()
    return 1 if caido else 0


if __name__ == "__main__":
    sys.exit(main())
