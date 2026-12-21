# -*- coding: utf-8 -*-
"""S231: la auditoría cuenta el día de VIIRS desde el 2026-09-01, donde empieza la historia diurna reprocesada.

POR QUÉ. El piso de R13FAA-102 (tests/test_frontera_dia_viirs_piso_r13faa102_s216.py) salía de la fecha de encendido
del barrido (`DIA_DESDE`, 2026-12-09) menos 7 días: 2026-12-02. Pero el día de VIIRS ya está reprocesado y parejo en los
11 volcanes desde el 2026-09-01 (#1378 del 1-sep al 25-nov y el reproceso s217dia del 26-nov en adelante): del 1-sep al
19-dic, de 4 a 12 records diurnos por volcán y día y ningún día sin record. Con el piso en el 2-dic, las alertas VIIRS
diurnas de MIROVA del 1-sep al 2-dic quedaban fuera de la paridad aunque tenemos sus pasadas: con los datos de main del
2026-12-21, 93 alertas (88 de 1 MW o más), de las que publicamos 89 (84). El piso de la auditoría pasa a una fecha
propia, separada de `DIA_DESDE` (que decide qué baja el barrido y no se toca). Aprobado por Nicolás el 2026-12-21.
Cuando se reprocese el día anterior al 1-sep, este piso se corre hacia atrás en el mismo cambio.
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def _utc(s):
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


@pytest.fixture
def aa(monkeypatch):
    import scripts.auto_audit_weekly as mod
    import corte_dia_barrido as corte
    from pipeline import profile as prof
    monkeypatch.setattr(mod, "_INICIO_DIA_VIIRS", {})
    monkeypatch.setattr(prof, "PROFILE_NAME", "mirova_equivalent")
    monkeypatch.setitem(corte.DIA_DESDE, ("mirova_equivalent", "VIIRS"), date(2026, 12, 9))
    return mod


def _serie(tmp_path, por_volcan):
    for vol, filas in por_volcan.items():
        (tmp_path / f"{vol}.json").write_text(json.dumps({"records": [
            {"sensor": s, "datetime_utc": f, "vrp_mw": 0} for s, f in filas]}), encoding="utf-8")
    return str(tmp_path)


CHILLAN_1SEP = ("VIIRS_NOAA20", "2026-09-01 18:00")   # de día en Chillán (14:00 hora local)
CHILLAN_HOY = ("VIIRS_NOAA20", "2026-12-09 18:00")
LASCAR_AGOSTO = ("VIIRS_NOAA21", "2026-08-15 18:00")   # de día en Láscar, antes del piso


def test_piso_de_la_auditoria_es_el_1_sep_y_no_depende_del_barrido(aa):
    assert aa._piso_dia("VIIRS") == _utc("2026-09-01T00:00:00")


def test_la_frontera_es_el_primer_record_diurno_desde_el_1_sep(aa, tmp_path):
    d = _serie(tmp_path, {"NevadosDeChillan": [CHILLAN_1SEP, CHILLAN_HOY]})
    assert aa.inicio_dia_viirs(d) == _utc("2026-09-01T18:00:00")


def test_un_record_anterior_al_piso_sigue_sin_mover_la_frontera(aa, tmp_path):
    """La protección de R13FAA-102 sigue: un record diurno de antes del 1-sep no adelanta la frontera."""
    d = _serie(tmp_path, {"NevadosDeChillan": [CHILLAN_1SEP], "Lascar": [LASCAR_AGOSTO]})
    assert aa.inicio_dia_viirs(d) == _utc("2026-09-01T18:00:00")


def test_la_alerta_diurna_de_chillan_750_del_24_oct_entra_a_la_paridad(aa, tmp_path):
    """Una de las alertas que se perdía de vista: Chillán VIIRS 750 2026-10-24 18:12 (8,41 MW en la tabla de MIROVA)."""
    import pipeline.profile as prof
    d = _serie(tmp_path, {"NevadosDeChillan": [CHILLAN_1SEP, CHILLAN_HOY]})
    aa.fijar_inicio_dia_viirs(aa.inicio_dia_viirs(d))
    lat, lon = aa._coords_por_volcan()["NevadosDeChillan"]
    with patch.object(prof, "ENABLE_DAYTIME_VIIRS", True):
        assert aa.es_pasada_diurna_descartada("VIIRS750", lat, lon, _utc("2026-10-24T18:12:00")) is False
        assert aa.es_pasada_diurna_descartada("VIIRS750", lat, lon, _utc("2026-08-20T18:12:00")) is True


def test_otro_perfil_no_hereda_el_piso_de_produccion(aa, monkeypatch):
    """El piso es de la serie de producción; la sombra de los 34 sigue con su regla (sin fecha registrada, sin piso)."""
    from pipeline import profile as prof
    monkeypatch.setattr(prof, "PROFILE_NAME", "sombra_34")
    assert aa._piso_dia("VIIRS") is None
