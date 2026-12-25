#!/usr/bin/env python3
"""Archivo de detecciones con el formato del archivo histórico de MIROVA (OSF v2.5), para frontend/archivo.html (S230).

FICHA (Resolución CPLT N°372): módulo de presentación. No detecta, no clasifica de nuevo y no cambia ningún valor
publicado: reordena en las columnas del archivo de MIROVA los datos que los records ya traen.

POR QUÉ. MIROVA ofrece un explorador de su archivo (filtros, gráficos y descarga CSV) que termina el 2025-12-31. Con
nuestras detecciones se puede ofrecer lo mismo para 2025-2026, en el mismo formato, para que quien ya trabaja con el
archivo de MIROVA lea el nuestro sin traducir columnas. Los archivos completos pesan 15 a 18 MB por volcán; las filas con
potencia de los 53 volcanes caben en pocos MB, así que se arman aquí una vez, al desplegar, y la página sólo filtra.

QUÉ VA EN CADA COLUMNA (esquema del OSF v2.5, «MIROVA Global VRP Database, Database Schema», febrero de 2026):
  id            correlativo por volcán, en orden de fecha (no hay identificador de base de datos).
  timeUTC       datetime_utc con segundos en 00 (guardamos la pasada al minuto).
  IDvolc        gvp_id de volcanoes.yaml; vacío si el volcán no lo tiene.
  Dayflag       diag_codigo_mirova.dayflag (lo decide la vía); sin él, 1 si el Sol está sobre el horizonte.
  Satellite     1 Terra, 2 Aqua, 3 Suomi NPP, 4 NOAA-20 (los códigos del OSF) y 5 NOAA-21 (el OSF no lo tiene).
  Resolution    1000 MODIS, 750 VIIRS banda M, 375 VIIRS banda I.
  SatZen/SatAzi sensor_zenith_deg / sensor_azimuth_deg.
  Npix          n_anomalous_pixels, todos los alertados.
  Tot_Lmir_*    diag_codigo_mirova.L_hot / L_bk: sumas sobre los alertados de la radiancia MIR y de su fondo (l. 83-84
                del .m de MIROVA, pipeline/mirova_v750_codigo.py).
  VRP           vrp_mw × 1e6, en W: la suma de todos los alertados (D32), la misma definición del OSF.
  LAT/LON       el alertado más caliente (mayor bt_k de anomaly_pixels), como dice el esquema. NO es hotspot_*, que es el
                más caliente del cúmulo elegido, ni final_hotspot_*, que es el centroide (D8').
  Max_Dist      el alertado más lejano, en metros, medido desde el punto del que mide el record (dist_km): el cráter en los
                11, el punto del catálogo en los preliminares. Volc_LAT/LON son ese mismo punto.
                Volc_LAT/LON salen del volcanoes.yaml de hoy: si el catálogo movió el punto después de procesar la
                pasada, no coinciden con el de su Max_Dist (3 de 15.100 filas el 2026-12-20, verificador S230).
  class         1 si distance_class es summit, 0 si es far. Si viene vacía (preliminares, que no tienen radio interior en
                el KML de MIROVA, y caídas a K), la regla del tablero: el centroide del cúmulo contra el radio interior
                (RADIO_CUMBRE_SOMBRA_KM = 5 km de index.html en los preliminares); queda marcada en Clase_derivada. Sin
                centroide no se clasifica. La regla automática de clase de MIROVA no está publicada: SIN DATO.
Columnas agregadas al final: Sensor (el nuestro), Via_codigo_MIROVA, Preliminar y Clase_derivada (1 o 0), y
  origen_dist_clase  desde dónde se midió la clase, tal como lo dice el record: centro_grilla_x0y0 es el centro de la grilla
                de MIROVA; vacío, el punto del que mide el record (el cráter o el del catálogo, Volc_LAT/LON). S238
                (R16FAD-106, aprobado por Nicolás el 2026-12-25). POR QUÉ: ese centro y el cráter pueden estar a cientos
                de metros, y cerca del radio eso cambia la clase; Max_Dist se sigue midiendo desde Volc_LAT/LON. El
                documento trae centro_clase, [lat, lon] de ese centro, para el círculo del mapa. No reclasifica nada.

Fuentes, como scripts/build_serie_json.py: los 11 de data/mirova_equivalent/; los preliminares de data/historia_34/ más
data/sombra_34/, unidos por (datetime_utc, sensor) con la sombra encima. Sólo pasadas con vrp_mw > 0, como el OSF.

Corre en pages-deploy.yml. Uso: python scripts/build_archivo_json.py --data data --volcanes volcanoes.yaml --salida _site/data/archivo
indice.json trae además primera_diurna: la primera pasada diurna con potencia, que el aviso de la página muestra
(escrita a mano quedó vieja cuando entró el día histórico, #1378).
Un volcán que no se pudo leer (también un preliminar) queda en indice.json con sin_dato = true y sin archivo propio.
POR QUÉ (S238, R16FAD-109, aprobado por Nicolás el 2026-12-25): antes salía de la lista sin aviso, y un volcán que no
aparece se lee como uno sin detecciones.
Salida: 0 bien; 2 si algún volcán quedó sin dato (los demás se escriben igual).
Prueba: tests/test_archivo_s230.py
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import yaml

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_s = importlib.util.spec_from_file_location("serie_s229", Path(__file__).with_name("build_serie_json.py"))
_S = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_S)
ONCE, fuentes_de, leer_volcan = _S.ONCE, _S.fuentes_de, _S.leer_volcan

COLUMNAS = ["id", "timeUTC", "IDvolc", "Dayflag", "Satellite", "Resolution", "SatZen", "SatAzi", "Npix", "Tot_Lmir_hot",
            "Tot_Lmir_bk", "VRP", "LAT", "LON", "Max_Dist", "Volc_Name", "Volc_LAT", "Volc_LON", "class",
            "Sensor", "Via_codigo_MIROVA", "Preliminar", "Clase_derivada", "origen_dist_clase"]
RADIO_PRELIMINAR_KM = 5.0   # RADIO_CUMBRE_SOMBRA_KM de frontend/index.html (la prueba exige que coincidan)
SATELITE = {"MODIS_TERRA": 1, "MODIS_AQUA": 2, "VIIRS_SNPP": 3, "VIIRS_NOAA20": 4, "VIIRS_NOAA21": 5}


def _v(x):
    return "" if x is None else x


def satelite_y_resolucion(sensor: str):
    s = str(sensor or "").upper()
    base = s[:-4] if s.endswith("_750") else s
    res = 1000 if s.startswith("MODIS") else (750 if s.endswith("_750") else 375)
    return SATELITE.get(base, ""), res


def clase(r: dict, radio_km):
    """(class, derivada). La del record; si viene vacía, el centroide del cúmulo contra el radio, como el tablero."""
    dc = r.get("distance_class")
    if dc in ("summit", "far"):
        return (1 if dc == "summit" else 0), 0
    pc = r.get("primary_cluster") or {}
    d = pc.get("centroid_dist_km")
    if d is None or radio_km is None:
        return "", 0
    return (1 if d <= radio_km else 0), 1


def centro_clase(recs: list):
    """[lat, lon] del centro de la grilla que trae el record más nuevo que lo declara (la regla de circulosCumbre de
    index.html); None si ninguno lo trae, y entonces el círculo va en el punto del que mide el record."""
    for r in reversed(recs):
        if r.get("origen_dist_clase") == "centro_grilla_x0y0" and r.get("origen_clase_lat") is not None and r.get("origen_clase_lon") is not None:
            return [r["origen_clase_lat"], r["origen_clase_lon"]]
    return None


def fila(r: dict, volc: dict, preliminar: bool, id_=None) -> list:
    dg = r.get("diag_codigo_mirova") if isinstance(r.get("diag_codigo_mirova"), dict) else {}
    pix = [p for p in (r.get("anomaly_pixels") or []) if isinstance(p, dict)]
    sat, res = satelite_y_resolucion(r.get("sensor"))
    dayflag = dg.get("dayflag")
    if dayflag is None and r.get("solar_zenith_deg") is not None:
        dayflag = 1 if r["solar_zenith_deg"] < 90 else 0
    caliente = max((p for p in pix if p.get("bt_k") is not None), key=lambda p: p["bt_k"], default=None)
    lat, lon = (caliente["lat"], caliente["lon"]) if caliente else (r.get("hotspot_lat"), r.get("hotspot_lon"))
    dists = [p["dist_km"] for p in pix if p.get("dist_km") is not None]
    radio = RADIO_PRELIMINAR_KM if preliminar else volc.get("inner_radius_km")
    c, derivada = clase(r, radio)
    vlat = volc.get("vent_lat", volc.get("lat"))
    vlon = volc.get("vent_lon", volc.get("lon"))
    t = str(r.get("datetime_utc") or "")
    return [
        _v(id_), t + ":00" if len(t) == 16 else t, _v(volc.get("gvp_id")), _v(dayflag), sat, res,
        _v(r.get("sensor_zenith_deg")), _v(r.get("sensor_azimuth_deg")), _v(r.get("n_anomalous_pixels")),
        _v(dg.get("L_hot")), _v(dg.get("L_bk")), round(float(r.get("vrp_mw") or 0) * 1e6, 3), _v(lat), _v(lon),
        round(max(dists) * 1000, 1) if dists else "", volc.get("display_name") or volc.get("name"), _v(vlat), _v(vlon), c,
        r.get("sensor") or "", 1 if r.get("via_codigo_mirova") is True else 0, 1 if preliminar else 0, derivada,
        _v(r.get("origen_dist_clase")),
    ]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--volcanes", required=True, type=Path)
    ap.add_argument("--salida", required=True, type=Path)
    a = ap.parse_args(argv)
    a.salida.mkdir(parents=True, exist_ok=True)
    catalogo = {v["name"]: v for v in yaml.safe_load(a.volcanes.read_text(encoding="utf-8"))["volcanoes"]}
    fuentes = fuentes_de(a.data)
    indice, total, diurnas = [], 0, []
    for v, rutas in fuentes.items():
        try:
            recs = leer_volcan(rutas)
            recs = sorted((r for r in recs if r.get("datetime_utc") and (r.get("vrp_mw") or 0) > 0),
                          key=lambda r: (r["datetime_utc"], r.get("sensor") or ""))
            volc = catalogo.get(v, {"name": v})
            pre = v not in ONCE
            filas = [fila(r, volc, pre, i + 1) for i, r in enumerate(recs)]
        except (ValueError, TypeError, KeyError, AttributeError, OSError) as e:   # JSON cortado, mal codificado o con otra forma
            print(f"  {v}: no se pudo leer ({e})", file=sys.stderr)
            indice.append({"name": v, "display": catalogo.get(v, {}).get("display_name") or v, "preliminar": v not in ONCE,
                           "n": None, "desde": None, "hasta": None, "sin_dato": True})
            continue
        diurnas += [f[1] for f in filas if f[3] == 1][:1]   # la primera diurna con potencia de este volcán (filas en orden)
        doc = {"volcano": v, "display": volc.get("display_name") or v, "preliminar": pre, "centro_clase": centro_clase(recs),
               "columnas": COLUMNAS, "filas": filas}
        txt = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
        (a.salida / f"{v}.json").write_text(txt, encoding="utf-8")
        total += len(txt.encode("utf-8"))
        indice.append({"name": v, "display": doc["display"], "preliminar": pre, "n": len(filas),
                       "desde": filas[0][1] if filas else None, "hasta": filas[-1][1] if filas else None})
    (a.salida / "indice.json").write_text(json.dumps({"columnas": COLUMNAS, "primera_diurna": min(diurnas) if diurnas else None, "volcanes": indice}, ensure_ascii=False),
                                          encoding="utf-8")
    con = [x for x in indice if not x.get("sin_dato")]
    print(f"archivo: {len(con)} de {len(fuentes)} volcanes, {sum(x['n'] for x in con)} filas, {total / 1048576:.1f} MB")
    return 0 if len(con) == len(fuentes) else 2


if __name__ == "__main__":
    sys.exit(main())
