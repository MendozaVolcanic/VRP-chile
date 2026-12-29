# -*- coding: utf-8 -*-
"""S221: Copahue VIIRS 750 busca con la caja `circulo` (la de ejemplo del .m más el círculo de inner_radius_km alrededor
de (X0, Y0)), y ningún otro volcán ni sensor cambia.

POR QUÉ. En S220, de 46 pasadas con alerta de MIROVA y ningún píxel nuestro, la de Copahue VIIRS 750 del 2026-08-10
05:54 tenía el píxel de MIROVA (celda (29, 30), a 3,72 km de (X0, Y0)) una fila al norte del 7 x 7 sensible de `def`:
con el umbral conservador no alcanzaba (margen 0,976) y con el sensible pasaba de sobra (3,563). El A/B preregistrado
de S221 (driver y cajas en la rama s221-ab-fuera-caja, experiments/_s221_ab_fuera_caja/) midió esa caja (brazo
B1) en las cuatro estaciones de 2026: recupera esa alerta (0,422 MW contra 0,40 de MIROVA) y no enciende ninguna otra
noche en 780 pasadas (175 noches limpias). Adoptarla fue aprobado por Nicolás el 2026-12-13.

Qué fija:
  1. grillas_mirova.yaml pone `circulo` en Copahue y deja la ROI de los demás como estaba en main (fc2ceba20).
  2. caja_roi("circulo") es exactamente el brazo B1 medido, armado aquí de cero (no con la función que se prueba).
  3. calcular_vrp_granulo entrega esa caja al detector en Copahue VIIRS 750 (lo que corre producción, sombra,
     laboratorio y reprocesos), y en los otros 54 volcanes y en MODIS y VIIRS 375 entrega la misma caja que en main.
  4. Una escena sintética con la celda de MIROVA 2 K más tibia alerta esa celda en Copahue (en main, no).
Las dos preguntas del instrumento: (1) mide la caja que usa la vía porque la captura en la llamada real a
procesar_grilla; (2) puede fallar: contra main (Copahue en def) dan rojo 1, 2, 3 y 4, y las mutaciones de la descripción
del PR (centro en n // 2, radio mayor, sin la caja def, sin pos_centro, otro volcán con circulo) dan rojo por aserción.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import mirova_v750_codigo as MV  # noqa: E402
from pipeline.geo_utils import get_detection_anchor  # noqa: E402

GRILLAS = ROOT / "pipeline" / "grillas_mirova.yaml"
VOLCANES = ROOT / "volcanoes.yaml"
HUELLAS = ROOT / "tests" / "datos_s221_cajas_main.json"
# roi_v750 en main fc2ceba20 (antes de este cambio): crater en Cordón Caulle, sens en Tupungatito, def en los demás.
ROI_V750_MAIN = {"PuyehueCordonCaulle": "crater", "Tupungatito": "sens"}
CELDA_MIROVA_2026_08_10 = (29, 30)


def _grillas():
    return yaml.safe_load(GRILLAS.read_text(encoding="utf-8"))["volcanes"]


def _volcanes():
    return {v["name"]: v for v in yaml.safe_load(VOLCANES.read_text(encoding="utf-8"))["volcanoes"]}


def _b1_de_cero(g, inner_km):
    """El brazo B1 del A/B S221 (experiments/_s221_ab_fuera_caja/cajas.py en la rama s221-ab-fuera-caja), escrito de
    cero: anillo 21 x 21 conservador, 7 x 7 sensible al centro de la grilla, más sensible toda celda cuyo centro está a
    <= inner_km (más 1e-9 km) de (X0, Y0) en posición fraccionaria."""
    n, paso = int(g["n"]), float(g["paso"])
    c = n // 2
    b = np.zeros((n, n))
    b[c - 10:c + 11, c - 10:c + 11] = 1
    b[c - 3:c + 4, c - 3:c + 4] = 2
    f0 = (g["ul_y"] - float(g["y0"])) / paso - 0.5
    c0 = (float(g["x0"]) - g["ul_x"]) / paso - 0.5
    r, q = np.indices((n, n))
    b[np.hypot(r - f0, q - c0) * paso / 1000.0 <= inner_km + 1e-9] = 2
    return b


def _pasada_sintetica(g, familia, celda_tibia=None, exceso_k=2.0):
    """Un «gránulo» cuyos píxeles son los centros de celda de la grilla del volcán: fondo quieto con ruido sembrado y,
    si se pide, una celda más tibia en el MIR. De noche, sin reflejo solar."""
    from pyproj import Transformer
    cfg = MV.FAMILIAS[familia]
    n, paso = int(g["n"]), float(g["paso"])
    xs = g["ul_x"] + paso * (np.arange(n) + 0.5)
    ys = g["ul_y"] - paso * (np.arange(n) + 0.5)
    X, Y = np.meshgrid(xs, ys)
    lon, lat = Transformer.from_crs(f"EPSG:{g['epsg']}", "EPSG:4326", always_xy=True).transform(X, Y)
    rng = np.random.default_rng(221)
    t15 = 262.0 + rng.normal(0, 0.4, (n, n))
    t13 = t15 + 2.0 + rng.normal(0, 0.4, (n, n))
    if celda_tibia is not None:
        t13[celda_tibia] += exceso_k
    b_mir, b_tir = cfg["bandas"]
    rad = {b_mir: MV.temperatura_a_radiancia(t13, cfg["lam_mir"]), b_tir: MV.temperatura_a_radiancia(t15, cfg["lam_tir"])}
    ang = {"sensor_zenith": np.full((n, n), 20.0), "sensor_azimuth": np.full((n, n), 100.0),
           "solar_zenith": np.full((n, n), 120.0), "solar_azimuth": np.full((n, n), 10.0)}
    return rad, np.asarray(lat, float), np.asarray(lon, float), ang


def _caja_que_recibe_el_detector(monkeypatch, nombre, familia, v):
    """Corre calcular_vrp_granulo y devuelve (caja que llegó a procesar_grilla, record)."""
    cfg = MV.FAMILIAS[familia]
    g = MV.grilla_del_volcan(nombre, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
    rad, lat, lon, ang = _pasada_sintetica(g, familia)
    vlat, vlon = get_detection_anchor(v)     # el ancla que run_pipeline pasa como vent_lat, vent_lon
    cap = {}
    orig = MV.procesar_grilla

    def espia(m13g, m15g, grilla, box, *a, **kw):
        cap["box"] = np.array(box, float)
        return orig(m13g, m15g, grilla, box, *a, **kw)

    monkeypatch.setattr(MV, "procesar_grilla", espia)
    rec = MV.calcular_vrp_granulo(rad, lat, lon, ang, nombre, vlat, vlon, v.get("inner_radius_km"), "sintetico",
                                  familia=familia)
    monkeypatch.setattr(MV, "procesar_grilla", orig)
    return cap.get("box"), rec, g


def test_el_yaml_pone_circulo_solo_en_copahue():
    gr = _grillas()
    assert gr["Copahue"]["roi_v750"] == "circulo"
    otros = {v: d.get("roi_v750", "def") for v, d in gr.items() if v != "Copahue"}
    assert otros == {v: ROI_V750_MAIN.get(v, "def") for v in otros}
    assert all("roi_modis" not in d for d in gr.values())   # MODIS sigue con def en todos
    assert "circulo" in MV.TIPOS_ROI


def test_caja_circulo_es_el_brazo_b1_medido():
    g = MV.grilla_del_volcan("Copahue")
    ik = _volcanes()["Copahue"]["inner_radius_km"]
    assert ik == 4
    b = MV.caja_roi("circulo", n=g["n"], inner_km=ik, pos_centro=MV.posicion_centro_grilla(g), paso_m=g["paso"])
    esperada = _b1_de_cero(g, ik)
    assert np.array_equal(b, esperada)
    assert int((b == 2).sum()) == 86 and int((b == 1).sum()) == 355     # g1_geometria_salida.txt del A/B
    assert b[CELDA_MIROVA_2026_08_10] == 2
    d = MV.caja_roi("def", n=g["n"], paso_m=g["paso"])
    assert np.all(b[d == 2] == 2)                                        # sólo agrega celdas sensibles


def test_caja_circulo_conserva_el_cuadro_def_con_un_radio_chico():
    """La definición es def MÁS el círculo: con un radio que no cubre el 7 x 7 (1 km), el cuadro def sigue sensible y
    el círculo agrega lo suyo. En Copahue (4 km) el círculo ya contiene el 7 x 7, así que sin esta prueba quitar el
    cuadro pasaría inadvertido (mutación M3 del PR)."""
    g = MV.grilla_del_volcan("Copahue")
    b = MV.caja_roi("circulo", n=g["n"], inner_km=1.0, pos_centro=MV.posicion_centro_grilla(g), paso_m=g["paso"])
    assert np.array_equal(b, _b1_de_cero(g, 1.0))
    d = MV.caja_roi("def", n=g["n"], paso_m=g["paso"])
    assert np.all(b[d == 2] == 2) and int((b == 2).sum()) == 49    # el círculo de 1 km cae dentro del 7 x 7


def test_caja_circulo_pide_radio_y_centro():
    with pytest.raises(ValueError):
        MV.caja_roi("circulo", n=67, inner_km=4)
    with pytest.raises(ValueError):
        MV.caja_roi("circulo", n=67, pos_centro=(32.67, 33.33))


def test_la_via_entrega_el_circulo_en_copahue_v750(monkeypatch):
    v = _volcanes()["Copahue"]
    box, rec, g = _caja_que_recibe_el_detector(monkeypatch, "Copahue", "VIIRS750", v)
    assert box is not None
    assert np.array_equal(box, _b1_de_cero(g, v["inner_radius_km"]))
    assert rec["diag_codigo_mirova"]["roi"] == "circulo"


def test_la_celda_de_mirova_del_2026_08_10_alerta_en_copahue(monkeypatch):
    """Escena sintética fiel en lo que decide: la celda (29, 30) 2 K más tibia en el MIR que su entorno quieto. Con la
    caja def queda bajo el umbral conservador (lo comprueba el final de esta prueba); con circulo alerta."""
    v = _volcanes()["Copahue"]
    g = MV.grilla_del_volcan("Copahue")
    rad, lat, lon, ang = _pasada_sintetica(g, "VIIRS750", celda_tibia=CELDA_MIROVA_2026_08_10)
    rec = MV.calcular_vrp_granulo(rad, lat, lon, ang, "Copahue", v["vent_lat"], v["vent_lon"], v["inner_radius_km"],
                                  "sintetico", familia="VIIRS750")
    celdas = {(p["fila"], p["col"]) for p in rec["anomaly_pixels"]}
    assert CELDA_MIROVA_2026_08_10 in celdas, celdas
    # y la misma escena con la caja de main no la alerta: el cambio es la caja, no el insumo
    box_def = MV.caja_roi("def", n=g["n"], paso_m=g["paso"])
    m13g, m15g = MV.remuestrear_grilla(lat, lon, rad["M13"], rad["M15"], g)
    pos = MV.posicion_de(g, v["vent_lat"], v["vent_lon"])
    rec_def = MV.procesar_grilla(m13g, m15g, g, box_def, 0, 90.0, pos, v["inner_radius_km"], "sintetico")
    assert CELDA_MIROVA_2026_08_10 not in {(p["fila"], p["col"]) for p in rec_def["anomaly_pixels"]}


@pytest.mark.parametrize("familia", ("VIIRS750", "MODIS", "VIIRS375"))
def test_los_demas_volcanes_y_sensores_reciben_la_caja_de_main(monkeypatch, familia):
    """La caja que llega al detector, en los 55 volcanes, es byte a byte la que entregaba main fc2ceba20 (huellas en
    tests/datos_s221_cajas_main.json, sacadas corriendo la vía de main sobre esta misma pasada sintética; script
    generar_cajas_main.py en la descripción del PR), salvo Copahue en VIIRS 750, que tiene que ser distinta. No usa
    caja_roi para calcular lo esperado: un cambio de la función en otra rama de la caja también saldría aquí. S250: producción
    pone encima, en VIIRS 375, la caja de MIROVA (D43); aquí se mide la de abajo, la que siguen usando los volcanes sin MIROVA. La
    nueva la fijan tests/test_reglas_mirova_s250.py y tests/test_encender_viirs_s250.py."""
    import pipeline.profile as PERFIL
    for k in ("ENABLE_V375_CAJA_CENTRO", "ENABLE_V375_CAJA_CAULLE"):
        monkeypatch.setattr(PERFIL, k, False)
    main = json.loads(HUELLAS.read_text(encoding="utf-8"))["cajas"]
    distintas, iguales_copahue = [], None
    for nombre, v in _volcanes().items():
        box, rec, g = _caja_que_recibe_el_detector(monkeypatch, nombre, familia, v)
        assert box is not None, nombre
        h = hashlib.sha256(np.ascontiguousarray(box, dtype="<f8").tobytes()).hexdigest()
        ref = main[f"{nombre}|{familia}"]
        if familia == "VIIRS750" and nombre == "Copahue":
            iguales_copahue = h == ref["sha256"]
            continue
        if h != ref["sha256"] or list(box.shape) != ref["forma"]:
            distintas.append(nombre)
    assert distintas == [], (familia, distintas)
    assert len(main) == 165
    if familia == "VIIRS750":
        assert iguales_copahue is False      # y en Copahue V750 sí cambió
