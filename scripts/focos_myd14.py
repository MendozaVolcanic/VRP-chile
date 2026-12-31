# ════════════════════════════════════════════════════════════════════
# FICHA SDA · focos_myd14.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Bajar de NASA la posición definitiva de los focos de incendio de Aqua, para rehacer la posición rápida de la historia.
# Lógica        : Baja de a uno los archivos MYD14 de una lista, lee los focos y escribe una tabla. Borra cada archivo al leerlo.
# Modelo/método : Lectura de datos. Sin aprendizaje automático. No detecta ni mide calor volcánico.
# Datos entrada : MYD14 definitivo (NASA LP DAAC, colección 6.1; la dirección la da el catálogo público CMR). SIN datos personales.
# Limitaciones  : Si NASA rechaza el permiso se detiene al primer rechazo y entrega lo que alcanzó, diciendo qué falta.
# Refs/datos    : tests/test_focos_myd14_s251.py; experiments/_s251_aqua_myd14/. Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""S251: tabla de focos definitivos de Aqua desde los MYD14 de NASA.

POR QUÉ. La posición rápida con que MIROVA midió Aqua se recupera restando dos anotaciones del mismo incendio: la de la versión
rápida (INPE la archiva) y la definitiva. Hasta 2025 la segunda está en los archivos públicos de FIRMS; la de 2026 todavía no, y sólo
la trae el MYD14, que pide el permiso de NASA. Es el mismo permiso del monitoreo en vivo: por eso una bajada a la vez, con pausa, y
un solo rechazo detiene todo. Insistir con el permiso rechazado bloquea la cuenta (A71).

Uso: EARTHDATA_TOKEN=... python scripts/focos_myd14.py --lista granulos.txt --salida DIR [--max N] [--pausa 2]
Salida: 0 todo; 3 falta algo; 2 NASA rechazó el permiso; 1 error de programa."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

# S254 POR QUÉ: MYD14 es un producto de LP DAAC. La primera corrida lo pidió a LAADS y NASA rechazó el permiso (2026-12-31); el
# catálogo público de NASA (CMR, sin permiso) da la dirección de cada archivo.
CATALOGO = "https://cmr.earthdata.nasa.gov/search/granules.umm_json?short_name=MYD14&version=061&provider=LPCLOUD&page_size=400"
# El único que recibe el permiso; desvía a un servidor de archivos con dirección firmada, que va sin él.
SERVIDORES = ("data.lpdaac.earthdatacloud.nasa.gov",)
PAT = re.compile(r"^A(\d{4})(\d{3})\.(\d{4})$")
BARRIDO_S = 1.4771                  # lo que demora una vuelta del espejo: diez líneas
CAMPOS = ("granulo", "hora_utc", "lat", "lon", "frp_mw", "confianza", "linea", "muestra")
HDF4 = b"\x0e\x03\x13\x01"


class Rechazo(Exception):
    """NASA no aceptó el permiso. No se reintenta."""


class NoDisponible(Exception):
    """El servidor no entregó el archivo (caído, lento, cortado). Se reintenta un poco y se sigue."""


def leer_lista(ruta) -> list[str]:
    g = [x.strip() for x in Path(ruta).read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
    malos = [x for x in g if not PAT.match(x)]
    if malos or not g:
        raise ValueError(f"lista vacía o con nombres que no son AAAAAAA.HHMM: {malos[:3]}")
    return list(dict.fromkeys(g))


def pedir(sesion, url, token=None):
    """Un GET. El permiso va sólo a SERVIDORES de NASA. Se reintenta lo que es claramente pasajero (sin conexión, 408 o 5xx) y lo que
    no está (404) queda como falta; TODO lo demás es un rechazo: ante una respuesta que no se entiende, no insistir con el permiso."""
    import requests
    for _ in range(4):                                       # NASA puede desviar de un servidor suyo a otro y de ahí a uno de archivos
        propio = urlparse(url).scheme == "https" and urlparse(url).netloc in SERVIDORES
        try:
            r = sesion.get(url, headers={"Authorization": f"Bearer {token}"} if token and propio else {}, timeout=(15, 90), allow_redirects=False)
        except requests.RequestException as e:
            raise NoDisponible(type(e).__name__) from None   # sin el texto: puede traer la dirección completa
        if r.is_redirect:
            url = urljoin(url, r.headers["Location"])
            if "urs.earthdata" in url or re.search(r"/(login|oauth)", urlparse(url).path):
                raise Rechazo("desvío a la pantalla de ingreso")
            continue
        if r.status_code in (404, 408) or r.status_code >= 500:
            raise NoDisponible(f"HTTP {r.status_code}")
        if r.status_code != 200:
            raise Rechazo(f"HTTP {r.status_code}")
        return r.content
    raise Rechazo("demasiados desvíos")


def direccion(sesion, granulo, listados, buscar) -> str:
    """La dirección del archivo según el catálogo público del día. El más nuevo si hay dos."""
    anio, dia, _ = PAT.match(granulo).groups()
    if (anio, dia) not in listados:
        f = datetime.strptime(anio + dia, "%Y%j").strftime("%Y-%m-%d")
        try:
            listados[anio, dia] = [u["URL"] for x in json.loads(buscar(f"{CATALOGO}&temporal={f}T00:00:00Z,{f}T23:59:59Z"))["items"]
                                   for u in x["umm"].get("RelatedUrls", []) if u.get("Type") == "GET DATA"]
        except (ValueError, KeyError, TypeError):
            raise NoDisponible("el catálogo respondió otra cosa") from None
    n = sorted((u.rsplit("/", 1)[1], u) for u in listados[anio, dia]
               if re.fullmatch(rf"MYD14\.{re.escape(granulo)}\.061\.\d{{13}}\.hdf", u.rsplit("/", 1)[1]))
    if not n:
        raise NoDisponible("no está en el catálogo del día")
    return n[-1][1]


def leer_focos(ruta, granulo) -> list[dict]:
    from pyhdf.SD import SD, SDC
    h = SD(str(ruta), SDC.READ)
    try:
        tablas = h.datasets()
        if "FP_latitude" not in tablas or 0 in tablas["FP_latitude"][1]:     # sin focos: no están o vienen vacías
            return []
        d = {k: h.select(k)[:].ravel() for k in ("FP_latitude", "FP_longitude", "FP_power", "FP_confidence", "FP_line", "FP_sample")}
    finally:
        h.end()
    t0 = datetime.strptime(granulo, "A%Y%j.%H%M")
    return [dict(zip(CAMPOS, (f"MYD14.{granulo}", (t0 + timedelta(seconds=int(ln) // 10 * BARRIDO_S)).strftime("%Y-%m-%dT%H:%M:%S"),
                              f"{la:.5f}", f"{lo:.5f}", f"{p:.3f}", int(c), int(ln), int(s))))
            for la, lo, p, c, ln, s in zip(*d.values())]


def bajar(lista, salida, token, sesion, pausa=2.0, intentos=3, max_fallas=5, dormir=time.sleep, leer=leer_focos, minutos_max=85.0,
          reloj=time.monotonic) -> int:
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    estado, filas, listados, corte, seguidas = {}, [], {}, None, 0

    def con_reintento(url, permiso=None):
        for i in range(intentos):
            dormir(pausa * (1 if i == 0 else 10 * i))
            try:
                return pedir(sesion, url, permiso)
            except NoDisponible as e:
                err = e
        raise err
    def escribir() -> int:
        """La tabla y el resumen con lo que hay. También a medio camino: si cancelan el trabajo no se pide todo de nuevo."""
        todos = {}
        for g in lista:
            todos[g] = estado.get(g, {"estado": "sin_intentar"})
        with gzip.open(salida / "focos_myd14.csv.gz", "wt", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
            w.writeheader()
            w.writerows(filas)
        listos = sum(e["estado"] == "listo" for e in todos.values())
        (salida / "resumen.json").write_text(json.dumps({
            "hecho_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "producto": "MYD14 061", "pedidos": len(lista), "listos": listos,
            "focos": len(filas), "corte": corte, "granulos": todos}, ensure_ascii=False, indent=1), encoding="utf-8")
        return listos
    t0 = reloj()
    for g in lista:
        if reloj() - t0 > minutos_max * 60:                 # GitHub mata el trabajo a los 100: antes hay que entregar
            corte = f"se acabó el tiempo ({minutos_max:g} minutos)"
            print(f"::error::se detiene: {corte}", flush=True)
            break
        try:
            url = direccion(sesion, g, listados, con_reintento)
            n = url.rsplit("/", 1)[1]
            b = con_reintento(url, token)
            if b[:4] != HDF4:
                raise Rechazo("llegó otra cosa en vez del archivo")      # la pantalla de ingreso o un aviso de permiso
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / n
                f.write_bytes(b)
                try:
                    x = leer(f, g)
                except Exception as e:  # noqa: BLE001
                    raise NoDisponible(f"no se pudo leer: {type(e).__name__}") from None
            filas += x
            estado[g] = {"estado": "listo", "archivo": n, "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b), "focos": len(x)}
            seguidas = 0
            if len(estado) % 20 == 0:
                escribir()
            print(f"{n}: {len(x)} focos", flush=True)
        except Rechazo as e:
            corte = f"NASA rechazó el permiso ({e})"
        except NoDisponible as e:
            estado[g] = {"estado": "falta", "motivo": str(e)}
            seguidas += 1
            print(f"FALTA {g}: {e}", flush=True)
            if seguidas >= max_fallas:
                corte = f"{seguidas} archivos seguidos sin entregar"
        if corte:
            print(f"::error::se detiene: {corte}", flush=True)
            break
    listos = escribir()
    print(f"{listos} de {len(lista)} archivos, {len(filas)} focos")
    return 2 if corte and corte.startswith("NASA") else 0 if listos == len(lista) else 3


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lista", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--max", type=int, default=0, help="sólo los primeros N (0: todos)")
    ap.add_argument("--pausa", type=float, default=2.0, help="segundos antes de cada petición")
    a = ap.parse_args(argv)
    token = (os.environ.get("EARTHDATA_TOKEN") or "").strip()
    if not token:
        print("::error::EARTHDATA_TOKEN vacío: no se pide nada a NASA")
        return 1
    if a.max < 0 or a.pausa < 1:
        ap.error("--max no puede ser negativo y --pausa parte en 1 segundo")
    lista = leer_lista(a.lista)
    import requests
    with requests.Session() as s:
        s.trust_env = False                 # sin .netrc: nunca usuario y clave
        return bajar(lista[:a.max or None], a.salida, token, s, a.pausa)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.exit(main())
