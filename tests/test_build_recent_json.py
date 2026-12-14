"""Tests para scripts/build_recent_json.py (fix dashboard liviano S120)."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.build_recent_json import filter_recent, parse_dt  # noqa: E402


def test_parse_dt_formats():
    assert parse_dt("2026-07-15 06:30") == datetime(2026, 7, 15, 6, 30, tzinfo=timezone.utc)
    assert parse_dt("2026-07-15T06:30") == datetime(2026, 7, 15, 6, 30, tzinfo=timezone.utc)
    assert parse_dt("2026-07-15") == datetime(2026, 7, 15, 0, 0, tzinfo=timezone.utc)
    assert parse_dt("") is None
    assert parse_dt("garbage") is None


def test_filter_recent_keeps_only_recent_and_metadata():
    cutoff = datetime(2026, 4, 7, tzinfo=timezone.utc)  # 100 días antes de 2026-07-16
    doc = {
        "updated": "2026-07-16T00:00",
        "records": [
            {"datetime_utc": "2026-07-15 06:30", "vrp_mw": 1.0},  # dentro
            {"datetime_utc": "2026-05-01 00:00", "vrp_mw": 2.0},  # dentro
            {"datetime_utc": "2025-09-15 00:00", "vrp_mw": 3.0},  # fuera (backfill)
            {"datetime_utc": "", "vrp_mw": 9.0},                  # sin fecha → fuera
        ],
    }
    out = filter_recent(doc, cutoff)
    assert len(out["records"]) == 2
    assert {r["vrp_mw"] for r in out["records"]} == {1.0, 2.0}
    assert out["updated"] == "2026-07-16T00:00"  # metadata conservada
    assert out["_recent_window_days"] == 100
    # el doc original NO se muta
    assert len(doc["records"]) == 4


def test_filter_recent_list_form():
    cutoff = datetime(2026, 4, 7, tzinfo=timezone.utc)
    doc = [{"datetime_utc": "2026-07-15 06:30"}, {"datetime_utc": "2024-01-01 00:00"}]
    out = filter_recent(doc, cutoff)
    assert len(out["records"]) == 1


# S223: la copia liviana no lleva diag_codigo_mirova.s1 (28 % de su texto y 40 % de lo comprimido, sin uso en el tablero).
def test_filter_recent_quita_s1_del_diag_sin_mutar_ni_tocar_lo_demas():
    cutoff = datetime(2026, 4, 7, tzinfo=timezone.utc)
    diag = {"s1": {"pasada1": {"sd_nti": 0.1}}, "motivo_vacio": None, "dayflag": 0, "vrp_mw_valor_archivo": 1.5}
    doc = {"records": [
        {"datetime_utc": "2026-07-15 06:30", "vrp_mw": 1.0, "diag_codigo_mirova": diag},
        {"datetime_utc": "2026-07-15 07:30", "vrp_mw": 0.0, "diag_codigo_mirova": None},
        {"datetime_utc": "2026-07-15 08:30", "vrp_mw": 0.0},
    ]}
    out = filter_recent(doc, cutoff)
    d0 = out["records"][0]["diag_codigo_mirova"]
    assert "s1" not in d0
    assert d0 == {"motivo_vacio": None, "dayflag": 0, "vrp_mw_valor_archivo": 1.5}
    assert out["records"][1]["diag_codigo_mirova"] is None and "diag_codigo_mirova" not in out["records"][2]
    assert out["records"][0]["vrp_mw"] == 1.0
    # el doc original (el <vol>.json completo del sitio) conserva s1
    assert "s1" in doc["records"][0]["diag_codigo_mirova"]


def test_ninguna_pagina_del_tablero_lee_s1():
    """Si una página empieza a leer el diagnóstico s1, la copia liviana debe volver a llevarlo
    (scripts/build_recent_json.py, CAMPOS_DIAG_SIN_USO_EN_TABLERO)."""
    import re
    from scripts.build_recent_json import CAMPOS_DIAG_SIN_USO_EN_TABLERO
    assert CAMPOS_DIAG_SIN_USO_EN_TABLERO == ("s1",)
    fe = Path(__file__).resolve().parents[1] / "frontend"
    if not fe.is_dir():
        import pytest
        pytest.skip("frontend/ no está en este checkout")
    claves = re.compile(r"\b(pasada1|pasada2|celda_decisiva|sd_nti|sd_eti|mu_nti|mu_eti|u_nti1|u_nti2|u_eti1|u_eti2)\b"
                        r"|diag_codigo_mirova\s*(\.\s*s1\b|\[\s*[\"']s1[\"']\s*\])")
    hallados = []
    for f in list(fe.rglob("*.js")) + list(fe.rglob("*.html")):
        for i, linea in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if claves.search(linea):
                hallados.append(f"{f.relative_to(fe)}:{i}")
    assert not hallados, hallados
