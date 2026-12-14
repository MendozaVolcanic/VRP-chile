# -*- coding: utf-8 -*-
"""S224, laboratorio (perfil experimental, fuera de producción): baja las bandas TIR 10, 13 y 14 de escenas ASTER L1T
nocturnas (LP DAAC, COG de 90 m) sobre Cordón Caulle y Nevados de Chillán, y guarda un recorte de +-15 km alrededor de
cada volcán. POR QUÉ: delimitar el suelo tibio de cada área del laboratorio con un sensor de 90 m, para redibujar sus
radios. Token: EARTHDATA_TOKEN_LAB (cuenta del laboratorio), nunca el del NRT. Ante 401 o 403 se detiene sin
reintentar. Uso: python -I bajar_aster.py lista_aster.txt salida/"""
import base64, json, math, os, sys, time
import requests
import rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer

PTS = {"PCC": (-40.525499, -72.146137), "Chillan": (-36.863, -71.377)}
MEDIO_KM = 15.0
lista, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
tok = open(os.path.expanduser("~/.earthdata_token")).read().strip()
try:
    pay = json.loads(base64.urlsafe_b64decode(tok.split(".")[1] + "==="))
    print("exp del token (UTC):", time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(pay["exp"])), flush=True)
except Exception as e:
    print("no se pudo leer exp:", type(e).__name__, flush=True)
s = requests.Session()
s.headers["Authorization"] = f"Bearer {tok}"
n_ok = n_err = 0
for linea in open(lista):
    if not linea.strip():
        continue
    k, url = linea.split()
    nom = os.path.basename(url)
    dst = os.path.join(out, f"{k}__{nom}")
    if os.path.exists(dst):
        continue
    r = s.get(url, timeout=120, allow_redirects=True)
    if r.status_code in (401, 403):
        print(f"ALTO: HTTP {r.status_code} en {nom}; no se reintenta", flush=True)
        sys.exit(2)
    if r.status_code != 200:
        print(f"error HTTP {r.status_code} {nom}", flush=True)
        n_err += 1
        continue
    tmp = dst + ".full.tif"
    open(tmp, "wb").write(r.content)
    with rasterio.open(tmp) as src:
        la, lo = PTS[k]
        tr = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
        x, y = tr.transform(lo, la)
        m = MEDIO_KM * 1000
        w = from_bounds(x - m, y - m, x + m, y + m, src.transform).round_offsets().round_lengths()
        a = src.read(1, window=w, boundless=True, fill_value=0)
        prof = src.profile.copy()
        prof.update(width=a.shape[1], height=a.shape[0], transform=src.window_transform(w), compress="deflate",
                    tiled=False, driver="GTiff")
        prof.pop("blockxsize", None); prof.pop("blockysize", None)
        with rasterio.open(dst, "w", **prof) as d:
            d.write(a, 1)
    os.remove(tmp)
    n_ok += 1
    print(f"ok {k} {nom} {a.shape} no-cero {int((a > 0).sum())}", flush=True)
print(f"listo: {n_ok} bajados, {n_err} con error", flush=True)
