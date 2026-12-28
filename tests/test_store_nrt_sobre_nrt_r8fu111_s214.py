# -*- coding: utf-8 -*-
"""S214 (auditoría integral S213, E-703; cierra la mitad viva de R8FU-111 de la ronda 8 de Codex): el reemplazo
automático de `pipeline/store.py::append_record` sólo ocurre de NRT a Standard. Un NRT nuevo no pisa un NRT guardado,
un Standard nuevo no pisa un Standard guardado y un NRT no pisa un Standard, salvo que el reproceso pida `overwrite`.

POR QUÉ. NASA entrega primero la versión rápida de cada gránulo (NRT, de LANCE) y días después la definitiva
(Standard). MIROVA publica cada pasada desde el NRT, así que lo que el tablero muestra de una pasada cambia sólo
cuando llega el definitivo (invariante escrito en tests/test_nrt_omitir_repetidos_s211.py). R8FU-111 encontró dos
mutaciones de `store.py` que ninguna prueba mataba: la clave sin sensor (M1, la mató #1177 con
`test_identidad_conserva_otro_sensor`) y el reemplazo que acepta NRT sobre NRT (M4). El verificador del frente E de
S213 corrió M4 contra 20 archivos de prueba y siguió vivo: si alguien la introdujera, cada reproceso NRT de una pasada
ya publicada reescribiría lo que MIROVA vio, sin que nadie lo pidiera y sin que la suite se pusiera roja. Esta prueba
la mata. No cambia el código: fija lo que `store.py` ya hace.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría si el reemplazo aceptara NRT sobre NRT? Sí: con M4 inyectada en
memoria (arnés en D:/vrp-trabajo/temporales/s214-pruebas/mutar_store_e703.py) fallan las de defensa. (2) ¿Podría pasar
sin mirar nada? No: las de control (`overwrite` reemplaza en los tres casos, el NRT a Standard sigue reemplazando)
fallarían si `append_record` no reemplazara nunca o si escribiera en otra parte.
"""
import copy

import pytest

from pipeline import store


def r(ver="nrt", vrp=5.0, granulo=None):
    return dict(datetime_utc="2026-11-03 08:05", sensor="MODIS_TERRA", product_version=ver,   # S248: Aqua ya no pasa a la definitiva
                granule=granulo or (ver + ".hdf"), via_codigo_mirova=True, n_anomalous_pixels=3 if vrp else 0,
                vrp_mw=vrp, distance_class="summit" if vrp else None, hotspot_dist_km=0.5,
                diag_codigo_mirova=dict(motivo_vacio=None),
                primary_cluster=dict(vrp_mw=vrp, centroid_dist_km=0.5))


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)

    def put(rec, **kw):
        store.append_record("caso", copy.deepcopy(rec), **kw)
        return store.get_records("caso")
    return put


# Pares (guardado, nuevo) que el reemplazo automático NO debe aceptar. El nuevo trae otro gránulo y otro valor, con la
# alerta en el mismo sentido (5 a 7 MW), para que un reemplazo indebido se vea en el número y no lo frene la regla
# R8FU-103 (que sólo rehúsa cuando la alerta se da vuelta).
NO_REEMPLAZA = [
    pytest.param("nrt", "nrt", id="nrt_sobre_nrt"),
    pytest.param("standard", "standard", id="standard_sobre_standard"),
    pytest.param("standard", "nrt", id="nrt_sobre_standard"),
]


@pytest.mark.parametrize("guardado,nuevo", NO_REEMPLAZA)
def test_sin_overwrite_no_reemplaza(app, guardado, nuevo):
    app(r(guardado, 5.0))
    recs = app(r(nuevo, 7.0, granulo="otro_" + nuevo + ".hdf"))
    assert len(recs) == 1
    got = recs[0]
    assert got["product_version"] == guardado
    assert got["vrp_mw"] == 5.0
    assert got["granule"] == guardado + ".hdf"


@pytest.mark.parametrize("guardado,nuevo", NO_REEMPLAZA)
def test_sin_overwrite_no_reescribe_el_archivo(app, guardado, nuevo):
    app(r(guardado, 5.0))
    p = store.DATA_DIR / "caso.json"
    antes = p.read_bytes()
    app(r(nuevo, 7.0, granulo="otro_" + nuevo + ".hdf"))
    assert p.read_bytes() == antes


# Control: el reproceso explícito sí reemplaza en los mismos tres casos (si no, la prueba de arriba pasaría con un
# append_record que no reemplaza nunca).
@pytest.mark.parametrize("guardado,nuevo", NO_REEMPLAZA)
def test_control_overwrite_reemplaza(app, guardado, nuevo):
    app(r(guardado, 5.0))
    got = app(r(nuevo, 7.0, granulo="otro_" + nuevo + ".hdf"), overwrite=True)[0]
    assert got["product_version"] == nuevo and got["vrp_mw"] == 7.0


# Control: el camino que sí es automático (NRT a Standard medido, misma alerta) sigue reemplazando.
def test_control_nrt_a_standard_reemplaza(app):
    app(r("nrt", 5.0))
    got = app(r("standard", 7.0))[0]
    assert got["product_version"] == "standard" and got["vrp_mw"] == 7.0
