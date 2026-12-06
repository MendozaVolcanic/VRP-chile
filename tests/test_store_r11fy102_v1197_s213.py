# -*- coding: utf-8 -*-
"""S213, verificador limpio de #1197 (R11FY-102): pruebas que matan las mutaciones que sobrevivían a
tests/test_store_r11fy102_foco_crater_s213.py.

POR QUÉ: en las pruebas del PR los tres campos de distancia (hotspot_dist_km, final_hotspot_dist_km y el centroide del
cúmulo) valían siempre lo mismo, así que no distinguían de cuál decide el predicado ni cuál queda guardada en
standard_alternativo (V1197-01). Con las pruebas del PR morían 5 de 11 mutaciones; con éstas, 9 de 11
(D:\vrp-trabajo\temporales\s213\verif_1197\mut\).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Si lo medido estuviera roto, ¿fallaría? Sí: K2, K7 y K9 fallan con el
store.py del tag pre-s212-store-r11fy102 o con las mutaciones M2, M7 y M9, por aserción. (2) Si el instrumento
estuviera muerto, ¿se vería distinto? Sí: K5 exige que el Standard reemplace cuando nada se publica en ninguna versión;
un arreglo que rehusara todo la deja roja. K11 queda como xfail estricta: documenta una diferencia conocida con el
tablero (V1197-02, sin casos hoy); si alguien la arregla, la prueba pasa y el xfail estricto avisa.
"""
import copy

import pytest
from pipeline import store


def r(ver="nrt", vrp=5.0, dist=0.5, clase=None, cdist="=", fdist="=", hdist="=", pc_vrp="=", pc=True):
    cd = dist if cdist == "=" else cdist
    rec = dict(datetime_utc="2026-11-08 08:00", sensor="VIIRS_NOAA20", product_version=ver, granule=ver + ".nc",
               via_codigo_mirova=True, n_anomalous_pixels=3 if vrp else 0, vrp_mw=vrp, distance_class=clase,
               hotspot_dist_km=dist if hdist == "=" else hdist, final_hotspot_dist_km=dist if fdist == "=" else fdist,
               final_hotspot_source="codigo_mirova", diag_codigo_mirova=dict(motivo_vacio=None))
    if pc:
        rec["primary_cluster"] = dict(vrp_mw=vrp if pc_vrp == "=" else pc_vrp, centroid_dist_km=cd)
    return rec


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    def put(rec, **kw):
        store.append_record("caso", copy.deepcopy(rec), **kw)
        return store.get_records("caso")
    return put


def test_k2_sin_centroide_se_publica_como_en_el_tablero(app):
    """mirovaEqVrp no filtra por distancia si centroid_dist_km es null: el NRT sin centroide se publica; un Standard
    con el cúmulo a 8 km no. Es un cruce (mata M2)."""
    app(r(dist=2.0, cdist=None))
    g = app(r("standard", dist=8.0))[0]
    assert g["product_version"] == "nrt", g


def test_k5_sin_alerta_en_las_dos_versiones_sigue_reemplazando(app):
    """Ninguna versión tiene alerta: nada se publica, aunque el cúmulo vacío cambie de lugar (mata M5)."""
    app(r(vrp=0, dist=2.0))
    g = app(r("standard", vrp=0, dist=8.0))[0]
    assert g["product_version"] == "standard" and "standard_alternativo" not in g, g


def test_k7_el_alternativo_guarda_final_hotspot_dist_km_no_hotspot_dist_km(app):
    app(r(dist=2.0))
    g = app(r("standard", dist=8.0, hdist=11.0))[0]
    assert g["product_version"] == "nrt"
    assert g["standard_alternativo"]["final_hotspot_dist_km"] == 8.0, g["standard_alternativo"]


def test_k9_decide_el_centroide_del_cumulo_no_final_hotspot(app):
    """El tablero mira primary_cluster.centroid_dist_km. Si sólo el centroide cruza los 5 km (final_hotspot quieto),
    lo publicado cambia (mata M9)."""
    app(r(dist=2.0))
    g = app(r("standard", dist=2.0, cdist=8.0))[0]
    assert g["product_version"] == "nrt", g


@pytest.mark.xfail(strict=True, reason="V1197-02: el store usa vrp_mw del record; el tablero, primary_cluster.vrp_mw")
def test_k11_cumulo_sin_potencia_no_se_publica_en_el_tablero(app):
    """mirovaEqVrp devuelve pc.vrp_mw: con pc.vrp_mw 0 y vrp_mw > 0 el tablero no publica nada. Un Standard que deja
    el cúmulo sin potencia cambia lo publicado aunque la alerta del record siga."""
    app(r(dist=2.0))
    g = app(r("standard", dist=2.0, pc_vrp=0.0))[0]
    assert g["product_version"] == "nrt", g
