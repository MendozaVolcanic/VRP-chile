# -*- coding: utf-8 -*-
"""S228: un record diurno NUESTRO anterior a la frontera del día de VIIRS no puede tapar una alerta nocturna perdida de la
misma fecha UTC (scripts/auto_audit_weekly.py::nuestros_por_noche)."""
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import auto_audit_weekly as aa  # noqa: E402

V, B = "NevadosDeChillan", "VIIRS375"


def _rec(fecha, vrp):
    return {"datetime_utc": fecha, "sensor": "VIIRS_NOAA20", "via_codigo_mirova": True, "vrp_mw": vrp,
            "distance_class": "summit", "sensor_zenith_deg": 10.0,
            "primary_cluster": {"vrp_mw": vrp, "centroid_dist_km": 0.5}} if vrp else {
            "datetime_utc": fecha, "sensor": "VIIRS_NOAA20", "via_codigo_mirova": True, "vrp_mw": 0}


def _noche(monkeypatch, frontera):
    monkeypatch.setattr(aa, "inicio_dia_viirs", lambda directorio=None: frontera)
    monkeypatch.setattr(aa, "detector_de_record", lambda *a, **k: "X")
    monkeypatch.setattr(aa, "detector_de_noche", lambda *a, **k: "X")
    recs = {V: [_rec("2026-10-20 05:30", 0), _rec("2026-10-20 18:30", 12.0)]}
    n = aa.nuestros_por_noche(recs, ("2026-10-01", "2026-10-31"), None)
    return aa.recall_por_sensor({(V, B, "2026-10-20"): 5.0}, n["vistos"], n["ours"], [B], {V})[B]


def test_el_dia_anterior_a_la_frontera_no_tapa_la_noche(monkeypatch):
    r = _noche(monkeypatch, datetime(2026, 12, 2, tzinfo=timezone.utc))
    assert r["n_noches"] == 1 and r["recall_dash_pct"] == 0.0


def test_el_dia_posterior_a_la_frontera_cuenta_como_antes(monkeypatch):
    r = _noche(monkeypatch, datetime(2026, 9, 1, tzinfo=timezone.utc))
    assert r["recall_dash_pct"] == 100.0


# Verificador de #1364: sin estos casos se podía limitar el salto a VIIRS 375, o descartar por fecha u hora, sin que nada
# lo notara.
FRONTERA = datetime(2026, 12, 2, tzinfo=timezone.utc)


def _descartada(monkeypatch, balde, fecha, latlon=(-36.863, -71.377)):
    monkeypatch.setattr(aa, "inicio_dia_viirs", lambda directorio=None: FRONTERA)
    monkeypatch.setattr(aa, "inicio_dia_modis", lambda directorio=None: FRONTERA)
    return aa._pasada_propia_descartada(balde, latlon, fecha)


@pytest.mark.parametrize("balde", ["MODIS", "VIIRS375", "VIIRS750"])
def test_los_tres_sensores_saltan_solo_el_dia_anterior_a_la_frontera(monkeypatch, balde):
    assert _descartada(monkeypatch, balde, "2026-11-30 18:30") is True
    assert _descartada(monkeypatch, balde, "2026-11-30 05:30") is False    # noche anterior a la frontera
    assert _descartada(monkeypatch, balde, "2026-12-03 18:30") is False    # día posterior a la frontera
    assert _descartada(monkeypatch, balde, "2026-11-30 12:40") is True     # el día lo dice el Sol, no una hora fija


def test_sin_fecha_legible_o_sin_coordenadas_no_se_descarta(monkeypatch):
    assert _descartada(monkeypatch, "VIIRS375", "sin fecha") is False
    assert _descartada(monkeypatch, "VIIRS375", "2026-11-30 18:30", latlon=None) is False
