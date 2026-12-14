# -*- coding: utf-8 -*-
"""S223 SAA: recorte crudo de I04, I05 y M13 (SDR de NOAA en NODD, AWS anónimo) alrededor de un píxel alertado.

POR QUÉ NODD y no LAADS. El L1B de NASA (el que usa la vía) se lee en LAADS con el token de producción; esa noche otras
dos tandas ya leían de ahí y una pasada tardó 7 min. NODD guarda los SDR de NOAA de los tres VIIRS desde antes de
2025 (probado: 2025-03-01 en noaa-nesdis-n20-pds), sin token, en S3, así que no compite con el NRT. Es otra
calibración de la misma cuenta digital (divergencia anotada en el INFORME); el filtro mira un contraste local de 1 a
2 K, que la calibración no cambia.

POR QUÉ crudo. El filtro de NASA (Schroeder et al. 2014, p. PDF 7) mira el M13 del píxel de 750 m que contiene al de
375 m y sus 8 vecinos, en la geometría del barrido. En el SDR cada píxel M es 2 x 2 píxeles I del mismo gránulo
(1536 filas I y 768 M por gránulo de 48 barridos), así que el M13 del píxel I (f, c) es el M13 (f // 2, c // 2).
Geolocalización: GMTCO (750 m, 4 veces más liviano que GITCO); el píxel objetivo se busca después en ±2 píxeles I.

Pasos por ítem: lista los GMTCO del día (caché por día y satélite), toma los gránulos de 86 s que empiezan entre 90 s
antes y 6 min después del inicio del gránulo NASA del record, elige el que contiene el punto por sus coordenadas
límite, busca la fila y columna más cercanas (latitud y longitud submuestreadas y luego refinadas) y recorta 26 x 26 I
(I04, I05, latitud, longitud, cenit) y 13 x 13 M (M13, M15).
Uso: python -I c7_leer_nodd.py <muestra.json> <carpeta_salida> [procesos]
"""
import io, json, math, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta

import numpy as np
import requests
import fsspec
import h5py

BUCKET = {"VIIRS_SNPP": ("noaa-nesdis-snpp-pds", "npp"), "VIIRS_NOAA20": ("noaa-nesdis-n20-pds", "j01"),
          "VIIRS_NOAA21": ("noaa-nesdis-n21-pds", "j02")}
SEMI_I = 12
_LIST = {}


def listar(bucket, pref):
    clave = (bucket, pref)
    if clave in _LIST:
        return _LIST[clave]
    out, tok = [], None
    while True:
        p = {"list-type": "2", "prefix": pref}
        if tok:
            p["continuation-token"] = tok
        t = requests.get(f"https://{bucket}.s3.amazonaws.com/", params=p, timeout=90).text
        out += re.findall(r"<Key>([^<]*)</Key>", t)
        m = re.search(r"<NextContinuationToken>([^<]*)<", t)
        if not m:
            break
        tok = m.group(1)
    _LIST[clave] = out
    return out


def abrir(bucket, key, bloque=2 ** 16):
    fs = fsspec.filesystem("http")
    f = fs.open(f"https://{bucket}.s3.amazonaws.com/{key}", "rb", block_size=bloque, cache_type="blockcache")
    return f, h5py.File(f, "r")


def t_de(key):
    m = re.search(r"_d(\d{8})_t(\d{6})", key)
    return datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")


def ident(key):
    return re.search(r"_(d\d{8}_t\d{7}_e\d{7}_b\d+)_", key).group(1)


def sdr_bt(h, banda_prod, nombre_all, f0, f1, c0, c1):
    g = h[f"All_Data/{nombre_all}"]
    raw = g["BrightnessTemperature"][f0:f1, c0:c1]
    if raw.dtype.kind == "f":
        # bandas M de doble ganancia (M13): float32 sin factores; relleno negativo (-999.x)
        bt = raw.astype(np.float64)
        bt[bt < 0] = np.nan
        return bt.astype(np.float32)
    fac = g["BrightnessTemperatureFactors"][:]
    bt = raw.astype(np.float64) * float(fac[0]) + float(fac[1])
    bt[raw >= 65528] = np.nan
    return bt.astype(np.float32)


def leer(item):
    bucket, tag = BUCKET[item["sat"]]
    t = datetime.strptime(item["t"], "%Y-%m-%d %H:%M")
    lat0, lon0 = item["lat"], item["lon"]
    cand = []
    for dia in sorted({(t - timedelta(minutes=2)).date(), (t + timedelta(minutes=7)).date()}):
        for k in listar(bucket, f"VIIRS-MOD-GEO-TC/{dia:%Y/%m/%d}/GMTCO_{tag}_"):
            tk = t_de(k)
            if t - timedelta(seconds=90) <= tk <= t + timedelta(minutes=6):
                cand.append(k)
    cand.sort()
    elegido = None
    cl = math.cos(math.radians(lat0))
    for k in cand:
        f, h = abrir(bucket, k)            # bloques chicos: sólo los atributos
        try:
            g = h["Data_Products/VIIRS-MOD-GEO-TC/VIIRS-MOD-GEO-TC_Gran_0"]
            N = float(np.ravel(g.attrs["North_Bounding_Coordinate"])[0])
            S = float(np.ravel(g.attrs["South_Bounding_Coordinate"])[0])
        finally:
            h.close()
            f.close()
        if not (S - 0.05 <= lat0 <= N + 0.05):
            continue
        f, h = abrir(bucket, k, 2 ** 23)   # bloques de 8 MB: cada arreglo es un solo trozo gzip
        try:
            G = h["All_Data/VIIRS-MOD-GEO-TC_All"]
            A = G["Latitude"][:].astype(np.float64)
            O = G["Longitude"][:].astype(np.float64)
            A[A < -900] = np.nan
            d = np.hypot((A - lat0) * 111.2, (O - lon0) * 111.2 * cl)
            if not np.isfinite(d).any():
                continue
            fm, cm = np.unravel_index(np.nanargmin(d), d.shape)
            dmin = float(d[fm, cm])
            if dmin > 1.0:
                continue
            nfm, ncm = A.shape
            nf, nc = 2 * nfm, 2 * ncm
            fobj, cobj = 2 * fm, 2 * cm       # uno de los 4 píxeles I del píxel M más cercano
            f0 = max(0, (fobj - SEMI_I) // 2 * 2); f1 = min(nf, f0 + 2 * SEMI_I + 2)
            c0 = max(0, (cobj - SEMI_I) // 2 * 2); c1 = min(nc, c0 + 2 * SEMI_I + 2)
            out = {"latM": A[f0 // 2:f1 // 2, c0 // 2:c1 // 2].astype(np.float32),
                   "lonM": O[f0 // 2:f1 // 2, c0 // 2:c1 // 2].astype(np.float32),
                   "vzaM": G["SatelliteZenithAngle"][f0 // 2:f1 // 2, c0 // 2:c1 // 2].astype(np.float32)}
            elegido = (k, fobj, cobj, dmin, f0, f1, c0, c1, out)
            break
        finally:
            h.close()
            f.close()
    if elegido is None:
        return None, f"sin gránulo SDR que contenga el punto ({len(cand)} candidatos)"
    k, fobj, cobj, dmin, f0, f1, c0, c1, out = elegido
    idg = ident(k)
    for prod, pre, nombre in (("VIIRS-I4-SDR", "SVI04", "VIIRS-I4-SDR_All"), ("VIIRS-I5-SDR", "SVI05", "VIIRS-I5-SDR_All"),
                              ("VIIRS-M13-SDR", "SVM13", "VIIRS-M13-SDR_All")):
        dia = t_de(k).date()
        ks = [x for x in listar(bucket, f"{prod}/{dia:%Y/%m/%d}/{pre}_{tag}_{idg[:15]}") if idg in x]
        if not ks:
            return None, f"falta {pre} para {idg}"
        f, h = abrir(bucket, ks[0], 2 ** 23)
        try:
            if pre.startswith("SVI"):
                out[pre[2:] + "_bt"] = sdr_bt(h, prod, nombre, f0, f1, c0, c1)
            else:
                out[pre[2:] + "_bt"] = sdr_bt(h, prod, nombre, f0 // 2, f1 // 2, c0 // 2, c1 // 2)
        finally:
            h.close()
            f.close()
    out.update({"f0": f0, "c0": c0, "f_obj": fobj, "c_obj": cobj, "d_obj_km": dmin, "gmtco": os.path.basename(k)})
    return out, "ok"


def una(args):
    item, carpeta = args
    dest = os.path.join(carpeta, item["id"] + ".npz")
    if os.path.exists(dest):
        return item["id"], "ya", 0.0
    t = time.time()
    msg = ""
    for intento in range(3):
        try:
            out, msg = leer(item)
            if out is None:
                return item["id"], msg, time.time() - t
            np.savez_compressed(dest, **out)
            return item["id"], "ok", time.time() - t
        except Exception as ex:
            msg = f"ERROR {type(ex).__name__}: {str(ex)[:200]}"
            time.sleep(5 * (intento + 1))
    return item["id"], msg, time.time() - t


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
    muestra = json.load(open(sys.argv[1], encoding="utf-8"))
    carpeta = sys.argv[2]
    proc = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    os.makedirs(carpeta, exist_ok=True)
    log = io.open(os.path.join(carpeta, "leer_log.txt"), "a", encoding="utf-8")
    pend = [x for x in muestra if not os.path.exists(os.path.join(carpeta, x["id"] + ".npz"))]
    print(f"{len(muestra)} en la muestra, {len(pend)} pendientes; {proc} procesos", flush=True)
    with ProcessPoolExecutor(max_workers=proc) as ex:
        for idn, msg, dt in ex.map(una, [(x, carpeta) for x in pend], chunksize=1):
            s = f"{time.strftime('%H:%M:%S', time.gmtime())} {idn} {msg} {dt:.1f} s"
            print(s, flush=True)
            print(s, file=log, flush=True)


if __name__ == "__main__":
    main()
