# -*- coding: utf-8 -*-
"""Polígonos de vegetación arbórea por volcán, dentro de la grilla de MIROVA (51 x 51 km), para el laboratorio.

Fuente: ESA WorldCover 10 m 2021 v200 (Zanaga et al. 2022, doi 10.5281/zenodo.7254221, licencia CC BY 4.0), clase 10
«Tree cover». Se lee por ventanas del COG público en AWS (s3://esa-worldcover, /vsicurl/), sin bajar teselas enteras.

POR QUÉ en la grilla de 375 m: la unidad que se rotula es el píxel alertado (375 m, 750 m o 1 km). Un parche de bosque
más chico que una celda de 375 m no se puede atribuir a una alerta. Se calcula la fracción de árboles de cada celda de
la grilla VIIRS 375 de MIROVA (la misma regla de pipeline/grillas_mirova.yaml) y la celda es «vegetación» si la
fracción es >= UMBRAL (mayoría). Se unen las celdas contiguas y se descartan los polígonos de menos de AREA_MIN_KM2
(un píxel MODIS), porque un parche menor que el píxel más grueso no distingue incendio de roca en ese sensor; los
huecos menores que eso se rellenan por la misma razón.

Uso (desde la raíz del repo): python -I experiments/_s194_areas/vegetacion.py pipeline/grillas_mirova.yaml
Escribe frontend/experimental/vegetacion/<Volcan>.geojson (lo leen la partición y la pestaña Laboratorio) y
experiments/_s194_areas/vegetacion_salida.txt. Necesita red (lee el COG público) y rasterio, que no está en
requirements.txt: se corre a mano, no en el CI.
"""
import io
import json
import math
import os
import sys

import numpy as np
import rasterio
import yaml
from affine import Affine
from pyproj import Transformer
from rasterio.features import shapes
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds
from shapely.geometry import Polygon, mapping, shape
from shapely.ops import transform as sh_transform, unary_union

UMBRAL = 0.5
AREA_MIN_KM2 = 1.0
PASO = 375.0
LEE_PASO_GRADOS = 1.0 / 3600  # lectura a ~30 m (overview del COG), suficiente para una fracción en 375 m
URL = "/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{}_Map.tif"
TIER_A = ["Lascar", "Isluga", "Lastarria", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue", "Llaima",
          "Villarrica", "PuyehueCordonCaulle", "Chaiten"]

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "frontend", "experimental", "vegetacion")
os.makedirs(OUT, exist_ok=True)
SAL = io.open(os.path.join(AQUI, "vegetacion_salida.txt"), "w", encoding="utf-8")


def log(*a):
    print(*a)
    print(*a, file=SAL)


def teselas(lon0, lat0, lon1, lat1):
    """Teselas de 3 x 3 grados de WorldCover; el nombre es la esquina SO (p. ej. S24W069)."""
    out = []
    for la in range(int(math.floor(lat0 / 3) * 3), int(math.floor(lat1 / 3) * 3) + 1, 3):
        for lo in range(int(math.floor(lon0 / 3) * 3), int(math.floor(lon1 / 3) * 3) + 1, 3):
            out.append(f"{'S' if la < 0 else 'N'}{abs(la):02d}{'W' if lo < 0 else 'E'}{abs(lo):03d}")
    return out


def main(ruta_grillas):
    g = yaml.safe_load(open(ruta_grillas, encoding="utf-8"))["volcanes"]
    env = rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                       GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2")
    with env:
        for v in TIER_A:
            c = g[v]
            epsg, x0, y0 = c["epsg"], c["x0"], c["y0"]
            n = int(math.floor(50000 / PASO)) + 1
            ulx = x0 - 25000 - PASO / 2
            uly = y0 - 25000 + (n - 1) * PASO + PASO / 2
            dst_t = Affine(PASO, 0, ulx, 0, -PASO, uly)
            a_geo = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
            xs = [ulx, ulx + n * PASO]
            ys = [uly - n * PASO, uly]
            lons, lats = a_geo.transform([xs[0], xs[1], xs[0], xs[1]], [ys[0], ys[0], ys[1], ys[1]])
            b = (min(lons) - 0.01, min(lats) - 0.01, max(lons) + 0.01, max(lats) + 0.01)
            frac = np.full((n, n), np.nan, np.float32)
            arb_shr = {}
            for t in teselas(*b):
                with rasterio.open(URL.format(t)) as src:
                    sb = src.bounds
                    ib = (max(b[0], sb.left), max(b[1], sb.bottom), min(b[2], sb.right), min(b[3], sb.top))
                    if ib[0] >= ib[2] or ib[1] >= ib[3]:
                        continue
                    w = from_bounds(*ib, transform=src.transform)
                    oh = max(1, int(round((ib[3] - ib[1]) / LEE_PASO_GRADOS)))
                    ow = max(1, int(round((ib[2] - ib[0]) / LEE_PASO_GRADOS)))
                    cls = src.read(1, window=w, out_shape=(oh, ow), resampling=Resampling.nearest)
                    st = Affine((ib[2] - ib[0]) / ow, 0, ib[0], 0, -(ib[3] - ib[1]) / oh, ib[3])
                    for k, cl in ((10, "arboles"), (20, "matorral")):
                        arb_shr[(t, cl)] = int((cls == k).sum())
                    m = np.where(cls == 0, -1.0, (cls == 10).astype(np.float32)).astype(np.float32)
                    d = np.full((n, n), np.nan, np.float32)
                    reproject(m, d, src_transform=st, src_crs="EPSG:4326", src_nodata=-1.0, dst_transform=dst_t,
                              dst_crs=f"EPSG:{epsg}", dst_nodata=np.nan, resampling=Resampling.average)
                    frac = np.where(np.isnan(frac), d, frac)
                    log(f"{v}: tesela {t}, lectura {ow} x {oh} (~30 m)")
            veg = (np.nan_to_num(frac, nan=0.0) >= UMBRAL).astype(np.uint8)
            polis = [shape(s) for s, val in shapes(veg, mask=veg.astype(bool), transform=dst_t) if val == 1]
            u = unary_union(polis)
            geoms = list(u.geoms) if u.geom_type == "MultiPolygon" else ([u] if not u.is_empty else [])
            keep = []
            for p in geoms:
                if p.area / 1e6 < AREA_MIN_KM2:
                    continue
                huecos = [h for h in p.interiors if Polygon(h).area / 1e6 >= AREA_MIN_KM2]
                keep.append(Polygon(p.exterior, huecos).simplify(1.0))
            to_geo = lambda x, y, z=None: a_geo.transform(x, y)  # noqa: E731
            feats = []
            for i, p in enumerate(sorted(keep, key=lambda q: -q.area)):
                pg = sh_transform(to_geo, p)
                gj = mapping(pg)
                gj = json.loads(json.dumps(gj), parse_float=lambda s: round(float(s), 5))
                feats.append({"type": "Feature", "properties": {"id": i, "area_km2": round(p.area / 1e6, 2)},
                              "geometry": gj})
            fc = {"type": "FeatureCollection",
                  "properties": {"volcan": v, "fuente": "ESA WorldCover 10 m 2021 v200, clase 10 (Tree cover); "
                                 "Zanaga et al. 2022, doi 10.5281/zenodo.7254221, CC BY 4.0",
                                 "regla": f"celdas de {PASO:.0f} m de la grilla VIIRS 375 de MIROVA con fracción de "
                                          f"árboles >= {UMBRAL}; polígonos y huecos < {AREA_MIN_KM2} km2 descartados",
                                 "epsg_grilla": epsg},
                  "features": feats}
            with open(os.path.join(OUT, f"{v}.geojson"), "w", encoding="utf-8") as f:
                json.dump(fc, f, ensure_ascii=False, separators=(",", ":"))
            area_tot = sum(p.area for p in keep) / 1e6
            celdas = int(veg.sum())
            log(f"{v}: celdas con árboles >= {UMBRAL}: {celdas} de {n * n} ({100 * celdas / n / n:.1f} %); "
                f"polígonos >= {AREA_MIN_KM2} km2: {len(keep)}, área {area_tot:.1f} km2 "
                f"({100 * area_tot / (n * PASO / 1000) ** 2:.1f} % de la grilla); fracción media de árboles en la "
                f"grilla {np.nanmean(frac) * 100:.1f} %; píxeles leídos árboles/matorral {arb_shr}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1])
