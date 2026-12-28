# -*- coding: utf-8 -*-
"""S210 (auditoría de Codex, ronda 8, R8FU-103; decisión de Nicolás del 2026-12-03, opción conservadora; A45 con tag
`pre-s210-store-r8fu103`).

EL FENÓMENO. MIROVA publica cada pasada desde la versión rápida de NASA (NRT, de LANCE) y no la vuelve a calcular cuando
días después llega la definitiva (Standard). Nosotros, desde S12, reemplazábamos el record NRT por el Standard. Si el
Standard daba vuelta la alerta, publicábamos algo que MIROVA no vio: en noviembre, 2 de 1.391 transiciones, las dos con
una alerta que nace con el Standard donde MIROVA dijo RUTINA (Láscar MODIS Aqua 2026-11-08 08:00, 0,246 MW; Chillán MODIS
Aqua 2026-11-28 21:10, 16,45 MW de día). Medido: D:\\vrp-trabajo\\temporales\\s210\\r8fu103\\medir_volteos_salida.txt.

EL ARREGLO. Si el NRT se midió y el Standard medido da vuelta la alerta (aparece o desaparece), se mantiene el NRT
publicado y el Standard se guarda en el record como `standard_alternativo` (sus números, para mirarlo después). Un
Standard que sólo corrige el valor de una alerta que sigue siendo alerta, o el de una pasada que sigue sin alerta, sigue
reemplazando; un NRT sin medir sigue siendo reemplazado por un Standard medido; `overwrite` sigue mandando.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría antes del arreglo? Sí: con el store.py del tag caen las pruebas del
volteo (el Standard reemplazaba). (2) ¿Podría pasar sin mirar nada? No: las de control (corrección de valor, NRT sin
medir, overwrite) exigen el reemplazo y fallarían si el arreglo rehusara todo.
"""
import copy

import pytest

from pipeline import store


def r(ver="nrt", vrp=5.0, via=True, motivo=None):
    return dict(datetime_utc="2026-11-08 08:00", sensor="MODIS_TERRA", product_version=ver,   # S248: Aqua ya no pasa a la definitiva
                granule=ver + ".hdf", via_codigo_mirova=via, n_anomalous_pixels=3 if vrp else 0,
                vrp_mw=vrp, distance_class="summit" if vrp else None, hotspot_dist_km=0.5,
                diag_codigo_mirova=dict(motivo_vacio=motivo),
                primary_cluster=dict(vrp_mw=vrp, centroid_dist_km=0.5))


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)

    def put(rec, **kw):
        store.append_record("caso", copy.deepcopy(rec), **kw)
        return store.get_records("caso")
    return put


def test_alerta_que_nace_con_el_standard_no_se_publica(app):
    """El caso de Láscar del 8-nov: NRT medido sin alerta, Standard medido con 0,246 MW."""
    app(r(vrp=0))
    got = app(r("standard", 0.246))
    assert len(got) == 1
    g = got[0]
    assert g["product_version"] == "nrt" and g["vrp_mw"] == 0, g
    alt = g["standard_alternativo"]
    assert alt["product_version"] == "standard" and alt["vrp_mw"] == 0.246 and alt["n_anomalous_pixels"] == 3


def test_alerta_que_el_standard_retira_se_mantiene(app):
    app(r(vrp=5.0))
    g = app(r("standard", 0))[0]
    assert g["product_version"] == "nrt" and g["vrp_mw"] == 5.0 and g["standard_alternativo"]["vrp_mw"] == 0


def test_volteo_repetido_es_idempotente(app):
    app(r(vrp=0))
    app(r("standard", 0.246))
    got = app(r("standard", 0.246))
    assert len(got) == 1 and got[0]["product_version"] == "nrt" and got[0]["standard_alternativo"]["vrp_mw"] == 0.246


@pytest.mark.parametrize("antes,despues", [(5.0, 2.0), (5.0, 7.0), (0, 0)])
def test_control_corregir_el_valor_sin_voltear_sigue_reemplazando(app, antes, despues):
    app(r(vrp=antes))
    g = app(r("standard", despues))[0]
    assert g["product_version"] == "standard" and g["vrp_mw"] == despues and "standard_alternativo" not in g


def test_control_nrt_sin_medir_lo_reemplaza_un_standard_medido(app):
    app(r(vrp=0, motivo="escena_invalida"))
    g = app(r("standard", 0.246))[0]
    assert g["product_version"] == "standard" and g["vrp_mw"] == 0.246


def test_control_overwrite_manda(app):
    app(r(vrp=0))
    g = app(r("standard", 0.246), overwrite=True)[0]
    assert g["product_version"] == "standard" and g["vrp_mw"] == 0.246


def test_el_volteo_repetido_no_reescribe_el_archivo(app, tmp_path, monkeypatch):
    """Verificador limpio de S210: cada corrida NRT (cada 2 h) vuelve a ofrecer el Standard; si el alternativo guardara
    algo que cambia por corrida (processed_utc), el JSON se reescribiría y habría un commit de datos cada 2 h. El reloj
    del store avanza 2 h entre corridas (si no, dos llamadas en el mismo segundo esconderían el cambio)."""
    from datetime import datetime as _dt, timedelta, timezone
    reloj = {"t": _dt(2026, 12, 3, 8, 0, tzinfo=timezone.utc)}

    class Reloj(_dt):
        @classmethod
        def now(cls, tz=None):
            reloj["t"] += timedelta(hours=2)
            return reloj["t"]

    monkeypatch.setattr(store, "datetime", Reloj)
    app(r(vrp=0))
    app(r("standard", 0.246))
    archivo = next(tmp_path.glob("*.json"))
    antes = archivo.read_bytes()
    app(r("standard", 0.246))
    assert archivo.read_bytes() == antes
