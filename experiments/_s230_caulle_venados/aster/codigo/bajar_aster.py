# -*- coding: utf-8 -*-
"""S231: baja el SKT (temperatura cinética) y su QA de los gránulos AST_08 nocturnos listados por CMR (PREREGISTRO_ASTER.md).
Token SÓLO desde C:\\Users\\nmend\\.earthdata_token (Bearer), nunca impreso; requests con trust_env=False para no leer el
_netrc con el par vencido (A71); en serie, una vez. Duplicados (mismo inicio de toma): queda el de producción más reciente.
Uso: python -I bajar_aster.py <lista.json de CMR> <carpeta_salida>"""
import io, json, os, sys, time
import requests
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
lista, out = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]
os.makedirs(out, exist_ok=True)
tok = open(os.path.expanduser("~/.earthdata_token"), encoding="utf-8").read().strip()


class Sesion(requests.Session):
    """Conserva el Bearer al redirigir sólo entre hosts de Earthdata (LP DAAC -> URS -> LP DAAC), como earthaccess; al
    S3 firmado va sin él (requests lo quita por defecto en todo cambio de host)."""
    def rebuild_auth(self, prep, resp):
        from urllib.parse import urlparse
        h = urlparse(prep.url).hostname or ""
        if h.endswith(("earthdata.nasa.gov", "earthdatacloud.nasa.gov")):
            prep.headers["Authorization"] = "Bearer " + tok
        else:
            prep.headers.pop("Authorization", None)


s = Sesion(); s.trust_env = False; s.headers["Authorization"] = "Bearer " + tok
por = {}
for g in lista:
    por.setdefault(g["time_start"], []).append(g)
elegidos = [sorted(v, key=lambda g: g["title"])[-1] for v in por.values()]
print(f"{len(lista)} gránulos, {len(elegidos)} tomas distintas", flush=True)
for g in sorted(elegidos, key=lambda g: g["time_start"]):
    for href in [l["href"] for l in g["links"] if l["href"].endswith(("_SKT.tif", "_SKT_QA_DataPlane.tif")) and l["href"].startswith("https")]:
        dest = os.path.join(out, href.rsplit("/", 1)[1])
        if os.path.exists(dest):
            continue
        r = s.get(href, timeout=180, allow_redirects=True)
        if "urs.earthdata.nasa.gov" in r.url or r.status_code != 200 or r.content[:4] not in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+"):
            from urllib.parse import urlparse
            print(f"FALLA {href.rsplit('/', 1)[1]}: HTTP {r.status_code}, termina en {urlparse(r.url).hostname}, "
                  f"{r.headers.get('content-type')}", flush=True)
            sys.exit(1)
        open(dest, "wb").write(r.content)
        print(f"ok {os.path.basename(dest)} {len(r.content) / 1e6:.2f} MB", flush=True)
        time.sleep(1)
