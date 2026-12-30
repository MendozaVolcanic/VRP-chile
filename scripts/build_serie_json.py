#!/usr/bin/env python3
"""Serie liviana de toda la historia de cada volcán, para las tarjetas del mosaico (S229).

POR QUÉ. Las tarjetas ofrecen 1, 3 y 6 meses y toda la historia. Los archivos completos pesan 15 a 18 MB por volcán en
data/mirova_equivalent/ y unos 14 MB en data/historia_34/: pedir «Todo» en la grilla bajaría cientos de MB. El gráfico
sólo necesita, de cada pasada, la potencia publicada, la distancia y las marcas que cambian cómo se lee (cráter no medido,
saturación, fondo no estimado). Este script deja eso.

CÓMO. Escribe <salida>/<volcán>.json con TODAS las pasadas, cada una con los campos que leen las funciones del mosaico
(CAMPOS y DIAG) y sin los demás. Las pasadas sin potencia se conservan porque dicen que esa noche se miró: sin ellas, un
volcán tranquilo y uno no observado se verían iguales. No calcula ni corrige ninguna cifra: el mosaico aplica a estos
records las mismas funciones que al archivo completo, y tests/test_serie_json_s229.py exige que den lo mismo.

Los 11 salen de data/mirova_equivalent/<V>.json. Los preliminares, de data/historia_34/ más data/sombra_34/, unidos por
(datetime_utc, sensor); si chocan gana la sombra, como en frontend/historia_34.js.

Corre en pages-deploy.yml sobre el artefacto que se publica, nunca sobre el repo.

Uso: python scripts/build_serie_json.py --data data --salida _site/data/serie
Salida: 0 bien; 2 si faltó la serie de algún volcán, también de un preliminar (S238, R16FAD-109: salía de la lista con
código 0). Las demás se escriben igual.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ONCE = ("Isluga", "Lascar", "Lastarria", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue", "Llaima",
        "Villarrica", "PuyehueCordonCaulle", "Chaiten")

CAMPOS = ("datetime_utc", "sensor", "vrp_mw", "vrp_mir_mw", "vrp_vent_mw", "distance_class", "final_hotspot_dist_km",
          "via_codigo_mirova", "vrp_exceeds_sanity_cap", "f5_core_vrp_mw", "t_max_k", "t_bg_k", "triggered_test1",
          "discarded_reason", "n_anomalous_pixels")
CUMULO = ("vrp_mw", "centroid_dist_km", "centroid_lat", "centroid_lon", "n_pixels")
DIAG = ("motivo_vacio", "px_mir_hueco_crater", "px_saturados_crater", "crater_sin_posicion", "px_saturados_al_techo",
        "vrp_mw_valor_archivo", "alertados_sin_fondo", "L_bk", "celdas_sin_dato",
        "fondo")   # S251: con fondo de vecinas (MODIS) no se avisa «fondo no estimado»
PIXEL = ("lat", "lon", "vrp_mw", "bt_k")


def con_potencia(r: dict) -> bool:
    """¿Alguna potencia del record es distinta de cero? Superconjunto de lo que el tablero puede publicar."""
    pc = r.get("primary_cluster") or {}
    return any(v for v in (r.get("vrp_mw"), r.get("vrp_mir_mw"), pc.get("vrp_mw")))


def _marcado(dg: dict) -> bool:
    return any(dg.get(k) for k in ("px_mir_hueco_crater", "px_saturados_crater", "crater_sin_posicion"))


def liviano(r: dict) -> dict:
    """El record con sólo lo que lee el mosaico. Sin potencia ni marcas: la hora, el sensor y si la escena quedó vacía."""
    dg = r.get("diag_codigo_mirova")
    dg = dg if isinstance(dg, dict) else None
    if not con_potencia(r) and not (dg and _marcado(dg)):
        out = {"datetime_utc": r.get("datetime_utc"), "sensor": r.get("sensor"), "vrp_mw": 0}
        if dg and dg.get("motivo_vacio"):
            out["diag_codigo_mirova"] = {"motivo_vacio": dg["motivo_vacio"]}
        # S251: sin esto el mosaico no sabría cuál de dos archivos de una pasada es el más completo (pasada_partida.js)
        elif dg and dg.get("celdas_sin_dato"):
            out["diag_codigo_mirova"] = {"celdas_sin_dato": dg["celdas_sin_dato"]}
        return out
    out = {k: r[k] for k in CAMPOS if k in r}
    pc = r.get("primary_cluster")
    if isinstance(pc, dict):
        out["primary_cluster"] = {k: pc[k] for k in CUMULO if k in pc}
    if dg is not None:
        out["diag_codigo_mirova"] = {k: dg[k] for k in DIAG if k in dg}
    # El recorte al núcleo (f5CoreMagnitude) sólo mira los píxeles en un record anterior a la vía y sin la cifra guardada.
    if r.get("via_codigo_mirova") is not True and not isinstance(r.get("f5_core_vrp_mw"), (int, float)) and r.get("anomaly_pixels"):
        out["anomaly_pixels"] = [{k: p[k] for k in PIXEL if k in p} for p in r["anomaly_pixels"]]
    c = cumbre_km(r)
    if c is not None:
        out["cumbre_km"] = c
    return out


def cumbre_km(r: dict):
    """Distancia del píxel alertado más cercano a la cumbre en una pasada lejana de la vía; None si no aplica (S237).

    POR QUÉ. Si el foco más fuerte está lejos, la potencia no se publica, pero puede haber calor más débil en el cráter
    (frontend/cumbre.js). La vista de series lo dice esa noche, y los píxeles no caben en la serie liviana.
    """
    if r.get("via_codigo_mirova") is not True or r.get("distance_class") == "summit":
        return None
    d = [p.get("dist_clase_km") if p.get("dist_clase_km") is not None else p.get("dist_km") for p in r.get("anomaly_pixels") or []]
    return min((x for x in d if x is not None), default=None)


def leer(ruta: Path) -> list:
    if not ruta.is_file():
        return []
    doc = json.loads(ruta.read_text(encoding="utf-8"))
    recs = doc.get("records", []) if isinstance(doc, dict) else doc
    if not isinstance(recs, list) or not all(isinstance(r, dict) for r in recs):
        raise ValueError(f"{ruta.name}: records no es una lista de pasadas")
    return recs


def unir(historia: list, sombra: list) -> list:
    """Une por (datetime_utc, sensor); en un choque gana la sombra."""
    clave = lambda r: (r.get("datetime_utc"), r.get("sensor"))
    nuevas = {clave(r) for r in sombra}
    return [r for r in historia if clave(r) not in nuevas] + sombra


def fuentes_de(data: Path) -> dict:
    """{volcán: rutas}. Los preliminares salen de las dos carpetas: con sólo la sombra, perderla borraba al volcán."""
    out = {v: (data / "mirova_equivalent" / f"{v}.json",) for v in ONCE}
    for n in sorted({p.name for c in ("historia_34", "sombra_34") for p in (data / c).glob("*.json")}):
        out.setdefault(n[:-5], (data / "historia_34" / n, data / "sombra_34" / n))
    return out


def leer_volcan(rutas) -> list:
    """Records de un volcán. POR QUÉ falla si la última ruta (la serie viva) no está o no trae pasadas: con sólo la historia, el volcán se
    vería tranquilo desde que ella termina. Sin historia es normal: los preliminares nuevos no la tienen."""
    if not rutas[-1].is_file():
        raise FileNotFoundError(f"no está {rutas[-1].name} en {rutas[-1].parent.name}")
    partes = [leer(p) for p in rutas]
    if not partes[-1]:
        raise ValueError(f"{rutas[-1].parent.name}/{rutas[-1].name} no trae pasadas")
    return partes[0] if len(partes) == 1 else unir(*partes)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--salida", required=True, type=Path)
    a = ap.parse_args(argv)
    a.salida.mkdir(parents=True, exist_ok=True)
    fuentes = fuentes_de(a.data)
    total, faltan = 0, []
    for v, rutas in fuentes.items():
        try:
            recs = leer_volcan(rutas)
        except (ValueError, OSError) as e:   # ValueError: JSON cortado, texto mal codificado u otra forma
            print(f"  {v}: no se pudo leer ({e})", file=sys.stderr)
            faltan.append(v)
            continue
        recs = [r for r in recs if isinstance(r, dict) and r.get("datetime_utc")]
        if not recs:
            print(f"  {v}: sin records", file=sys.stderr)
            faltan.append(v)
            continue
        recs.sort(key=lambda r: (r["datetime_utc"], r.get("sensor") or ""))
        txt = json.dumps({"volcano": v, "records": [liviano(r) for r in recs]}, ensure_ascii=False, separators=(",", ":"))
        (a.salida / f"{v}.json").write_text(txt, encoding="utf-8")
        total += len(txt.encode("utf-8"))
    n = len(fuentes) - len(faltan)
    print(f"series livianas: {n} de {len(fuentes)} volcanes, {total / 1048576:.1f} MB")
    return 2 if faltan else 0


if __name__ == "__main__":
    sys.exit(main())
