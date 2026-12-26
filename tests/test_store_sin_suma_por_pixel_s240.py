# -*- coding: utf-8 -*-
"""S240 (hallazgo R17-03 de la auditoría de Codex, ronda 17): store.py ya no suma la potencia píxel por píxel.

POR QUÉ. La potencia de una pasada se calcula una sola vez, en el detector: la suma de todos los píxeles alertados. La
suma opcional de store.py (S37, apagada en producción) la rehacía desde la lista de píxeles, y la vía «código MIROVA» no
guarda potencia por píxel: encendida, habría escrito 0 MW en una pasada con calor. Ese campo sólo lo leían dos guiones de un
experimento viejo (experiments/84 y 85), con respaldo a vrp_mw. Retirada con
aprobación de Nicolás el 2026-12-26 (A45, tag pre-s240-suma-por-pixel).

QUÉ FIJA: un record positivo de la vía conserva su potencia y no gana un campo en 0, aunque algún perfil vuelva a pedir
la suma; y nadie en pipeline/ vuelve a nombrar el interruptor.
"""
from pathlib import Path

import pytest

import pipeline.store as store

RAIZ = Path(__file__).resolve().parents[1]
CAMPOS = ("vrp_mw_sum_active", "hotspot_dist_km_furthest")


@pytest.mark.parametrize("con_potencia_por_pixel", [False, True])
def test_un_record_con_calor_no_gana_una_suma_aparte(tmp_path, monkeypatch, con_potencia_por_pixel):
    monkeypatch.setattr(store, "ENABLE_SUM_VRP_REPORTING", True, raising=False)
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    px = {"lat": -23.37, "lon": -67.73, "dist_km": 0.4, "bt_k": 285.0}
    if con_potencia_por_pixel:
        px["vrp_mw"] = 0.216
    store.append_record("Lascar", {
        "datetime_utc": "2026-12-25 08:10", "sensor": "MODIS_AQUA", "vrp_mw": 0.432, "via_codigo_mirova": True,
        "hotspot_dist_km": 0.4, "anomaly_pixels": [px, dict(px)], "product_version": "nrt"})
    r = store.get_records("Lascar")[0]
    assert r["vrp_mw"] == pytest.approx(0.432) and len(r["anomaly_pixels"]) == 2
    assert [c for c in CAMPOS if c in r] == []


def test_nadie_en_pipeline_nombra_el_interruptor():
    archivos = [p for p in (RAIZ / "pipeline").rglob("*") if p.suffix in (".py", ".yaml") and "_archive" not in p.parts]
    assert len(archivos) > 30, "la búsqueda tiene que mirar los perfiles y los módulos"
    assert [p.name for p in archivos if "sum_vrp_reporting" in p.read_text(encoding="utf-8").lower()] == []
