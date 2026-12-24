# -*- coding: utf-8 -*-
"""Lector de Landsat 8/9 OLI/TIRS Collection 2 nivel 1 (USGS M2M) recortado a la caja de cada volcán.

POR QUÉ nivel 1 y no nivel 2: el piso A (Massimetti et al. 2020) usa reflectancia de techo de atmósfera (TOA), que
sale del nivel 1 con los coeficientes del MTL; el nivel 2 entrega reflectancia de superficie, sobre la que los
umbrales no valen. El piso B (Layana et al. 2020) usa además radiancia espectral y la temperatura de brillo de la
banda 10, que también salen del nivel 1.

POR QUÉ M2M de USGS: es la vía oficial y autorizada para el proyecto (secret USGS ya cargado en el repo, decisión de
Nicolás del 2026-12-09); el bucket usgs-landsat de AWS es de pago por el que pide. Credenciales sólo de las variables
de entorno USGS_USERNAME y USGS_M2M_TOKEN (token de aplicación M2M, nunca contraseña). Si faltan o vienen vacías el
lector corta con SystemExit: en GitHub Actions un secret ausente llega como texto vacío y, sin este control, el flujo
terminaría verde sin haber leído nada. Nunca se registran ni se muestran el token, la clave de sesión ni las URL de
descarga (llevan firma): los errores se informan con el nombre de la banda y el tipo de error, no con la URL.

Fuentes de las fórmulas (USGS, «Using the USGS Landsat Level-1 Data Product»,
https://www.usgs.gov/landsat-missions/using-usgs-landsat-level-1-data-product, leída el 2026-12-09):
- Radiancia TOA: L = ML * Qcal + AL (RADIANCE_MULT_BAND_x, RADIANCE_ADD_BAND_x).
- Reflectancia TOA: rho' = Mrho * Qcal + Arho (REFLECTANCE_MULT_BAND_x, REFLECTANCE_ADD_BAND_x), corregida por el
  ángulo solar rho = rho' / sin(SUN_ELEVATION) (elevación en el centro de la escena).
- Temperatura de brillo: T = K2 / ln(K1 / L + 1) (K1_CONSTANT_BAND_10, K2_CONSTANT_BAND_10).
Bits de calidad (USGS, «Landsat Collection 2 Quality Assessment Bands»,
https://www.usgs.gov/landsat-missions/landsat-collection-2-quality-assessment-bands, leída el 2026-12-09):
- QA_PIXEL (tabla de Landsat 8-9): bit 0 relleno, bit 1 nube dilatada («cloud dilation»), bit 2 cirro («high
  confidence cirrus»), bit 3 nube («high confidence cloud»); releída el 2026-12-10 para R14FAB-105.
- QA_RADSAT (OLI/TIRS): bit 4 saturación de B5, bit 5 de B6, bit 6 de B7, bit 11 oclusión por el relieve; la banda 10
  no tiene bit.
"""
from __future__ import annotations

import math
import os
import re
import time

import numpy as np

API_M2M = "https://m2m.cr.usgs.gov/api/api/json/stable"
DATASET_L1 = "landsat_ot_c2_l1"
FUENTE = "usgs-m2m"

# POR QUÉ estas bandas: B5 (865 nm), B6 (1610 nm) y B7 (2200 nm) son las equivalentes de B8A, B11 y B12 de Sentinel-2
# en Massimetti 2020; B10 (10,9 um) es el térmico del piso B. QA_PIXEL y QA_RADSAT dan nube, relleno y saturación.
BANDAS_LANDSAT = {"nir": 5, "swir1": 6, "swir2": 7}
BANDA_TIR = 10
ARCHIVOS = {"nir": "_B5.TIF", "swir1": "_B6.TIF", "swir2": "_B7.TIF", "tir": "_B10.TIF",
            "qa_pixel": "_QA_PIXEL.TIF", "qa_radsat": "_QA_RADSAT.TIF", "mtl": "_MTL.txt"}
BIT_RELLENO = 0
BIT_NUBE = 3
BIT_CIRRO = 2
BITS_RADSAT = {"nir": 4, "swir1": 5, "swir2": 6}
BIT_OCLUSION = 11


# ------------------------------------------------------------------------------------------------------------------
# Credenciales
# ------------------------------------------------------------------------------------------------------------------

def credenciales() -> tuple[str, str]:
    """(usuario, token) de USGS_USERNAME y USGS_M2M_TOKEN; SystemExit si alguno falta o viene vacío."""
    usuario = (os.environ.get("USGS_USERNAME") or "").strip()
    token = (os.environ.get("USGS_M2M_TOKEN") or "").strip()
    if not usuario or not token:
        raise SystemExit("[ERROR] Faltan USGS_USERNAME o USGS_M2M_TOKEN (o vienen vacías). En GitHub Actions: "
                         "revisar los secrets del repo. En el computador: cargarlas en el entorno del proceso.")
    return usuario, token


# ------------------------------------------------------------------------------------------------------------------
# MTL e identificador (puros)
# ------------------------------------------------------------------------------------------------------------------

_LINEA = re.compile(r"^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$")


def _valor(texto: str):
    if len(texto) >= 2 and texto[0] == texto[-1] == '"':
        return texto[1:-1]
    try:
        if re.fullmatch(r"[+-]?\d+", texto):
            return int(texto)
        return float(texto)
    except ValueError:
        return texto


def parsear_mtl(texto: str) -> dict:
    """MTL de Collection 2 a {grupo: {clave: valor}} con el grupo más interno; números como int o float."""
    grupos: list[str] = []
    salida: dict = {}
    for linea in texto.splitlines():
        m = _LINEA.match(linea)
        if not m:
            continue
        clave, val = m.group(1), m.group(2)
        if clave == "GROUP":
            grupos.append(val)
        elif clave == "END_GROUP":
            if grupos:
                grupos.pop()
        else:
            salida.setdefault(grupos[-1] if grupos else "", {})[clave] = _valor(val)
    return salida


def valor_mtl(mtl: dict, clave: str, grupo: str | None = None):
    """Valor de una clave del MTL. Si aparece en varios grupos con valores distintos, exige `grupo`."""
    if grupo is not None:
        return mtl[grupo][clave]
    vistos = [g[clave] for g in mtl.values() if clave in g]
    if not vistos:
        raise KeyError(clave)
    if any(v != vistos[0] for v in vistos[1:]):
        raise ValueError(f"{clave} tiene valores distintos en el MTL; indicar el grupo")
    return vistos[0]


def fecha_utc_mtl(mtl: dict) -> str:
    """DATE_ACQUIRED + SCENE_CENTER_TIME, al segundo, con Z."""
    hora = str(valor_mtl(mtl, "SCENE_CENTER_TIME"))
    return f"{valor_mtl(mtl, 'DATE_ACQUIRED')}T{hora[:8]}Z"


def describir_id(display_id: str) -> dict:
    """Plataforma, sensor, nivel y categoría desde LANDSAT_PRODUCT_ID (LC08_L1TP_PPPRRR_AAAAMMDD_AAAAMMDD_02_T1)."""
    partes = display_id.split("_")
    plataformas = {"LC08": "Landsat-8", "LC09": "Landsat-9"}
    if len(partes) != 7 or partes[0] not in plataformas:
        raise ValueError(f"{display_id}: no es un producto OLI/TIRS de Landsat 8 o 9")
    return {"plataforma": plataformas[partes[0]], "sensor": "OLI", "nivel": partes[1], "categoria": partes[6]}


# ------------------------------------------------------------------------------------------------------------------
# Conversiones (puras)
# ------------------------------------------------------------------------------------------------------------------

def dn_a_reflectancia_landsat(dn: np.ndarray, m: float, a: float, elev_sol_deg: float, relleno: int = 0):
    """Reflectancia TOA corregida por el sol: (Mrho * DN + Arho) / sin(SUN_ELEVATION); NaN donde DN es relleno."""
    dn = np.asarray(dn)
    rho = ((dn.astype(np.float64) * m + a) / math.sin(math.radians(elev_sol_deg))).astype(np.float32)
    rho[dn == relleno] = np.nan
    return rho


def dn_a_radiancia_landsat(dn: np.ndarray, ml: float, al: float, relleno: int = 0):
    """Radiancia espectral TOA (W m-2 sr-1 um-1) = ML * DN + AL; NaN donde DN es relleno."""
    dn = np.asarray(dn)
    rad = (dn.astype(np.float64) * ml + al).astype(np.float32)
    rad[dn == relleno] = np.nan
    return rad


def temperatura_brillo(rad: np.ndarray, k1: float, k2: float) -> np.ndarray:
    """T (K) = K2 / ln(K1 / L + 1); NaN donde la radiancia es nula, negativa o falta."""
    rad = np.asarray(rad, dtype=np.float64)
    t = np.full(rad.shape, np.nan)
    ok = np.isfinite(rad) & (rad > 0)
    t[ok] = k2 / np.log(k1 / rad[ok] + 1.0)
    return t.astype(np.float32)


def bit(qa: np.ndarray, n: int) -> np.ndarray:
    """True donde el bit n de la banda de calidad está encendido."""
    return (np.asarray(qa).astype(np.uint32) >> n) & 1 == 1


# ------------------------------------------------------------------------------------------------------------------
# Red: M2M (requests) y lectura por ventana (rasterio)
# ------------------------------------------------------------------------------------------------------------------

class ClienteM2M:
    """Cliente mínimo del USGS M2M: login-token, scene-search, download-options, download-request, logout."""

    def __init__(self):
        import requests
        self._usuario, self._token = credenciales()
        self._s = requests.Session()
        self._clave = None
        self.abierta_en = 0.0          # hora (epoch) del último ingreso; la usa quien decide si un 403 es vencimiento

    def _post(self, endpoint: str, cuerpo: dict):
        h = {"X-Auth-Token": self._clave} if self._clave else {}
        r = self._s.post(f"{API_M2M}/{endpoint}", json=cuerpo, headers=h, timeout=120)
        if r.status_code != 200:
            raise RuntimeError(f"M2M {endpoint}: HTTP {r.status_code}")
        d = r.json()
        if d.get("errorCode"):
            raise RuntimeError(f"M2M {endpoint}: {d['errorCode']}")
        return d.get("data")

    def entrar(self):
        self._clave = self._post("login-token", {"username": self._usuario, "token": self._token})
        if not self._clave:
            raise RuntimeError("M2M login-token no devolvió clave de sesión")
        self.abierta_en = time.time()

    def salir(self):
        try:
            self._post("logout", {})
        except Exception:  # cerrar sesión es cortesía: no debe tapar el resultado
            pass
        self._clave = None

    def __enter__(self):
        self.entrar()
        return self

    def __exit__(self, *exc):
        self.salir()

    def buscar_escenas(self, lon0, lat0, lon1, lat1, desde: str, hasta: str) -> list[dict]:
        filtro = {"acquisitionFilter": {"start": desde, "end": hasta},
                  "spatialFilter": {"filterType": "mbr", "lowerLeft": {"latitude": lat0, "longitude": lon0},
                                    "upperRight": {"latitude": lat1, "longitude": lon1}}}
        # POR QUÉ por páginas (S233): scene-search entrega como máximo maxResults escenas (también las nocturnas, que se
        # descartan después). En Nevados de Chillán, de 2020 a 2026, hay más de 1000 y la API devolvía sólo las más
        # nuevas: la serie Landsat empezaba en 2022 sin aviso. Se pide desde startingNumber hasta totalHits; si una
        # página llega llena sin totalHits, no se sabe si faltan y se falla en voz alta.
        # Una respuesta nula, una página vacía antes de totalHits o un nextRecord que no avanza también fallan: son la
        # misma serie corta sin aviso que se quiere evitar (verificador del PR).
        tam, ini, todas = 1000, 1, []
        while True:
            r = self._post("scene-search", {"datasetName": DATASET_L1, "maxResults": tam, "startingNumber": ini,
                                            "sceneFilter": filtro, "metadataType": "full"})
            if r is None:
                raise RuntimeError(f"M2M scene-search: respuesta vacía en startingNumber {ini}")
            res = r.get("results") or []
            todas += res
            total = r.get("totalHits")
            if total is None:
                if len(res) >= tam:
                    raise RuntimeError("M2M scene-search: página llena sin totalHits; no se sabe si faltan escenas")
                return todas
            if len(todas) >= total:
                return todas
            sig = r.get("nextRecord") or ini + len(res)
            if not res or sig <= ini:
                raise RuntimeError(f"M2M scene-search: cortó en {len(todas)} de {total} escenas (startingNumber {ini})")
            ini = sig

    def urls(self, entity_id: str, display_id: str, sufijos: dict, esperas: int = 6) -> dict:
        """URL de descarga de cada archivo pedido. La URL no trae el nombre del archivo: se empareja por el entityId
        de la descarga, que lo contiene con «_» en vez de «.» y en mayúsculas (..._MTL_TXT para ..._MTL.txt;
        medido en Chillan-Landsat-Termico el 2026-12-06)."""
        opts = self._post("download-options", {"datasetName": DATASET_L1, "entityIds": [entity_id]}) or []
        sec = [s for o in opts if "Band File" in (o.get("productName") or "") and o.get("available")
               for s in (o.get("secondaryDownloads") or [])]
        pedir = {}
        for nombre, suf in sufijos.items():
            e = next((s for s in sec if s.get("displayId") == display_id + suf), None)
            if e:
                pedir[nombre] = e
        if not pedir:
            return {}
        etiqueta = f"vrp-swir-{int(time.time())}"
        res = self._post("download-request", {"label": etiqueta, "downloads": [
            {"entityId": e["entityId"], "productId": e["id"]} for e in pedir.values()]}) or {}
        disp = list(res.get("availableDownloads", []))
        for _ in range(esperas):
            if len([x for x in disp if x.get("url")]) >= len(pedir):
                break
            time.sleep(10)
            ret = self._post("download-retrieve", {"label": etiqueta}) or {}
            disp = list(ret.get("available", [])) + disp
        out = {}
        for nombre, e in pedir.items():
            clave = e["displayId"].replace(".", "_").upper()
            a = next((x for x in disp if clave in str(x.get("entityId", "")).upper() and x.get("url")), None)
            if a:
                out[nombre] = a["url"]
        return out


def _metadato(escena: dict, nombre: str):
    for m in escena.get("metadata") or []:
        if m.get("fieldName") == nombre:
            return m.get("value")
    return None


def buscar(volcan: dict, desde: str, hasta: str, cliente: ClienteM2M | None = None) -> list[dict]:
    """Escenas diurnas Landsat 8/9 C2 L1 cuya huella contiene al volcán, entre dos fechas (AAAA-MM-DD, inclusivas).

    POR QUÉ la huella y no sólo el rectángulo de búsqueda: M2M devuelve toda escena que toca el rectángulo de la caja
    más un margen; una que apenas lo roza daría una caja casi vacía. Se descarta si su huella (spatialCoverage) no
    contiene al volcán y se marca `caja_completa` como en Sentinel-2.
    """
    from swir.recorte import caja_completa, contiene, limites_latlon
    propio = cliente is None
    cli = cliente or ClienteM2M()
    if propio:
        cli.entrar()
    try:
        crudas = cli.buscar_escenas(*limites_latlon(volcan["lat"], volcan["lon"], volcan["semilado_km"]),
                                    desde, hasta)
    finally:
        if propio:
            cli.salir()
    salida = []
    for e in crudas:
        did = e.get("displayId", "")
        try:
            desc = describir_id(did)
        except ValueError:
            continue
        dia_noche = str(_metadato(e, "Day/Night Indicator") or "").upper()
        if dia_noche == "NIGHT":  # la capa SWIR es diurna: de noche no hay reflejo solar
            continue
        huella = e.get("spatialCoverage")
        if huella is None:
            raise RuntimeError(f"{did}: M2M no entregó la huella (spatialCoverage)")
        if not contiene(huella, volcan["lon"], volcan["lat"]):
            continue
        salida.append({"id_escena": did, "entity_id": e["entityId"], **desc,
                       "fecha": did.split("_")[3], "nubosidad_escena": e.get("cloudCover"),
                       "dia_noche": dia_noche or None,
                       "caja_completa": caja_completa(huella, volcan["lat"], volcan["lon"], volcan["semilado_km"])})
    return sorted(salida, key=lambda x: (x["fecha"], x["id_escena"]))


def _leer_ventana_url(url: str, nombre: str, v: dict | None, lat=None, lon=None, semilado_km=None):
    """Lee la caja de un GeoTIFF remoto por rangos HTTP. Sin `v`, la calcula con su grilla y la devuelve.

    Los errores se informan sin la URL (lleva firma) y, mientras lee, ningún registro de rasterio, GDAL ni urllib3 la
    deja pasar (swir.recorte.sin_urls_en_registros: GDAL la escribe al reintentar un 503 o 429).
    """
    import rasterio
    from rasterio.windows import Window

    from swir.recorte import OPCIONES_GDAL, sin_urls_en_registros, ventana_caja
    try:
        with sin_urls_en_registros(), rasterio.Env(**OPCIONES_GDAL):
            with rasterio.open(url) as src:
                t = tuple(src.transform.to_gdal())
                crs = src.crs.to_string()
                if v is None:
                    v = ventana_caja(t, crs, lat, lon, semilado_km)
                    v["_grilla"] = t
                elif t != v["_grilla"]:
                    raise ValueError("grilla distinta de la de B5")
                w = Window(v["col_off"], v["fila_off"], v["ancho"], v["alto"])
                fuera = (v["col_off"] < 0 or v["fila_off"] < 0 or v["col_off"] + v["ancho"] > src.width
                         or v["fila_off"] + v["alto"] > src.height)
                datos = src.read(1, window=w, boundless=fuera, fill_value=0) if fuera else src.read(1, window=w)
                return datos, v, crs
    except ValueError:
        raise
    except Exception as e:
        raise RuntimeError(f"no se pudo leer {nombre} ({type(e).__name__})") from None


def _bajar_mtl(url: str, id_escena: str) -> str:
    """Texto del MTL. Un error se informa con el id de la escena y el tipo de error, nunca con la URL (lleva firma)."""
    import requests

    from swir.recorte import sin_urls_en_registros
    try:
        with sin_urls_en_registros():
            r = requests.get(url, timeout=120)
    except Exception as e:
        raise RuntimeError(f"{id_escena}: no se pudo bajar el MTL ({type(e).__name__})") from None
    if r.status_code != 200:
        raise RuntimeError(f"{id_escena}: MTL HTTP {r.status_code}")
    return r.text


def leer(item: dict, volcan: dict, cliente: ClienteM2M | None = None):
    """EscenaRecortada de un item de `buscar` para el volcán (dict de swir.volcanes.tier_a).

    Sin `cliente`, abre su propia sesión M2M sólo para pedir las URL y la cierra antes de leer: las URL de descarga
    siguen sirviendo después del logout (comprobado el 2026-12-09 con LC09_L1TP_233076_20261204_20261204_02_T1: MTL
    HTTP 200 y B5 leído entero tras cerrar la sesión; D:/vrp-trabajo/temporales/s216-swir/lectores/sesion_logout_salida.txt).
    """
    from swir.escena import EscenaRecortada

    propio = cliente is None
    cli = cliente or ClienteM2M()
    if propio:
        cli.entrar()
    try:
        urls = cli.urls(item["entity_id"], item["id_escena"], ARCHIVOS)
    finally:
        if propio:
            cli.salir()
    faltan = sorted(set(ARCHIVOS) - set(urls))
    if faltan:
        raise RuntimeError(f"{item['id_escena']}: USGS no entregó {faltan}")
    texto = _bajar_mtl(urls["mtl"], item["id_escena"])
    if item["id_escena"] not in texto:
        raise RuntimeError(f"{item['id_escena']}: el MTL bajado es de otra escena")
    mtl = parsear_mtl(texto)
    elev = float(valor_mtl(mtl, "SUN_ELEVATION"))
    if elev <= 0:
        raise ValueError(f"{item['id_escena']}: escena nocturna (SUN_ELEVATION {elev})")

    lat, lon, semi = volcan["lat"], volcan["lon"], volcan["semilado_km"]
    dn = {}
    dn["nir"], v, crs = _leer_ventana_url(urls["nir"], "B5", None, lat, lon, semi)
    for nombre in ("swir1", "swir2", "tir", "qa_pixel", "qa_radsat"):
        dn[nombre], _, _ = _leer_ventana_url(urls[nombre], ARCHIVOS[nombre][1:].rsplit(".", 1)[0], v)

    qa, radsat = dn["qa_pixel"], dn["qa_radsat"]
    centro = (v["alto"] // 2, v["ancho"] // 2)
    if bit(qa, BIT_RELLENO)[centro] or dn["nir"][centro] == 0:
        raise ValueError(f"{item['id_escena']}: el volcán {volcan['nombre']} cae fuera de la huella de datos")
    valido = ~bit(qa, BIT_RELLENO) & ~bit(radsat, BIT_OCLUSION)
    for nombre in BANDAS_LANDSAT:
        valido &= dn[nombre] != 0
    refl, rad, sat = {}, {}, {}
    for nombre, b in BANDAS_LANDSAT.items():
        refl[nombre] = dn_a_reflectancia_landsat(dn[nombre], valor_mtl(mtl, f"REFLECTANCE_MULT_BAND_{b}"),
                                                 valor_mtl(mtl, f"REFLECTANCE_ADD_BAND_{b}"), elev)
        rad[nombre] = dn_a_radiancia_landsat(dn[nombre], valor_mtl(mtl, f"RADIANCE_MULT_BAND_{b}"),
                                             valor_mtl(mtl, f"RADIANCE_ADD_BAND_{b}"))
        refl[nombre][~valido] = np.nan
        rad[nombre][~valido] = np.nan
        sat[nombre] = bit(radsat, BITS_RADSAT[nombre])
    k1 = valor_mtl(mtl, f"K1_CONSTANT_BAND_{BANDA_TIR}")
    k2 = valor_mtl(mtl, f"K2_CONSTANT_BAND_{BANDA_TIR}")
    tir_rad = dn_a_radiancia_landsat(dn["tir"], valor_mtl(mtl, f"RADIANCE_MULT_BAND_{BANDA_TIR}"),
                                     valor_mtl(mtl, f"RADIANCE_ADD_BAND_{BANDA_TIR}"))
    tir_rad[bit(qa, BIT_RELLENO) | bit(radsat, BIT_OCLUSION)] = np.nan  # USGS no da bit de saturación de B10
    nube = bit(qa, BIT_NUBE)
    # POR QUÉ (R14FAB-105, decisión 4 del acta de la ronda 14; decisión de Nicolás del 2026-12-10: el cirro cuenta como nube):
    # un cero bajo cirro no descarta calor, así que el rótulo de la caja cuenta nube (bit 3) o cirro (bit 2). El piso
    # B sigue excluyendo sólo el bit 3 (`nube`): cambiar qué píxeles mide no se decidió en esa acta.
    nube_rotulo = nube | bit(qa, BIT_CIRRO)

    pid = str(valor_mtl(mtl, "LANDSAT_PRODUCT_ID"))
    desc = describir_id(pid)
    meta = {
        "SUN_ELEVATION": elev, "SUN_AZIMUTH": float(valor_mtl(mtl, "SUN_AZIMUTH")),
        "EARTH_SUN_DISTANCE": valor_mtl(mtl, "EARTH_SUN_DISTANCE") if any(
            "EARTH_SUN_DISTANCE" in g for g in mtl.values()) else None,
        "M_rho": {n: valor_mtl(mtl, f"REFLECTANCE_MULT_BAND_{b}") for n, b in BANDAS_LANDSAT.items()},
        "A_rho": {n: valor_mtl(mtl, f"REFLECTANCE_ADD_BAND_{b}") for n, b in BANDAS_LANDSAT.items()},
        "ML": {n: valor_mtl(mtl, f"RADIANCE_MULT_BAND_{b}") for n, b in {**BANDAS_LANDSAT, "tir": BANDA_TIR}.items()},
        "AL": {n: valor_mtl(mtl, f"RADIANCE_ADD_BAND_{b}") for n, b in {**BANDAS_LANDSAT, "tir": BANDA_TIR}.items()},
        "K1": k1, "K2": k2,
        "WRS_PATH": valor_mtl(mtl, "WRS_PATH") if any("WRS_PATH" in g for g in mtl.values()) else None,
        "WRS_ROW": valor_mtl(mtl, "WRS_ROW") if any("WRS_ROW" in g for g in mtl.values()) else None,
        "nubosidad_escena": item.get("nubosidad_escena"), "caja_completa": item.get("caja_completa"),
        "metodo_nube": "QA_PIXEL bit 3 (nube) o bit 2 (cirro) (USGS C2); el piso B excluye sólo el bit 3",
        "semilado_km": semi, "ventana": {k: v[k] for k in ("col_off", "fila_off", "ancho", "alto")},
        "avisos": [],
    }
    return EscenaRecortada(
        id_escena=pid, plataforma=desc["plataforma"], sensor="OLI", fuente=FUENTE, nivel=desc["nivel"],
        categoria=desc["categoria"], fecha_utc=fecha_utc_mtl(mtl), volcan=volcan["nombre"], crs=crs,
        transform=v["transform"], pixel_m=float(abs(v["_grilla"][1])),
        nir=refl["nir"], swir1=refl["swir1"], swir2=refl["swir2"],
        rad_nir=rad["nir"], rad_swir1=rad["swir1"], rad_swir2=rad["swir2"],
        tir_rad=tir_rad, tir_tb_k=temperatura_brillo(tir_rad, k1, k2),
        saturado_nir=sat["nir"], saturado_swir1=sat["swir1"], saturado_swir2=sat["swir2"],
        nube=nube, valido=valido, meta=meta, nube_rotulo=nube_rotulo)
