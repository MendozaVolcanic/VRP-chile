# -*- coding: utf-8 -*-
"""S207 (issue #1162): las dos pasadas MODIS diurnas de Nevados de Chillán juzgadas en #1158 pasan a
PERDIDAS_ACEPTADAS, y ninguna otra pasada.

POR QUÉ: el audit semanal del 2026-11-30 quedó FUERA DE BANDA por dos alertas protegidas de MIROVA sin publicar:
Chillán MODIS 2026-11-13 12:55 (10,26 MW) y 2026-11-29 21:50 (3,46 MW), las dos de día. Son las mismas que el issue
#1158 diagnosticó (experiments/_s206_modis_dia_1158/): la vía las midió al 97 % y al 88 % de su umbral de contraste
diurno; el umbral absoluto de NTI no alertó en ninguna pasada diurna de Chillán y la regla «o» del texto del paper las
recuperaría a cambio de 34 falsas alarmas o más. Nicolás decidió anotarlas como alertas marginales no reproducibles
(aprobado por Nicolás el 2026-11-30; #1159, ficha v1.133), pero esa anotación sólo llegó a la vigilancia de la guardia de MODIS
(experiments/_s171_modd_adopcion/sombra_pasadas_juzgadas_modis.json), no al audit, que tiene su propio registro. Sin la
entrada, el flag vuelve cada semana hasta que las pasadas salgan de la ventana de 60 días (fines de enero).
Control: cualquier otra pasada (otro minuto, otro día, otro sensor, otro volcán) sigue siendo flag.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scripts.auto_audit_weekly as aa  # noqa: E402

FRONTERA = "2026-09-18"
WIN = ("2026-10-01", "2026-11-30")
CLAVES = [("NevadosDeChillan", "MODIS", "2026-11-13 12:55"), ("NevadosDeChillan", "MODIS", "2026-11-29 21:50")]


def _fila(vol, b, fecha, vrp, dist=None):
    return {"volcano": vol, "sensor_bucket": b, "fecha_utc": fecha, "vrp_mw": vrp, "tipo": "ALERTA_TERMICA",
            "source": "CONS", "dist_km": dist}


def _brec(vol, b, fecha, pub, sensor):
    dt = datetime.strptime(fecha, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    return {"vol": vol, "b": b, "dt": dt, "noche": fecha[:10], "pub": pub, "sha": "abc", "sensor": sensor}


def _protegidas(filas, recs):
    return aa.alertas_protegidas(filas, recs, WIN, FRONTERA, diurna=lambda *a: False)


@pytest.mark.parametrize("clave", CLAVES)
def test_las_dos_estan_en_el_registro_con_su_issue(clave):
    assert clave in aa.PERDIDAS_ACEPTADAS
    motivo = aa.PERDIDAS_ACEPTADAS[clave]
    assert "#1158" in motivo and "#1162" in motivo


@pytest.mark.parametrize("clave,vrp,sensor", [(CLAVES[0], 10.26, "MODIS_TERRA"), (CLAVES[1], 3.46, "MODIS_AQUA")])
def test_no_son_flag_y_se_informan_como_aceptadas(clave, vrp, sensor):
    vol, b, minuto = clave
    lista = _protegidas([_fila(vol, b, minuto + ":00", vrp, dist=1.0)], [_brec(vol, b, minuto, False, sensor)])
    assert [(p["estado"], p["perdida_aceptada"]) for p in lista] == [("sin_publicar", True)]
    assert aa.flags_protegidas(lista, "K") == []
    aparte = aa.protegidas_aparte(lista, "K")
    assert len(aparte) == 1 and "pérdida aceptada" in aparte[0] and f"{vol} MODIS {minuto}" in aparte[0]


@pytest.mark.parametrize("vol,b,fecha,sensor", [
    ("NevadosDeChillan", "MODIS", "2026-11-13 14:35:00", "MODIS_AQUA"),       # otra pasada del mismo día
    ("NevadosDeChillan", "MODIS", "2026-11-14 12:55:00", "MODIS_TERRA"),      # otro día, misma hora
    ("NevadosDeChillan", "VIIRS375", "2026-11-29 21:50:00", "VIIRS_NOAA21"),  # mismo minuto, otro sensor
    ("Villarrica", "MODIS", "2026-11-29 21:50:00", "MODIS_AQUA"),             # mismo minuto, otro volcán
])
def test_el_registro_no_acepta_ninguna_otra_pasada(vol, b, fecha, sensor):
    lista = _protegidas([_fila(vol, b, fecha, 1.5)], [_brec(vol, b, fecha[:16], False, sensor)])
    assert lista[0]["perdida_aceptada"] is False
    assert len(aa.flags_protegidas(lista, "K")) == 1
    assert aa.protegidas_aparte(lista, "K") == []
