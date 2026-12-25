# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/noche_landsat.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Responder si el calor de un aviso de VRP Chile o de MIROVA está en el cráter de Villarrica, con las
#                 tomas nocturnas de Landsat 8/9 (onda corta, 2,2 um, píxel de 30 m). Alimenta la página de laboratorio
#                 frontend/experimental/noche.html. No decide alertas ni cambia ningún valor publicado.
# Lógica        : busca en USGS M2M las escenas nocturnas que contienen el cráter; lee B7 y B10 en una caja de 14 km;
#                 decide si el cielo estaba despejado con la baja de temperatura con la altura; decide si hay luz en el
#                 cráter y si es lo más brillante en 5 km; cruza cada noche con aviso con la toma a 12 h o menos.
# Modelo/método : regla determinística con umbrales fijos escritos antes de leer imágenes (S232), sin ML.
# Límites       : NO PASÓ su criterio sellado en Villarrica: ubicó 66 de 67 noches despejadas con 1 MW o más, pero vio
#                 luz en 4 de 25 noches despejadas sin calor publicado (el máximo era 10 %). No mide potencia, no ve
#                 calor tibio y no se probó con calor fuera del cráter. No anuncia luz lejos del cráter.
# Datos entrada : Landsat 8/9 C2 L1 (USGS M2M); data/mirova_equivalent/Villarrica.json (sólo lectura);
#                 latest_consolidado.csv (tabla de MIROVA); en la carga histórica, el archivo OSF v2.5 de MIROVA.
#                 SIN datos personales.
# Responsable   : laboratorio VRP Chile (S234). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Ficha nocturna de Landsat.

Uso:
  python -m swir.noche_landsat                              (diario: tomas de los últimos 30 días)
  python -m swir.noche_landsat --desde 2022-09-02 --osf <VRP_GLOBAL_ARCHIVE_2025.csv>      (historia, en local)
  python -m swir.noche_landsat --solo-cruce                 (rehace el cruce con el VRP, sin USGS)
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import struct
import sys
import time
import zlib
from pathlib import Path

import numpy as np
import yaml

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config" / "laboratorio_noche.yaml"
GEOMETRIA = Path(__file__).resolve().parent / "datos" / "noche_villarrica.npz"
SALIDA = "data/laboratorio_noche/villarrica"
ESQUEMA = "lab-noche-v1"
ARCHIVOS = {"b7": "_B7.TIF", "b10": "_B10.TIF", "mtl": "_MTL.txt"}

# Umbrales sellados en S232 antes de leer ninguna imagen (preregistro, versión 3). No se ajustan aquí: cambiarlos
# invalida las cifras que muestra la página.
# Enmienda del 2026-12-24 (S236), aprobada por Nicolás el 2026-12-24: cambia sólo cuándo una toma es válida, no los
# umbrales. Antes bastaba con el 90 % de B10 a 6 km y el cráter completo en B7. Ahora también tienen que estar completos la
# corona (B10) y los 21 controles (B7); si falta algo, la toma es «sin datos» y se vuelve a leer. Detalle y comprobación:
# experiments/_s234_ficha_nocturna/ENMIENDA_S236.md.
RADIO_CRATER_M = 250.0
RADIO_BUSQUEDA_M = 5000.0
RADIO_UBICA_M = 300.0
UMBRAL_B7 = 0.1            # W m-2 sr-1 um-1, unas 10 veces el fondo nocturno
GRAD_DESPEJADO = -5.0      # grados C por km de altura
CORONA_MIN = -5.0          # grados C de la corona de la cumbre respecto de la recta
HORAS_MISMA_NOCHE = 12.0
# Una toma que no se pudo leer se reintenta hasta 90 días; si lleva más de 7, la corrida queda roja para que alguien mire.
DIAS_REINTENTO, DIAS_PENDIENTE_ROJA = 90, 7

ESTADOS_TOMA = ("luz", "luz_nube", "sin_luz", "tapado", "revisar", "sin_datos")
RUMBOS = ("norte", "noreste", "este", "sureste", "sur", "suroeste", "oeste", "noroeste")
RECORTES_M = {"": 1050, "_10km": 5000}


def cargar_config(ruta=CONFIG):
    return yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))


class Geometria:
    """Relieve en una grilla UTM fija de 30 m centrada en el cráter, y las zonas que usa la regla.

    POR QUÉ 21 círculos de control: dicen cuánto brilla el terreno que no tiene lava esa misma noche. El cráter cuenta
    sólo si supera a los 21; así una noche ruidosa no fabrica una detección."""

    def __init__(self, z, x0, y0, cx, cy, controles, epsg=32618):
        self.z = np.asarray(z, dtype=np.float64)
        self.x0, self.y0, self.cx, self.cy, self.epsg = float(x0), float(y0), float(cx), float(cy), int(epsg)
        self.controles = np.asarray(controles, dtype=np.float64)
        n = len(self.z)
        self.xx, self.yy = np.meshgrid(self.x0 + (np.arange(n) + .5) * 30, self.y0 - (np.arange(n) + .5) * 30)
        self.d = np.hypot(self.xx - self.cx, self.yy - self.cy)
        self.crater = self.d <= RADIO_CRATER_M
        self.corona = (self.d >= 350) & (self.d <= 1000)
        self.anillo = (self.d >= 1000) & (self.d <= 6000)
        self.discos = [np.hypot(self.xx - x, self.yy - y) <= RADIO_CRATER_M for x, y in self.controles]

    def pixel(self, este, norte):
        return int((self.y0 - (self.cy + norte)) // 30), int((self.cx + este - self.x0) // 30)


def cargar_geometria(ruta=GEOMETRIA):
    g = np.load(ruta)
    return Geometria(g["z"], g["x0"], g["y0"], g["cx"], g["cy"], g["controles"], int(g["epsg"]))


# ── La regla (pura) ──
def medir(b7, tb10, geo):
    """Mide una noche. b7: radiancia de 2,2 um; tb10: temperatura de brillo de B10 en grados C; NaN sin dato.

    POR QUÉ el cielo se juzga con el relieve: de noche y despejado el terreno se enfría con la altura; una nube borra esa
    relación. La corona de la cumbre se mira aparte por si hay nube posada sólo arriba. Ninguna usa el cráter.

    POR QUÉ se exigen la corona y los 21 controles completos (enmienda S236): un control vacío no es terreno oscuro, es
    terreno que no se miró. Con el primero vacío la comparación daba siempre «no detecta», y un cráter brillante salía
    «despejado, sin luz»; con otro vacío, la luz se comparaba con menos terreno que el declarado. Sin corona no se sabe si
    había nube en la cumbre. En esos casos la toma no responde: guarda qué faltó y cuántos controles tenían dato."""
    n_ctl = sum(bool(np.isfinite(b7[k]).all()) for k in geo.discos)
    faltan = [nombre for nombre, falta in (
        ("termico", float(np.isfinite(tb10[geo.d <= 6000]).mean()) < 0.9),
        ("crater", not np.isfinite(b7[geo.crater]).all()),
        ("corona", not np.isfinite(tb10[geo.corona]).all()),
        ("controles", n_ctl < len(geo.discos))) if falta]
    if faltan:
        return {"util": False, "n_controles": n_ctl, "faltan": faltan}
    m = geo.anillo & np.isfinite(tb10)
    a, b = np.polyfit(geo.z[m] / 1000, tb10[m], 1)
    corona = float(np.nanmedian((tb10 - (a * geo.z / 1000 + b))[geo.corona]))
    v = float(np.nanmax(b7[geo.crater]))
    ctl = max(float(np.nanmax(b7[k])) for k in geo.discos)
    busca = np.where(geo.d <= RADIO_BUSQUEDA_M, b7, np.nan)
    dist = float(geo.d[np.unravel_index(np.nanargmax(busca), busca.shape)])
    out = {"util": True, "n_controles": n_ctl, "grad": round(float(a), 2), "corona": round(corona, 1),
           "despejada": bool(a <= GRAD_DESPEJADO and corona >= CORONA_MIN),
           "v": round(v, 3), "control": round(ctl, 3), "detecta": bool(v > ctl and v > UMBRAL_B7)}
    out["ubica"] = bool(out["detecta"] and dist <= RADIO_UBICA_M)
    if out["ubica"]:
        out["foco"] = foco(b7, geo)
    return out


def foco(b7, geo):
    """Centro de la luz: promedio, pesado por brillo, de los píxeles sobre la mitad del máximo a 300 m o menos."""
    w = np.where(geo.d <= RADIO_UBICA_M, np.nan_to_num(b7), 0.0)
    m = w >= w.max() / 2
    dx = float((geo.xx[m] * w[m]).sum() / w[m].sum() - geo.cx)
    dy = float((geo.yy[m] * w[m]).sum() / w[m].sum() - geo.cy)
    return {"dx": round(dx), "dy": round(dy), "dist_m": round(math.hypot(dx, dy)),
            "rumbo": RUMBOS[int((math.degrees(math.atan2(dx, dy)) + 22.5) // 45) % 8],
            "v": round(float(w.max()), 2), "n_px": int((w > UMBRAL_B7).sum())}


def estado(m):
    """Estado de una toma. Sin el cráter, la corona o algún control no hay respuesta: es «sin datos», nunca calma."""
    if not m["util"]:
        return "sin_datos"
    if m["ubica"]:
        return "luz" if m["despejada"] else "luz_nube"
    if m["detecta"]:
        return "revisar"
    return "sin_luz" if m["despejada"] else "tapado"


# ── Imagen ──
# Escala logarítmica fija, de 0,01 a 30, para que dos noches se puedan comparar a ojo.
def indice_color(b7):
    v = np.clip(np.nan_to_num(np.asarray(b7, dtype=np.float64)), 0.01, 30.0)
    return np.round((np.log10(v) + 2) / (math.log10(30) + 2) * 255).astype(np.uint8)


_COLORES = np.array([[5, 7, 13], [59, 21, 8], [166, 61, 8], [242, 140, 30], [255, 233, 176]], dtype=float)
PALETA = np.stack([np.interp(np.linspace(0, 4, 256), np.arange(5), _COLORES[:, k]) for k in range(3)], 1).round().astype(np.uint8)


def png_noche(b7):
    """PNG de paleta (un byte por píxel): el fondo nocturno es casi todo negro y pesa poco."""
    idx = indice_color(b7)
    h, w = idx.shape

    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)
    crudo = b"".join(b"\x00" + fila.tobytes() for fila in idx)
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0))
            + trozo(b"PLTE", PALETA.tobytes()) + trozo(b"IDAT", zlib.compress(crudo, 9)) + trozo(b"IEND", b""))


def guardar_recortes(b7, geo, carpeta, id_):
    i, j = geo.pixel(0, 0)
    (carpeta / "recortes").mkdir(parents=True, exist_ok=True)
    for suf, metros in RECORTES_M.items():
        n = int(metros / 30)
        (carpeta / "recortes" / f"{id_}{suf}.png").write_bytes(png_noche(b7[i - n:i + n + 1, j - n:j + n + 1]))


# ── VRP publicado: sólo de noche y sólo de la cumbre ──
# POR QUÉ se descartan los lejanos: un calor a 20 km (una quema) no es un aviso del cráter; cruzarlo con la imagen del
# cráter haría decir a la ficha algo sobre otra cosa.
def vrp_chile(volcan, raiz=RAIZ):
    d = json.loads((Path(raiz) / "data" / "mirova_equivalent" / f"{volcan}.json").read_text(encoding="utf-8"))
    out = []
    for r in d["records"]:
        mw = ((r.get("primary_cluster") or {}).get("vrp_mw") if r.get("primary_cluster") else r.get("vrp_mw")) or 0
        z = r.get("solar_zenith_deg")
        if mw > 0 and z is not None and z > 90 and r.get("distance_class") == "summit":
            out.append([r["datetime_utc"][:16], round(float(mw), 2), r.get("sensor")])
    return sorted(out)


def vrp_mirova(raiz, cfg):
    from swir.laboratorio_nhi import cenit_solar
    out = []
    with open(Path(raiz) / "latest_consolidado.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["Volcan"] != cfg["volcan"]:
                continue
            mw = float(r["VRP_MW"] or 0)
            t = dt.datetime.fromisoformat(r["Fecha_Satelite_UTC"][:16])
            if mw > 0 and float(r["Distancia_km"] or 0) <= cfg["max_dist_km"] and cenit_solar(t, cfg["lat"], cfg["lon"]) > 90:
                out.append([t.strftime("%Y-%m-%d %H:%M"), round(mw, 2), r["Sensor"]])
    return sorted(out)


def vrp_osf(ruta, cfg):
    """MIROVA Global VRP Database v2.5 (doi 10.17605/OSF.IO/ZM62W, CC BY 4.0), hasta 2025. Sólo en la carga histórica."""
    from swir.laboratorio_nhi import cenit_solar
    k = 111.32 * math.cos(math.radians(cfg["lat"]))
    out = []
    with open(ruta, encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            if r["Volc_Name"] != cfg["volcan"] or r["Dayflag"] != "0":
                continue
            t = dt.datetime.strptime(r["timeUTC"][:16], "%d/%m/%Y %H:%M")
            km = math.hypot((float(r["LAT"]) - cfg["lat"]) * 111.32, (float(r["LON"]) - cfg["lon"]) * k)
            if t.date().isoformat() >= cfg["desde"] and float(r["VRP"]) > 0 and km <= cfg["max_dist_km"] \
                    and cenit_solar(t, cfg["lat"], cfg["lon"]) > 90:
                out.append([t.strftime("%Y-%m-%d %H:%M"), round(float(r["VRP"]) / 1e6, 2), f"{int(float(r['Resolution']))} m"])
    return sorted(out)


# ── Cruce de avisos y tomas (puro) ──
def _t(s):
    return dt.datetime.fromisoformat(s.replace("Z", "").replace(" ", "T")[:19])


def noche(s):
    """Fecha de la noche: la de la madrugada. La tarde UTC (desde las 12) pertenece a la noche que sigue."""
    return (_t(s) + dt.timedelta(hours=12)).date().isoformat()


FUENTE = {"vrp_chile": "VRP Chile", "mirova_tabla": "MIROVA", "mirova_osf": "MIROVA"}


def causa_sin_datos(t):
    return f"llegó incompleta ({', '.join(t.get('faltan') or ['sin detalle'])})"


def por_que(t, pendientes=()):
    """Una frase sólo cuando hay algo que explicar: se usó otra escena de la misma noche, o ninguna sirvió. S238.

    POR QUÉ: el volcán suele quedar en dos escenas vecinas del mismo paso, con el mismo cráter a la misma hora. Quien lee la
    ficha tiene que saber cuál se miró; y si ninguna sirvió, que esa noche no se midió, que no es lo mismo que «sin luz»."""
    lista = lambda xs: "; ".join(f"{x['id']}, {x['causa'].removeprefix(x['id'] + ': ')}" for x in xs)
    if t is None:
        return "No medido: " + lista([{"id": p["id"], "causa": p["motivo"]} for p in pendientes]) + "."
    otras = t.get("en_lugar_de") or []
    if t["estado"] == "sin_datos":
        return "No medido: " + lista([{"id": t["id"], "causa": causa_sin_datos(t)}] + otras) + "."
    if otras:
        return f"Se usó {t['id']} porque {'la elegida no sirvió' if len(otras) == 1 else 'las anteriores no sirvieron'}: {lista(otras)}."
    return None


def armar_fichas(vrp, tomas, pendientes):
    """Una ficha por noche con aviso o con toma. El aviso es el VRP más alto de la noche; `otra`, el más alto de la
    otra fuente. La toma responde sólo si está a 12 h o menos; las vecinas van como contexto (id, días)."""
    por_noche = {}
    for k, filas in vrp.items():
        for t, mw, sensor in filas:
            a = {"t": t, "mw": mw, "fuente": FUENTE[k], "sensor": sensor}
            v = por_noche.setdefault(noche(t), {})
            if a["fuente"] not in v or mw > v[a["fuente"]]["mw"]:
                v[a["fuente"]] = a
    tomas = sorted(tomas, key=lambda t: t["fecha_utc"])
    usadas, fichas = set(), []
    for n, v in por_noche.items():
        orden = sorted(v.values(), key=lambda a: (-a["mw"], a["fuente"] != "VRP Chile"))
        aviso, ta = orden[0], _t(orden[0]["t"])
        f = {"noche": n, "aviso": aviso, "otra": orden[1] if len(orden) > 1 else None, "toma": None, "dif_min": None}
        cerca = [t for t in tomas if abs((_t(t["fecha_utc"]) - ta).total_seconds()) <= HORAS_MISMA_NOCHE * 3600]
        if cerca:
            # Una toma con respuesta antes que una sin datos; entre iguales, la más próxima.
            t = min(cerca, key=lambda t: (t["estado"] == "sin_datos", abs((_t(t["fecha_utc"]) - ta).total_seconds())))
            usadas.add(t["id"])
            f.update(toma=t["id"], dif_min=round((_t(t["fecha_utc"]) - ta).total_seconds() / 60), respuesta=t["estado"])
            if por_que(t):
                f["por_que"] = por_que(t)
        elif any(p["fecha"] == n for p in pendientes):
            f["respuesta"] = "sin_leer"      # la toma existe y falta leerla: no es «no hay toma»
            f["por_que"] = por_que(None, [p for p in pendientes if p["fecha"] == n])
        else:
            f["respuesta"] = "sin_toma"
            dias = lambda t: abs((_t(t["fecha_utc"]).date() - ta.date()).days)
            a = [t for t in tomas if _t(t["fecha_utc"]) < ta]
            d = [t for t in tomas if _t(t["fecha_utc"]) > ta]
            f["antes"] = [a[-1]["id"], dias(a[-1])] if a else None
            f["despues"] = [d[0]["id"], dias(d[0])] if d else None
        fichas.append(f)
    for t in tomas:
        # Una segunda toma de una noche con aviso no abre otra ficha: diría «sin calor publicado», y lo hay.
        if t["id"] not in usadas and noche(t["fecha_utc"]) not in por_noche:
            fichas.append({"noche": noche(t["fecha_utc"]), "aviso": None, "otra": None, "toma": t["id"], "dif_min": None,
                           "respuesta": t["estado"], **({"por_que": por_que(t)} if por_que(t) else {})})
    return sorted(fichas, key=lambda f: (f["noche"], f["aviso"] is not None))


# ── USGS ──
def buscar_noches(cliente, cfg, desde, hasta):
    """Escenas nocturnas de Landsat 8/9 cuya huella contiene el cráter."""
    from swir import lector_landsat as ll
    from swir.recorte import contiene, limites_latlon
    out = []
    for e in cliente.buscar_escenas(*limites_latlon(cfg["lat"], cfg["lon"], 7.0), desde, hasta):
        try:
            d = ll.describir_id(e.get("displayId", ""))
        except ValueError:
            continue
        if str(ll._metadato(e, "Day/Night Indicator") or "").upper() != "NIGHT":
            continue
        huella = e.get("spatialCoverage")
        if huella is None:
            raise RuntimeError(f"{e['displayId']}: M2M no entregó la huella")
        if contiene(huella, cfg["lon"], cfg["lat"]):
            out.append({"id_escena": e["displayId"], "entity_id": e["entityId"], **d,
                        "fecha": e["displayId"].split("_")[3]})
    return out


def _leer_banda(url, nombre, geo):
    """Una banda remuestreada (vecino más próximo) a la grilla fija. Los errores nunca muestran la URL: lleva firma."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.vrt import WarpedVRT

    from swir.recorte import OPCIONES_GDAL, sin_urls_en_registros
    n = len(geo.z)
    op = {**OPCIONES_GDAL, "CPL_VSIL_CURL_CHUNK_SIZE": "262144", "CPL_VSIL_CURL_USE_HEAD": "NO"}
    try:
        with sin_urls_en_registros(), rasterio.Env(**op), rasterio.open(url) as src, \
                WarpedVRT(src, crs=f"EPSG:{geo.epsg}", transform=from_origin(geo.x0, geo.y0, 30, 30), width=n, height=n,
                          resampling=Resampling.nearest, src_nodata=0, nodata=0) as v:
            return v.read(1)
    except Exception as e:
        raise RuntimeError(f"no se pudo leer {nombre} ({type(e).__name__})") from None


def leer_escena(item, cliente, geo):
    """(radiancia de B7, temperatura de brillo de B10 en grados C, fecha UTC) de una escena nocturna."""
    from swir import lector_landsat as ll
    urls = cliente.urls(item["entity_id"], item["id_escena"], ARCHIVOS)
    faltan = sorted(set(ARCHIVOS) - set(urls))
    if faltan:
        raise RuntimeError(f"{item['id_escena']}: USGS no entregó {faltan}")
    texto = ll._bajar_mtl(urls["mtl"], item["id_escena"])
    if item["id_escena"] not in texto:
        raise RuntimeError(f"{item['id_escena']}: el MTL bajado es de otra escena")
    mtl = ll.parsear_mtl(texto)
    v = lambda k: ll.valor_mtl(mtl, k)
    if float(v("SUN_ELEVATION")) >= 0:
        raise ValueError(f"{item['id_escena']}: no es una escena nocturna")
    rad = {}
    for b in (7, 10):
        dn = _leer_banda(urls[f"b{b}"], f"B{b}", geo)
        rad[b] = ll.dn_a_radiancia_landsat(dn, v(f"RADIANCE_MULT_BAND_{b}"), v(f"RADIANCE_ADD_BAND_{b}"))
    # Una banda entera vacía con la otra llena es una lectura rota, no una noche sin datos (S231): se reintenta.
    if np.isfinite(rad[7]).any() != np.isfinite(rad[10]).any():
        raise RuntimeError(f"{item['id_escena']}: una banda vacía y la otra con datos (lectura rota)")
    tb = ll.temperatura_brillo(rad[10], v("K1_CONSTANT_BAND_10"), v("K2_CONSTANT_BAND_10")) - 273.15
    return rad[7], tb, ll.fecha_utc_mtl(mtl)


# ── Corrida ──
def armar_toma(id_, plataforma, categoria, fecha_utc, m):
    fila = {"id": id_, "fecha_utc": fecha_utc, "plataforma": plataforma, "categoria": categoria, "estado": estado(m)}
    fila.update({k: m[k] for k in ("grad", "corona", "v", "control", "foco", "n_controles", "faltan") if k in m})
    return fila


def _paso(t):
    return t["fecha_utc"][:10], t["plataforma"]


def leer_serie(carpeta):
    ruta = carpeta / "serie.json"
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {"tomas": [], "pendientes": [], "vrp": {}}


def cerrar(cfg, serie, carpeta, raiz, osf=None):
    """Rehace el VRP y el cruce, borra recortes de tomas que ya no están y escribe la serie."""
    vrp = serie.setdefault("vrp", {})
    vrp["vrp_chile"] = vrp_chile(cfg["volcan"], raiz)
    vrp["mirova_tabla"] = vrp_mirova(raiz, cfg)
    if osf:
        vrp["mirova_osf"] = vrp_osf(osf, cfg)
    serie.update(esquema=ESQUEMA, volcan=cfg["volcan"], lat=cfg["lat"], lon=cfg["lon"], desde=cfg["desde"],
                 max_dias_sin_toma=cfg["max_dias_sin_toma"], max_horas_sin_revisar=cfg["max_horas_sin_revisar"],
                 fichas=armar_fichas(vrp, serie["tomas"], serie["pendientes"]))
    # allow_nan=False: un NaN no es JSON y dejaría la página entera sin datos. Falla aquí, antes de tocar ningún archivo.
    texto = json.dumps(serie, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    ids = {t["id"] for t in serie["tomas"]}
    for p in (carpeta / "recortes").glob("*.png") if (carpeta / "recortes").exists() else []:
        if p.stem.removesuffix("_10km") not in ids:
            p.unlink()
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "serie.json").write_text(texto, encoding="utf-8")


def correr(cfg, desde, hasta, raiz=RAIZ, cliente=None, ahora=None, osf=None, intentos=3):
    """Lee las tomas nuevas y rehace la ficha. Devuelve 1 si no se pudo revisar el catálogo o fallaron todas."""
    from swir.laboratorio_nhi import elegir_escenas
    raiz = Path(raiz); carpeta = raiz / SALIDA
    momento = ahora or dt.datetime.now(dt.timezone.utc)
    ahora = momento.strftime("%Y-%m-%dT%H:%M:%SZ")
    hace = lambda dias: (momento - dt.timedelta(days=dias)).date().isoformat()
    serie = leer_serie(carpeta)
    ruta_estado = carpeta / "estado.json"
    previo = json.loads(ruta_estado.read_text(encoding="utf-8")) if ruta_estado.exists() else {}
    est = {"corrida_utc": ahora, "revisado_utc": previo.get("revisado_utc"), "error": None}
    tomas = {_paso(t): t for t in serie["tomas"]}
    pend = {p["id"]: p for p in serie["pendientes"]}
    desde = min([desde] + [p["fecha"] for p in pend.values() if p["fecha"] >= hace(DIAS_REINTENTO)])
    rc, escenas, otras, listadas = 0, [], {}, None
    clave = lambda e: (f"{e['fecha'][:4]}-{e['fecha'][4:6]}-{e['fecha'][6:]}", e["plataforma"].lower())
    # POR QUÉ una toma «sin datos» no cuenta como leída: el hueco puede ser de la lectura y no de la escena. Se vuelve a
    # pedir en cada corrida mientras siga entre las fechas que se buscan (30 días en la diaria).
    con_respuesta = {k: t for k, t in tomas.items() if t["estado"] != "sin_datos"}
    try:
        if cliente is None:
            raise RuntimeError("sin sesión de USGS M2M")
        ids = {t["id"] for t in con_respuesta.values()}
        cand = [e for e in buscar_noches(cliente, cfg, desde, hasta) if e["id_escena"] not in ids]
        listadas = {e["id_escena"] for e in cand}
        # POR QUÉ: USGS publica primero una versión preliminar (RT) y después la definitiva, con otro nombre. Un paso
        # con la definitiva ya leída no se vuelve a leer; una preliminar se cambia por la definitiva.
        escenas, _ = elegir_escenas(cand, list(con_respuesta.values()))
        # Preliminar ya leída que sigue listada junto a otra preliminar del mismo paso: se queda la leída.
        escenas = [e for e in escenas if not (e["categoria"] == "RT" and clave(e) in con_respuesta)]
        # Las otras escenas de cada paso (la fila vecina o la preliminar): se leen sólo si la elegida viene sin datos o no
        # se puede leer.
        for e in sorted(cand, key=lambda e: (e["categoria"] == "RT", e["id_escena"])):
            if e not in escenas:
                otras.setdefault(clave(e), []).append(e)
        est["revisado_utc"] = ahora
    except Exception as e:
        est["error"], rc = str(e)[:160], 1
        print(f"::warning::USGS: {est['error']}", flush=True)
    print(f"{len(escenas)} tomas nocturnas nuevas entre {desde} y {hasta}", flush=True)
    geo = cargar_geometria() if escenas else None
    fallas, parar, elegidas = 0, False, {e["id_escena"] for e in escenas}
    no_sirvieron, fallidas = {}, set()            # S238: por paso, qué escena no sirvió en esta corrida y por qué

    def probar_otra(paso):
        """Agrega la siguiente escena del mismo paso. POR QUÉ no una preliminar si ya hay respuesta: no la mejora."""
        while otras.get(paso):
            o = otras[paso].pop(0)
            if paso not in con_respuesta or o["categoria"] != "RT":
                escenas.append(o)
                return
    for n, e in enumerate(escenas, 1):            # la lista crece si hay que probar otra escena del mismo paso
        id_, paso = e["id_escena"], clave(e)
        fecha = paso[0]
        motivo = "corrida detenida por el límite de USGS" if parar else None
        # La otra escena del paso va con un solo intento: con USGS caído, tres por escena pasarían el tope del flujo.
        veces = 0 if parar else intentos if id_ in elegidas else 1
        for k in range(veces):
            try:
                b7, tb, f_utc = leer_escena(e, cliente, geo)
                t = armar_toma(id_, e["plataforma"].lower(), e["categoria"], f_utc, medir(b7, tb, geo))
                motivo = None
                if t["estado"] != "sin_datos":
                    guardar_recortes(b7, geo, carpeta, id_)
                    tomas[paso] = con_respuesta[paso] = t
                else:
                    # Nunca borra una respuesta ya leída de ese paso.
                    if paso not in con_respuesta and (paso not in tomas or id_ in elegidas):
                        tomas[paso] = t
                    no_sirvieron.setdefault(paso, []).append({"id": id_, "causa": causa_sin_datos(t)})
                    probar_otra(paso)
                    print(f"::warning::{id_}: sin datos ({', '.join(t['faltan'])}; {t['n_controles']} de {len(geo.discos)} controles)", flush=True)
                print(f"[{n}/{len(escenas)}] {id_}: {t['estado']}", flush=True)
                break
            except Exception as x:
                motivo = str(x)[:160] or type(x).__name__
                # La cuenta de USGS es compartida: ante su límite se para, no se insiste (S231).
                if "RATE_LIMIT" in motivo.upper():
                    parar = True
                    break
                if k < veces - 1:
                    time.sleep(15 * (k + 1))
        if motivo:
            fallas += 1
            fallidas.add(id_)
            no_sirvieron.setdefault(paso, []).append({"id": id_, "causa": motivo})
            if not parar:                         # ante el límite de USGS no se pide nada más
                probar_otra(paso)
            pend[id_] = {"id": id_, "fecha": fecha, "plataforma": e["plataforma"].lower(), "motivo": motivo}
            print(f"::warning::{id_}: {motivo}", flush=True)
    if escenas and fallas == len(escenas) or parar:
        est["error"], rc = f"{fallas} de {len(escenas)} tomas sin leer", 1
    leidas = {e["id_escena"] for e in escenas} - fallidas
    for paso, malas in no_sirvieron.items():
        t = tomas.get(paso)
        if t and (t["id"] in leidas or t["estado"] == "sin_datos"):
            if otras_malas := [m for m in malas if m["id"] != t["id"]]:
                t["en_lugar_de"] = otras_malas
    serie["tomas"] = sorted(tomas.values(), key=lambda t: t["fecha_utc"])
    # Un paso leído ya no está pendiente. POR QUÉ la excepción: si una escena falló y la otra llegó incompleta, la noche
    # sigue sin medir y la falla es nuestra; queda pendiente hasta leerla, tener respuesta o que USGS deje de listarla.
    # Mientras esté pendiente se vuelve a pedir hasta 90 días y envejece a rojo.
    def sigue(p):
        paso = (p["fecha"], p["plataforma"])
        return paso not in tomas or (paso not in con_respuesta and p["id"] not in leidas
                                     and (listadas is None or p["id"] in listadas))
    serie["pendientes"] = sorted(filter(sigue, pend.values()), key=lambda p: p["id"])
    viejas = [p for p in serie["pendientes"] if hace(DIAS_REINTENTO) <= p["fecha"] < hace(DIAS_PENDIENTE_ROJA)]
    if viejas and not rc:
        est["error"], rc = f"{len(viejas)} tomas llevan más de {DIAS_PENDIENTE_ROJA} días sin poder leerse", 1
        print(f"::error::{est['error']}", flush=True)
    cerrar(cfg, serie, carpeta, raiz, osf)
    ruta_estado.write_text(json.dumps(est, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    return rc


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--dias", type=int, default=30)
    p.add_argument("--desde"); p.add_argument("--hasta"); p.add_argument("--osf")
    p.add_argument("--solo-cruce", action="store_true")
    a = p.parse_args(argv)
    cfg = cargar_config()
    if a.solo_cruce:
        cerrar(cfg, leer_serie(RAIZ / SALIDA), RAIZ / SALIDA, RAIZ, a.osf)
        return 0
    hoy = dt.datetime.now(dt.timezone.utc).date()
    from swir.lector_landsat import ClienteM2M
    cliente = None
    try:
        cliente = ClienteM2M(); cliente.entrar()
    except (Exception, SystemExit) as e:          # credencial ausente o USGS en mantención: termina en rojo
        print(f"::warning::USGS M2M no responde ({str(e)[:80]})", flush=True)
        cliente = None
    try:
        return correr(cfg, a.desde or (hoy - dt.timedelta(days=a.dias)).isoformat(), a.hasta or hoy.isoformat(),
                      RAIZ, cliente, osf=a.osf)
    finally:
        if cliente is not None:
            cliente.salir()


if __name__ == "__main__":
    sys.exit(main())
