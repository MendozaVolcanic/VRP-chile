# -*- coding: utf-8 -*-
"""S220: la caja SWIR de Puyehue-Cordón Caulle mira el cráter de 2011, El Azufral y Las Sopas.

POR QUÉ. La caja SWIR (swir/volcanes.py) se centraba en el punto del catálogo de volcanoes.yaml (lat, lon), a 7,6 km
del cráter de la erupción 2011 y 2012 (vent_lat, vent_lon del mismo archivo, que es también el cráter de la caja
`roi_v750: crater` de pipeline/grillas_mirova.yaml). Con 5 km de semilado dejaba afuera el cráter de 2011 y el
campo geotermal Las Sopas (a 3,6 km del cráter), y El Azufral quedaba en el borde. La capa diurna no miraba donde hay
calor. Arreglo aprobado por Nicolás el 2026-12-11: centrar la caja en el vent con `centro: vent` en
swir/volcanes_swir.yaml, sin copiar coordenadas (el catálogo sigue siendo la única fuente).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría si la caja no contuviera los puntos? Sí: se recorta con la misma
función de producción (swir/recorte.py, ventana_caja) en las cuatro grillas UTM que puede usar este volcán y se exige
cada punto adentro con al menos 1 km de margen; con el centro de main falla (cráter y Las Sopas afuera). (2) ¿Y si
el override no se leyera? La segunda prueba exige que el centro sea el vent y no el catálogo.

Coordenadas de los campos geotermales: Dorsch, K. (2003), tesis doctoral LMU München, doi 10.5282/edoc.1828, Anexo 2,
convertidas desde PSAD56 (D:/vrp-trabajo/temporales/s220/senal_persistente/INFORME.md §3.1), y el punto de Las Sopas
aportado el 2026-12-11 (mismo informe, §3.1 bis). Se prueban también las variantes con las coordenadas de Dorsch
leídas como WGS84, que quedan más lejos del cráter.
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

PCC = "PuyehueCordonCaulle"
CATALOGO = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}

PUNTOS = {
    "cráter 2011 (vent de volcanoes.yaml)": (CATALOGO[PCC]["vent_lat"], CATALOGO[PCC]["vent_lon"]),
    "El Azufral (Dorsch 2003, PSAD56)": (-40.5456, -72.1710),
    "El Azufral (Dorsch 2003, leído como WGS84)": (-40.5423, -72.1684),
    "Las Sopas (Dorsch 2003, PSAD56)": (-40.4954, -72.1608),
    "Las Sopas (Dorsch 2003, leído como WGS84)": (-40.4921, -72.1581),
    "Las Sopas (punto aportado el 2026-12-11)": (-40.495410, -72.160323),
}
# Grillas que usa la capa en este volcán: Sentinel-2 T19GBR (EPSG:32719, 20 m), Landsat de los path 232 y 233
# (EPSG:32619 y 32618, 30 m, UTM norte con northing negativo) y, por si una tesela S2 de la zona 18 cubre la caja,
# EPSG:32718.
GRILLAS = [("EPSG:32719", 20.0), ("EPSG:32718", 20.0), ("EPSG:32619", 30.0), ("EPSG:32618", 30.0)]
MARGEN_MIN_KM = 1.0


def _transform_sintetico(crs, paso, lat, lon):
    """Geotransform GDAL de una escena de `paso` m que cubre de sobra el punto (origen sobre la grilla del paso)."""
    from pyproj import Transformer
    x, y = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform(lon, lat)
    return (math.floor(x / paso) * paso - 60000.0, paso, 0.0, math.ceil(y / paso) * paso + 60000.0, 0.0, -paso)


@pytest.mark.parametrize("crs,paso", GRILLAS)
def test_caja_pcc_contiene_crater_2011_azufral_y_sopas_con_margen(crs, paso):
    from pyproj import Transformer
    from swir.recorte import ventana_caja
    from swir.volcanes import por_nombre
    v = por_nombre(PCC)
    w = ventana_caja(_transform_sintetico(crs, paso, v["lat"], v["lon"]), crs, v["lat"], v["lon"], v["semilado_km"])
    x0, dx, _, y0, _, dy = w["transform"]
    xmin, xmax = x0, x0 + w["ancho"] * dx
    ymax, ymin = y0, y0 + w["alto"] * dy
    t = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    fuera = []
    for nombre, (lat, lon) in PUNTOS.items():
        x, y = t.transform(lon, lat)
        margen_km = min(x - xmin, xmax - x, y - ymin, ymax - y) / 1000.0
        if margen_km < MARGEN_MIN_KM:
            fuera.append(f"{nombre}: margen {margen_km:.2f} km")
    assert not fuera, f"{crs}: puntos fuera de la caja o a menos de {MARGEN_MIN_KM} km del borde: {fuera}"


def test_centro_de_la_caja_pcc_es_el_vent_del_catalogo_y_los_demas_el_punto_del_catalogo():
    from swir.volcanes import tier_a
    vols = {v["nombre"]: v for v in tier_a()}
    assert (vols[PCC]["lat"], vols[PCC]["lon"]) == (CATALOGO[PCC]["vent_lat"], CATALOGO[PCC]["vent_lon"])
    assert vols[PCC]["semilado_km"] == 5
    for nombre, v in vols.items():
        if nombre != PCC:
            assert (v["lat"], v["lon"]) == (CATALOGO[nombre]["lat"], CATALOGO[nombre]["lon"]), nombre


def test_el_vent_de_pcc_es_el_crater_de_la_caja_crater_de_la_grilla():
    # El vent es el que usa la vía como cráter de la caja `crater` (pipeline/grillas_mirova.yaml, roi_v750) y el que
    # el informe de S220 llama cráter 2011. Si alguien cambiara la ROI de PCC, este centro hay que revisarlo.
    grillas = yaml.safe_load((RAIZ / "pipeline" / "grillas_mirova.yaml").read_text(encoding="utf-8"))["volcanes"]
    assert grillas[PCC]["roi_v750"] == "crater"


def _yaml(tmp_path, texto):
    p = tmp_path / "volcanes_swir.yaml"
    p.write_text(texto, encoding="utf-8")
    return p


def test_centro_desconocido_falla(tmp_path):
    from swir.volcanes import tier_a
    malo = _yaml(tmp_path, "defecto:\n  semilado_km: 5\nvolcanes:\n  Lascar:\n    centro: cumbre\n")
    with pytest.raises(ValueError, match="cumbre"):
        tier_a(archivo_swir=malo)


def test_centro_vent_sin_vent_en_el_catalogo_falla(tmp_path):
    from swir.volcanes import tier_a
    cat = tmp_path / "volcanoes.yaml"
    cat.write_text("volcanoes:\n- name: X\n  lat: -10.0\n  lon: -70.0\n  radius_km: 25\n", encoding="utf-8")
    conf = _yaml(tmp_path, "defecto:\n  semilado_km: 5\nvolcanes:\n  X:\n    centro: vent\n")
    with pytest.raises(ValueError, match="vent_lat"):
        tier_a(catalogo=cat, archivo_swir=conf)


def test_centro_catalogo_explicito_es_el_por_defecto(tmp_path):
    from swir.volcanes import tier_a
    cat = tmp_path / "volcanoes.yaml"
    cat.write_text("volcanoes:\n- name: X\n  lat: -10.0\n  lon: -70.0\n  radius_km: 25\n  vent_lat: -10.1\n"
                   "  vent_lon: -70.1\n", encoding="utf-8")
    con = tier_a(catalogo=cat, archivo_swir=_yaml(tmp_path, "defecto:\n  semilado_km: 5\nvolcanes:\n  X:\n"
                                                            "    centro: catalogo\n"))
    sin = tier_a(catalogo=cat, archivo_swir=_yaml(tmp_path, "defecto:\n  semilado_km: 5\nvolcanes: {}\n"))
    assert (con[0]["lat"], con[0]["lon"]) == (sin[0]["lat"], sin[0]["lon"]) == (-10.0, -70.0)
    vent = tier_a(catalogo=cat, archivo_swir=_yaml(tmp_path, "defecto:\n  semilado_km: 5\nvolcanes:\n  X:\n"
                                                             "    centro: vent\n"))
    assert (vent[0]["lat"], vent[0]["lon"]) == (-10.1, -70.1)


# ------------------------------------------------------------------------------------------------ rótulo de la página
NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")


def _node(cuerpo):
    prog = f"const S = require({json.dumps((RAIZ / 'frontend' / 'swir.js').as_posix())});\n{cuerpo}"
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@NODE
def test_la_pagina_rotula_la_cruz_por_el_centro_que_guarda_la_escena():
    # POR QUÉ: las escenas de Cordón Caulle registradas antes de S220 tienen la caja centrada en el catálogo y las
    # nuevas en el vent; la página tiene que decir cuál es cada una, leyendo caja.centro_* y no el nombre del volcán.
    cat, vent = CATALOGO[PCC], (CATALOGO[PCC]["vent_lat"], CATALOGO[PCC]["vent_lon"])
    out = _node(f"""const v = S.VOLCANES_SWIR.find((x) => x.nombre === "{PCC}");
const l = S.VOLCANES_SWIR.find((x) => x.nombre === "Lascar");
process.stdout.write(JSON.stringify([
  S.textoCentroCaja({{centro_lat: {cat['lat']}, centro_lon: {cat['lon']}}}, v),
  S.textoCentroCaja({{centro_lat: {vent[0]}, centro_lon: {vent[1]}}}, v),
  S.textoCentroCaja({{centro_lat: l.lat, centro_lon: l.lon}}, l),
  S.textoCentroCaja({{centro_lat: -23.3, centro_lon: -67.7}}, l),
  S.textoCentroCaja(null, v)]));""")
    vieja, nueva, lascar, propia, sin = out
    assert "punto del catálogo" in vieja and "anterior a S220" in vieja and "Las Sopas" in vieja
    assert "cráter de 2011" in nueva and "no el punto del catálogo" in nueva and "El Azufral" in nueva
    assert "anterior a S220" not in nueva
    assert lascar.startswith("La cruz es el punto del catálogo") and "Cordón Caulle" not in lascar
    assert "centro propio" in propia
    assert sin.startswith("La cruz es el punto del catálogo")
