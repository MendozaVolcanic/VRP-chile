# -*- coding: utf-8 -*-
"""COPIA S230 (laboratorio) de swir/lector_s2.py de origin/main con la banda B05 agregada para el NHI.
Lector de Sentinel-2 L1C (reflectancia de techo de atmósfera) recortado a la caja de cada volcán.

POR QUÉ L1C y no L2A: los umbrales del algoritmo SWIR de MIROVA (Massimetti et al. 2020, Remote Sensing 12:820) están
fijados sobre reflectancia TOA. La reflectancia de superficie (L2A, Sen2Cor) cambia la escala de B11 y B12 según el
modelo de atmósfera, y sobre ella un índice tipo NHI dio falsos positivos masivos en el proyecto hermano de Chillán.
Planetary Computer sólo sirve L2A de Sentinel-2, así que no sirve para el piso A.

POR QUÉ Earth Search (Element84) y el bucket `sentinel-s2-l1c`: su colección STAC `sentinel-2-l1c` apunta a los JP2
originales de ESA en s3://sentinel-s2-l1c, que se leen por HTTPS sin firmar y por rangos (bloques de 512 x 512), así
que se baja sólo la caja y no la tesela de 110 km (comprobado el 2026-12-09 con la tesela 19KFQ del 2026-12-08:
GET por rango 206, listado del prefijo permitido; INFORME de la pieza SWIR-1). No pide credencial.

Lo que el lector hace y nada más: busca, recorta, convierte DN a reflectancia TOA y radiancia, y arma las máscaras de
saturación, nube y dato válido. No decide nada sobre calor.

Fuentes de las fórmulas (comprobadas el 2026-12-09):
- Reflectancia TOA: L1C_TOA = (DN + RADIO_ADD_OFFSET) / QUANTIFICATION_VALUE, con el offset por banda desde el
  baseline 04.00 (25-ene-2022); ESA, SentiWiki «S2 Products» (https://sentiwiki.copernicus.eu/web/s2-products). Los
  dos valores se leen del metadato del producto (General_Info/Product_Image_Characteristics); un producto sin
  RADIO_ADD_OFFSET (baseline anterior a 04.00) tiene offset 0; uno de baseline 04.00 o posterior sin el offset de B8A,
  B11 o B12 no se lee (R15FAC-111).
- Radiancia: L = rho * ESUN * U * cos(zenit solar) / pi, con ESUN = SOLAR_IRRADIANCE por banda y U del metadato;
  SentiWiki «S2 Products» lo dice en texto («Radiance is reflectance × cos(SunZenithAngle) × solarIrradiance × U / π»,
  señalado por el verificador del PR #1263). U = 1 / r^2 (r, distancia Tierra Sol en UA): U del producto del
  2026-12-08 (1,0297) es mayor que 1 cerca del perihelio y cae junto a 1 / r^2 de la fórmula de ESA (1,0310).
- Capas de calidad (SentiWiki «S2 Processing»): MSK_QUALIT tiene 8 capas en este orden: ANC_LOST, ANC_DEG,
  MSI_LOST, MSI_DEG, QT_DEFECTIVE_PIXELS, QT_NODATA_PIXELS, QT_PARTIALLY_CORRECTED_PIXELS, QT_SATURATED_PIXELS_L1A
  (la 8, «saturated pixels before on-ground radiometric processing»). MSK_CLASSI (60 m) tiene 3: OPAQUE, CIRRUS,
  SNOW/ICE.
- Valor de saturación: el SPECIAL_VALUE «SATURATED» del metadato del producto (32767 en el baseline 05.13, no 65535):
  se lee, no se fija.
"""
from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET

import numpy as np

STAC_URL = "https://earth-search.aws.element84.com/v1"
COLECCION = "sentinel-2-l1c"
BUCKET_S3 = "s3://sentinel-s2-l1c/"
BUCKET_HTTPS = "https://sentinel-s2-l1c.s3.eu-central-1.amazonaws.com/"
FUENTE = "earth-search"

# POR QUÉ estas bandas: B8A (865 nm), B11 (1610 nm) y B12 (2190 nm) son las de Massimetti 2020 y son nativas de 20 m.
# El segundo número es el bandId del metadato del producto (orden B1..B8, B8A, B9, B10, B11, B12).
BANDAS_S2 = {"nir": ("B8A", 8), "swir1": ("B11", 11), "swir2": ("B12", 12), "rededge": ("B05", 4)}  # S230: + B05 (703 nm) para el NHI
ASSETS_S2 = {"nir": "nir08", "swir1": "swir16", "swir2": "swir22", "rededge": "rededge1"}
CAPA_QUALIT = {"MSI_LOST": 3, "QT_NODATA_PIXELS": 6, "QT_SATURATED_PIXELS_L1A": 8}
CAPA_CLASSI = {"OPAQUE": 1, "CIRRUS": 2, "SNOW_ICE": 3}


# ------------------------------------------------------------------------------------------------------------------
# Metadatos (puros)
# ------------------------------------------------------------------------------------------------------------------

def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _todos(raiz, nombre):
    return [e for e in raiz.iter() if _local(e.tag) == nombre]


def _uno(raiz, nombre):
    hallados = _todos(raiz, nombre)
    if not hallados:
        raise KeyError(f"el metadato no trae {nombre}")
    return hallados[0]


def parsear_metadato_producto(xml: str | bytes) -> dict:
    """Metadato del producto L1C (metadata.xml de la carpeta products/ del bucket, el MTD_MSIL1C.xml del SAFE)."""
    raiz = ET.fromstring(xml)
    especiales = {}
    for sv in _todos(raiz, "Special_Values"):
        especiales[_uno(sv, "SPECIAL_VALUE_TEXT").text.strip()] = int(_uno(sv, "SPECIAL_VALUE_INDEX").text)
    baseline = _uno(raiz, "PROCESSING_BASELINE").text.strip()
    offset = {i: 0 for i in range(13)}
    leidos = set()
    for e in _todos(raiz, "RADIO_ADD_OFFSET"):
        offset[int(e.get("band_id"))] = int(float(e.text))
        leidos.add(int(e.get("band_id")))
    # POR QUÉ (R15FAC-111, decisión 4 del acta de la ronda 15 de Codex): ESA corre el rango dinámico del L1C con un
    # offset por banda «starting from January 25th, 2022 (PB 04.00)» y lo informa en
    # General_Info/Product_Image_Characteristics (SentiWiki «S2 Products», https://sentiwiki.copernicus.eu/web/s2-products,
    # leída el 2026-12-11). En un producto de baseline 04.00 o posterior el offset es parte de la calibración: si falta
    # (metadato truncado, cambio de formato), calibrar con 0 corre la reflectancia en 0,1 con el -1000 de los productos
    # actuales (DN 1500: 0,15 en vez de 0,05) y la capa puede marcar o perder calor sin que nadie lo vea. Se falla en
    # voz alta; `swir/correr.py` lo registra como escena sin dato con este motivo y la corrida sigue con las demás.
    # Antes de 04.00 no hay offset: 0 es el valor correcto, no un relleno.
    faltan = sorted(bid for _, bid in BANDAS_S2.values() if bid not in leidos)
    if trae_mascaras_jp2(baseline) and faltan:
        raise ValueError(f"baseline {baseline} (04.00 o posterior) sin RADIO_ADD_OFFSET de las bandas {faltan}: "
                         "no se calibra como producto antiguo")
    esun = {int(e.get("bandId")): float(e.text) for e in _todos(raiz, "SOLAR_IRRADIANCE")}
    uri = _uno(raiz, "PRODUCT_URI").text.strip()
    return {
        "id_escena": uri[:-5] if uri.endswith(".SAFE") else uri,
        "baseline": baseline,
        "plataforma": _uno(raiz, "SPACECRAFT_NAME").text.strip(),
        "cuantificacion": float(_uno(raiz, "QUANTIFICATION_VALUE").text),
        "offset": offset,
        "esun": esun,
        "u": float(_uno(raiz, "U").text),
        "nodata": especiales.get("NODATA", 0),
        "saturado": especiales.get("SATURATED"),
    }


def parsear_metadato_tile(xml: str | bytes) -> dict:
    """Metadato de la tesela (metadata.xml de tiles/, el MTD_TL.xml del SAFE): fecha, CRS y ángulos solares."""
    raiz = ET.fromstring(xml)
    sensado = _uno(raiz, "SENSING_TIME").text.strip()
    zen = _uno(_uno(raiz, "Sun_Angles_Grid"), "Zenith")
    grilla = np.array([[float(v) for v in fila.text.split()] for fila in _todos(zen, "VALUES")], dtype=float)
    geo = _uno(raiz, "Geoposition")
    media = _uno(raiz, "Mean_Sun_Angle")
    return {
        "fecha_utc": sensado[:19] + "Z",
        "crs": _uno(raiz, "HORIZONTAL_CS_CODE").text.strip(),
        "zenit_medio": float(_uno(media, "ZENITH_ANGLE").text),
        "azimut_medio": float(_uno(media, "AZIMUTH_ANGLE").text),
        "grilla_zenit": grilla,
        "paso_col": float(_uno(zen, "COL_STEP").text),
        "paso_fila": float(_uno(zen, "ROW_STEP").text),
        "ulx": float(_uno(geo, "ULX").text),
        "uly": float(_uno(geo, "ULY").text),
    }


def zenit_en(tile: dict, x: float, y: float) -> float:
    """Zenit solar (grados) en el punto (x, y) del CRS de la tesela, interpolado de la grilla de 5 km.

    POR QUÉ no el medio de la tesela: el zenit varía unos décimos de grado a lo largo de los 110 km de la tesela
    (0,19° entre el volcán y el medio en Láscar el 2026-12-08) y cos(zenit) entra directo en la radiancia; con el sol
    bajo (invierno austral) el efecto en cos(zenit) es mayor. Convención: el nodo (i, j) está en
    (ULX + j * COL_STEP, ULY - i * ROW_STEP), la esquina superior izquierda de la tesela es el nodo (0, 0) (decisión
    propia, no leída del PSD de ESA; la prueba real compara el resultado contra el zenit medio). Bilineal; fuera de la
    grilla se toma el borde. Si la grilla trae NaN cerca del punto, se usa el zenit medio.
    """
    g = tile["grilla_zenit"]
    fi = (tile["uly"] - y) / tile["paso_fila"]
    cj = (x - tile["ulx"]) / tile["paso_col"]
    fi = min(max(fi, 0.0), g.shape[0] - 1.0)
    cj = min(max(cj, 0.0), g.shape[1] - 1.0)
    i0, j0 = min(int(math.floor(fi)), g.shape[0] - 2), min(int(math.floor(cj)), g.shape[1] - 2)
    a, b = fi - i0, cj - j0
    c = g[i0:i0 + 2, j0:j0 + 2]
    if not np.isfinite(c).all():
        return float(tile["zenit_medio"])
    return float((1 - a) * (1 - b) * c[0, 0] + (1 - a) * b * c[0, 1] + a * (1 - b) * c[1, 0] + a * b * c[1, 1])


# ------------------------------------------------------------------------------------------------------------------
# Conversiones (puras)
# ------------------------------------------------------------------------------------------------------------------

def dn_a_reflectancia_s2(dn: np.ndarray, offset: int, cuantificacion: float, nodata: int = 0) -> np.ndarray:
    """Reflectancia TOA = (DN + RADIO_ADD_OFFSET) / QUANTIFICATION_VALUE; NaN donde DN es NODATA.

    No se recorta a cero lo negativo: el lector no decide; los detectores ven el número tal cual.
    """
    dn = np.asarray(dn)
    rho = (dn.astype(np.float32) + np.float32(offset)) / np.float32(cuantificacion)
    rho[dn == nodata] = np.nan
    return rho


def reflectancia_a_radiancia_s2(rho: np.ndarray, esun: float, u: float, zenit_deg: float) -> np.ndarray:
    """Radiancia espectral TOA (W m-2 sr-1 um-1) = rho * ESUN * U * cos(zenit) / pi (U = 1 / d^2, d en UA)."""
    f = esun * u * math.cos(math.radians(zenit_deg)) / math.pi
    return (np.asarray(rho, dtype=np.float32) * np.float32(f)).astype(np.float32)


def mascara_saturacion_s2(dn: np.ndarray, valor_saturado: int | None, qualit_l1a: np.ndarray | None = None):
    """Saturado si el DN es el SPECIAL_VALUE «SATURATED» del producto o si la capa QT_SATURATED_PIXELS_L1A lo marca."""
    dn = np.asarray(dn)
    sat = np.zeros(dn.shape, dtype=bool) if valor_saturado is None else (dn == valor_saturado)
    if qualit_l1a is not None:
        sat |= np.asarray(qualit_l1a) != 0
    return sat


def vecino_grilla_gruesa(grueso: np.ndarray, t_grueso: tuple, t_fino: tuple, forma: tuple) -> np.ndarray:
    """Lleva una máscara de 60 m (MSK_CLASSI) a la caja de 20 m por vecino más cercano (centro del píxel fino)."""
    filas, cols = forma
    x = t_fino[0] + (np.arange(cols) + 0.5) * t_fino[1]
    y = t_fino[3] + (np.arange(filas) + 0.5) * t_fino[5]
    c = np.floor((x - t_grueso[0]) / t_grueso[1]).astype(int)
    f = np.floor((y - t_grueso[3]) / t_grueso[5]).astype(int)
    if c.min() < 0 or f.min() < 0 or c.max() >= grueso.shape[1] or f.max() >= grueso.shape[0]:
        raise ValueError("la ventana gruesa no cubre la caja fina")
    return grueso[np.ix_(f, c)]


# ------------------------------------------------------------------------------------------------------------------
# Elección de teselas (pura)
# ------------------------------------------------------------------------------------------------------------------

def elegir_items(candidatos: list[dict], lat: float, lon: float, semilado_km: float) -> list[dict]:
    """Una tesela por toma (datatake): la que contiene la caja entera si la hay, y la de generación más nueva.

    POR QUÉ: las teselas MGRS se traslapan unos 10 km, así que una misma pasada puede llegar en dos teselas con el
    volcán en las dos; contarla dos veces duplicaría la escena en el registro. Una toma reprocesada (sufijo _1 de
    Earth Search) trae otra generación del mismo dato: queda la más nueva. Se descartan las teselas cuya huella de
    datos no contiene al volcán. Agrega `caja_completa` a cada elegido.
    """
    from swir.recorte import caja_completa, contiene
    por_toma: dict[str, list] = {}
    for c in candidatos:
        if not contiene(c["geometria"], lon, lat):
            continue
        completa = caja_completa(c["geometria"], lat, lon, semilado_km)
        por_toma.setdefault(c["toma"], []).append({**c, "caja_completa": completa})
    elegidos = []
    for toma in sorted(por_toma):
        elegidos.append(max(por_toma[toma], key=lambda c: (c["caja_completa"], c["generacion"], c["id_escena"])))
    return elegidos


# ------------------------------------------------------------------------------------------------------------------
# Red: búsqueda y lectura (necesitan pystac_client, requests y rasterio)
# ------------------------------------------------------------------------------------------------------------------

def trae_mascaras_jp2(baseline: str) -> bool:
    """¿El producto trae MSK_QUALIT y MSK_CLASSI como JP2? Sí desde el baseline 04.00 (antes venían en GML).

    La misma frontera marca desde cuándo el producto trae RADIO_ADD_OFFSET (`parsear_metadato_producto`).

    POR QUÉ importa: si el producto las trae y no se pueden leer, es un fallo (de red, casi siempre) y la lectura tiene
    que fallar para reintentarse otro día; publicar la escena sin máscara de nube o de saturación la haría pasar por
    despejada y sin saturados. Sólo un producto que de verdad no las trae se lee sin ellas, con un aviso.
    """
    mayor, menor = (int(p) for p in baseline.split(".")[:2])
    return (mayor, menor) >= (4, 0)


def _https(href: str) -> str:
    if href.startswith(BUCKET_S3):
        return BUCKET_HTTPS + href[len(BUCKET_S3):]
    return href


def buscar(volcan: dict, desde: str, hasta: str) -> list[dict]:
    """Escenas L1C que cubren el volcán entre dos fechas (AAAA-MM-DD, inclusivas), una por toma."""
    import pystac_client
    cliente = pystac_client.Client.open(STAC_URL)
    busq = cliente.search(collections=[COLECCION], intersects={"type": "Point", "coordinates": [volcan["lon"],
                          volcan["lat"]]}, datetime=f"{desde}T00:00:00Z/{hasta}T23:59:59Z")
    cands = []
    for it in busq.items():
        p = it.properties
        uri = p["s2:product_uri"]
        cands.append({
            "id_escena": uri[:-5] if uri.endswith(".SAFE") else uri,
            "stac_id": it.id,
            "plataforma": "Sentinel-2" + p["platform"][-1].upper(),
            "fecha_utc": p["datetime"][:19] + "Z",
            "toma": p["s2:datatake_id"],
            "generacion": p.get("s2:generation_time", ""),
            "baseline": p.get("s2:processing_baseline"),
            "nubosidad_tesela": p.get("eo:cloud_cover"),
            "tesela": p.get("grid:code", "").replace("MGRS-", ""),
            "geometria": it.geometry,
            "hrefs": {k: _https(it.assets[a].href) for k, a in
                      {**ASSETS_S2, "metadato_tesela": "granule_metadata", "info_tesela": "tileinfo_metadata"}.items()},
        })
    return sorted(elegir_items(cands, volcan["lat"], volcan["lon"], volcan["semilado_km"]),
                  key=lambda c: c["fecha_utc"])


def _get(url: str, timeout: int = 120) -> bytes:
    import requests
    r = requests.get(url, timeout=timeout)
    r.raise_for_status()
    return r.content


from swir.recorte import OPCIONES_GDAL, sin_urls_en_registros  # noqa: E402


def _leer_ventana(ruta: str, v: dict, banda: int | list = 1, relleno: int = 0, transform_esperado=None):
    """Lee la ventana `v` (de ventana_caja) por rangos HTTP; boundless sólo si la caja se sale de la imagen."""
    import rasterio
    from rasterio.windows import Window
    with sin_urls_en_registros(), rasterio.Env(**OPCIONES_GDAL), rasterio.open(ruta) as src:
        if transform_esperado is not None and tuple(src.transform.to_gdal()) != tuple(transform_esperado):
            raise ValueError(f"{ruta.rsplit('/', 1)[-1]}: grilla distinta de la esperada")
        w = Window(v["col_off"], v["fila_off"], v["ancho"], v["alto"])
        fuera = (v["col_off"] < 0 or v["fila_off"] < 0 or v["col_off"] + v["ancho"] > src.width
                 or v["fila_off"] + v["alto"] > src.height)
        if fuera:
            return src.read(banda, window=w, boundless=True, fill_value=relleno)
        return src.read(banda, window=w)


def _transform_de(ruta: str) -> tuple:
    import rasterio
    with sin_urls_en_registros(), rasterio.Env(**OPCIONES_GDAL), rasterio.open(ruta) as src:
        return tuple(src.transform.to_gdal())


def leer(item: dict, volcan: dict):
    """EscenaRecortada de un item de `buscar` para el volcán (dict de swir.volcanes.tier_a)."""
    from pyproj import Transformer

    from swir.escena import EscenaRecortada
    from swir.recorte import ventana_caja

    h = item["hrefs"]
    tile = parsear_metadato_tile(_get(h["metadato_tesela"]))
    info = json.loads(_get(h["info_tesela"]))
    prod = parsear_metadato_producto(_get(BUCKET_HTTPS + info["productPath"] + "/metadata.xml"))
    if prod["id_escena"] != item["id_escena"]:
        raise ValueError(f"el metadato del producto es de {prod['id_escena']}, no de {item['id_escena']}")
    t20 = _transform_de(h["nir"])
    v = ventana_caja(t20, tile["crs"], volcan["lat"], volcan["lon"], volcan["semilado_km"])
    forma = (v["alto"], v["ancho"])
    base_qi = h["nir"].rsplit("/", 1)[0] + "/qi/"
    x, y = Transformer.from_crs("EPSG:4326", tile["crs"], always_xy=True).transform(volcan["lon"], volcan["lat"])
    zenit = zenit_en(tile, x, y)

    avisos = []
    con_mascaras = trae_mascaras_jp2(prod["baseline"])
    if not con_mascaras:
        avisos.append(f"baseline {prod['baseline']} anterior a 04.00: sin MSK_QUALIT ni MSK_CLASSI en JP2; "
                      "saturación sólo por valor especial y nube = None")
    refl, rad, sat = {}, {}, {}
    valido = np.ones(forma, dtype=bool)
    for nombre, (banda, bid) in BANDAS_S2.items():
        dn = _leer_ventana(h[nombre], v, relleno=prod["nodata"], transform_esperado=t20)
        valido &= dn != prod["nodata"]
        refl[nombre] = dn_a_reflectancia_s2(dn, prod["offset"][bid], prod["cuantificacion"], prod["nodata"])
        rad[nombre] = reflectancia_a_radiancia_s2(refl[nombre], prod["esun"][bid], prod["u"], zenit)
        sat_l1a = None
        if con_mascaras:  # un fallo aquí hace fallar la lectura (ver trae_mascaras_jp2)
            q = _leer_ventana(base_qi + f"QUALIT_{banda}.jp2", v, banda=list(CAPA_QUALIT.values()),
                              transform_esperado=t20)
            perdido, sin_dato, sat_l1a = q[0] != 0, q[1] != 0, q[2]
            valido &= ~(perdido | sin_dato)
        sat[nombre] = mascara_saturacion_s2(dn, prod["saturado"], sat_l1a)
        if nombre == "nir":
            dentro_huella = dn[v["alto"] // 2, v["ancho"] // 2] != prod["nodata"]
    if not dentro_huella:
        raise ValueError(f"{item['id_escena']}: el volcán {volcan['nombre']} cae fuera de la huella de datos")

    for nombre in BANDAS_S2:  # contrato: NaN fuera del dato válido en reflectancia y radiancia
        refl[nombre][~valido] = np.nan
        rad[nombre][~valido] = np.nan

    nube, frac_nieve, metodo_nube = None, None, None
    if con_mascaras:  # un fallo aquí hace fallar la lectura (ver trae_mascaras_jp2)
        ruta = base_qi + "CLASSI_B00.jp2"
        t60 = _transform_de(ruta)
        x0, y0 = v["transform"][0], v["transform"][3]
        c0 = math.floor((x0 - t60[0]) / t60[1]) - 1
        f0 = math.floor((y0 - t60[3]) / t60[5]) - 1
        n60 = math.ceil(v["ancho"] * abs(t20[1]) / abs(t60[1])) + 3
        v60 = {"col_off": c0, "fila_off": f0, "ancho": n60, "alto": n60}
        cl = _leer_ventana(ruta, v60, banda=list(CAPA_CLASSI.values()))
        t60_caja = (t60[0] + c0 * t60[1], t60[1], 0.0, t60[3] + f0 * t60[5], 0.0, t60[5])
        nube = (vecino_grilla_gruesa(cl[0], t60_caja, v["transform"], forma) != 0) | \
               (vecino_grilla_gruesa(cl[1], t60_caja, v["transform"], forma) != 0)
        nieve = vecino_grilla_gruesa(cl[2], t60_caja, v["transform"], forma) != 0
        frac_nieve = float(nieve[valido].mean()) if valido.any() else None
        metodo_nube = "MSK_CLASSI de ESA (60 m): opaca o cirro"

    meta = {
        "baseline": prod["baseline"], "cuantificacion": prod["cuantificacion"],
        "offset": {n: prod["offset"][b] for n, (_, b) in BANDAS_S2.items()},
        "esun": {n: prod["esun"][b] for n, (_, b) in BANDAS_S2.items()},
        "u": prod["u"], "d_ua": 1.0 / math.sqrt(prod["u"]),
        "zenit_sol_deg": zenit, "SUN_ELEVATION": 90.0 - zenit,
        "zenit_medio_tesela": tile["zenit_medio"], "SUN_AZIMUTH": tile["azimut_medio"],
        "valor_saturado": prod["saturado"], "nodata": prod["nodata"],
        "tesela": item.get("tesela"), "stac_id": item.get("stac_id"), "toma": item.get("toma"),
        "nubosidad_tesela": item.get("nubosidad_tesela"), "caja_completa": item.get("caja_completa"),
        "frac_nieve_caja": frac_nieve, "metodo_nube": metodo_nube,
        "semilado_km": volcan["semilado_km"], "ventana": {k: v[k] for k in ("col_off", "fila_off", "ancho", "alto")},
        "avisos": avisos,
        "rad_rededge": rad["rededge"], "sat_rededge": sat["rededge"],  # S230 (NHI)
    }
    return EscenaRecortada(
        id_escena=prod["id_escena"], plataforma=prod["plataforma"], sensor="MSI", fuente=FUENTE, nivel="L1C",
        categoria=None, fecha_utc=tile["fecha_utc"], volcan=volcan["nombre"], crs=tile["crs"],
        transform=v["transform"], pixel_m=float(abs(t20[1])),
        nir=refl["nir"], swir1=refl["swir1"], swir2=refl["swir2"],
        rad_nir=rad["nir"], rad_swir1=rad["swir1"], rad_swir2=rad["swir2"], tir_rad=None, tir_tb_k=None,
        saturado_nir=sat["nir"], saturado_swir1=sat["swir1"], saturado_swir2=sat["swir2"],
        nube=nube, valido=valido, meta=meta)
