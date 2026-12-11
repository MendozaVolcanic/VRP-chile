# -*- coding: utf-8 -*-
"""Volcanes de la capa SWIR: los 11 Tier A de volcanoes.yaml y su caja de recorte.

POR QUÉ leer volcanoes.yaml y no copiar coordenadas: el catálogo es la única fuente del centro de cada volcán en el
proyecto; una copia a mano se desfasa en silencio. Los Tier A son los que corren el NRT con la grilla MIROVA de 51 km
(`radius_km: 25`, S131); la capa SWIR parte por ellos (decisión de Nicolás, 2026-12-09). El semilado de la caja va en
swir/volcanes_swir.yaml (5 km por defecto: caja de 10 km de Massimetti et al. 2020 §2.2).
"""
from __future__ import annotations

from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
CATALOGO = RAIZ / "volcanoes.yaml"
ARCHIVO_SWIR = Path(__file__).resolve().parent / "volcanes_swir.yaml"
RADIO_TIER_A_KM = 25


def tier_a(catalogo: Path = CATALOGO, archivo_swir: Path = ARCHIVO_SWIR) -> list[dict]:
    """Lista de dicts {nombre, lat, lon, semilado_km} de los volcanes con radius_km 25, en el orden del catálogo.

    Falla si volcanes_swir.yaml nombra un volcán que no es Tier A: un nombre mal escrito dejaría la caja por defecto
    sin aviso.
    """
    vols = yaml.safe_load(Path(catalogo).read_text(encoding="utf-8"))["volcanoes"]
    conf = yaml.safe_load(Path(archivo_swir).read_text(encoding="utf-8")) or {}
    defecto = (conf.get("defecto") or {})["semilado_km"]
    propios = conf.get("volcanes") or {}
    elegidos = [v for v in vols if v.get("radius_km") == RADIO_TIER_A_KM]
    nombres = {v["name"] for v in elegidos}
    desconocidos = sorted(set(propios) - nombres)
    if desconocidos:
        raise ValueError(f"volcanes_swir.yaml nombra volcanes que no son Tier A en volcanoes.yaml: {desconocidos}")
    salida = []
    for v in elegidos:
        semilado = (propios.get(v["name"]) or {}).get("semilado_km", defecto)
        salida.append({"nombre": v["name"], "lat": v["lat"], "lon": v["lon"], "semilado_km": semilado})
    return salida


def por_nombre(nombre: str) -> dict:
    for v in tier_a():
        if v["nombre"] == nombre:
            return v
    raise KeyError(f"{nombre} no es un volcán Tier A de volcanoes.yaml")
