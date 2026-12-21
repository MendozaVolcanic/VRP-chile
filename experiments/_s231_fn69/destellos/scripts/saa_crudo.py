# -*- coding: utf-8 -*-
r"""S231 fn69 (a): ¿los píxeles lejanos de las 8 pasadas K2 de posición radiante son destellos SAA?

Para cada caso baja de NODD (AWS, anónimo) el GITCO, I4 e I5 del gránulo SDR que contiene el píxel lejano, guarda un
recorte de 41 x 41 píxeles I en <salida>/crudo/<id>.npz y borra los HDF5. Mide como S223 (c6_medir_crudo.py): en la
ventana 5 x 5 alrededor del píxel I más cercano, el de mayor dT4 = I4 - mediana de 8 vecinos; dT4min = I4 - máximo de
8 vecinos; dT5 = I5 - mediana de 8 vecinos. Mismo cálculo en el píxel del cráter (control: calor que MIROVA también
alertó) y en 20 puntos al azar del recorte a 4 píxeles o más del objetivo (nulo). Sin M13 (NODD ya no lo tiene para
esas fechas): la regla conservadora de S223 (dT4 >= 15, dT4min > 0, dT5 < 1, r < 0,3) sólo puede evaluarse sin r.
Uso: python -I saa_crudo.py <casos.json> <dir_descargas> <salida_dir>
"""
import sys, io, os, json, re, math, random, urllib.request
from datetime import datetime, timedelta
import numpy as np, h5py, fsspec
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)
CASOS, DL, OUT = sys.argv[1:4]
os.makedirs(os.path.join(OUT, "crudo"), exist_ok=True)
BUCKET = {"NOAA20": ("n20", "j01"), "NOAA21": ("n21", "j02"), "SNPP": ("snpp", "npp")}


def listar(b, prod, dia):
    url = "https://noaa-nesdis-%s-pds.s3.amazonaws.com/?list-type=2&prefix=%s/%s/&max-keys=1000" % (b, prod, dia)
    t = urllib.request.urlopen(url, timeout=120).read().decode()
    return re.findall(r"<Key>([^<]+)</Key>", t)


def gring(b, key):
    with fsspec.open("https://noaa-nesdis-%s-pds.s3.amazonaws.com/%s" % (b, key), block_size=2**20).open() as fh, \
            h5py.File(fh, "r") as h:
        out = []
        def vis(n, o):
            if "Gran_0" in n and "G-Ring_Latitude" in o.attrs:
                out.append((np.ravel(o.attrs["G-Ring_Latitude"]), np.ravel(o.attrs["G-Ring_Longitude"])))
        h.visititems(vis)
        return out[0]


def dentro(lat, lon, la, lo):
    # punto en polígono (G-Ring), rayos
    n, ins = len(la), False
    for i in range(n):
        j = (i - 1) % n
        if ((la[i] > lat) != (la[j] > lat)) and lon < (lo[j] - lo[i]) * (lat - la[i]) / (la[j] - la[i]) + lo[i]:
            ins = not ins
    return ins


def bajar(b, key):
    p = os.path.join(DL, os.path.basename(key))
    if not os.path.exists(p):
        urllib.request.urlretrieve("https://noaa-nesdis-%s-pds.s3.amazonaws.com/%s" % (b, key), p)
    return p


def bt(p, prod):
    with h5py.File(p, "r") as h:
        g = h["All_Data"][[k for k in h["All_Data"]][0]]
        raw = g["BrightnessTemperature"][()]
        f = g["BrightnessTemperatureFactors"][()]
    v = raw * f[0] + f[1]
    v = v.astype(float); v[raw >= 65528] = np.nan
    return v


def nb8(A, i, j):
    return np.delete(A[i - 1:i + 2, j - 1:j + 2].astype(float).ravel(), 4)


def medir(I4, I5, i0, j0):
    mejor = None
    for i in range(i0 - 2, i0 + 3):
        for j in range(j0 - 2, j0 + 3):
            if i < 1 or j < 1 or i >= I4.shape[0] - 1 or j >= I4.shape[1] - 1 or not np.isfinite(I4[i, j]):
                continue
            v = nb8(I4, i, j)
            if np.isfinite(v).sum() < 6:
                continue
            d = I4[i, j] - np.nanmedian(v)
            if mejor is None or d > mejor[0]:
                mejor = (d, i, j)
    if mejor is None:
        return None
    d, i, j = mejor
    return {"i": i, "j": j, "I4": round(float(I4[i, j]), 2), "dT4": round(float(d), 2),
            "dT4min": round(float(I4[i, j] - np.nanmax(nb8(I4, i, j))), 2),
            "dT5": None if not np.isfinite(I5[i, j]) else round(float(I5[i, j] - np.nanmedian(nb8(I5, i, j))), 2)}


casos = json.load(open(CASOS, encoding="utf-8"))
rnd = random.Random(20261221)
res = []
for c in casos:
    b, pref = BUCKET[c["sat"]]
    dt = datetime.strptime(c["dt"], "%Y-%m-%d %H:%M")
    dia = dt.strftime("%Y/%m/%d")
    geo = [k for k in listar(b, "VIIRS-IMG-GEO-TC", dia)]
    cand = []
    for k in geo:
        m = re.search(r"_t(\d{6})", k)
        t = datetime.strptime(dt.strftime("%Y%m%d") + m.group(1), "%Y%m%d%H%M%S")
        if dt - timedelta(minutes=1) <= t <= dt + timedelta(minutes=7):
            cand.append(k)
    sel = None
    for k in sorted(cand):
        la, lo = gring(b, k)
        if dentro(c["lat_lejano"], c["lon_lejano"], la, lo):
            sel = k; break
    if sel is None:
        print(c["id"], "sin gránulo que contenga el píxel; candidatos", len(cand)); res.append({**c, "error": "sin granulo"}); continue
    tcode = re.search(r"(_t\d{7})", sel).group(1)
    i4k = [k for k in listar(b, "VIIRS-I4-SDR", dia) if tcode in k][0]
    i5k = [k for k in listar(b, "VIIRS-I5-SDR", dia) if tcode in k][0]
    pg, p4, p5 = bajar(b, sel), bajar(b, i4k), bajar(b, i5k)
    with h5py.File(pg, "r") as h:
        g = h["All_Data/VIIRS-IMG-GEO-TC_All"]; LA = g["Latitude"][()]; LO = g["Longitude"][()]; SZ = g["SatelliteZenithAngle"][()]
    I4, I5 = bt(p4, "I4"), bt(p5, "I5")
    def idx(lat, lon):
        d = np.hypot((LA - lat) * 111.2, (LO - lon) * 111.2 * math.cos(math.radians(lat)))
        d[LA < -900] = np.inf
        k = np.unravel_index(np.argmin(d), d.shape)
        return k, float(d[k])
    (fi, fj), dkm = idx(c["lat_lejano"], c["lon_lejano"])
    (ci, cj), dck = idx(c["lat_crater"], c["lon_crater"])
    f0, c0 = max(fi - 20, 0), max(fj - 20, 0)
    np.savez_compressed(os.path.join(OUT, "crudo", c["id"] + ".npz"), I4=I4[f0:fi + 21, c0:fj + 21], I5=I5[f0:fi + 21, c0:fj + 21],
                        LA=LA[f0:fi + 21, c0:fj + 21], LO=LO[f0:fi + 21, c0:fj + 21], f0=f0, c0=c0, gitco=os.path.basename(sel))
    obj = medir(I4, I5, fi, fj)
    cra = medir(I4, I5, ci, cj)
    nul = []
    for _ in range(200):
        a, bb = fi + rnd.randint(-20, 20), fj + rnd.randint(-20, 20)
        if math.hypot(a - fi, bb - fj) < 4:
            continue
        q = medir(I4, I5, a, bb)
        if q:
            nul.append(q)
        if len(nul) >= 20:
            break
    fila = {**c, "gitco": os.path.basename(sel), "d_px_km": round(dkm, 2), "cenit": round(float(SZ[fi, fj]), 1),
            "lejano": obj, "crater": cra, "d_crater_px_km": round(dck, 2),
            "nulo_dT4_ge15": sum(1 for q in nul if q["dT4"] >= 15), "nulo_n": len(nul),
            "nulo_dT4_mediana": round(float(np.median([q["dT4"] for q in nul])), 2) if nul else None}
    res.append(fila)
    print(json.dumps({k: fila[k] for k in ("id", "gitco", "d_px_km", "cenit", "lejano", "crater", "nulo_dT4_ge15", "nulo_n", "nulo_dT4_mediana")}, ensure_ascii=False))
    for p in (pg, p4, p5):
        os.remove(p)
json.dump(res, open(os.path.join(OUT, "saa_crudo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
