# ════════════════════════════════════════════════════════════════════
# FICHA SDA · swir/laboratorio_nhi.py · SDA: VRP Chile (clon MIROVA), laboratorio · ID: VRP-CL
# Objetivo      : Mantener al día, por área de config/laboratorio_nhi.yaml, la serie de píxeles calientes de
#                 Sentinel-2 por intensidad NHI (swir/nhi.py), su radiancia SWIR y un recorte PNG por toma, junto
#                 al VRP nocturno de VRP Chile y de MIROVA del mismo volcán. Alimenta el visor de laboratorio
#                 frontend/experimental/nhi.html. No decide alertas ni cambia ningún valor publicado.
# Lógica        : busca en Earth Search (colección sentinel-2-l1c, sin credencial) las tomas que cubren el área,
#                 lee por rangos HTTP sólo el recorte de B5, B8A, B11 y B12, pasa a radiancia TOA con el metadato
#                 del producto y de la tesela, clasifica con swir/nhi.py, deduplica las tomas que salen en dos
#                 teselas y escribe data/laboratorio_nhi/<id>/serie.json y los PNG del recorte.
# Modelo/método : el de swir/nhi.py (NHI Tool v1.5; Genzano et al. 2020, Remote Sensing 12:3232).
# Datos entrada : Sentinel-2 L1C de ESA en el bucket público sentinel-s2-l1c; VRP de data/mirova_equivalent/ (VRP
#                 Chile), latest_consolidado.csv (tabla de MIROVA del scraper) y, sólo en la carga histórica, el
#                 archivo OSF v2.5 de MIROVA (doi 10.17605/OSF.IO/ZM62W, CC BY 4.0). SIN datos personales.
# Responsable   : laboratorio VRP Chile (S230). Ficha del sistema: docs/FICHA_SDA_VRP_CHILE.md.
# ════════════════════════════════════════════════════════════════════
"""Serie de laboratorio NHI por área.

Uso:
  python -m swir.laboratorio_nhi --dias 15                         (diario, en Actions)
  python -m swir.laboratorio_nhi --area villarrica_crater --desde 2022-09-01 --hasta 2024-10-31   (historia, local)
  python -m swir.laboratorio_nhi --solo-vrp --osf <VRP_GLOBAL_ARCHIVE_2025.csv>                   (VRP de MIROVA OSF)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import struct
import sys
import time
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import yaml

from swir import nhi

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config" / "laboratorio_nhi.yaml"
SALIDA = RAIZ / "data" / "laboratorio_nhi"
ESQUEMA = "lab-nhi-v1"
STAC = "https://earth-search.aws.element84.com/v1"
BUCKET_HTTP = "https://sentinel-s2-l1c.s3.eu-central-1.amazonaws.com/"
# banda NHI -> (asset de Earth Search, índice de banda en el metadato del producto L1C)
BANDAS = {"b703": ("rededge1", 4), "b800": ("nir08", 8), "b1600": ("swir16", 11), "b2200": ("swir22", 12)}
COLOR = {"media": (230, 194, 0), "alta": (232, 55, 27), "extrema": (155, 31, 168)}


def cargar_areas(ruta=CONFIG):
    with open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f)["areas"]


# ── PNG sin dependencias (zlib del estándar): el visor los agranda con image-rendering: pixelated ──
def png_rgb(rgb: np.ndarray) -> bytes:
    rgb = np.ascontiguousarray(rgb, dtype=np.uint8)
    h, w, _ = rgb.shape
    crudo = b"".join(b"\x00" + rgb[i].tobytes() for i in range(h))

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


def leer_toma(item, area, cache_prod):
    """Recorte de las 4 bandas en radiancia TOA, con su grilla y metadatos. Lanza si falta algo."""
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
    s = area["recorte_m"]
    rad = {}
    for n, (_, ib) in BANDAS.items():
        with rasterio.open(hrefs[n]) as src:
            xs, ys = warp_transform("EPSG:4326", src.crs, [area["lon"]], [area["lat"]])
            win = from_bounds(xs[0] - s, ys[0] - s, xs[0] + s, ys[0] + s, src.transform).round_offsets().round_lengths()
            dn = src.read(1, window=win, boundless=True, fill_value=0)
            rad[n] = nhi.radiancia_toa_s2(dn, pm["offset"].get(ib, 0.0), pm["cuantificacion"], pm["irradiancia"][ib], pm["U"], zen)
            if n == "b2200":
                t = src.window_transform(win)
                transform = (t.c, t.a, t.b, t.f, t.d, t.e)       # orden GDAL
                crs = src.crs.to_string()
    return rad, transform, crs, {"producto": info["name"], "cenit_solar_deg": zen, "href_l2a_corregido": corregido,
                                 "centro_px": centro_en_pixeles(transform, xs[0], ys[0]), "pixel_m": abs(transform[1])}


def centro_en_pixeles(transform, x, y):
    """Centro del área en coordenadas de píxel del recorte (columna, fila; fraccionario, origen en la esquina
    noroeste). El visor dibuja ahí el círculo. transform en orden GDAL (x0, dx, 0, y0, 0, dy), dy negativo."""
    x0, dx, _, y0, _, dy = transform
    return [round((x - x0) / dx, 3), round((y - y0) / dy, 3)]


def armar_fila(item_id, props, meta, r, forma):
    """Fila de una toma en serie.json: lo que el visor lee (prueba test_campos_que_lee_el_visor...)."""
    return {
        "id": item_id, "fecha_utc": props["datetime"][:19] + "Z", "plataforma": props.get("platform"),
        "tesela": item_id.split("_")[1], "nubes_escena_pct": props.get("eo:cloud_cover"),
        **meta, **r,
        "suma_b1600": round(r["suma_b1600"], 3), "suma_b2200": round(r["suma_b2200"], 3),
        "recorte_px": list(forma),
    }


def procesar_toma_con_reintentos(item, area, cache_prod, carpeta, intentos=3, espera_s=5):
    """POR QUÉ: una falla de red pasajera (DNS, lectura cortada) no es una toma mala; se reintenta antes de anotarla."""
    for k in range(intentos):
        try:
            return procesar_toma(item, area, cache_prod, carpeta)
        except Exception:
            if k == intentos - 1:
                raise
            time.sleep(espera_s * (k + 1))


def procesar_toma(item, area, cache_prod, carpeta):
    rad, transform, crs, meta = leer_toma(item, area, cache_prod)
    return procesar_radiancias(item.id, item.properties, rad, transform, crs, meta, area, carpeta)


def procesar_radiancias(item_id, props, rad, transform, crs, meta, area, carpeta):
    """Clases, resumen del área y PNG de una toma ya leída (radiancia TOA de b703, b800, b1600 y b2200)."""
    valido = np.all([np.isfinite(rad[n]) for n in BANDAS], axis=0)
    media, alta, extrema = nhi.clases_nhi_s2(rad["b703"], rad["b800"], rad["b1600"], rad["b2200"])
    forma = rad["b2200"].shape
    if area["forma"] == "circulo":
        mascara = nhi.mascara_circulo(forma, transform, crs, area["lat"], area["lon"], area["radio_m"])
    else:
        mascara = nhi.mascara_caja(forma, transform, crs, area["lat"], area["lon"], area["semilado_m"])
    r = nhi.resumen_area(media, alta, extrema, rad["b1600"], rad["b2200"], valido, mascara)
    # POR QUÉ: un cero con el área tapada no es un cero térmico. El NHI Tool descarta como nube o nieve iluminada los
    # píxeles con b703 >= 70 (705 nm brillante); la fracción del área en esa condición dice si la toma vio el cráter.
    r["frac_area_705_brillante"] = nhi.fraccion_705_brillante(rad["b703"], mascara, valido)
    fondo = imagen_falso_color(rad["b800"], rad["b1600"], rad["b2200"])
    dentro = lambda m: m & mascara & valido
    (carpeta / "recortes").mkdir(parents=True, exist_ok=True)
    (carpeta / "recortes" / f"{item_id}.png").write_bytes(png_rgb(pintar_clases(fondo, dentro(media), dentro(alta), dentro(extrema))))
    (carpeta / "recortes" / f"{item_id}_img.png").write_bytes(png_rgb(fondo))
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
            out.append([r["datetime_utc"], round(float(mw), 4), r.get("sensor")])
    return sorted(out)


def vrp_mirova_tabla(volcan, lat, lon, raiz=RAIZ):
    import csv
    ruta = raiz / "latest_consolidado.csv"
    if not ruta.exists():
        return None
    out = []
    with open(ruta, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("Volcan") != volcan:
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
    nombre = {"PuyehueCordonCaulle": "Puyehue-Cordón Caulle"}.get(volcan, volcan)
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
    """Una fila por toma (fecha y plataforma); si una toma sale en dos teselas, gana la preferida del área."""
    por_id = {t["id"]: t for t in previas}
    por_id.update({t["id"]: t for t in nuevas})
    elegidas = {}
    for t in sorted(por_id.values(), key=lambda t: (t["tesela"] != tesela, t["id"])):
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
        if f.stem.removesuffix("_img") not in ids:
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


def correr_area(area, desde, hasta, raiz=RAIZ, osf=None, solo_vrp=False, hilos=8):
    carpeta = raiz / "data" / "laboratorio_nhi" / area["id"]
    serie = leer_serie(carpeta)
    errores, intentadas = [], 0
    if not solo_vrp:
        # POR QUÉ ids_vistos: una toma descartada (duplicado _1 de la misma tesela y día, o área incompleta) no está en
        # tomas; sin esta lista se volvería a bajar cada día de la ventana. Las tomas con error NO entran: se reintentan.
        ya = {t["id"] for t in serie["tomas"]} | set(serie.get("ids_vistos", []))
        items = [i for i in buscar(area, desde, hasta) if i.id not in ya]
        intentadas = len(items)
        print(f"{area['id']}: {len(items)} tomas nuevas entre {desde} y {hasta}", flush=True)
        nuevas, cache = [], {}
        with ThreadPoolExecutor(max_workers=hilos) as ex:
            fut = {ex.submit(procesar_toma_con_reintentos, i, area, cache, carpeta): i.id for i in items}
            for f in as_completed(fut):
                try:
                    t = f.result()
                    if t["area_completa"]:
                        nuevas.append(t)
                except Exception as e:                                    # una toma rota no frena la serie
                    errores.append([fut[f], repr(e)[:200]])
        vistos = set(serie.get("ids_vistos", [])) | {i.id for i in items if i.id not in {e[0] for e in errores}}
        serie["tomas"] = unir_tomas(serie["tomas"], nuevas, area["tesela"])
        serie["ids_vistos"] = sorted(vistos)
        borrar_recortes_huerfanos(carpeta, {t["id"] for t in serie["tomas"]})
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
        "esquema": ESQUEMA, "area": {k: area[k] for k in area if k != "fuente_centro"},
        "generado_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fuentes": {
            "sentinel2": "Sentinel-2 L1C (ESA Copernicus), Earth Search de Element84, sin credencial",
            "metodo": "NHI Tool v1.5, Genzano et al. 2020, Remote Sensing 12:3232",
            "vrp_chile": "data/mirova_equivalent (vía código MIROVA), noche, VRP > 0",
            "mirova_tabla": "latest_consolidado.csv (scraper de mirovaweb.it), noche, VRP > 0",
            "mirova_osf": "MIROVA Global VRP Database v2.5, doi 10.17605/OSF.IO/ZM62W, CC BY 4.0; noche, VRP > 0",
        },
        "vrp": vrp, "errores_ultima_corrida": errores,
    })
    # POR QUÉ: sin tomas ni VRP nuevos, la serie no cambia y no hay commit (la hora sola no es un cambio).
    nuevo = json.dumps({k: v for k, v in serie.items() if k != "generado_utc"}, sort_keys=True, ensure_ascii=False)
    if nuevo == previo:
        serie["generado_utc"] = leer_serie(carpeta).get("generado_utc", serie["generado_utc"])
    escribir_serie(carpeta, serie)
    print(f"{area['id']}: {len(serie['tomas'])} tomas en la serie, {len(errores)} con error", flush=True)
    return serie, errores, intentadas


def indice(raiz=RAIZ, areas=None):
    areas = areas or cargar_areas()
    filas = []
    for a in areas:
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
    a = p.parse_args(argv)
    hoy = dt.datetime.now(dt.timezone.utc).date()
    hasta = a.hasta or hoy.isoformat()
    desde = a.desde or (hoy - dt.timedelta(days=a.dias)).isoformat()
    areas = [x for x in cargar_areas() if not a.area or x["id"] == a.area]
    if not areas:
        print(f"área desconocida: {a.area}"); return 2
    # POR QUÉ: una toma rota (un 404 del bucket, un recorte truncado) no debe frenar la serie ni teñir de rojo la
    # corrida; queda en errores_ultima_corrida de su serie. Falla en voz alta sólo si se intentaron 3 o más tomas y
    # fallaron todas (el lector o la red están caídos).
    caido = False
    for area in areas:
        _, err, intentadas = correr_area(area, max(desde, str(area["desde"])), hasta, osf=a.osf, solo_vrp=a.solo_vrp)
        if err:
            print(f"::warning::{area['id']}: {len(err)} de {intentadas} tomas con error (ver errores_ultima_corrida)", flush=True)
        caido |= intentadas >= 3 and len(err) == intentadas
    indice()
    return 1 if caido else 0


if __name__ == "__main__":
    sys.exit(main())
