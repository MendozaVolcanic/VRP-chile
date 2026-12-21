# -*- coding: utf-8 -*-
"""S216 (R13FAA-102 de la ronda 13 de Codex, decisión 4 del acta aprobada por Nicolás el 2026-12-09): la frontera del
día de VIIRS en la auditoría semanal tiene piso.

POR QUÉ. La historia no se reprocesa de día: la auditoría cuenta el VIIRS diurno de MIROVA sólo desde la frontera, el
primer record VIIRS diurno de la serie (tests/test_perfil_dia_viirs_s216.py). Pero ese mínimo es global: un solo record
diurno antiguo de CUALQUIER volcán (un reproceso de una ventana vieja con el día ya encendido) adelantaba la frontera para
los once y para los dos sensores, y todas las alertas diurnas de MIROVA anteriores al encendido pasaban a contar como
pasadas que miramos y no vimos: falsas alarmas de recall en la semanal, sin que el detector cambie (el verificador lo
reprodujo con un record de Láscar del 1-oct: la pasada de Chillán 750 del 20-nov dejaba de descartarse,
D:/vrp-trabajo/temporales/s216/verif_r13/rep_102.txt).

Arreglo aprobado: frontera global, pero ignorando los records diurnos anteriores a la fecha de encendido registrada
(`DIA_DESDE` de scripts/corte_dia_barrido.py) menos los 7 días que rellena el NRT (`default_date_window`,
scripts/run_pipeline.py). La frontera sigue saliendo de los datos (S155). Sólo VIIRS: en MODIS la frontera real de los
datos (2026-10-31 12:35) cae antes de su piso (2026-11-14) y el piso sacaría de la semanal 9 alertas diurnas de MIROVA de
Chillán que sí tienen record nuestro (D:/vrp-trabajo/temporales/s216/r13fix/102/impacto_piso_modis.txt); el acta lo deja
para decisión de Nicolás, así que MODIS queda como estaba y la última prueba lo fija.

⚠️ S231 (A113; aprobado por Nicolás el 2026-12-21): en producción el piso de VIIRS ya no sale de `DIA_DESDE` menos 7
días sino de `PISO_DIA_AUDITORIA` (2026-09-01, donde empieza la historia diurna reprocesada;
tests/test_piso_dia_viirs_auditoria_s231.py). Estas pruebas siguen midiendo la regla derivada, que rige para todo perfil
sin piso propio: el fixture vacía `PISO_DIA_AUDITORIA`. Texto conservado.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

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
    monkeypatch.setattr(mod, "_INICIO_DIA_MODIS", {})
    monkeypatch.setattr(mod, "PISO_DIA_AUDITORIA", {})   # S231: se prueba la regla derivada de DIA_DESDE
    monkeypatch.setattr(prof, "PROFILE_NAME", "mirova_equivalent")
    # Encendido de VIIRS el 2026-12-09 (el registrado hoy): piso 2026-12-02 00:00 UTC.
    monkeypatch.setitem(corte.DIA_DESDE, ("mirova_equivalent", "VIIRS"), date(2026, 12, 9))
    monkeypatch.setitem(corte.DIA_DESDE, ("mirova_equivalent", "MODIS"), date(2026, 11, 21))
    return mod


def _serie(tmp_path, por_volcan):
    for vol, filas in por_volcan.items():
        (tmp_path / f"{vol}.json").write_text(json.dumps({"records": [
            {"sensor": s, "datetime_utc": f, "vrp_mw": 0} for s, f in filas]}), encoding="utf-8")
    return str(tmp_path)


CHILLAN_HOY = ("VIIRS_NOAA20", "2026-12-09 18:00")      # de día en Chillán (15:00 hora local)
LASCAR_VIEJO = ("VIIRS_NOAA21", "2026-10-01 18:00")     # de día en Láscar, dos meses antes del encendido


def test_un_record_diurno_antiguo_de_otro_volcan_no_mueve_la_frontera(aa, tmp_path):
    """El caso del verificador (rep_102): la serie sana da 12-09 18:00; con el record viejo de Láscar, también."""
    (tmp_path / "sano").mkdir()
    (tmp_path / "cont").mkdir()
    sano = _serie(tmp_path / "sano", {"NevadosDeChillan": [CHILLAN_HOY]})
    assert aa.inicio_dia_viirs(sano) == _utc("2026-12-09T18:00:00")
    cont = _serie(tmp_path / "cont", {"NevadosDeChillan": [CHILLAN_HOY], "Lascar": [LASCAR_VIEJO]})
    assert aa.inicio_dia_viirs(cont) == _utc("2026-12-09T18:00:00")


def test_la_pasada_de_chillan_750_anterior_al_encendido_sigue_descartada(aa, tmp_path):
    """Con la serie contaminada, la pasada diurna de MIROVA de Chillán 750 del 20-nov sigue sin evaluarnos."""
    from unittest.mock import patch
    import pipeline.profile as prof
    cont = _serie(tmp_path, {"NevadosDeChillan": [CHILLAN_HOY], "Lascar": [LASCAR_VIEJO]})
    aa.fijar_inicio_dia_viirs(aa.inicio_dia_viirs(cont))
    lat, lon = aa._coords_por_volcan()["NevadosDeChillan"]
    with patch.object(prof, "ENABLE_DAYTIME_VIIRS", True):
        assert aa.es_pasada_diurna_descartada("VIIRS750", lat, lon, _utc("2026-11-20T17:40:00")) is True
        assert aa.es_pasada_diurna_descartada("VIIRS375", lat, lon, _utc("2026-12-10T18:00:00")) is False


def test_solo_records_anteriores_al_piso_es_como_no_tener_ninguno(aa, tmp_path):
    """Sin ningún record diurno desde el piso, la frontera es None (todo el día de VIIRS se descarta y el aviso de
    zombi de la semanal, avisos_dia_viirs_sin_records, avisa)."""
    d = _serie(tmp_path, {"Lascar": [LASCAR_VIEJO]})
    assert aa.inicio_dia_viirs(d) is None


def test_borde_un_record_en_el_piso_cuenta_y_uno_un_minuto_antes_no(aa, tmp_path):
    """Chaitén (42,8° S) tiene sol a las 00:00 UTC en diciembre: un record justo en el piso (2026-12-02 00:00) es la
    frontera; uno a las 23:59 del día anterior se ignora."""
    lat, lon = aa._coords_por_volcan()["Chaiten"]
    assert aa._solar_elevation(lat, lon, _utc("2026-12-01T23:59:00")) > 0   # precondición: los dos son de día
    assert aa._solar_elevation(lat, lon, _utc("2026-12-02T00:00:00")) > 0
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    en_piso = _serie(tmp_path / "a", {"Chaiten": [("VIIRS_NOAA20", "2026-12-02 00:00")], "NevadosDeChillan": [CHILLAN_HOY]})
    antes = _serie(tmp_path / "b", {"Chaiten": [("VIIRS_NOAA20", "2026-12-01 23:59")], "NevadosDeChillan": [CHILLAN_HOY]})
    assert aa.inicio_dia_viirs(en_piso) == _utc("2026-12-02T00:00:00")
    assert aa.inicio_dia_viirs(antes) == _utc("2026-12-09T18:00:00")


def test_sin_fecha_de_encendido_registrada_no_hay_piso(aa, tmp_path, monkeypatch):
    import corte_dia_barrido as corte
    monkeypatch.delitem(corte.DIA_DESDE, ("mirova_equivalent", "VIIRS"))
    d = _serie(tmp_path, {"NevadosDeChillan": [CHILLAN_HOY], "Lascar": [LASCAR_VIEJO]})
    assert aa.inicio_dia_viirs(d) == _utc("2026-10-01T18:00:00")


def test_el_piso_usa_los_dias_que_rellena_el_nrt():
    """Los 7 días del piso son los de la ventana por defecto del NRT (scripts/run_pipeline.py, default_date_window)."""
    import scripts.auto_audit_weekly as mod
    texto = (ROOT / "scripts" / "run_pipeline.py").read_text(encoding="utf-8")
    m = re.search(r"def default_date_window\(today: datetime, lookback_days: int = (\d+)\)", texto)
    assert m, "no se encontró default_date_window en run_pipeline.py"
    assert mod.RELLENO_NRT_DIAS == int(m.group(1)) == 7


def test_modis_queda_sin_piso_hasta_que_nicolas_decida(aa, tmp_path):
    """La frontera real de MODIS (2026-10-31) cae antes de su piso (2026-11-14): el piso cambiaría la semanal de MODIS
    y el acta pide preguntarlo antes. Hasta entonces, un record MODIS diurno antiguo sigue moviendo su frontera."""
    d = _serie(tmp_path, {"NevadosDeChillan": [("MODIS_TERRA", "2026-10-31 15:00")]})
    assert aa.inicio_dia_modis(d) == _utc("2026-10-31T15:00:00")
