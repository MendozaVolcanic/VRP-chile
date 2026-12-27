"""Áreas, rutas y grilla de los tres volcanes. El centro y el radio salen de config/laboratorio_nhi.yaml."""
import os, sys, tempfile
from pathlib import Path
import numpy as np, yaml
from pyproj import Transformer
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from swir.termico_landsat import Geometria
# Lo bajado y lo intermedio van fuera del repo: S244_TMP, o una carpeta temporal del sistema.
TMP = Path(os.environ.get("S244_TMP") or Path(tempfile.gettempdir()) / "termico_landsat"); TMP.mkdir(parents=True, exist_ok=True)
IDS = ("lascar_crater", "chillan_crater", "villarrica_crater")
AREAS = {a["id"]: a for a in yaml.safe_load((RAIZ / "config/laboratorio_nhi.yaml").read_text(encoding="utf-8"))["areas"] if a["id"] in IDS}
EPSG = {"lascar_crater": 32619, "chillan_crater": 32619, "villarrica_crater": 32618}
LADO = 467                      # 14 km en píxeles de 30 m
DESDE, HASTA = "2022-09-01", "2026-12-27"
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="40", GDAL_HTTP_MAX_RETRY="3")
def grilla(i):
    cx, cy = Transformer.from_crs(4326, EPSG[i], always_xy=True).transform(AREAS[i]["lon"], AREAS[i]["lat"])
    return round((cx - 7000) / 30) * 30, round((cy + 7000) / 30) * 30, cx, cy
def geometria(i):
    x0, y0, cx, cy = grilla(i)
    return Geometria(np.load(TMP / f"dem_{i}.npz")["z"], x0, y0, cx, cy, AREAS[i]["radio_m"], EPSG[i])
def leer(url, i, modo="nearest", nodata=None):
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.vrt import WarpedVRT
    x0, y0, _, _ = grilla(i)
    with rasterio.open(url) as s, WarpedVRT(s, crs=f"EPSG:{EPSG[i]}", transform=from_origin(x0, y0, 30, 30), width=LADO, height=LADO,
                                            resampling=Resampling[modo], **({} if nodata is None else dict(src_nodata=nodata, nodata=nodata))) as v:
        return v.read(1)
