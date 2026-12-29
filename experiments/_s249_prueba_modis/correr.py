"""Baja cada gránulo MODIS de objetivos.json, guarda el recorte nativo de cada volcán (bandas 21, 22, 31 y 32) y mide todos los brazos de reglas.py.
Sólo lectura: no escribe en data/ ni en el repo. Uso: python correr.py TROZO N_TROZOS SALIDA    Salida 1 si falta algún gránulo (se sube lo que haya).
La bajada es la de experiments/_s248_modis_completo/recortar.py."""
import json
import re
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

import reglas as R

MV = R.MV
AQUI = Path(__file__).resolve().parent
ANG = ("sensor_zenith", "sensor_azimuth", "solar_zenith", "solar_azimuth")
RADIO_RECORTE_KM = 60.0


def marcas(ruta):
    """Lo que el archivo de NASA dice de sí mismo: Día, Noche o Ambos, y cuántos barridos hizo en cada modo. None en lo que no se pueda leer.

    POR QUÉ: de noche MODIS no graba las bandas de luz reflejada. MIROVA procesó con el umbral de noche algunas pasadas con el Sol arriba; si
    el archivo de esas pasadas viene marcado distinto de Día, ahí está la regla."""
    out = {"daynight": None, "barridos_dia": None, "barridos_noche": None}
    try:
        from pyhdf.SD import SD, SDC
        at = SD(str(ruta), SDC.READ).attributes()
        m = re.search(r"OBJECT\s*=\s*DAYNIGHTFLAG.*?VALUE\s*=\s*\"(\w+)\"", str(at.get("CoreMetadata.0", "")), re.S)
        out["daynight"] = m[1] if m else None
        for k, a in (("barridos_dia", "Number of Day mode scans"), ("barridos_noche", "Number of Night mode scans")):
            if a in at:
                out[k] = int(np.ravel(at[a])[0])
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {str(e)[:80]}"
    return out


def leer_granulo(l1b, geo):
    """Bandas 21, 22, 31 y 32 en radiancia, posición y ángulos del gránulo entero."""
    from pyhdf.SD import SD, SDC
    from pipeline import process_modis as PM
    d = PM.read_modis_l1b(l1b)
    em = SD(str(l1b), SDC.READ).select("EV_1KM_Emissive")
    at, dn = em.attributes(), em[11].astype(np.float64)
    assert at["band_names"].split(",")[10:12] == ["31", "32"], at["band_names"]   # banda 32: fila 11 de EV_1KM_Emissive
    lat, lon, ang = MV.leer_geo_mxd03(geo)
    return dict(lat_mxd03=lat, lon_mxd03=lon, b21=np.asarray(d["band21"], np.float64), b22=np.asarray(d["band22"], np.float64), b31=np.asarray(d["band31"], np.float64),
                b32=np.where(dn > 32767, np.nan, (dn - at["radiance_offsets"][11]) * at["radiance_scales"][11]), **{k: ang[k] for k in ANG})


def unir(a, b):
    """Dos gránulos seguidos del mismo satélite, uno debajo del otro: la costura deja de existir."""
    return {k: np.vstack([a[k], b[k]]) for k in a}


def recortar(G, volcan, km=RADIO_RECORTE_KM):
    g = R.grilla(volcan)
    with np.errstate(invalid="ignore"):
        f, c = np.nonzero(MV._haversine(G["lat_mxd03"], G["lon_mxd03"], g["centro_lat"], g["centro_lon"]) < km)
    if not len(f):
        return None
    w = (slice(f.min(), f.max() + 1), slice(c.min(), c.max() + 1))
    z = {k: v[w] for k, v in G.items()}
    z["linea"] = np.broadcast_to(np.arange(f.min(), f.max() + 1)[:, None], z["lat_mxd03"].shape)
    return z


def guardar(z, ruta, archivo):
    np.savez_compressed(ruta, lat_mxd03=z["lat_mxd03"], lon_mxd03=z["lon_mxd03"], linea=z["linea"].astype("i4"), archivo=archivo,
                        **{k: z[k].astype("f4") for k in ("b21", "b22", "b31", "b32") + ANG})


def procesar(o, G, carpeta_rec, archivo):
    """El recorte y los brazos de un objetivo. Una de cada diez pasadas lleva además la cifra de la vía de producción sobre el gránulo entero."""
    z = recortar(G, o["volcan"])
    if z is None:
        return {"brazos": None}
    guardar(z, carpeta_rec / f"n_{o['id']:05d}.npz", archivo)
    r = R.medir(z, o["volcan"]) or {"brazos": None}
    if o["id"] % 10 == 0:
        rad = {"MIR": R.merge_mir_bands(G["b21"], G["b22"], True), "TIR": G["b31"]}
        r["produccion"] = R.produccion(rad, G["lat_mxd03"], G["lon_mxd03"], {k: G[k] for k in ANG}, o["volcan"], o["sensor"])
    return r


def bajar(clave, tmp):
    """(L1B, geolocalización, marca Día o Noche del catálogo de NASA) del gránulo MOD021KM.A2026060.0135, versión 6.1."""
    import earthaccess
    from pipeline import fetch
    prod, dia, hm = clave.split(".")
    t = datetime.strptime(dia[1:] + hm, "%Y%j%H%M")
    r, cat = {}, None
    for p in (prod, prod.replace("021KM", "03")):
        gs = earthaccess.search_data(short_name=p, version="6.1", temporal=((t + timedelta(seconds=30)).isoformat(), (t + timedelta(minutes=4)).isoformat()), count=50)
        gs = [g for g in gs if any(re.search(rf"{p}\.{dia}\.{hm}\.061\.", str(u)) for u in g.data_links())]
        fs = fetch.download_granules(gs[:1], Path(tmp) / p) if gs else []
        if not fs:
            raise RuntimeError(f"sin {p} ({len(gs)} en CMR)")
        r[p[3:]] = fs[0]
        if p == prod:
            try:
                cat = gs[0]["umm"]["DataGranule"]["DayNightFlag"]
            except Exception:  # noqa: BLE001
                cat = None
    return r["021KM"], r["03"], cat


def main():
    from pipeline import fetch
    k, n, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    (out / "rec").mkdir(parents=True, exist_ok=True)
    por = {}
    for o in json.loads((AQUI / "objetivos.json").read_text(encoding="utf-8")):
        por.setdefault(o["granule"], []).append(o)
    mios, res, faltan = sorted(por)[k::n], {}, []
    fetch.auth()
    for i, clave in enumerate(mios):
        for intento in (1, 2):
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    l1b, geo, cat = bajar(clave, tmp)
                    G, m = leer_granulo(l1b, geo), dict(marcas(l1b), catalogo=cat)
                    for o in por[clave]:
                        res[o["id"]] = dict(procesar(o, G, out / "rec", Path(l1b).name), archivo=Path(l1b).name, marca=m)
                        if o.get("granule_antes"):   # la costura: el gránulo anterior y éste, unidos antes de interpolar
                            a1, a2, _ = bajar(o["granule_antes"], Path(tmp) / "antes")
                            z = recortar(unir(leer_granulo(a1, a2), G), o["volcan"])
                            guardar(z, out / "rec" / f"n_{o['id']:05d}_unidos.npz", Path(a1).name + "+" + Path(l1b).name)
                            res[o["id"]]["unidos"] = R.medir(z, o["volcan"])
                break
            except Exception as e:  # noqa: BLE001
                print("FALTA" if intento == 2 else "reintento", clave, type(e).__name__, str(e)[:200], flush=True)
                if intento == 2:
                    faltan.append(clave)
        if i % 10 == 0:
            print(i, "de", len(mios), clave, flush=True)
            (out / f"res_{k}.json").write_text(json.dumps(res), encoding="utf-8")
    (out / f"res_{k}.json").write_text(json.dumps(res), encoding="utf-8")
    (out / f"faltan_{k}.json").write_text(json.dumps(faltan), encoding="utf-8")
    print(len(mios) - len(faltan), "de", len(mios))
    return 1 if faltan else 0


if __name__ == "__main__":
    sys.exit(main())
