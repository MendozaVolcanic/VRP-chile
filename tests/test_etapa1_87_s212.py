# -*- coding: utf-8 -*-
"""S212: etapa 1 de los 87 (10 volcanes del Ranking de riesgo específico de volcanes activos de Chile 2023, SERNAGEOMIN).

POR QUÉ. Un volcán con la coordenada equivocada mide el calor de otro lugar, y si el error está igual en volcanoes.yaml,
en la grilla de MIROVA y en el tablero, las pruebas de coherencia entre ellos no lo ven (verificador limpio de S212,
mutación que sobrevivía). Esta prueba amarra los 10 a la fuente: la tabla del ranking (tabloide SERNAGEOMIN del
12-oct-2023; texto extraído en D:/vrp-trabajo/temporales/s207/v87/ranking2023.json, fuera del repo, por eso se copia
aquí). Y amarra cada capa de agua del tablero a su volcán (la otra mutación que sobrevivía: la capa de otro volcán).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cambiar una coordenada de un volcán nuevo en el
yaml, o copiar la capa de agua de otro volcán, la hace caer. (2) ¿Y si no hubiera nada que comparar? Se exige que estén
los 10 y que haya una capa por volcán activo.
"""
import json
import re
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]

# nombre interno: (posición en el ranking, categoría, lat, lon), tal cual la tabla del ranking 2023.
RANKING_2023 = {
    "PuntiagudoCordonCenizos": (24, 2, -40.973, -72.269),
    "Hornopiren": (29, 2, -41.876, -72.431),
    "ApagadoHualaihue": (30, 2, -41.884, -72.589),
    "MonteBurney": (32, 3, -52.326, -73.379),
    "Reclus": (34, 3, -50.96, -73.58),
    "Yanteles": (38, 3, -43.5, -72.814),
    "Socompa": (48, 3, -24.396, -68.246),
    "Fui": (51, 3, -39.901, -71.928),
    "Maipo": (52, 3, -34.166, -69.828),
    "Lautaro": (54, 3, -49.02, -73.506),
}


def _yaml():
    return {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}


def _tablero():
    s = (RAIZ / "frontend" / "volcanes.js").read_text(encoding="utf-8")   # S221: antes en index.html
    i = s.index("const VOLCANOES_ALL = [")
    j = s.index("\n];", i)
    return {m.group(1): (float(m.group(2)), float(m.group(3)))
            for m in re.finditer(r'name:\s*"([^"]+)"[^}]*?lat:\s*(-?[\d.]+),\s*lon:\s*(-?[\d.]+)', s[i:j])}


def test_los_10_estan_con_la_coordenada_del_ranking_en_yaml_grilla_y_tablero():
    vol = _yaml()
    grillas = yaml.safe_load((RAIZ / "pipeline" / "grillas_mirova.yaml").read_text(encoding="utf-8"))["volcanes"]
    tab = _tablero()
    for nombre, (pos, cat, lat, lon) in RANKING_2023.items():
        v = vol[nombre]
        assert (v["lat"], v["lon"]) == (lat, lon), nombre
        assert v.get("active") is True and v["radius_km"] == 5, nombre
        assert f"posición {pos}" in str(v.get("notes", "")), nombre
        g = grillas[nombre]
        assert (g["centro_lat"], g["centro_lon"]) == (round(lat, 5), round(lon, 5)), nombre
        assert g["epsg"] == 32700 + int((lon + 180.0) // 6.0) + 1, nombre
        assert tab[nombre] == (lat, lon), nombre


def test_los_10_estan_en_la_matriz_de_la_sombra():
    wf = yaml.safe_load((RAIZ / ".github" / "workflows" / "sombra-34.yml").read_text(encoding="utf-8"))
    matriz = set(wf["jobs"]["process"]["strategy"]["matrix"]["volcano"])
    assert set(RANKING_2023) <= matriz


def test_cada_capa_de_agua_es_de_su_volcan():
    """La capa guarda el volcán y el punto con que se generó; tiene que ser el volcán del archivo y estar a menos de
    0,05° (unos 5 km) de su punto en volcanoes.yaml (algunos se corrigieron en S190 por la ficha RNVV, a menos de 1 km)."""
    vol = _yaml()
    activos = [n for n, v in vol.items() if v.get("active", True)]
    assert len(activos) >= 53
    for nombre in activos:
        p = json.loads((RAIZ / "frontend" / "agua" / f"{nombre}.geojson").read_text(encoding="utf-8"))["properties"]
        assert p["volcan"] == nombre, (nombre, p["volcan"])
        assert abs(p["lat"] - vol[nombre]["lat"]) < 0.05 and abs(p["lon"] - vol[nombre]["lon"]) < 0.05, (nombre, p)
