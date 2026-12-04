# -*- coding: utf-8 -*-
"""S211: el NRT no vuelve a bajar archivos que ya dejaron su record, y los 11 volcanes corren a la vez.

POR QUÉ, COMO GEÓLOGO. El turno ve un dato cuando termina la corrida entera. Medido la semana del 2026-11-28
(D:\\vrp-trabajo\\temporales\\s211\\latencia_etapas.txt), de noche NASA demora 2,1 h y nosotros unos 28 min más, y después
el tablero espera a que terminen los 11 volcanes, que iban en dos tandas. Buena parte de cada trabajo es volver a bajar
los 7 días anteriores, archivo por archivo, para que pipeline/store.py los descarte por repetidos: sin `overwrite` un
record sólo cambia cuando llega el definitivo sobre el provisorio, que es OTRO archivo.

QUÉ EXIGE. Con `--omitir-repetidos`, un archivo L1B cuyo nombre exacto ya está en un record del volcán no se baja, sólo en
los días de anteayer hacia atrás. Ayer y hoy se bajan completos: son los que prueban que el token y los servidores
funcionan (`_DESCARGA_BUENA`, S176; `_HOSTS_DESCARGA_BUENA`, S210). Un nombre que no se puede leer se baja igual.
"""
from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pipeline.fetch as fetch  # noqa: E402

NRT = ROOT / ".github" / "workflows" / "nrt.yml"
VOLCAN = {"name": "Lascar", "lat": -23.37, "lon": -67.73, "radius_km": 25, "sensors": ["MODIS"]}
AHORA = datetime(2026, 11, 24, 8, 10)
AQUA_NRT = "MYD021KM.A2026325.0600.061.2026325090000.NRT.hdf"
AQUA_DEF = "MYD021KM.A2026325.0600.061.2026325190000.hdf"


def _granulo(nombre, dia="2026-11-21", hhmm="0600", ur=None):
    """Como responde CMR: en LANCE el GranuleUR es un número y el nombre del archivo viene en ProducerGranuleId."""
    return {"umm": {"GranuleUR": ur or "LANCEMODIS:3117603138",
                    "DataGranule": {"Identifiers": [{"Identifier": nombre, "IdentifierType": "ProducerGranuleId"}]},
                    "TemporalExtent": {"RangeDateTime": {
                        "BeginningDateTime": f"{dia}T{hhmm[:2]}:{hhmm[2:]}:00.000Z"}}}}


@pytest.fixture(autouse=True)
def _aislado(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda s: None)
    monkeypatch.setattr(fetch, "auth", lambda: None)
    fetch.limpiar_fallas()
    yield
    fetch.limpiar_fallas()
    fetch.configurar_archivos_vistos(None)


def _bajados(monkeypatch, tmp_path, nombre, fecha, **kw):
    """Nombres de L1B que se pidieron a earthaccess para Aqua en `fecha`."""
    dia = fecha.strftime("%Y-%m-%d")
    l1b, geo = _granulo(nombre, dia, **kw), _granulo("MYD03.A2026325.0600.061.x.hdf", dia)
    monkeypatch.setattr(fetch, "search_granules", lambda clave, *a: {"MODIS_AQUA_L1B": [l1b],
                                                                    "MODIS_AQUA_GEO": [geo]}.get(clave, []))
    pedidos = []

    def descarga(granulos, local_path):
        pedidos.extend(g["umm"]["DataGranule"]["Identifiers"][0]["Identifier"] for g in granulos)
        rutas = []
        for i, _g in enumerate(granulos):
            p = Path(local_path) / f"{i}.x"
            p.write_bytes(b"FALSO")
            rutas.append(str(p))
        return rutas

    monkeypatch.setattr(fetch.earthaccess, "download", descarga)
    fetch.fetch_for_volcano(VOLCAN, fecha, tmp_path, nighttime_only=False, ahora=AHORA)
    return [p for p in pedidos if "021KM" in p]


def test_control_sin_configurar_se_baja(monkeypatch, tmp_path):
    assert _bajados(monkeypatch, tmp_path, AQUA_NRT, datetime(2026, 11, 21)) == [AQUA_NRT]


def test_el_mismo_archivo_de_un_dia_viejo_no_se_baja(monkeypatch, tmp_path):
    fetch.configurar_archivos_vistos({AQUA_NRT})
    assert _bajados(monkeypatch, tmp_path, AQUA_NRT, datetime(2026, 11, 21)) == []
    assert fetch.fallas_de_cobertura() == []
    assert not [i for i in fetch.incidencias_de_cobertura() if i["tipo"] != "sin_granulos"], "no es un hueco"


def test_el_definitivo_de_una_pasada_que_sólo_tiene_provisorio_se_baja(monkeypatch, tmp_path):
    """El paso de provisorio a definitivo (store.py, NRT->standard) tiene que seguir ocurriendo."""
    fetch.configurar_archivos_vistos({AQUA_NRT})
    assert _bajados(monkeypatch, tmp_path, AQUA_DEF, datetime(2026, 11, 21)) == [AQUA_DEF]


@pytest.mark.parametrize("fecha,baja", [(datetime(2026, 11, 24), True), (datetime(2026, 11, 23), True),
                                        (datetime(2026, 11, 22), False)])
def test_hoy_y_ayer_se_bajan_siempre(monkeypatch, tmp_path, fecha, baja):
    fetch.configurar_archivos_vistos({AQUA_NRT})
    assert bool(_bajados(monkeypatch, tmp_path, AQUA_NRT, fecha)) is baja


def test_un_nombre_ilegible_se_baja_igual():
    g = {"umm": {"GranuleUR": "LAADS:1"}}
    fetch.configurar_archivos_vistos({AQUA_NRT})
    assert fetch._quitar_archivos_vistos("MODIS_AQUA", datetime(2026, 11, 21), [g], AHORA) == [g]


def test_el_nombre_sale_del_ur_si_no_hay_identificador():
    g = {"umm": {"GranuleUR": AQUA_DEF}}
    fetch.configurar_archivos_vistos({AQUA_DEF})
    assert fetch._quitar_archivos_vistos("MODIS_AQUA", datetime(2026, 11, 21), [g], AHORA) == []


def test_archivos_con_record_incluye_el_definitivo_alternativo():
    """R8FU-103: un definitivo que daría vuelta la alerta queda en `standard_alternativo`; ya se procesó."""
    import scripts.run_pipeline as rp
    recs = [{"granule": AQUA_NRT, "standard_alternativo": {"granule": AQUA_DEF}}, {"granule": None}, {}]
    assert rp.archivos_con_record(recs) == {AQUA_NRT, AQUA_DEF}


def test_run_pipeline_entrega_los_nombres_y_no_con_overwrite(monkeypatch):
    import scripts.run_pipeline as rp
    dados = []
    monkeypatch.setattr(rp.fetch, "configurar_archivos_vistos", lambda n: dados.append(n))
    monkeypatch.setattr(rp.store, "get_records", lambda v, last_n=None: [{"granule": AQUA_DEF}])
    monkeypatch.setattr(rp, "process_date", lambda *a, **k: None)
    monkeypatch.setattr(rp.fetch, "configurar_ventana", lambda *a, **k: True)
    monkeypatch.setattr(rp, "informar_cobertura", lambda *a, **k: 0)
    base = ["run_pipeline.py", "--volcano", "Lascar", "--date", "2026-11-21"]
    for extra, esperado in ((["--omitir-repetidos"], {AQUA_DEF}), ([], None)):
        dados.clear()
        monkeypatch.setattr(sys, "argv", base + extra)
        with pytest.raises(SystemExit) as e:
            rp.main()
        assert e.value.code == 0 and dados[-1] == esperado, (extra, dados)
    monkeypatch.setattr(sys, "argv", base + ["--omitir-repetidos", "--overwrite"])
    with pytest.raises(SystemExit) as e:
        rp.main()
    assert e.value.code not in (0, None), "reprocesar pide volver a bajar: no se combinan"


def _nrt():
    return yaml.safe_load(NRT.read_text(encoding="utf-8"))["jobs"]["process"]


def test_el_nrt_usa_la_bandera_salvo_en_un_reproceso():
    paso = next(s for s in _nrt()["steps"] if s.get("id") == "pipeline_mireq")
    run = paso["run"]
    assert "--omitir-repetidos" in run
    i = run.index("--omitir-repetidos")
    assert 'VRP_OVERWRITE' in run[:i], "con overwrite no va"


def test_los_once_volcanes_corren_en_una_sola_tanda():
    """El tablero se publica cuando termina la corrida entera: con 8 a la vez, los 3 últimos la atrasaban ~10 min."""
    est = _nrt()["strategy"]
    assert est["max-parallel"] >= len(est["matrix"]["volcano"])
