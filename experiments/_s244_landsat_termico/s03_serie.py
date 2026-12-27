"""Mide cada toma y escribe data/laboratorio_termico/<id>/serie.json con su veredicto.
Noche: Villarrica, recortes de nivel 1 de S232 (USGS M2M); Chillán, datos publicados del visor Chillan-Landsat-Termico (nivel 1)."""
from comun import *
import base64, json, glob, requests, concurrent.futures as cf
from swir.lector_landsat import temperatura_brillo
from swir.termico_landsat import juzgar, medir, radiancia_trad, reservas, texto_serie, una_por_paso
# Recortes nocturnos de S232 (.npz con b10, tr y hora). Sin la variable corta aquí: no se rehace la serie sin sus noches.
S232 = Path(os.environ["S232_RECORTES"])
MESES12 = "2025-12-28"
def dia(i, geo):
    out = []
    for f in sorted((TMP / "dia" / i).glob("*.npz")):
        a = np.load(f)
        tb = temperatura_brillo(radiancia_trad(a["trad"]), *a["k"]) - 273.15
        out.append(fila(f.stem, str(a["t"])[:19] + "Z", True, medir(tb, geo, True, a["qa"], tuple(a["sol"]))))
    return out
def fila(id_, t, d, m): return {"id": id_, "fecha_utc": t, "plataforma": "L" + id_[3], "dia": d, **m}
def noche_villarrica(geo):
    fs = {e["id"]: e["f"] for e in una_por_paso([dict(id=f.stem, f=f) for f in S232.glob("*.npz")])}
    out = []
    for k, f in fs.items():
        a = np.load(f); x0, y0, _, _ = grilla("villarrica_crater")
        dc, df = round((x0 - a["tr"][2]) / 30), round((a["tr"][5] - y0) / 30)
        assert (dc, df) == (0, 0), (dc, df)
        s = k.split("_")[3]
        out.append(fila(k, f"{s[:4]}-{s[4:6]}-{s[6:]}T{str(a['hora'])[:8]}Z", False, medir(a["b10"], geo, False)))
    return out
def noche_chillan(geo):
    from rasterio.transform import from_bounds, from_origin
    from rasterio.warp import reproject, Resampling
    j = json.loads((TMP / "chillan_visor/datos.json").read_text(encoding="utf-8")); (la0, lo0), (la1, lo1) = j["bounds"]
    T = Transformer.from_crs(4326, 3857, always_xy=True); a, b = T.transform(lo0, la0), T.transform(lo1, la1)
    org = from_bounds(*a, *b, j["ancho"], j["alto"]); x0, y0, _, _ = grilla("chillan_crater"); out = []
    for e in una_por_paso([dict(id=e["escena"], e=e) for e in j["escenas"] if e["tipo"] == "noche"]):
        e = e["e"]; t = np.frombuffer(base64.b64decode(e["temp"]), "<i2").reshape(j["alto"], j["ancho"]).astype("f4"); t[t == -32768] = np.nan
        d = np.full((LADO, LADO), np.nan, "f4")
        reproject(t / 10, d, src_transform=org, src_crs="EPSG:3857", dst_transform=from_origin(x0, y0, 30, 30), dst_crs=f"EPSG:{EPSG['chillan_crater']}",
                  src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.nearest)
        out.append(fila(e["escena"], f"{e['fecha']}T{e['hora']}:00Z", False, medir(d, geo, False)))
    return out
def noches_catalogo(i):
    f = TMP / f"noches_{i}.json"
    if not f.exists():
        ids = []
        for y in range(int(DESDE[:4]), int(HASTA[:4]) + 1):
            r = requests.post("https://landsatlook.usgs.gov/stac-server/search", json=dict(collections=["landsat-c2l1"], intersects=dict(type="Point", coordinates=[AREAS[i]["lon"], AREAS[i]["lat"]]),
                datetime=f"{max(DESDE, f'{y}-01-01')}T00:00:00Z/{min(HASTA, f'{y}-12-31')}T23:59:59Z", limit=1000), timeout=60).json()
            assert r["numberMatched"] == len(r["features"])
            ids += [e["id"] for e in r["features"] if e["id"][:4] in ("LC08", "LC09") and e["properties"]["view:sun_elevation"] < 0]
        f.write_text(json.dumps(ids))
    return [e["id"] for e in una_por_paso([dict(id=k) for k in json.loads(f.read_text())])]
def uno(i):
    geo = geometria(i)
    n = noche_villarrica(geo) if i[0] == "v" else noche_chillan(geo) if i[0] == "c" else []
    # Las noches que bajó el flujo termico-noches.yml sólo viven en la serie: rehacerla no las borra.
    f = RAIZ / "data/laboratorio_termico" / i / "serie.json"; leida = {t["id"] for t in n}
    n += [t for t in (json.loads(f.read_text(encoding="utf-8"))["tomas"] if f.exists() else []) if not t["dia"] and t["id"] not in leida]
    tomas = sorted(dia(i, geo) + n, key=lambda t: t["fecha_utc"])
    llave = lambda k: (k.split("_")[0], k.split("_")[3])
    hay = {llave(t["id"]) for t in n}
    # POR QUÉ se listan: una noche sin bajar no es una noche sin calor.
    sin = [f"{s[:4]}-{s[4:6]}-{s[6:]}" for s in (k.split("_")[3] for k in noches_catalogo(i) if llave(k) not in hay)]
    falta = [e['t'][:10] for e in una_por_paso(json.loads((TMP / f"stac_{i}.json").read_text())) if not (TMP / "dia" / i / f"{e['id']}.npz").exists()]
    a = AREAS[i]
    v = juzgar(tomas, DESDE, HASTA)
    s = dict(esquema="lab-termico-v1", area={k: a[k] for k in ("id", "volcan", "nombre", "lat", "lon", "radio_m")}, desde=DESDE, hasta=HASTA,
             controles_m=[[round(x - geo.cx), round(y - geo.cy), round(float(geo.z[k].mean()))] for (x, y), k in zip(geo.controles, geo.discos)],
             altura_crater_m=round(float(geo.z[geo.crater].mean())), veredicto=v, noches_sin_bajar=sin, dias_sin_leer=falta, tomas=tomas)
    s["reservas"] = reservas(s)
    d = RAIZ / "data/laboratorio_termico" / i; d.mkdir(parents=True, exist_ok=True)
    (d / "serie.json").write_text(texto_serie(s), encoding="utf-8", newline="\n")
    r = [f"== {i}: {len(tomas)} tomas, días sin leer {falta}, noches sin bajar {len(sin)} (últimos 12 meses {sum(x >= MESES12 for x in sin)})"]
    for p in v:
        for q in v[p]: r.append(f"  {p} {q}: total {sum(t['dia'] == (q == 'dia') and t['fecha_utc'] >= (MESES12 if p[0] == '1' else DESDE) for t in tomas)} {v[p][q]}")
    return "\n".join(r)
if __name__ == "__main__":
    ids = sys.argv[1:] or IDS
    with cf.ProcessPoolExecutor(2) as p: print("\n".join(p.map(uno, ids)))
