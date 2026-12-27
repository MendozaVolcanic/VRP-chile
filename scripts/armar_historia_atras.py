# -*- coding: utf-8 -*-
"""FICHA (Resolución CPLT N°372). Arma data/historia_atras/<Volcan>/<año>.json.gz desde los trozos del reproceso (S242).
No detecta ni cambia potencias: junta lo que la vía «código MIROVA» ya calculó.

POR QUÉ. Para saber si una noche es rara en un volcán hay que conocer sus años anteriores, con erupciones y con calma.
Lo publicado empieza el 2025-02-15; hacia atrás se reprocesa un año por vuelta (aprobado por Nicolás el 2026-12-27). Va
comprimido y un archivo por año porque en JSON con sangría un volcán ocupa 14 a 18 MB por 20 meses, y así el tablero
baja sólo el año que alguien pide. Se lee desde el repo, no desde Pages (techo de 1 GB del sitio).

REGLAS, y por qué:
- Las de unir_trozos.py (S180): intento más alto, sólo la ventana del trozo, clave repetida se rehúsa, sólo el perfil
  del reproceso. Además, todo record con la marca de la vía: uno de la guardia mezclaría dos detectores en la serie.
- El año de la pasada (UTC) decide su archivo. Nada desde el 2025-02-15: eso ya está publicado.
- Con un archivo que ya existe gana lo que ya estaba: lo publicado no cambia porque alguien repita una vuelta.
- La clase cumbre o lejana de los volcanes con radio propio (los 11) se mide desde el centro de la grilla de MIROVA. El
  perfil del reproceso la mide desde el cráter, y lo publicado, desde el centro (S216, S231): sin este paso la serie
  tendría dos reglas y el mismo foco cambiaría de lado al cruzar el 2025-02-15. Es el cálculo de
  experiments/_s231_clase/reclasificar.py; la detección, la potencia y la posición no cambian.
- Todo o nada: se arma y revisa todo en memoria, y si falla una escritura se deshacen las demás.

Uso (ensayo si no va --aplicar):
    python scripts/armar_historia_atras.py <dir_run> [<dir_run> ...] --informe informe.json [--aplicar]
Cada <dir_run> es la carpeta de `gh run download`, con trozo-<V>-<i>-<a>_<b>-intento-<n>/<V>.json.
Prueba: tests/test_historia_atras_armado_s242.py
"""
from __future__ import annotations

import argparse
import functools
import gzip
import importlib.util
import io
import json
import math
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CORTE = "2025-02-15"   # primer día ya publicado; el tablero usa el mismo (frontend/historia_atras.js)
ORIGEN_CENTRO = "centro_grilla_x0y0"
_FECHA = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d$")

_spec = importlib.util.spec_from_file_location(
    "unir_trozos_s180", RAIZ / "experiments" / "_s180_reemplazo_via" / "unir_trozos.py")
U = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(U)
Rehusado = U.Rehusado


def satelite(sensor) -> str:
    """MODIS_AQUA -> AQUA, VIIRS_NOAA20_750 -> NOAA20."""
    return str(sensor or "").replace("_750", "").split("_", 1)[-1]


@functools.lru_cache(maxsize=None)
def _geometria(v: str):
    """(epsg, x0, y0, radio de la cumbre en km) o None si el volcán no tiene radio propio."""
    import yaml
    vol = {x["name"]: x for x in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
    if v not in vol:
        raise Rehusado(f"REHUSADO: {v} no está en volcanoes.yaml")
    if vol[v].get("inner_radius_km") is None:
        return None
    g = yaml.safe_load((RAIZ / "pipeline" / "grillas_mirova.yaml").read_text(encoding="utf-8"))["volcanes"][v]
    return g["epsg"], float(g["x0"]), float(g["y0"]), float(vol[v]["inner_radius_km"])


def clase_desde_centro(v: str, records: list[dict]) -> int:
    """Rehace la clase desde el centro de MIROVA en los records que no la traen así. Devuelve cuántos cambian de clase."""
    geo = _geometria(v)
    if geo is None:
        return 0
    from pyproj import Transformer
    epsg, x0, y0, radio = geo
    ida = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    olon, olat = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True).transform(x0, y0)

    def dist(lat, lon):
        x, y = ida.transform(lon, lat)
        return math.hypot(x - x0, y - y0) / 1000.0

    cambian = 0
    for r in records:
        pc = r.get("primary_cluster") or {}
        if r.get("distance_class") not in ("summit", "far") or pc.get("centroid_lat") is None or r.get("origen_dist_clase"):
            continue
        pc["centroid_dist_vent_km"] = pc.get("centroid_dist_km")
        pc["centroid_dist_km"] = round(dist(pc["centroid_lat"], pc["centroid_lon"]), 3)
        clase = "summit" if pc["centroid_dist_km"] <= radio else "far"
        cambian += clase != r["distance_class"]
        r["distance_class"] = clase
        r["origen_dist_clase"] = ORIGEN_CENTRO
        r["origen_clase_lat"], r["origen_clase_lon"] = round(olat, 5), round(olon, 5)
        for p in r.get("anomaly_pixels") or []:
            p["dist_clase_km"] = round(dist(p["lat"], p["lon"]), 2)
    return cambian


def comprimir(store: dict) -> bytes:
    """JSON compacto en gzip con mtime 0: el mismo contenido da los mismos bytes."""
    b = io.BytesIO()
    with gzip.GzipFile(fileobj=b, mode="wb", mtime=0, compresslevel=9, filename="") as g:
        g.write(json.dumps(store, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    return b.getvalue()


def _leer_existente(ruta: Path, v: str, anio: int) -> dict | None:
    if not ruta.exists():
        return None
    try:
        s = json.loads(gzip.decompress(ruta.read_bytes()))
        ok = s["volcano"] == v and s["anio"] == anio and s["perfil"] == U.PERFIL and isinstance(s["records"], list)
    except (OSError, EOFError, ValueError, KeyError, TypeError) as e:
        raise Rehusado(f"REHUSADO: {ruta} no se puede leer ({e})") from e
    if not ok:
        raise Rehusado(f"REHUSADO: {ruta} no es de {v} {anio} con el perfil {U.PERFIL}")
    return s


def _clave(r):
    return r["datetime_utc"], r["sensor"]


def _dias_sin_pasadas(dias: list[str]) -> list[str]:
    a, b = date.fromisoformat(dias[0]), date.fromisoformat(dias[-1])
    todos = {(a + timedelta(n)).isoformat() for n in range((b - a).days + 1)}
    return sorted(todos - set(dias))


def armar(dirs: list[Path], salida: Path) -> tuple[dict, dict]:
    """({ruta: bytes} sólo de lo que cambia, informe). No escribe."""
    stores, inf_union = U.unir(dirs)
    if not stores:
        raise Rehusado("REHUSADO: no hay ningún trozo en esas carpetas")
    escribir, informe = {}, {"corte": CORTE, "volcanes": {}}
    for v, s in stores.items():
        for r in s["records"]:
            quien = f"{v} {r.get('datetime_utc')} {r.get('sensor')}"
            if not _FECHA.match(r.get("datetime_utc") or "") or not r.get("sensor"):
                raise Rehusado(f"REHUSADO: {quien}: fecha o sensor con otra forma")
            if r.get("via_codigo_mirova") is not True:
                raise Rehusado(f"REHUSADO: {quien}: sin la marca de la vía")
            if r["datetime_utc"] >= CORTE:
                raise Rehusado(f"REHUSADO: {quien}: desde el {CORTE} ya está publicado")
        i = inf_union["volcanes"][v]
        inf_v = informe["volcanes"][v] = {k: i[k] for k in ("trozos", "desde", "hasta", "dias", "huecos", "fuera_de_ventana")}
        inf_v["cambian_de_clase"] = clase_desde_centro(v, s["records"])
        inf_v["anios"] = {}
        for anio in sorted({int(r["datetime_utc"][:4]) for r in s["records"]}):
            ruta = salida / v / f"{anio}.json.gz"
            nuevos = {_clave(r): r for r in s["records"] if int(r["datetime_utc"][:4]) == anio}
            viejo = _leer_existente(ruta, v, anio)
            estaban = {_clave(r): r for r in (viejo or {}).get("records", [])}
            todo = {**nuevos, **estaban}   # gana lo que ya estaba
            recs = [todo[k] for k in sorted(todo)]
            store = {"volcano": v, "perfil": U.PERFIL, "anio": anio,
                     "satelites": sorted({satelite(r["sensor"]) for r in recs}), "records": recs}
            datos = comprimir(store)
            if store != viejo:
                escribir[ruta] = datos
            dias = sorted({k[0][:10] for k in todo})
            inf_v["anios"][str(anio)] = {
                "total": len(recs), "nuevos": len(nuevos.keys() - estaban.keys()), "ya_estaban": len(nuevos.keys() & estaban.keys()),
                "satelites": store["satelites"], "dias_con_pasadas": len(dias), "dias_sin_pasadas": _dias_sin_pasadas(dias),
                "con_potencia": sum(1 for r in recs if (r.get("vrp_mw") or 0) > 0), "bytes": len(datos)}
    return escribir, informe


def escribir_todo(escribir: dict) -> None:
    """Todo o nada: primero los temporales, después los cambios de nombre; si uno falla, se vuelve atrás."""
    antes = {p: (p.read_bytes() if p.exists() else None) for p in escribir}
    tmps = {p: p.with_name(p.name + ".tmp") for p in escribir}
    hechos = []
    try:
        for p, datos in escribir.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            tmps[p].write_bytes(datos)
        for p in escribir:
            os.replace(tmps[p], p)
            hechos.append(p)
    except BaseException:
        for p in hechos:
            if antes[p] is None:
                p.unlink()
            else:
                p.write_bytes(antes[p])
        raise
    finally:
        for t in tmps.values():
            t.unlink(missing_ok=True)


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--salida", default=str(RAIZ / "data" / "historia_atras"))
    ap.add_argument("--informe", required=True)
    ap.add_argument("--aplicar", action="store_true")
    a = ap.parse_args(argv)
    try:
        escribir, inf = armar([Path(x) for x in a.runs], Path(a.salida))
    except Rehusado as e:
        print(e, file=sys.stderr)
        return 2
    if a.aplicar:
        escribir_todo(escribir)
    inf["aplicado"] = a.aplicar
    inf["archivos_que_cambian"] = len(escribir)
    for v, i in inf["volcanes"].items():
        print(f"{v}: {i['desde']} a {i['hasta']}, {i['dias']} días, {len(i['huecos'])} huecos, "
              f"{i['cambian_de_clase']} cambian de clase")
        for anio, x in i["anios"].items():
            print(f"  {anio}: {x['total']} pasadas ({x['nuevos']} nuevas, {x['ya_estaban']} ya estaban), "
                  f"{x['con_potencia']} con potencia, {len(x['dias_sin_pasadas'])} días sin pasadas, {x['bytes'] / 1e6:.2f} MB, "
                  f"{' '.join(x['satelites'])}")
    print(f"{'ESCRITOS' if a.aplicar else 'ENSAYO, nada escrito'}: {len(escribir)} archivos")
    Path(a.informe).write_text(json.dumps(inf, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
