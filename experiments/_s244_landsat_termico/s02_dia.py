"""Tomas de día, nivel 2, desde Planetary Computer (sin cuenta): ST_TRAD y QA_PIXEL por ventana. Reanudable. Lo más nuevo primero."""
from comun import *
import json, requests, time, concurrent.futures as cf
from swir.lector_landsat import parsear_mtl
from swir.termico_landsat import una_por_paso
S = "https://planetarycomputer.microsoft.com/api/"; t0 = time.time(); MAX = float(sys.argv[1]) if len(sys.argv) > 1 else 50
def catalogo(i):
    f = TMP / f"stac_{i}.json"
    if f.exists(): return json.loads(f.read_text())
    out = []
    for y in range(int(DESDE[:4]), int(HASTA[:4]) + 1):
        r = requests.post(S + "stac/v1/search", json=dict(collections=["landsat-c2-l2"], intersects=dict(type="Point", coordinates=[AREAS[i]["lon"], AREAS[i]["lat"]]),
            datetime=f"{max(DESDE, f'{y}-01-01')}/{min(HASTA, f'{y}-12-31')}", limit=500, query={"platform": {"in": ["landsat-8", "landsat-9"]}}), timeout=60).json()
        assert not [l for l in r.get("links", []) if l["rel"] == "next"]
        out += [dict(id=e["id"], t=e["properties"]["datetime"], sol=[e["properties"]["view:sun_azimuth"], e["properties"]["view:sun_elevation"]],
                     trad=e["assets"]["trad"]["href"] if "trad" in e["assets"] else None, qa=e["assets"]["qa_pixel"]["href"], mtl=e["assets"]["mtl.json"]["href"]) for e in r["features"]]
    f.write_text(json.dumps(out)); return out
T = requests.get(S + "sas/v1/token/landsat-c2-l2", timeout=30).json()["token"]
def una(a):
    i, e = a; f = TMP / "dia" / i / f"{e['id']}.npz"
    if f.exists(): return "ya"
    if time.time() - t0 > MAX: return "pendiente"
    if not e["trad"]: return "sin térmico"
    try:
        # El MTL en texto: en las escenas de 2022 y 2023 el catálogo no tiene la copia en JSON (404).
        q = requests.get(e["mtl"].replace("MTL.json", "MTL.txt") + "?" + T, timeout=40); q.raise_for_status()
        m = parsear_mtl(q.text)["LEVEL1_THERMAL_CONSTANTS"]
        np.savez_compressed(f, trad=leer(e["trad"] + "?" + T, i, nodata=-9999), qa=leer(e["qa"] + "?" + T, i, nodata=1), sol=e["sol"], t=e["t"],
                            k=[float(m["K1_CONSTANT_BAND_10"]), float(m["K2_CONSTANT_BAND_10"])])
        return "guardada"
    except Exception as x: return "error " + type(x).__name__
J = []
for i in IDS:
    (TMP / "dia" / i).mkdir(parents=True, exist_ok=True)
    c = una_por_paso(catalogo(i)); print(i, len(c), "pasadas de día"); J += [(i, e) for e in c]
J.sort(key=lambda a: a[1]["t"], reverse=True)
from collections import Counter
with cf.ThreadPoolExecutor(8) as p: print(Counter(p.map(una, J)), round(time.time() - t0), "s")
