"""V1-750 (etapa 2a, aprobada por la coordinadora S220 el 2026-12-12): igual que v1_leer.py pero VIIRS 750 (M13, M15),
VJ102MOD/VJ103MOD y VJ202MOD/VJ203MOD; recortes en recortes750/. Texto de v1 conservado abajo.

V1: recorte de una pasada nocturna VIIRS 375 (I04, I05) alrededor de Las Sopas, por lectura parcial (rango HTTP).

POR QUÉ por rango: un par VJ102IMG + VJ103IMG pesa ~232 MB; el recorte de ±12 km cabe en unas decenas de filas. Patrón
tomado de Goes S36e (s36e_comun.py): CMR para los granos pareados, URL firmada con el token y lectura con fsspec +
h5py por bloques. Token: SÓLO C:\\Users\\nmend\\.earthdata_token (Bearer), nunca impreso; requests con trust_env=False
para no leer el _netrc con el par vencido (A71); no se siguen redirecciones a URS.

Guarda en recortes/<plat>_<inicio>.npz: lat, lon, sensor_zenith, I04 y I05 en radiancia (factor de escala del
archivo) y en temperatura de brillo (la LUT del propio archivo), quality flags, y los bytes leídos.
Punto: ubicación aportada por el geólogo de SERNAGEOMIN el 2026-12-11.
Medido el 2026-12-12 (3 pasadas por variante): bloques de 256 KB, ~18 MB y ~50 s por pasada; de 4 MB, 71 a 92 MB y
23 a 34 s. Con 3 hilos el rendimiento total no subió (140 s por pasada en cada hilo): LAADS limita pedidos, no bytes. Se usan
bloques de 1 MB y 2 hilos.
Uso: python -I v1_leer_750.py <plataforma VJ1|VJ2> <t0 ISO> <t1 ISO> [max_granos] [hilos]
"""
import json, math, os, sys, time, urllib.parse
import numpy as np
import requests
import fsspec
import h5py

AQUI = os.path.dirname(os.path.abspath(__file__))
REC = os.path.join(AQUI, "recortes750")
os.makedirs(REC, exist_ok=True)
PT = (-40.495410, -72.160323)
SEMI_KM = 12.0
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"
PLAT = {"VJ1": ("VJ102MOD", "VJ103MOD", "2.1"), "VJ2": ("VJ202MOD", "VJ203MOD", "2.1")}
_S = None


def sesion():
    global _S
    if _S is None:
        tok = open(os.path.expanduser("~/.earthdata_token"), encoding="utf-8").read().strip()
        _S = requests.Session()
        _S.trust_env = False
        _S.headers["Authorization"] = "Bearer " + tok
    return _S


def firmar(url):
    s = sesion()
    for _ in range(6):
        r = s.get(url, headers={"Range": "bytes=0-0"}, allow_redirects=False, timeout=90)
        if r.status_code in (301, 302, 303, 307, 308):
            nueva = r.headers["Location"]
            if "urs.earthdata.nasa.gov" in nueva:
                raise RuntimeError("redirige a URS: token no aceptado")
            url = nueva
            continue
        if r.status_code in (200, 206):
            return url
        raise RuntimeError(f"HTTP {r.status_code} al firmar")
    return url


def cmr(sn, ver, t0, t1):
    out, page = [], 1
    while True:
        p = {"short_name": sn, "version": ver, "point": f"{PT[1]},{PT[0]}", "temporal": f"{t0},{t1}",
             "day_night_flag": "night", "page_size": 2000, "page_num": page}
        e = requests.get(CMR, params=p, timeout=120).json()["feed"]["entry"]
        out += e
        if len(e) < 2000:
            return out
        page += 1


def pasadas(plat, t0, t1):
    l1, geo, ver = PLAT[plat]
    def url(x):
        return [l["href"] for l in x["links"] if l["href"].startswith("https") and l["href"].endswith(".nc")][0]
    a = {x["time_start"]: x for x in cmr(l1, ver, t0, t1)}
    b = {x["time_start"]: x for x in cmr(geo, ver, t0, t1)}
    return [{"plat": plat, "t": ts, "l1b": url(a[ts]), "geo": url(b[ts])} for ts in sorted(set(a) & set(b))]


class Abierto:
    def __init__(self, url):
        self.fs = fsspec.filesystem("http")
        self.f = self.fs.open(firmar(url), "rb", block_size=2 ** 20, cache_type="blockcache")
        self.h = h5py.File(self.f, "r")

    def bytes(self):
        try:
            return self.f.cache._fetch_block_cached.cache_info().misses * self.f.blocksize
        except Exception:
            return None

    def close(self):
        self.h.close()
        self.f.close()


def escalar(d, raw):
    a = d.attrs
    x = raw.astype(np.float64)
    bad = np.zeros(raw.shape, bool)
    if "_FillValue" in a:
        bad |= raw == a["_FillValue"][0]
    if "valid_max" in a:
        bad |= raw > a["valid_max"][0]
    if "valid_min" in a:
        bad |= raw < a["valid_min"][0]
    x = x * float(a.get("scale_factor", [1.0])[0]) + float(a.get("add_offset", [0.0])[0])
    x[bad] = np.nan
    return x


def dist_km(lat, lon):
    return np.hypot((lat - PT[0]) * 111.2, (lon - PT[1]) * 111.2 * math.cos(math.radians(PT[0])))


def leer(p):
    g = Abierto(p["geo"])
    try:
        lat_d, lon_d = g.h["geolocation_data/latitude"], g.h["geolocation_data/longitude"]
        nfil, ncol = lat_d.shape
        # fila del punto por bisección sobre bloques del tamaño del trozo (chunk) del archivo: la latitud en la columna
        # más cercana es monótona a lo largo del paso dentro de un gránulo. Lee ~10 bloques, no el arreglo entero
        # (la v1 leía lat[::32, :], que toca todos los trozos: 219 MB por gránulo).
        ch = (lat_d.chunks or (32, ncol))[0]

        def bloque(k):
            r0_ = k * ch
            la_ = lat_d[r0_:r0_ + ch, :].astype(np.float64)
            lo_ = lon_d[r0_:r0_ + ch, :].astype(np.float64)
            la_[la_ < -900] = np.nan
            d_ = dist_km(la_, lo_)
            if not np.isfinite(d_).any():
                return np.nan, None
            i_, j_ = np.unravel_index(np.nanargmin(d_), d_.shape)
            return float(la_[i_, j_] - PT[0]), (r0_ + i_, j_, float(d_[i_, j_]))

        nk = (nfil + ch - 1) // ch
        ka, kb = 0, nk - 1
        ga, ia = bloque(ka)
        gb, ib = bloque(kb)
        cand = [x for x in (ia, ib) if x]
        if not cand:
            return None, g.bytes(), None
        mejor = min(cand, key=lambda x: x[2])
        for _ in range(16):
            if not (np.isfinite(ga) and np.isfinite(gb)) or ga * gb > 0 or kb - ka <= 1:
                break
            km_ = (ka + kb) // 2
            gm, im = bloque(km_)
            if im and im[2] < mejor[2]:
                mejor = im
            if not np.isfinite(gm):
                break
            if gm * ga < 0:
                kb, gb = km_, gm
            else:
                ka, ga = km_, gm
        if mejor[2] > 25:
            return None, g.bytes(), None
        r = mejor[0]
        r0, r1 = max(0, r - 48), min(nfil, r + 48)
        la = escalar(lat_d, lat_d[r0:r1, :])
        lo = escalar(lon_d, lon_d[r0:r1, :])
        dd = dist_km(la, lo)
        dentro = dd <= SEMI_KM * 1.42
        filas, cols = np.where(dentro.any(1))[0], np.where(dentro.any(0))[0]
        if len(filas) == 0 or np.nanmin(dd) > 1.0:
            return None, g.bytes(), None
        a, b, c0, c1 = filas[0], filas[-1] + 1, cols[0], cols[-1] + 1
        out = {"lat": la[a:b, c0:c1].astype(np.float32), "lon": lo[a:b, c0:c1].astype(np.float32)}
        sz = g.h["geolocation_data/sensor_zenith"]
        out["sensor_zenith"] = escalar(sz, sz[r0 + a:r0 + b, c0:c1]).astype(np.float32)
        fila0, col0 = r0 + a, c0
        bgeo = g.bytes()
    finally:
        g.close()
    l = Abierto(p["l1b"])
    try:
        for bnd in ("M13", "M15"):
            ds = l.h["observation_data/" + bnd]
            raw = ds[fila0:fila0 + out["lat"].shape[0], col0:col0 + out["lat"].shape[1]]
            out[bnd + "_rad"] = escalar(ds, raw).astype(np.float32)
            lut = l.h["observation_data/" + bnd + "_brightness_temperature_lut"][:]
            idx = raw.astype(np.int64)
            ok = (idx >= 0) & (idx < len(lut)) & np.isfinite(out[bnd + "_rad"])
            bt = np.full(raw.shape, np.nan, np.float32)
            bt[ok] = lut[idx[ok]]
            out[bnd + "_bt"] = bt
            qf = l.h["observation_data/" + bnd + "_quality_flags"]
            out[bnd + "_qf"] = qf[fila0:fila0 + out["lat"].shape[0], col0:col0 + out["lat"].shape[1]]
        bl1 = l.bytes()
    finally:
        l.close()
    return out, (bgeo or 0) + (bl1 or 0), {"fila0": int(fila0), "col0": int(col0)}


def main():
    plat, t0, t1 = sys.argv[1], sys.argv[2], sys.argv[3]
    mx = int(sys.argv[4]) if len(sys.argv) > 4 else 10 ** 9
    hilos = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    ps = pasadas(plat, t0, t1)
    print(f"{plat}: {len(ps)} pasadas nocturnas pareadas", flush=True)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=hilos) as ex:
        list(ex.map(una, ps[:mx]))


def una(p):
        plat = p["plat"]
        dest = os.path.join(REC, f"{plat}_{p['t'][:16].replace(':', '')}.npz")
        if os.path.exists(dest):
            return
        t = time.time()
        try:
            out, nb, pos = leer(p)
            if out is None:
                print(f"  {p['t']} fuera del grano o lejos ({nb} B)", flush=True)
                return
            np.savez_compressed(dest, **out, t=p["t"], plat=plat, bytes_leidos=nb, **pos)
            print(f"  ok {p['t']} {out['lat'].shape} {nb/1e6:.1f} MB {time.time()-t:.1f} s", flush=True)
        except Exception as ex:
            print(f"  ERROR {p['t']}: {type(ex).__name__}: {str(ex)[:160]}", flush=True)


if __name__ == "__main__":
    main()
