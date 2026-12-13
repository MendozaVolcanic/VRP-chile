# -*- coding: utf-8 -*-
"""S216, decisión 6 del acta de la auditoría S213 (D-603): la vía clasifica cumbre o lejana desde (X0, Y0).

POR QUÉ. MIROVA separa el calor «del volcán» del calor «lejano» con un círculo de radio inner_radius_km; nosotros
copiábamos el radio pero lo centrábamos en el vent del catálogo. Desde dónde lo centra MIROVA no está en su código
operacional (los .m del OSF no clasifican cumbre o lejana) y no está demostrado: medido contra su tabla
(experiments/_s214_acta6/INFORME.md), en las pasadas cuya publicación cambia el centro de su grilla, (X0, Y0), acierta
8 de 8, el del KMZ 7 de 8 y el vent 0 de 8. En Tupungatito el vent está a 4,8 km de (X0, Y0) y el radio es 7: un foco a
4 km del vent, del lado opuesto, queda a casi 9 km de (X0, Y0). Usar (X0, Y0) como origen de la clase es decisión de
Nicolás del 2026-12-09 (decisión 6 del acta S213), sólo hacia adelante, con el flag enable_via_clase_desde_centro_grilla.

Qué fija esta prueba:
  - la posición de (X0, Y0) en las grillas de los tres sensores (columna 25000 / paso, fila n - 1 - 25000 / paso);
  - procesar_grilla con pos_clase mide distance_class y centroid_dist_km (el par que decide qué se publica) desde ese
    punto; todo lo que el tablero rotula «del cráter» sigue desde el vent (final_hotspot_dist_km, hotspot_dist_km, el
    dist_km de cada píxel) y cada píxel trae además dist_clase_km, su distancia desde el origen de la clase (A3); con el
    flag apagado o encendido el record difiere SÓLO en esos campos; sin pos_clase el record es el de siempre;
  - la caja de detección sigue centrada en el cráter con el flag encendido;
  - calcular_vrp_granulo usa (X0, Y0) sólo con el flag encendido y sólo si el volcán tiene inner_radius_km (los 34 de
    la sombra no tienen radio y su clase la arma el tablero con la distancia: no se tocan);
  - el perfil de producción lo enciende y el valor por defecto de profile.py es apagado.

Las distancias esperadas se calculan aquí en metros UTM con (X0, Y0) leído del yaml, no con la función que se prueba.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from pipeline import mirova_v750_codigo as MV  # noqa: E402
from pipeline import profile as PERFIL  # noqa: E402

VOLCAN = "Tupungatito"
VENT_LAT, VENT_LON = -33.389044, -69.826374   # volcanoes.yaml, vent_lat/vent_lon de Tupungatito (get_detection_anchor)
INNER_KM = 7.0                       # volcanoes.yaml, inner_radius_km de Tupungatito
FLAG = "ENABLE_VIA_CLASE_DESDE_CENTRO_GRILLA"
X0Y0 = yaml.safe_load(open(REPO / "pipeline" / "grillas_mirova.yaml", encoding="utf-8"))["volcanes"][VOLCAN]


def _xy_celda(g, f, k):
    """Centro UTM (m) de la celda (f, k): columnas desde ul_x hacia el este, filas desde ul_y hacia el sur."""
    return g["ul_x"] + g["paso"] * (k + 0.5), g["ul_y"] - g["paso"] * (f + 0.5)


def _celda_foco(g, pos_vent, d_vent_km=4.0):
    """Celda a ~d_vent_km del vent, del lado opuesto a (X0, Y0): cerca del vent y lejos del centro."""
    pc = MV.posicion_centro_grilla(g)
    uf, uk = pos_vent[0] - pc[0], pos_vent[1] - pc[1]
    norma = math.hypot(uf, uk)
    celdas = d_vent_km * 1000.0 / g["paso"]
    return int(round(pos_vent[0] + uf / norma * celdas)), int(round(pos_vent[1] + uk / norma * celdas))


def _escena(g, foco):
    """Foco de dos píxeles (el máximo y un vecino al este, más tibio): el centroide y el máximo no coinciden, así que una
    prueba que confunda la distancia del centroide con la del máximo cae."""
    rng = np.random.default_rng(216)
    n = g["n"]
    T15 = 265.0 + rng.normal(0, 0.3, (n, n))
    T13 = T15 - 3 + rng.normal(0, 0.3, (n, n))
    T13[foco] += 30
    T13[foco[0], foco[1] + 1] += 20
    return MV.temperatura_a_radiancia(T13, MV.LAMBDA_M13), MV.temperatura_a_radiancia(T15, MV.LAMBDA_M15)


def _distancias_esperadas(g, foco):
    """(desde X0Y0, desde el vent) del centroide del cúmulo de dos píxeles (foco y su vecino al este)."""
    x, y = _xy_celda(g, foco[0], foco[1] + 0.5)
    xv, yv = _xy_celda(g, *MV.posicion_de(g, VENT_LAT, VENT_LON))
    return (math.hypot(x - X0Y0["x0"], y - X0Y0["y0"]) / 1000.0, math.hypot(x - xv, y - yv) / 1000.0)


def _dist_px(g, f, k):
    """(desde X0Y0, desde el vent) del centro de la celda (f, k)."""
    x, y = _xy_celda(g, f, k)
    xv, yv = _xy_celda(g, *MV.posicion_de(g, VENT_LAT, VENT_LON))
    return (math.hypot(x - X0Y0["x0"], y - X0Y0["y0"]) / 1000.0, math.hypot(x - xv, y - yv) / 1000.0)


# ------------------------------------------------------------------------------------------- posición de (X0, Y0)
@pytest.mark.parametrize("familia", ["VIIRS750", "VIIRS375", "MODIS"])
def test_posicion_centro_grilla_es_x0_y0(familia):
    cfg = MV.FAMILIAS[familia]
    g = MV.grilla_del_volcan(VOLCAN, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
    f, k = MV.posicion_centro_grilla(g)
    x, y = _xy_celda(g, f, k)
    assert abs(x - X0Y0["x0"]) < 1e-6 and abs(y - X0Y0["y0"]) < 1e-6
    assert abs(k - 25000.0 / g["paso"]) < 1e-9 and abs(f - (g["n"] - 1 - 25000.0 / g["paso"])) < 1e-9


def test_control_vent_y_centro_estan_separados_en_tupungatito():
    """Sin separación la prueba no distingue los dos orígenes (S214: 4,833 km)."""
    g = MV.grilla_del_volcan(VOLCAN)
    xv, yv = _xy_celda(g, *MV.posicion_de(g, VENT_LAT, VENT_LON))
    assert math.hypot(xv - X0Y0["x0"], yv - X0Y0["y0"]) / 1000.0 > 4.5


# ------------------------------------------------------------------------------------------- procesar_grilla
def _record(pos_clase):
    g = MV.grilla_del_volcan(VOLCAN)
    pos_vent = MV.posicion_de(g, VENT_LAT, VENT_LON)
    foco = _celda_foco(g, pos_vent)
    m13, m15 = _escena(g, foco)
    box = MV.caja_roi(g["roi"], n=g["n"], celda_crater=MV.celda_de(g, VENT_LAT, VENT_LON), inner_km=INNER_KM,
                      paso_m=g["paso"])
    pc = MV.posicion_centro_grilla(g) if pos_clase else None
    rec = MV.procesar_grilla(m13, m15, g, box, 0, 40.0, pos_vent, INNER_KM, "VIIRS_NOAA20_750", pos_clase=pc)
    return rec, _distancias_esperadas(g, foco)


def test_control_el_foco_alerta_y_cae_entre_los_dos_circulos():
    rec, (d_centro, d_vent) = _record(False)
    assert rec["primary_cluster"] is not None and rec["primary_cluster"]["n_pixels"] == 2
    assert d_vent <= INNER_KM < d_centro


def test_sin_pos_clase_el_record_es_el_de_siempre():
    rec, (_, d_vent) = _record(False)
    assert rec["distance_class"] == "summit"
    assert abs(rec["primary_cluster"]["centroid_dist_km"] - d_vent) < 0.002
    assert "origen_dist_clase" not in rec and "centroid_dist_vent_km" not in rec["primary_cluster"]
    assert all("dist_clase_km" not in p for p in rec["anomaly_pixels"])


def test_con_pos_clase_la_clase_y_su_distancia_salen_de_x0_y0():
    rec, (d_centro, d_vent) = _record(True)
    pc = rec["primary_cluster"]
    assert rec["distance_class"] == "far"
    assert abs(pc["centroid_dist_km"] - d_centro) < 0.002
    # A3: el record dice desde dónde mide la distancia de la clase y guarda la del cráter
    assert abs(pc["centroid_dist_vent_km"] - d_vent) < 0.002
    assert rec["origen_dist_clase"] == "centro_grilla_x0y0"


def test_con_pos_clase_lo_que_el_tablero_rotula_del_crater_sigue_desde_el_vent():
    """El tablero rotula «km del cráter» con final_hotspot_dist_km (tarjeta, popup, gráfico de distancia, título de la
    marca de cumbre) y con el dist_km de cada píxel: con el origen nuevo tienen que seguir siendo distancias al cráter."""
    rec, (_, d_vent) = _record(True)
    g = MV.grilla_del_volcan(VOLCAN)
    assert abs(rec["final_hotspot_dist_km"] - d_vent) < 0.002
    maximo = max(rec["anomaly_pixels"], key=lambda p: p["bt_k"])
    assert abs(rec["hotspot_dist_km"] - _dist_px(g, maximo["fila"], maximo["col"])[1]) < 0.002
    for p in rec["anomaly_pixels"]:
        dc, dv = _dist_px(g, p["fila"], p["col"])
        assert abs(p["dist_km"] - dv) < 0.01
        assert abs(p["dist_clase_km"] - dc) < 0.01      # la del origen de la clase, aparte (la usa la marca de cumbre)


def test_encendido_y_apagado_difieren_solo_en_los_campos_declarados():
    """Detección, potencia, posición radiante, máximo y píxeles: idénticos. Sólo cambian la clase, su distancia y las
    marcas de origen."""
    a, _ = _record(False)
    b, _ = _record(True)
    pa, pb = a.pop("primary_cluster"), b.pop("primary_cluster")
    assert b.pop("origen_dist_clase") == "centro_grilla_x0y0"
    # el lugar del origen: (X0, Y0) en grados (el mapa dibuja ahí el radio de la cumbre)
    g = MV.grilla_del_volcan(VOLCAN)
    from pyproj import Transformer
    x, y = Transformer.from_crs("EPSG:4326", f"EPSG:{g['epsg']}", always_xy=True).transform(
        b.pop("origen_clase_lon"), b.pop("origen_clase_lat"))
    assert math.hypot(x - X0Y0["x0"], y - X0Y0["y0"]) < 2.0
    assert a.pop("distance_class") != b.pop("distance_class")
    assert pb.pop("centroid_dist_vent_km") == pa["centroid_dist_km"]
    assert pa.pop("centroid_dist_km") != pb.pop("centroid_dist_km")
    assert pa == pb
    for p in b["anomaly_pixels"]:
        p.pop("dist_clase_km")
    assert a == b


# ------------------------------------------------------------------------------------------- calcular_vrp_granulo
def _granulo_y_grilla(monkeypatch):
    """Gránulo mínimo (malla de 1 km alrededor del centro, de noche) y la grilla remuestreada reemplazada por la escena
    de arriba: lo que se prueba es qué origen pasa calcular_vrp_granulo a procesar_grilla, no la interpolación."""
    g = MV.grilla_del_volcan(VOLCAN)
    pos_vent = MV.posicion_de(g, VENT_LAT, VENT_LON)
    foco = _celda_foco(g, pos_vent)
    m13g, m15g = _escena(g, foco)
    monkeypatch.setattr(MV, "remuestrear_grilla", lambda *a, **k: (m13g, m15g))
    fil, col = np.indices((61, 61))
    lat = g["centro_lat"] + (30 - fil) / 111.32
    lon = g["centro_lon"] + (col - 30) / (111.32 * math.cos(math.radians(g["centro_lat"])))
    rad = {"M13": np.full(lat.shape, 0.5), "M15": np.full(lat.shape, 7.0)}
    ang = {"solar_zenith": np.full(lat.shape, 120.0), "sensor_zenith": np.full(lat.shape, 10.0),
           "solar_azimuth": np.full(lat.shape, 0.0), "sensor_azimuth": np.full(lat.shape, 90.0)}
    return rad, lat, lon, ang, _distancias_esperadas(g, foco)


@pytest.mark.parametrize("encendido", [True, False])
def test_calcular_vrp_granulo_usa_x0_y0_solo_con_el_flag(monkeypatch, encendido):
    rad, lat, lon, ang, (d_centro, d_vent) = _granulo_y_grilla(monkeypatch)
    monkeypatch.setattr(PERFIL, FLAG, encendido)
    rec = MV.calcular_vrp_granulo(rad, lat, lon, ang, VOLCAN, VENT_LAT, VENT_LON, INNER_KM, "VIIRS_NOAA20_750")
    d = rec["primary_cluster"]["centroid_dist_km"]
    if encendido:
        assert rec["distance_class"] == "far" and abs(d - d_centro) < 0.002
    else:
        assert rec["distance_class"] == "summit" and abs(d - d_vent) < 0.002
        assert "origen_dist_clase" not in rec


def test_calcular_vrp_granulo_sin_radio_interior_no_cambia_el_origen(monkeypatch):
    """Los 34 de la sombra no tienen inner_radius_km: su clase la arma el tablero con centroid_dist_km desde el vent
    (frontend/index.html, derivarClaseSombra). La decisión 6 es sobre el círculo de MIROVA; sin círculo no se toca."""
    rad, lat, lon, ang, (_, d_vent) = _granulo_y_grilla(monkeypatch)
    monkeypatch.setattr(PERFIL, FLAG, True)
    rec = MV.calcular_vrp_granulo(rad, lat, lon, ang, VOLCAN, VENT_LAT, VENT_LON, None, "VIIRS_NOAA20_750")
    assert rec["distance_class"] is None
    assert abs(rec["primary_cluster"]["centroid_dist_km"] - d_vent) < 0.002
    assert "origen_dist_clase" not in rec


def test_la_caja_de_deteccion_sigue_en_el_crater_con_el_flag(monkeypatch):
    rad, lat, lon, ang, _ = _granulo_y_grilla(monkeypatch)
    monkeypatch.setattr(PERFIL, FLAG, True)
    llamadas = []
    original = MV.caja_roi
    monkeypatch.setattr(MV, "caja_roi", lambda *a, **k: llamadas.append(k.get("celda_crater")) or original(*a, **k))
    MV.calcular_vrp_granulo(rad, lat, lon, ang, VOLCAN, VENT_LAT, VENT_LON, INNER_KM, "VIIRS_NOAA20_750")
    g = MV.grilla_del_volcan(VOLCAN)
    assert llamadas == [MV.celda_de(g, VENT_LAT, VENT_LON)]
    assert llamadas[0] != MV.celda_de(g, *MV.latlon_de(g, *MV.posicion_centro_grilla(g)))


# ------------------------------------------------------------------------------------------- perfil
def _thresholds(nombre):
    return yaml.safe_load(open(REPO / "pipeline" / "profiles" / f"{nombre}.yaml", encoding="utf-8"))["thresholds"]


def test_produccion_lo_enciende_y_el_valor_por_defecto_es_apagado():
    assert _thresholds("mirova_equivalent").get("enable_via_clase_desde_centro_grilla") is True
    assert "enable_via_clase_desde_centro_grilla" not in _thresholds("laboratorio")   # el laboratorio sigue a producción
    texto = (REPO / "pipeline" / "profile.py").read_text(encoding="utf-8")
    assert ('ENABLE_VIA_CLASE_DESDE_CENTRO_GRILLA: bool = bool(_t.get("enable_via_clase_desde_centro_grilla", '
            'False))') in texto


@pytest.mark.parametrize("nombre", ["_s172_retro_paquete", "_s172_retro_k", "sombra_codigo_mirova", "sombra_34",
                                    "_s190_ab_diurno_via_control", "_s190_ab_diurno_via_on"])
def test_perfiles_historicos_no_heredan_el_origen_nuevo(nombre):
    """Sólo hacia adelante: los perfiles que reprocesan historia (reproc-historia-via.yml, reproc-retro-paquete.yml) o
    que son brazos de A/B ya medidos lo declaran apagado, para no heredar en silencio un cambio de producción (A117)."""
    assert _thresholds(nombre).get("enable_via_clase_desde_centro_grilla") is False
