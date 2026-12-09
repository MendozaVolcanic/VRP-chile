# -*- coding: utf-8 -*-
"""S214, decisión 1 del acta de la auditoría S213 (VB-03), aprobada por Nicolás el 2026-12-07: corte de fecha del día
en el barrido de huecos.

POR QUÉ: el barrido semanal (barrido-huecos.yml, `run_pipeline --solo-sin-record`) procesa toda pasada sin record de
los días 9 a 30. Antes de encender el día de un sensor sus pasadas diurnas no tienen record, así que son «huecos»: el
2026-11-30 publicó 350 pasadas MODIS diurnas del 31-oct al 14-nov con 11 alertas (B-402). Nicolás decidió
conservarlas y poner el corte: una pasada diurna sólo se barre desde la fecha en que su sensor empezó a procesar de
día (MODIS 2026-11-21, D27). Un sensor sin fecha registrada no rellena día en el barrido.

QUÉ EXIGE.
(1) `scripts/corte_dia_barrido.py`: la regla por plataforma y fecha, y el envoltorio del filtro nocturno.
(2) `scripts/run_pipeline.py --solo-sin-record` procesa cada fecha con el corte puesto; sin la bandera (NRT,
    reprocesos) el filtro queda intacto.
(3) `pipeline/fetch.py` sigue leyendo `pipeline.diurno.aplica_filtro_nocturno` en el momento de filtrar (si lo
    importara al cargar el módulo, el corte no llegaría a la descarga).
(4) Un perfil del barrido con el día encendido tiene fecha registrada; si alguien enciende el día de VIIRS sin
    registrarla, esta prueba cae y el encendido no pasa en silencio.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import corte_dia_barrido as corte  # noqa: E402
import pipeline.diurno as diurno  # noqa: E402
import pipeline.profile as vrp_profile  # noqa: E402

BARRIDO = ROOT / ".github" / "workflows" / "barrido-huecos.yml"


# ── (1) la regla ────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("plataforma, fecha, esperado", [
    ("MODIS_AQUA", date(2026, 11, 20), False),       # día anterior al encendido (D27)
    ("MODIS_TERRA", date(2026, 11, 21), True),       # el día del encendido cuenta
    ("MODIS_AQUA", datetime(2026, 12, 1, 18, 30), True),
    ("VIIRS_NOAA20", date(2026, 12, 1), False),      # VIIRS no tiene fecha: no se rellena su día
    ("VIIRS_NOAA21_750", date(2026, 12, 1), False),
    ("OTRA", date(2026, 12, 1), False),
])
def test_dia_permitido(plataforma, fecha, esperado):
    assert corte.dia_permitido(plataforma, fecha, "mirova_equivalent") is esperado


def test_fecha_de_modis_es_la_de_d27():
    assert corte.DIA_DESDE[("mirova_equivalent", "MODIS")] == date(2026, 11, 21)


def test_el_envoltorio_descarta_el_dia_antes_del_encendido_y_deja_la_noche():
    abierto = lambda nighttime_only, plataforma: False          # el perfil abre el día (como MODIS en producción)
    cerrado = lambda nighttime_only, plataforma: bool(nighttime_only)
    antes = corte.filtro_con_corte(abierto, date(2026, 11, 14), "mirova_equivalent")
    despues = corte.filtro_con_corte(abierto, date(2026, 11, 22), "mirova_equivalent")
    assert antes(True, "MODIS_AQUA") is True                    # se filtra el día: no se baja
    assert despues(True, "MODIS_AQUA") is False                 # desde el encendido, el día se baja
    assert antes(False, "MODIS_AQUA") is False                  # sin filtro nocturno pedido, no inventa uno
    # Control: si el perfil ya cerraba el día, el corte no lo abre.
    assert corte.filtro_con_corte(cerrado, date(2026, 12, 1), "mirova_equivalent")(True, "VIIRS_NOAA20") is True


def test_aplicar_pone_y_saca_el_corte_aunque_haya_error():
    original = diurno.aplica_filtro_nocturno
    with pytest.raises(RuntimeError):
        with corte.aplicar(date(2026, 11, 14)):
            assert getattr(diurno.aplica_filtro_nocturno, "corte_dia_barrido", False)
            raise RuntimeError("falla a mitad del día")
    assert diurno.aplica_filtro_nocturno is original


# ── (2) run_pipeline ────────────────────────────────────────────────────────────────────────────

def _main(monkeypatch, argv):
    import scripts.run_pipeline as rp
    vistos = []

    def fake_process_date(volcano, d, **k):
        f = diurno.aplica_filtro_nocturno
        vistos.append((d.strftime("%Y-%m-%d"), bool(getattr(f, "corte_dia_barrido", False)),
                       f(True, "MODIS_AQUA")))

    monkeypatch.setattr(sys, "argv", ["run_pipeline.py"] + argv)
    monkeypatch.setattr(rp.store, "get_records", lambda nombre, last_n=None: [])
    monkeypatch.setattr(rp, "process_date", fake_process_date)
    monkeypatch.setattr(rp.fetch, "configurar_ventana", lambda *a, **k: False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    with pytest.raises(SystemExit) as e:
        rp.main()
    return e.value.code, vistos


def test_el_barrido_procesa_cada_fecha_con_el_corte(monkeypatch):
    monkeypatch.setattr(vrp_profile, "ENABLE_DAYTIME_MODIS", True)     # como producción
    codigo, vistos = _main(monkeypatch, ["--volcano", "Lascar", "--start", "2026-11-20", "--end", "2026-11-21",
                                         "--solo-sin-record"])
    assert codigo == 0
    # el 20 se filtra el día MODIS (True); el 21 ya no (False)
    assert vistos == [("2026-11-20", True, True), ("2026-11-21", True, False)]


def test_control_sin_barrido_el_filtro_queda_intacto(monkeypatch):
    monkeypatch.setattr(vrp_profile, "ENABLE_DAYTIME_MODIS", True)
    codigo, vistos = _main(monkeypatch, ["--volcano", "Lascar", "--date", "2026-11-14"])
    assert vistos == [("2026-11-14", False, False)]                       # el NRT baja el día MODIS


# ── (3) fetch lee el filtro en el momento de filtrar ────────────────────────────────────────────

def test_fetch_lee_el_filtro_nocturno_al_filtrar():
    src = (ROOT / "pipeline" / "fetch.py").read_text(encoding="utf-8")
    importaciones = re.findall(r"^(\s*)from pipeline\.diurno import aplica_filtro_nocturno\s*$", src, re.MULTILINE)
    assert importaciones and all(ind for ind in importaciones), \
        "fetch.py debe importar aplica_filtro_nocturno dentro de la función, no al cargar el módulo"
    assert not re.search(r"^from pipeline\.diurno import .*aplica_filtro_nocturno", src, re.MULTILINE)


# ── (4) un perfil del barrido con el día encendido tiene fecha registrada ──────────────────────

def _perfiles_del_barrido():
    txt = BARRIDO.read_text(encoding="utf-8")
    return sorted(set(re.findall(r"--profile\s+(\w+)", txt)))


def _flags_dia(perfil):
    env = dict(os.environ, VRP_PROFILE=perfil, PYTHONIOENCODING="utf-8")
    o = subprocess.run([sys.executable, "-c", "import pipeline.profile as p; "
                        "print(int(p.ENABLE_DAYTIME_MODIS), int(p.ENABLE_DAYTIME_VIIRS))"],
                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert o.returncode == 0, o.stderr[-800:]
    modis, viirs = o.stdout.split()[-2:]
    return {"MODIS": modis == "1", "VIIRS": viirs == "1"}


def test_control_el_barrido_usa_perfiles():
    assert "mirova_equivalent" in _perfiles_del_barrido()


def test_control_produccion_tiene_el_dia_modis_encendido():
    """Si esto cayera, la regla (4) estaría midiendo un perfil sin día y no vería nada."""
    assert _flags_dia("mirova_equivalent")["MODIS"] is True


def test_todo_sensor_con_dia_encendido_en_el_barrido_tiene_fecha_registrada():
    sin_fecha = {p: corte.avisos_sin_fecha(_flags_dia(p), p) for p in _perfiles_del_barrido()}
    sin_fecha = {p: s for p, s in sin_fecha.items() if s}
    assert not sin_fecha, (
        f"perfiles del barrido con el día encendido sin fecha en scripts/corte_dia_barrido.py DIA_DESDE: {sin_fecha}. "
        "Registra la fecha en que el sensor empezó a procesar de día (decisión 1 del acta S213).")


# ── verificador de #1217: la fecha es por perfil y por sensor, y el aviso tiene que poder sonar ───────────────────

def test_la_fecha_es_por_perfil_y_sensor():
    """Si alguien enciende el día MODIS en sombra_34, el barrido de la sombra no rellena desde el 21-nov de producción:
    ese perfil no tiene fecha propia (verificador de #1217, reproducido con un perfil de prueba)."""
    assert corte.dia_permitido("MODIS_AQUA", date(2026, 11, 25), "mirova_equivalent") is True
    assert corte.dia_permitido("MODIS_AQUA", date(2026, 11, 25), "sombra_34") is False


def test_control_negativo_avisos_sin_fecha():
    """Debe avisar cuando un perfil enciende el día de un sensor sin fecha propia (mata «avisos siempre vacío»)."""
    # ⚠️ S216 (A113; D-10, #813, decisión de Nicolás del 2026-12-09): producción ya tiene fecha de VIIRS; el aviso se prueba
    # con un perfil sin fechas. Texto original: `avisos_sin_fecha({"MODIS": True, "VIIRS": True}, "mirova_equivalent")
    # == ["VIIRS"]`.
    assert corte.avisos_sin_fecha({"MODIS": True, "VIIRS": True}, "experimental") == ["MODIS", "VIIRS"]
    assert corte.avisos_sin_fecha({"MODIS": True, "VIIRS": True}, "mirova_equivalent") == []
    assert corte.avisos_sin_fecha({"MODIS": True, "VIIRS": False}, "sombra_34") == ["MODIS"]
    assert corte.avisos_sin_fecha({"MODIS": False, "VIIRS": False}, "sombra_34") == []
    assert corte.avisos_sin_fecha({"MODIS": True, "VIIRS": False}, "mirova_equivalent") == []


def test_el_barrido_avisa_en_el_log_y_no_rellena(monkeypatch, capsys):
    """Perfil del barrido con el día MODIS encendido y sin fecha propia: aviso en el log y el día no se baja."""
    monkeypatch.setattr(vrp_profile, "PROFILE_NAME", "sombra_34")
    monkeypatch.setattr(vrp_profile, "ENABLE_DAYTIME_MODIS", True)
    codigo, vistos = _main(monkeypatch, ["--volcano", "Lascar", "--date", "2026-11-25", "--solo-sin-record"])
    assert codigo == 0
    assert vistos == [("2026-11-25", True, True)]                          # el día MODIS se filtra
    out = capsys.readouterr().out
    assert "::warning::" in out and "MODIS" in out


def test_control_sin_aviso_en_produccion(monkeypatch, capsys):
    monkeypatch.setattr(vrp_profile, "PROFILE_NAME", "mirova_equivalent")
    monkeypatch.setattr(vrp_profile, "ENABLE_DAYTIME_MODIS", True)
    monkeypatch.setattr(vrp_profile, "ENABLE_DAYTIME_VIIRS", False)
    _main(monkeypatch, ["--volcano", "Lascar", "--date", "2026-11-25", "--solo-sin-record"])
    assert "::warning::" not in capsys.readouterr().out
