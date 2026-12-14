# -*- coding: utf-8 -*-
"""S225 Villarrica (laboratorio, perfil experimental): recorte VIIRS 375 (I04, I05) de una pasada nocturna desde los SDR
de NOAA en NODD (AWS, anónimo, sin token), con el mismo formato de los recortes L1B del laboratorio
(areas_mas_meses/pcc_radios/lectores/v1_leer.py), para medir con medir_r.py sin cambiarlo.

POR QUÉ NODD. El L1B de NASA se lee en LAADS con token; NODD guarda 91 días de SDR de NOAA-20 y NOAA-21 sin
credencial y se lee desde GitHub Actions sin competir con el NRT (patrón de experiments/_s223_saa/scripts/c7_leer_nodd.py
de origin/main). Es otra calibración de la misma cuenta digital: por eso la prueba de identidad contra el L1B
(identidad_nodd_l1b.py) va antes de medir.

POR QUÉ la caja de la grilla de MIROVA. Se recorta el cuadrado de 51 x 51 km de la grilla de MIROVA del volcán
(pipeline/grillas_mirova.yaml: centro_lat, centro_lon), en la geometría del barrido, sin reproyectar: todo píxel I cuyo
centro cae a 25,5 km o menos en cada eje del centro de la grilla, más el rectángulo de filas y columnas que los
contiene (como el L1B del laboratorio, que guarda el rectángulo del barrido).

POR QUÉ apilar gránulos. Un SDR es de 86 s (48 barridos, 1536 filas I); el L1B de NASA es de 6 min. Si la caja cae en el
borde de dos SDR, se apilan las filas de los gránulos consecutivos que la tocan (mismo número de columnas, orden de
tiempo), y luego se recorta.

Saturación. El L1B marca la muestra saturada en el bit 2 de su quality flag (A37; comun_r.SAT_BIT). En el SDR el
estado de saturación son los bits 2 y 3 de QF1_VIIRSIBANDSDR (0 ninguna, 1 alguna, 2 todas); se traduce a la misma
convención: I04_qf bit 2 = 1 si esos bits no son 0. Se guarda además QF1 sin traducir.

Uso: python -I leer_nodd_v375.py <lista.json> <carpeta_salida> [procesos]
lista.json: [{"id": "VJ1_2026-11-01T0500", "sat": "VJ1", "t": "2026-11-01T05:00", "centro": [lat, lon], "semi_km": 25.5}]
"""
import io, json, math, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta

import numpy as np
import requests
import fsspec
import h5py

BUCKET = {"VJ1": ("noaa-nesdis-n20-pds", "j01"), "VJ2": ("noaa-nesdis-n21-pds", "j02")}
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


def km(lat, lon, c):
    """Distancias en km (dy, dx) desde el centro c, en el plano local (como comun_r.Geo.dist)."""
    return (lat - c[0]) * 111.2, (lon - c[1]) * 111.2 * math.cos(math.radians(c[0]))


def leer_banda(h, nombre):
    """Radiancia y temperatura de brillo con los factores del propio archivo; QF1 tal cual."""
    g = h[f"All_Data/{nombre}"]
    out = {}
    for var, fac in (("Radiance", "RadianceFactors"), ("BrightnessTemperature", "BrightnessTemperatureFactors")):
        raw = g[var][:]
        if raw.dtype.kind == "f":
            x = raw.astype(np.float64)
            x[x < -900] = np.nan
        else:
            f = g[fac][:]
            x = raw.astype(np.float64) * float(f[0]) + float(f[1])
            x[raw >= 65528] = np.nan
        out[var] = x.astype(np.float32)
    out["QF1"] = g["QF1_VIIRSIBANDSDR"][:]
    return out


def leer(item):
    bucket, tag = BUCKET[item["sat"]]
    t = datetime.strptime(item["t"], "%Y-%m-%dT%H:%M")
    c = tuple(item["centro"])
    semi = float(item.get("semi_km", 25.5))
    dlat = semi / 111.2 + 0.1
    cand = []
    for dia in sorted({(t - timedelta(minutes=3)).date(), (t + timedelta(minutes=9)).date()}):
        for k in listar(bucket, f"VIIRS-IMG-GEO-TC/{dia:%Y/%m/%d}/GITCO_{tag}_"):
            if t - timedelta(seconds=120) <= t_de(k) <= t + timedelta(minutes=7, seconds=30):
                cand.append(k)
    cand = sorted(set(cand), key=t_de)
    trozos = []
    for k in cand:
        f, h = abrir(bucket, k)
        try:
            g = h["Data_Products/VIIRS-IMG-GEO-TC/VIIRS-IMG-GEO-TC_Gran_0"]
            N = float(np.ravel(g.attrs["North_Bounding_Coordinate"])[0])
            S = float(np.ravel(g.attrs["South_Bounding_Coordinate"])[0])
        finally:
            h.close()
            f.close()
        if not (S - dlat <= c[0] <= N + dlat):
            continue
        f, h = abrir(bucket, k, 2 ** 23)
        try:
            G = h["All_Data/VIIRS-IMG-GEO-TC_All"]
            A = G["Latitude"][:].astype(np.float64)
            O = G["Longitude"][:].astype(np.float64)
            A[A < -900] = np.nan
            O[O < -900] = np.nan
            dy, dx = km(A, O, c)
            dentro = (np.abs(dy) <= semi) & (np.abs(dx) <= semi)
            if not dentro.any():
                continue
            Z = G["SatelliteZenithAngle"][:].astype(np.float64)
            Z[Z < -900] = np.nan
            trozos.append({"k": k, "lat": A, "lon": O, "zen": Z, "dentro": dentro})
        finally:
            h.close()
            f.close()
    if not trozos:
        return None, f"sin gránulo SDR con la caja ({len(cand)} candidatos)"
    # consecutivos: si hay un hueco de tiempo entre trozos (> 100 s), queda el bloque con más píxeles dentro
    bloques, actual = [], [trozos[0]]
    for a, b in zip(trozos, trozos[1:]):
        if (t_de(b["k"]) - t_de(a["k"])).total_seconds() <= 100:
            actual.append(b)
        else:
            bloques.append(actual)
            actual = [b]
    bloques.append(actual)
    trozos = max(bloques, key=lambda bl: sum(int(x["dentro"].sum()) for x in bl))
    lat = np.vstack([x["lat"] for x in trozos])
    lon = np.vstack([x["lon"] for x in trozos])
    zen = np.vstack([x["zen"] for x in trozos])
    dentro = np.vstack([x["dentro"] for x in trozos])
    filas, cols = np.where(dentro.any(1))[0], np.where(dentro.any(0))[0]
    a, b, c0, c1 = filas[0], filas[-1] + 1, cols[0], cols[-1] + 1
    out = {"lat": lat[a:b, c0:c1].astype(np.float32), "lon": lon[a:b, c0:c1].astype(np.float32),
           "sensor_zenith": zen[a:b, c0:c1].astype(np.float32)}
    for prod, pre, nombre, clave in (("VIIRS-I4-SDR", "SVI04", "VIIRS-I4-SDR_All", "I04"),
                                     ("VIIRS-I5-SDR", "SVI05", "VIIRS-I5-SDR_All", "I05")):
        partes = []
        for x in trozos:
            idg = ident(x["k"])
            dia = t_de(x["k"]).date()
            ks = [y for y in listar(bucket, f"{prod}/{dia:%Y/%m/%d}/{pre}_{tag}_{idg[:15]}") if idg in y]
            if not ks:
                return None, f"falta {pre} para {idg}"
            f, h = abrir(bucket, ks[0], 2 ** 23)
            try:
                partes.append(leer_banda(h, nombre))
            finally:
                h.close()
                f.close()
        rad = np.vstack([p["Radiance"] for p in partes])[a:b, c0:c1]
        bt = np.vstack([p["BrightnessTemperature"] for p in partes])[a:b, c0:c1]
        qf1 = np.vstack([p["QF1"] for p in partes])[a:b, c0:c1]
        sat = ((qf1.astype(np.int64) >> 2) & 0b11) != 0
        out[clave + "_rad"] = rad
        out[clave + "_bt"] = bt
        out[clave + "_qf"] = np.where(sat, 0b100, 0).astype(np.uint16)
        out[clave + "_qf1_sdr"] = qf1
    out["gitco"] = np.array([os.path.basename(x["k"]) for x in trozos])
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
            tz = item["t"] + ":00.000Z"
            np.savez_compressed(dest + ".tmp.npz", **out, t=tz, plat=item["sat"], fuente="NODD SDR NOAA")
            os.replace(dest + ".tmp.npz", dest)
            return item["id"], f"ok {out['lat'].shape} {len(out['gitco'])} gránulo(s)", time.time() - t
        except Exception as ex:
            msg = f"ERROR {type(ex).__name__}: {str(ex)[:200]}"
            time.sleep(5 * (intento + 1))
    return item["id"], msg, time.time() - t


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
    lista = json.load(open(sys.argv[1], encoding="utf-8"))
    carpeta = sys.argv[2]
    proc = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    os.makedirs(carpeta, exist_ok=True)
    log = io.open(os.path.join(carpeta, "leer_log.txt"), "a", encoding="utf-8")
    pend = [x for x in lista if not os.path.exists(os.path.join(carpeta, x["id"] + ".npz"))]
    print(f"{len(lista)} en la lista, {len(pend)} pendientes; {proc} procesos", flush=True)
    with ProcessPoolExecutor(max_workers=proc) as ex:
        for idn, msg, dt in ex.map(una, [(x, carpeta) for x in pend], chunksize=1):
            s = f"{time.strftime('%H:%M:%S', time.gmtime())} {idn} {msg} {dt:.1f} s"
            print(s, flush=True)
            print(s, file=log, flush=True)


if __name__ == "__main__":
    main()
