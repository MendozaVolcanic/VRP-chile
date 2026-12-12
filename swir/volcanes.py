# -*- coding: utf-8 -*-
"""Volcanes de la capa SWIR: los 11 Tier A de volcanoes.yaml y su caja de recorte.

POR QUÉ leer volcanoes.yaml y no copiar coordenadas: el catálogo es la única fuente del centro de cada volcán en el
proyecto; una copia a mano se desfasa en silencio. Los Tier A son los que corren el NRT con la grilla MIROVA de 51 km
(`radius_km: 25`, S131); la capa SWIR parte por ellos (tarea del 2026-12-09). El semilado de la caja va en
swir/volcanes_swir.yaml (5 km por defecto: caja de 10 km de Massimetti et al. 2020 §2.2).

Centro de la caja (S220): el punto del catálogo (lat, lon) salvo que swir/volcanes_swir.yaml diga `centro: vent`,
que toma vent_lat y vent_lon del mismo volcanoes.yaml. POR QUÉ un nombre y no coordenadas: así el yaml del SWIR
nunca guarda una copia de un punto que puede corregirse en el catálogo.
"""
from __future__ import annotations

from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
CATALOGO = RAIZ / "volcanoes.yaml"
ARCHIVO_SWIR = Path(__file__).resolve().parent / "volcanes_swir.yaml"
RADIO_TIER_A_KM = 25
CENTROS = ("catalogo", "vent")


def tier_a(catalogo: Path = CATALOGO, archivo_swir: Path = ARCHIVO_SWIR) -> list[dict]:
    """Lista de dicts {nombre, lat, lon, semilado_km} de los volcanes con radius_km 25, en el orden del catálogo.

    lat y lon son el centro de la caja: el punto del catálogo, o el vent si volcanes_swir.yaml dice `centro: vent`.
    Falla si volcanes_swir.yaml nombra un volcán que no es Tier A (un nombre mal escrito dejaría la caja por defecto
    sin aviso), si `centro` no es uno de CENTROS o si pide el vent de un volcán que no lo tiene en el catálogo.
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
        propio = propios.get(v["name"]) or {}
        semilado = propio.get("semilado_km", defecto)
        centro = propio.get("centro", "catalogo")
        if centro not in CENTROS:
            raise ValueError(f"volcanes_swir.yaml: centro {centro!r} de {v['name']} no es uno de {CENTROS}")
        lat, lon = v["lat"], v["lon"]
        if centro == "vent":
            if v.get("vent_lat") is None or v.get("vent_lon") is None:
                raise ValueError(f"volcanes_swir.yaml pide centro vent para {v['name']}, que no tiene vent_lat y "
                                 "vent_lon en volcanoes.yaml")
            lat, lon = v["vent_lat"], v["vent_lon"]
        salida.append({"nombre": v["name"], "lat": lat, "lon": lon, "semilado_km": semilado})
    return salida


def por_nombre(nombre: str) -> dict:
    for v in tier_a():
        if v["nombre"] == nombre:
            return v
    raise KeyError(f"{nombre} no es un volcán Tier A de volcanoes.yaml")
