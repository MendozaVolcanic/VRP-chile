# -*- coding: utf-8 -*-
"""S248: en MODIS Aqua se publica la versión rápida de NASA, como MIROVA, y la definitiva queda guardada al lado.

POR QUÉ. NASA publica cada pasada dos veces: rápida, con la posición del satélite estimada, y días después la definitiva. En Aqua
la radiancia es la misma y la posición cambia (32 m en la mediana, hasta 248), lo que reparte distinto el calor entre las celdas. MIROVA usa la
rápida: de 10 alertas del 21 al 27 de diciembre da su cifra en 8, y la definitiva en 1 (experiments/_s248_aqua_rapida, regla escrita antes).
Aprobado por Nicolás el 2026-12-28 (A45, tag pre-s248-aqua). Terra y VIIRS no cambian: ahí las dos versiones dan lo mismo.
"""
import copy

import pytest

from pipeline import store


def r(ver="nrt", vrp=5.0, sensor="MODIS_AQUA", via=True, motivo=None):
    return dict(datetime_utc="2026-12-24 21:15", sensor=sensor, product_version=ver, granule=ver + ".hdf", via_codigo_mirova=via,
                n_anomalous_pixels=3 if vrp else 0, vrp_mw=vrp, distance_class="summit" if vrp else None, hotspot_dist_km=0.5,
                diag_codigo_mirova=dict(motivo_vacio=motivo), primary_cluster=dict(vrp_mw=vrp, centroid_dist_km=0.5))


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)

    def put(rec, **kw):
        store.append_record("caso", copy.deepcopy(rec), **kw)
        return store.get_records("caso")[0]
    return put


def test_aqua_conserva_la_rapida_y_guarda_la_definitiva(app):
    app(r(vrp=19.29))
    g = app(r("standard", 18.03))
    assert g["product_version"] == "nrt" and g["vrp_mw"] == 19.29
    assert g["standard_alternativo"]["product_version"] == "standard" and g["standard_alternativo"]["vrp_mw"] == 18.03


def test_aqua_sin_alerta_en_ninguna_tambien_conserva_la_rapida(app):
    app(r(vrp=0))
    assert app(r("standard", 0))["product_version"] == "nrt"


@pytest.mark.parametrize("sensor", ("MODIS_TERRA", "VIIRS_NOAA20", "VIIRS_NOAA21_750"))
def test_los_demas_siguen_pasando_a_la_definitiva(app, sensor):
    app(r(vrp=19.29, sensor=sensor))
    g = app(r("standard", 18.03, sensor=sensor))
    assert g["product_version"] == "standard" and g["vrp_mw"] == 18.03


def test_una_rapida_sin_medir_o_de_k_si_se_reemplaza(app):
    app(r(vrp=0, motivo="sin_radiancia_valida"))
    assert app(r("standard", 4.0))["product_version"] == "standard"


def test_una_rapida_de_k_se_reemplaza_por_la_via(app):
    app(r(vrp=5.0, via=False))
    assert app(r("standard", 4.0))["product_version"] == "standard"


def test_overwrite_sigue_mandando(app):
    app(r(vrp=19.29))
    assert app(r("standard", 18.03), overwrite=True)["product_version"] == "standard"


def test_repetir_la_definitiva_no_reescribe(app, monkeypatch):
    app(r(vrp=19.29))
    app(r("standard", 18.03))
    veces = []
    monkeypatch.setattr(store, "_save", lambda *a, **k: veces.append(1))
    store.append_record("caso", r("standard", 18.03))
    assert not veces
