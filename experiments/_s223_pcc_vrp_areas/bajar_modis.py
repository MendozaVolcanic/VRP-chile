# -*- coding: utf-8 -*-
"""S223: recortes MODIS nocturnos (Terra MOD021KM/MOD03 y Aqua MYD021KM/MYD03, colección 6.1) alrededor de Las Sopas.

POR QUÉ entero y no por rango: el L1B de MODIS es HDF4 y pyhdf necesita el archivo en disco. Cada gránulo se baja a una
carpeta temporal propia, se recorta a ±SEMI_KM km y se borra; sólo queda el .npz (decenas de kB).
Token: SÓLO C:\\Users\\nmend\\.earthdata_token (Bearer), nunca impreso; requests con trust_env=False (sin _netrc, A71);
no se siguen redirecciones a URS (mismo patrón que v1_leer.py de S220).
Bandas: 21 y 22 (3,959 um; la 22 es la primaria de la vía y la 21 la de baja ganancia para cuando la 22 satura, D21) y
31 (11,03 um), del SDS EV_1KM_Emissive con radiance_scales/offsets del archivo. Saturación de la 22: valor 65533 (A37).
Geolocalización y cenit del MOD03/MYD03 (1 km, mismo barrido).
Uso (entorno conda vrp, con su Library\\bin en el PATH): python -I bajar_modis.py <carpeta_salida> <t0 ISO> <t1 ISO> [procesos]
"""
import io, math, os, shutil, sys, tempfile, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import requests

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
PT = (-40.495410, -72.160323)
SEMI_KM = 16.0
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"
PLAT = {"MOD": ("MOD021KM", "MOD03"), "MYD": ("MYD021KM", "MYD03")}
EMISIVAS = [20, 21, 22, 23, 24, 25, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36]   # orden de EV_1KM_Emissive


def sesion():
    tok = open(os.path.expanduser("~/.earthdata_token"), encoding="utf-8").read().strip()
    s = requests.Session()
    s.trust_env = False
    s.headers["Authorization"] = "Bearer " + tok
    return s


def cmr(sn, t0, t1):
    out, page = [], 1
    while True:
        p = {"short_name": sn, "version": "6.1", "point": f"{PT[1]},{PT[0]}", "temporal": f"{t0},{t1}",
             "day_night_flag": "night", "page_size": 2000, "page_num": page}
        e = requests.get(CMR, params=p, timeout=120).json()["feed"]["entry"]
        out += e
        if len(e) < 2000:
            return out
        page += 1


def pasadas(plat, t0, t1):
    l1, geo = PLAT[plat]
    url = lambda x: [l["href"] for l in x["links"] if l["href"].startswith("https://data.laadsdaac") and l["href"].endswith(".hdf")][0]
    a = {x["time_start"]: x for x in cmr(l1, t0, t1)}
    b = {x["time_start"]: x for x in cmr(geo, t0, t1)}
    return [{"plat": plat, "t": ts, "l1b": url(a[ts]), "geo": url(b[ts])} for ts in sorted(set(a) & set(b))]


def bajar(s, url, dest):
    for _ in range(6):
        r = s.get(url, allow_redirects=False, timeout=120, stream=True)
        if r.status_code in (301, 302, 303, 307, 308):
            nueva = r.headers["Location"]
            if "urs.earthdata.nasa.gov" in nueva:
                raise RuntimeError("redirige a URS: token no aceptado")
            url = nueva
            continue
        r.raise_for_status()
        with open(dest, "wb") as f:
            for ch in r.iter_content(2 ** 20):
                f.write(ch)
        return os.path.getsize(dest)
    raise RuntimeError("demasiadas redirecciones")


def leer(fl1, fgeo):
    from pyhdf.SD import SD, SDC
    g = SD(fgeo, SDC.READ)
    lat = g.select("Latitude")[:].astype(np.float64)
    lon = g.select("Longitude")[:].astype(np.float64)
    zs = g.select("SensorZenith")
    zen = zs[:].astype(np.float64) * zs.attributes().get("scale_factor", 0.01)
    g.end()
    lat[lat < -90] = np.nan
    d = np.hypot((lat - PT[0]) * 111.2, (lon - PT[1]) * 111.2 * math.cos(math.radians(PT[0])))
    dentro = d <= SEMI_KM * 1.42
    if not dentro.any() or np.nanmin(d) > 1.0:
        return None
    fil, col = np.where(dentro.any(1))[0], np.where(dentro.any(0))[0]
    a, b, c0, c1 = int(fil[0]), int(fil[-1] + 1), int(col[0]), int(col[-1] + 1)   # pyhdf no acepta enteros de numpy
    out = {"lat": lat[a:b, c0:c1].astype(np.float32), "lon": lon[a:b, c0:c1].astype(np.float32),
           "sensor_zenith": zen[a:b, c0:c1].astype(np.float32)}
    h = SD(fl1, SDC.READ)
    sds = h.select("EV_1KM_Emissive")
    at = sds.attributes()
    raw = sds[:, a:b, c0:c1]
    h.end()
    vmax = at["valid_range"][1]
    for banda in (21, 22, 31):
        k = EMISIVAS.index(banda)
        dn = raw[k].astype(np.int64)
        rad = (dn - at["radiance_offsets"][k]) * at["radiance_scales"][k]
        rad = rad.astype(np.float64)
        out[f"B{banda}_dn"] = dn.astype(np.uint16)
        rad[dn > vmax] = np.nan                  # 65533 saturado, 65535 relleno y otros códigos sobre valid_range
        out[f"B{banda}_rad"] = rad.astype(np.float32)
    return out


def una(p, OUT):
    dest = os.path.join(OUT, f"{p['plat']}_{p['t'][:16].replace(':', '')}.npz")
    if os.path.exists(dest):
        return "ya"
    t = time.time()
    tmp = tempfile.mkdtemp(prefix="modis_", dir=os.path.join(OUT, "_tmp"))
    try:
        s = sesion()
        for k in range(3):
            try:
                n1 = bajar(s, p["l1b"], os.path.join(tmp, "l1b.hdf"))
                n2 = bajar(s, p["geo"], os.path.join(tmp, "geo.hdf"))
                out = leer(os.path.join(tmp, "l1b.hdf"), os.path.join(tmp, "geo.hdf"))
                if out is None:
                    print(f"fuera {p['plat']} {p['t']}", flush=True)
                    return "fuera"
                np.savez_compressed(dest, **out, t=p["t"], plat=p["plat"], bytes_bajados=n1 + n2)
                print(f"ok {p['plat']} {p['t']} {out['lat'].shape} {(n1 + n2) / 1e6:.0f} MB {time.time() - t:.0f} s", flush=True)
                return "ok"
            except Exception as ex:
                print(f"ERROR {k + 1} {p['plat']} {p['t']}: {type(ex).__name__}: {str(ex)[:150]}", flush=True)
                time.sleep(20 * (k + 1))
        return "error"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    OUT, t0, t1 = sys.argv[1], sys.argv[2], sys.argv[3]
    NP = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    os.makedirs(os.path.join(OUT, "_tmp"), exist_ok=True)
    ps = sorted(pasadas("MOD", t0, t1) + pasadas("MYD", t0, t1), key=lambda p: p["t"])
    if len(sys.argv) > 5:
        ps = ps[:int(sys.argv[5])]
    print(f"{len(ps)} pasadas nocturnas pareadas {t0} a {t1}; {NP} procesos", flush=True)
    with ProcessPoolExecutor(max_workers=NP) as ex:
        r = list(ex.map(una, ps, [OUT] * len(ps), chunksize=1))
    print({k: r.count(k) for k in ("ok", "fuera", "error", "ya")}, flush=True)
