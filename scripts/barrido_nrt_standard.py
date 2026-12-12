# -*- coding: utf-8 -*-
# FICHA SDA (Resolución CPLT N°372). Nombre: selector del barrido semanal de records NRT a Standard.
# Propósito      : encontrar los records publicados que siguen con el L1B provisorio (NRT) de NASA cuando el NRT ya no
#                  vuelve a esa fecha, y decir cuáles ya tienen el Standard en el catálogo de NASA (CMR).
# Lógica         : un record se elige si es `product_version: nrt`, su pasada tiene de 9 a 90 días y no tiene
#                  `standard_alternativo`; los NRT de más de 90 días se avisan y no se barren. Con --cmr se pregunta a CMR, con el short_name y la versión del Standard de
#                  pipeline/fetch.py y la misma caja del volcán que fetch, si existe el archivo Standard de esa misma
#                  pasada (plataforma y minuto); si existe pero no toca la caja, el record es de «borde» y se avisa
#                  sin barrerlo. Arma la matriz por carpeta y volcán para .github/workflows/barrido-nrt-standard.yml.
# Datos entrada  : data/mirova_equivalent/*.json, data/sombra_34/*.json y volcanoes.yaml (posición y radius_km de
#                  cada volcán, para la caja); el catálogo público de CMR. SIN datos
#                  personales.
# Salida         : una lista en pantalla y, a pedido, un JSON y la matriz del workflow. No escribe en data/.
# Responsable    : Nicolás Mendoza (SERNAGEOMIN). Barrido semanal aprobado por Nicolás el 2026-12-11 (S220).
"""Selector del barrido semanal de records NRT a Standard (S220).

POR QUÉ. Cada pasada se publica primero con el L1B provisorio (NRT) de NASA; días después llega el Standard, con la
calibración y la geolocalización definitivas. `pipeline/store.py` cambia el record provisorio por el definitivo sólo
cuando una corrida vuelve a procesar la pasada, y el NRT (nrt.yml) y la sombra diaria (sombra-34.yml) vuelven sólo a hoy
y los 7 días anteriores (`scripts/run_pipeline.py::default_date_window`). El barrido de huecos (barrido-huecos.yml)
salta toda pasada que ya tiene record. Si el Standard llega después de esos 8 días, nada vuelve y el record queda
provisorio para siempre: 44 records MODIS de noviembre en los 11 (#1296 los pasó a mano) y 92 en la sombra al
2026-12-11.

POR QUÉ 9 DÍAS. El record sale de la ventana del NRT al cumplir 8 días; 9 deja un día de margen para que el barrido no
toque nunca una fecha que el NRT todavía procesa (las dos corridas escriben el mismo JSON) y coincide con el borde del
barrido de huecos. No hace falta esperar más: en los records Standard publicados desde el 2026-09-01, la hora de
producción del archivo Standard (en su nombre) llega hasta 9,5 días después de la pasada en VIIRS y 4,7 en MODIS, y
el congelamiento de CMR del 2026-11-26 escondió Standard ya producidos más de 7 días; por eso se confirma en CMR en
vez de fijar una espera, y lo que todavía no está se intenta la semana siguiente.

POR QUÉ UN TOPE DE 90 DÍAS (verificador limpio de #1303, g1). store.py también rehúsa el Standard, sin escribir
`standard_alternativo`, cuando la escena Standard no está medida sobre una alerta NRT medida (R8FU-101) o cuando
bajaría de la vía a K (R8FU-114). Ese record sigue NRT y sin marca, así que sin tope se elegiría y se bajaría cada
semana para siempre. Se eligió un tope de edad y no un archivo de estado con los intentos: no agrega un tercer escritor
a archivos que ya escriben el NRT y el barrido (cada entrada de la matriz sube un solo JSON), no necesita tocar store.py
y no hay estado que pueda quedar desfasado del record. 90 días son 12 miércoles: aun con el cron de GitHub entregando
una parte de los disparos, una pasada recibe varios intentos, y un rehusado cuesta a lo más 12 descargas. El Standard
más tardío medido se produjo a 9,5 días de la pasada, así que el tope no deja fuera ningún Standard por llegar. Los NRT de
más de 90 días no desaparecen: el selector los lista con un aviso y el workflow cuenta en su resumen los reemplazos
que store.py rehusó.

POR QUÉ LA CAJA DEL VOLCÁN (S220, arreglo menor). fetch busca los gránulos con la caja `lon ± radius_km/111,
lat ± radius_km/111` (pipeline/fetch.py::_buscar_en_cmr) y después exige el mismo minuto. Sin caja, el selector daba por
«Standard en CMR» un archivo que fetch nunca baja porque no toca el volcán. Pasa cuando el volcán queda en la costura
entre dos gránulos de 6 minutos: el polígono del gránulo NRT tocó la caja y el del Standard del mismo minuto no. Caso
real: Mentolat, VIIRS_NOAA21_750 del 2026-11-27 06:00 (gránulo VJ202MOD_NRT.A2026331.0600, escena inválida con la grilla
sin datos); el Standard de las 06:00 no toca la caja y la pasada ya tiene su record Standard de las 05:54. Ese record
NRT se deja como está (es una escena inválida de 0 MW y quitarlo es tarea de store.py, regla A45): el selector lo marca
«borde», lo avisa con el record Standard vecino y no lo pone en la matriz. Al pasar los 90 días cae en el aviso del tope.

QUÉ NO SE ELIGE. Un record con `standard_alternativo`: su Standard ya se procesó y store.py lo rehusó porque daba vuelta
la alerta que MIROVA publicó (R8FU-103); volver a bajarlo no cambiaría nada. Un record Standard, uno sin etiqueta o uno
sin sensor, nunca.

Sólo biblioteca estándar y pyyaml: el job de selección no instala earthaccess ni lee credenciales (CMR es público).
Uso:
    python scripts/barrido_nrt_standard.py [--cmr] [--carpeta sombra_34] [--salida-json x.json] [--matriz-github]
Prueba: tests/test_barrido_nrt_standard_s220.py.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

DIAS_MIN = 9
DIAS_MAX = 90   # tope de edad: ver «POR QUÉ UN TOPE DE 90 DÍAS» arriba
# Carpeta de data/ -> perfil que la escribe (data_subdir del perfil; la prueba lo exige).
CARPETAS = {"mirova_equivalent": "mirova_equivalent", "sombra_34": "sombra_34"}

# Plataforma del record -> clave del L1B en pipeline/fetch.py::PRODUCTS (la misma tabla de fetch_for_volcano).
_CLAVE_L1B = {"MODIS_TERRA": "MODIS_TERRA_L1B", "MODIS_AQUA": "MODIS_AQUA_L1B",
              "VIIRS_SNPP": "VIIRS_SNPP_L1B", "VIIRS_NOAA20": "VIIRS_NOAA20_L1B", "VIIRS_NOAA21": "VIIRS_NOAA21_L1B",
              "VIIRS_SNPP_750": "VIIRS_SNPP_MOD_L1B", "VIIRS_NOAA20_750": "VIIRS_NOAA20_MOD_L1B",
              "VIIRS_NOAA21_750": "VIIRS_NOAA21_MOD_L1B"}
_PAT_MINUTO = re.compile(r"\.A(\d{4})(\d{3})\.(\d{2})(\d{2})\.")
CMR_URL = "https://cmr.earthdata.nasa.gov/search/granules.umm_json"
RADIO_POR_DEFECTO_KM = 30   # el de pipeline/fetch.py::fetch_for_volcano si el volcán no trae radius_km
VECINO_MAX_MIN = 10         # un record Standard del mismo sensor a 10 minutos o menos es la misma pasada (gránulo de 6)


def hoy_utc() -> date:
    return datetime.now(timezone.utc).date()


def _fecha(dt_utc: str) -> date:
    return datetime.strptime(dt_utc[:10], "%Y-%m-%d").date()


def _nrt_pendiente(r: dict) -> bool:
    return r.get("product_version") == "nrt" and bool(r.get("sensor")) and not r.get("standard_alternativo")


def es_objetivo(r: dict, hoy: date, dias_min: int = DIAS_MIN, dias_max: int = DIAS_MAX) -> bool:
    """True si el record es NRT, de `dias_min` a `dias_max` días y sin Standard ya evaluado."""
    try:
        return _nrt_pendiente(r) and dias_min <= (hoy - _fecha(r["datetime_utc"])).days <= dias_max
    except (KeyError, TypeError, ValueError):
        return False


def fuera_del_tope(r: dict, hoy: date, dias_max: int = DIAS_MAX) -> bool:
    """True si el record sería objetivo salvo por pasar el tope de edad: se avisa, no se barre."""
    try:
        return _nrt_pendiente(r) and (hoy - _fecha(r["datetime_utc"])).days > dias_max
    except (KeyError, TypeError, ValueError):
        return False


def claves_objetivo(records: list, hoy: date, dias_min: int = DIAS_MIN, dias_max: int = DIAS_MAX) -> set:
    """Las pasadas a pasar a Standard, como (sensor, datetime_utc): la clave con que store.py deduplica."""
    return {(r["sensor"], r["datetime_utc"]) for r in records if es_objetivo(r, hoy, dias_min, dias_max)}


def _products_de_fetch() -> dict:
    """PRODUCTS de pipeline/fetch.py leído como literal (sin importar fetch, que carga earthaccess y el .env)."""
    arbol = ast.parse((RAIZ / "pipeline" / "fetch.py").read_text(encoding="utf-8"))
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign) and any(getattr(t, "id", None) == "PRODUCTS" for t in nodo.targets):
            return ast.literal_eval(nodo.value)
    raise RuntimeError("PRODUCTS no está en pipeline/fetch.py")


def producto_standard(sensor: str) -> tuple:
    """(short_name, [versiones]) del L1B Standard de la plataforma, como lo pide fetch (nunca la colección NRT)."""
    p = _products_de_fetch()[_CLAVE_L1B[sensor]]
    return p["short_name"], list(p["versions"]) if "versions" in p else [p["version"]]


def minuto_de_nombre(nombre: str) -> str | None:
    """«AAAA-MM-DD HH:MM» de inicio de la pasada, desde A<año><día>.<hhmm> (como fetch._minuto_granulo)."""
    m = _PAT_MINUTO.search(nombre or "")
    if not m:
        return None
    anio, dia, hh, mi = (int(x) for x in m.groups())
    return (datetime(anio, 1, 1) + timedelta(days=dia - 1, hours=hh, minutes=mi)).strftime("%Y-%m-%d %H:%M")


def _nombre(item: dict) -> str:
    umm = item.get("umm") or {}
    for i in (umm.get("DataGranule") or {}).get("Identifiers") or []:
        if i.get("IdentifierType") == "ProducerGranuleId" and i.get("Identifier"):
            return str(i["Identifier"])
    return str(umm.get("GranuleUR") or "")


def caja_de_volcan(nombre: str, archivo: Path | None = None):
    """(oeste, sur, este, norte) con que fetch busca los gránulos del volcán (pipeline/fetch.py::_buscar_en_cmr);
    None si el volcán no está en volcanoes.yaml."""
    import yaml
    datos = yaml.safe_load((archivo or RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))
    for v in datos.get("volcanoes") or []:
        if v.get("name") == nombre:
            d = v.get("radius_km", RADIO_POR_DEFECTO_KM) / 111.0
            return (v["lon"] - d, v["lat"] - d, v["lon"] + d, v["lat"] + d)
    return None


def _consultar_cmr(params: dict) -> dict:
    url = CMR_URL + "?" + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, headers={"User-Agent": "vrp-chile-barrido-nrt"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def standard_en_cmr(sensor: str, dt_utc: str, consultar=_consultar_cmr, caja=None):
    """True si CMR tiene el archivo Standard de esa pasada (dentro de `caja`, si se da); False si no; None si la
    consulta falló (SIN DATO)."""
    short_name, versiones = producto_standard(sensor)
    t = datetime.strptime(dt_utc, "%Y-%m-%d %H:%M")
    params = {"short_name": short_name, "version[]": versiones, "page_size": 50,
              "temporal": f"{t:%Y-%m-%dT%H:%M}:00Z,{t:%Y-%m-%dT%H:%M}:59Z"}
    if caja is not None:
        params["bounding_box"] = ",".join(str(round(x, 6)) for x in caja)
    try:
        items = consultar(params).get("items") or []
    except Exception as e:  # red, HTTP, JSON: no se sabe, y no se inventa
        print(f"  CMR sin respuesta para {sensor} {dt_utc}: {type(e).__name__}: {str(e)[:120]}")
        return None
    for it in items:
        n = _nombre(it)
        if minuto_de_nombre(n) == dt_utc and "_NRT" not in n and ".NRT." not in n:
            return True
    return False


def estado_standard(sensor: str, dt_utc: str, caja, consultar=None):
    """Lo que fetch encontraría: True (el Standard de esa pasada toca la caja del volcán), «borde» (existe, pero no
    toca la caja: fetch nunca lo baja), False (no está) o None (CMR no respondió). Sin caja, como antes."""
    consultar = consultar or _consultar_cmr
    if caja is None:
        return standard_en_cmr(sensor, dt_utc, consultar)
    r = standard_en_cmr(sensor, dt_utc, consultar, caja=caja)
    if r is not False:
        return r
    return "borde" if standard_en_cmr(sensor, dt_utc, consultar) is True else False


def _vecino_standard(recs: list, r: dict):
    """La pasada de un record Standard del mismo sensor a VECINO_MAX_MIN minutos o menos (otro minuto), o None."""
    t = datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M")
    for o in recs:
        if o.get("sensor") == r["sensor"] and o.get("product_version") == "standard" and o is not r:
            try:
                dt = abs((datetime.strptime(o["datetime_utc"], "%Y-%m-%d %H:%M") - t).total_seconds()) / 60
            except (KeyError, TypeError, ValueError):
                continue
            if 0 < dt <= VECINO_MAX_MIN:
                return o["datetime_utc"]
    return None


def elegir(raiz: Path, carpetas, hoy: date, dias_min: int = DIAS_MIN, dias_max: int = DIAS_MAX,
           fuera: list | None = None) -> list:
    """Los records objetivo de cada carpeta, ordenados por carpeta, volcán y pasada. Si se pasa `fuera`, se le
    agregan los NRT pendientes de más de `dias_max` días."""
    salida = []
    for carpeta in carpetas:
        for f in sorted((raiz / "data" / carpeta).glob("*.json")):
            try:
                recs = json.loads(f.read_text(encoding="utf-8")).get("records") or []
            except (OSError, ValueError, AttributeError) as e:
                print(f"::warning::no se pudo leer {f}: {e}")
                continue
            for r in recs:
                if fuera is not None and fuera_del_tope(r, hoy, dias_max):
                    fuera.append({"carpeta": carpeta, "volcan": f.stem, "sensor": r["sensor"],
                                  "datetime_utc": r["datetime_utc"], "dias": (hoy - _fecha(r["datetime_utc"])).days})
                if es_objetivo(r, hoy, dias_min, dias_max):
                    salida.append({"carpeta": carpeta, "volcan": f.stem, "sensor": r["sensor"],
                                   "datetime_utc": r["datetime_utc"], "granule": r.get("granule"),
                                   "dias": (hoy - _fecha(r["datetime_utc"])).days,
                                   "vecino_standard": _vecino_standard(recs, r)})
    return sorted(salida, key=lambda e: (e["carpeta"], e["volcan"], e["datetime_utc"], e["sensor"]))


def armar_matriz(elegidos: list) -> list:
    """Una entrada por carpeta y volcán con al menos una pasada cuyo Standard no se descartó (True o SIN DATO; no
    False ni «borde», que fetch no bajaría), con el rango de fechas. Fuera del rango no se baja nada, y dentro sólo las pasadas objetivo (fetch, --solo-nrt-a-standard)."""
    rango = {}
    for e in elegidos:
        if e.get("standard_cmr") not in (True, None):
            continue
        k = (e["carpeta"], e["volcan"])
        d = e["datetime_utc"][:10]
        ini, fin = rango.get(k, (d, d))
        rango[k] = (min(ini, d), max(fin, d))
    return [{"carpeta": c, "perfil": CARPETAS[c], "volcano": v, "inicio": ini, "fin": fin}
            for (c, v), (ini, fin) in sorted(rango.items())]


def _resumen(elegidos: list, con_cmr: bool, dias_min: int = DIAS_MIN, dias_max: int = DIAS_MAX) -> str:
    filas = {}
    for e in elegidos:
        k = (e["carpeta"], e["sensor"])
        f = filas.setdefault(k, {"nrt_viejos": 0, "standard_en_cmr": 0, "sin_standard": 0, "sin_dato": 0, "borde": 0})
        f["nrt_viejos"] += 1
        if con_cmr:
            f[{True: "standard_en_cmr", False: "sin_standard", None: "sin_dato", "borde": "borde"}[
                e.get("standard_cmr")]] += 1
    lineas = [f"| carpeta | sensor | NRT de {dias_min} a {dias_max} días | Standard en CMR | aún sin Standard | CMR sin dato "
              f"| Standard sin tocar el volcán (borde) |",
              "|---|---|---|---|---|---|---|"]
    for (c, s), f in sorted(filas.items()):
        cols = [f["standard_en_cmr"], f["sin_standard"], f["sin_dato"], f["borde"]] if con_cmr else ["-"] * 4
        lineas.append(f"| {c} | {s} | {f['nrt_viejos']} | " + " | ".join(str(x) for x in cols) + " |")
    cols = ("standard_en_cmr", "sin_standard", "sin_dato", "borde")
    lineas.append(f"| total | | {len(elegidos)} | " + (" | ".join(str(sum(f[c] for f in filas.values())) for c in cols)
                                                      if con_cmr else "- | - | - | -") + " |")
    return "\n".join(lineas)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--raiz", default=str(RAIZ))
    ap.add_argument("--carpeta", action="append", choices=sorted(CARPETAS), help="por defecto, todas")
    ap.add_argument("--dias-min", type=int, default=DIAS_MIN)
    ap.add_argument("--dias-max", type=int, default=DIAS_MAX)
    ap.add_argument("--hoy", help="AAAA-MM-DD (UTC); por defecto, hoy")
    ap.add_argument("--cmr", action="store_true", help="confirmar en CMR que el Standard de cada pasada existe")
    ap.add_argument("--salida-json")
    ap.add_argument("--matriz-github", action="store_true", help="escribe matriz= y hay= en $GITHUB_OUTPUT")
    a = ap.parse_args(argv)
    hoy = datetime.strptime(a.hoy, "%Y-%m-%d").date() if a.hoy else hoy_utc()
    fuera = []
    elegidos = elegir(Path(a.raiz), a.carpeta or sorted(CARPETAS), hoy, a.dias_min, a.dias_max, fuera)
    if a.cmr:
        cache, cajas = {}, {}
        for e in elegidos:
            if e["volcan"] not in cajas:
                cajas[e["volcan"]] = caja_de_volcan(e["volcan"])
                if cajas[e["volcan"]] is None:
                    print(f"::warning::{e['volcan']} no está en volcanoes.yaml: su Standard se confirma sin caja")
            k = (e["sensor"], e["datetime_utc"], cajas[e["volcan"]])
            if k not in cache:   # el mismo volcán y pasada en las dos carpetas: una consulta
                cache[k] = estado_standard(*k, consultar=_consultar_cmr)
            e["standard_cmr"] = cache[k]
    matriz = armar_matriz(elegidos)
    print(f"Hoy (UTC) {hoy}; records NRT de {a.dias_min} a {a.dias_max} días, sin standard_alternativo:")
    tabla = _resumen(elegidos, a.cmr, a.dias_min, a.dias_max)
    print(tabla)
    for e in elegidos:
        print(f"  {e['carpeta']}/{e['volcan']} {e['sensor']} {e['datetime_utc']} ({e['dias']} d) "
              f"standard_cmr={e.get('standard_cmr', '-')}")
    print(f"Matriz: {len(matriz)} entradas (carpeta y volcán)")
    borde = [e for e in elegidos if e.get("standard_cmr") == "borde"]
    if borde:
        print(f"::notice::{len(borde)} records NRT de borde no se barren: el Standard de su minuto existe en CMR pero no "
              f"toca la caja del volcán, así que fetch nunca lo baja (el volcán quedó en la costura entre dos gránulos)")
        for e in borde:
            vecino = (f"la pasada ya tiene record Standard a las {e['vecino_standard']}" if e.get("vecino_standard")
                      else "sin record Standard vecino: revisar a mano")
            print(f"  borde: {e['carpeta']}/{e['volcan']} {e['sensor']} {e['datetime_utc']} ({e['dias']} d); {vecino}")
    if fuera:
        print(f"::warning::{len(fuera)} records NRT de más de {a.dias_max} días no se barren (tope de edad); "
              f"revisarlos a mano: el Standard nunca llegó o store.py lo rehúsa")
        for e in fuera:
            print(f"  fuera del tope: {e['carpeta']}/{e['volcan']} {e['sensor']} {e['datetime_utc']} ({e['dias']} d)")
    if a.salida_json:
        Path(a.salida_json).write_text(json.dumps({"hoy": str(hoy), "dias_min": a.dias_min, "dias_max": a.dias_max,
                                                   "cmr": a.cmr, "elegidos": elegidos, "matriz": matriz,
                                                   "fuera_del_tope": fuera},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
    if a.matriz_github:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"matriz={json.dumps(matriz)}\nhay={'true' if matriz else 'false'}\n")
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write(f"## Barrido NRT a Standard ({hoy})\n\n{tabla}\n\nMatriz: {len(matriz)} entradas. "
                        f"NRT de más de {a.dias_max} días, fuera del barrido: {len(fuera)}.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
