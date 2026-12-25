# -*- coding: utf-8 -*-
"""S237 (auditoría de Codex, ronda 18, R18-A-01 y R18-A-03; opción B aprobada por Nicolás el 2026-12-24): las pasadas que
NASA ofreció y no dejaron record quedan escritas en data/cobertura/<volcán>.json, lista `sin_record`.

POR QUÉ. El satélite barre una franja y a veces el volcán queda en la orilla: hay imagen, pero no hay píxeles encima. Esa
pasada desaparecía sin minuto ni motivo, y una pasada buena perdida por un defecto nuestro se habría visto igual.

QUÉ FIJA: el minuto en la incidencia; la comparación «ofrecido menos con record»; que el día no procesado por decisión no
cuente; que la primera hora se conserve aunque la pasada salga y vuelva; y que `no_medidas` y `dias_cerrados`, que son lo
que lee el tablero, no cambien por estas pasadas.
"""
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _cargar(nombre):
    spec = importlib.util.spec_from_file_location(f"{nombre}_s237", ROOT / "scripts" / f"{nombre}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


rp, cp = _cargar("run_pipeline"), _cargar("cobertura_publicada")
fetch = rp.fetch
AHORA = datetime(2026, 12, 20, 15, 0, tzinfo=timezone.utc)
D, P = "2026-12-18", "VIIRS_NOAA21"
M1, M2 = D + " 05:24", D + " 07:06"
T1, T2, T3 = "2026-12-19T04:00:00Z", "2026-12-19T10:00:00Z", "2026-12-20T14:00:00Z"
RECORD = {"sensor": P, "datetime_utc": M2, "solar_zenith_deg": 120.0}


def _b(ofrecidas, utc=T1, ok=True, **k):
    return {"volcan": "Lascar", "fecha": D, "plataforma": P, "ok": ok, "utc": utc, "ofrecidas": ofrecidas, **k}


def _cob(b, fallas=(), incidencias=()):
    return {"busquedas": [b], "fallas": list(fallas), "incidencias": list(incidencias), "generado_utc": b["utc"]}


def _falla(minuto):
    return {"volcan": "Lascar", "fecha": D, "plataforma": P, "etapa": "descarga", "pasada": minuto}


def _inc(minuto, tipo="sin_record"):
    return {"tipo": tipo, "volcan": "Lascar", "fecha": D, "plataforma": P, "pasada": minuto}


def _act(estado, cob, records=(RECORD,), ahora=AHORA):
    return cp.actualizar(estado, cob, "Lascar", ahora, records=None if records is None else list(records))


def _lista(e):
    return [(x["minuto"], x["plataforma"], x["motivo"], x["desde_utc"]) for x in e["sin_record"]]


# ── run_pipeline: el minuto y lo que no se procesa por decisión ─────────────────────────────────────────────────────

@pytest.fixture
def limpio():
    fetch.limpiar_fallas()
    rp._NO_PROCESA.clear()
    yield
    fetch.limpiar_fallas()
    rp._NO_PROCESA.clear()


def test_la_incidencia_sin_record_lleva_el_minuto(limpio):
    rp._sin_record({"name": "Lascar", "lat": -23.37, "lon": -67.73}, datetime(2026, 12, 18), P, Path("VJ202IMG.A2026352.0524.021.nc"), 0, Path("no_existe.nc"))
    i, = fetch.incidencias_de_cobertura()
    assert (i["tipo"], i["pasada"], i["plataforma"]) == ("sin_record", M1, P)


@pytest.mark.parametrize("filtra,sensor,esperado", [
    (True, True, [D + " 18:00"]),                      # la sombra: de día no se procesa
    (False, True, []),                                 # producción: el día está encendido
    (False, False, [M1, D + " 18:00"]),                # sensor apagado en el perfil: nada se procesa
])
def test_no_procesa_dice_lo_que_el_perfil_deja_fuera(limpio, monkeypatch, filtra, sensor, esperado):
    monkeypatch.setattr(rp.diurno, "aplica_filtro_nocturno", lambda n, p: filtra)
    monkeypatch.setattr(rp.vrp_profile, "SENSOR_VIIRS_375", sensor)
    fetch._registrar_busqueda("Lascar", D, P, 0, [M1, D + " 18:00"])
    fetch._registrar_busqueda("Otro", D, P, 0, [D + " 18:00"])
    rp._anotar_no_procesa({"name": "Lascar", "lat": -23.37, "lon": -67.73}, datetime(2026, 12, 18), True)
    uno, otro = rp._busquedas_de_la_corrida()
    assert uno["no_procesa"] == esperado and "no_procesa" not in otro


def test_la_corrida_entera_lo_escribe_en_su_json(limpio, monkeypatch, tmp_path):
    def gran(hora):
        t = f"{D}T{hora}:00Z"
        return {"umm": {"TemporalExtent": {"RangeDateTime": {"BeginningDateTime": t, "EndingDateTime": t}},
                        "GranuleUR": f"MYD021KM.A2026352.{hora.replace(':', '')}.061.falso.hdf"}}
    monkeypatch.setattr(fetch, "auth", lambda: None)
    monkeypatch.setattr(fetch.earthaccess, "search_data", lambda **k: [gran("07:12"), gran("18:00")])
    monkeypatch.setattr(fetch, "download_granules", lambda gs, d: [])
    monkeypatch.setattr(rp, "TMP_DIR", tmp_path / "tmp")
    monkeypatch.setenv("VRP_BUSQUEDA_VENTANA", "0")
    monkeypatch.setattr(rp.diurno, "aplica_filtro_nocturno", lambda n, p: bool(n))
    monkeypatch.setattr(sys, "argv", ["x", "--volcano", "Lascar", "--date", D, "--cobertura-json", str(tmp_path / "c.json")])
    with pytest.raises(SystemExit):
        rp.main()
    fetch.reiniciar_ventana()
    bs = json.loads((tmp_path / "c.json").read_text(encoding="utf-8"))["busquedas"]
    assert bs and all(b["ofrecidas"] == [D + " 07:12", D + " 18:00"] and b["no_procesa"] == [D + " 18:00"] for b in bs)


def test_un_error_al_anotar_no_corta_la_corrida(limpio, monkeypatch, capsys):
    fetch._registrar_busqueda("Lascar", D, P, 0, ["minuto ilegible"])
    monkeypatch.setattr(rp.diurno, "aplica_filtro_nocturno", lambda n, p: True)
    rp._anotar_no_procesa({"name": "Lascar", "lat": -23.37, "lon": -67.73}, datetime(2026, 12, 18), True)
    assert "AVISO" in capsys.readouterr().out and "no_procesa" not in rp._busquedas_de_la_corrida()[0]


# ── cobertura_publicada: la comparación ─────────────────────────────────────────────────────────────────────────────

def test_descartada_por_el_procesador_y_sin_explicacion():
    e = _act(None, _cob(_b([M1, M2]), incidencias=[_inc(M1)]))
    assert _lista(e) == [(M1, P, "otro", T1)]
    e = _act(None, _cob(_b([M1, M2])))
    assert _lista(e) == [(M1, P, "sin_explicacion", T1)]
    assert e["no_medidas"] == [] and e["dias_cerrados"] == {D: [P]}      # el tablero no ve nada nuevo


def test_lo_que_no_se_procesa_por_decision_no_se_anota():
    assert _act(None, _cob(_b([M1, M2], no_procesa=[M1])))["sin_record"] == []


def test_la_pasada_fallida_va_solo_en_no_medidas():
    e = _act(None, _cob(_b([M1, M2]), fallas=[_falla(M1)]))
    assert e["sin_record"] == [] and [p["minuto"] for p in e["no_medidas"][0]["pasadas"]] == [M1]


def test_falla_sin_minuto_no_culpa_a_ninguna_pasada():
    e = _act(None, _cob(_b([M1, M2]), incidencias=[_inc(None, "sin_geolocalizacion")]))
    assert e["sin_record"] == [] and len(e["no_medidas"]) == 1


def test_falla_sin_minuto_en_dia_cerrado_deja_rastro():
    """En un día cerrado esa falla no se publica (S210); la pasada sin record tiene que quedar en algún lado."""
    e = _act({"dias_cerrados": {D: [P]}}, _cob(_b([M1, M2]), incidencias=[_inc(None, "sin_geolocalizacion")]))
    assert e["no_medidas"] == [] and _lista(e) == [(M1, P, "sin_explicacion", T1)]


# ── la primera hora se conserva ─────────────────────────────────────────────────────────────────────────────────────

def test_pendiente_que_se_ofrece_sin_dejar_record_pasa_a_sin_record_con_su_hora():
    e = _act(None, _cob(_b([M1, M2], T1), fallas=[_falla(M1)]))
    e = _act(e, _cob(_b([M1, M2], T2)))
    assert e["no_medidas"] == [] and _lista(e) == [(M1, P, "sin_explicacion", T1)]


def test_falla_sale_y_vuelve_a_fallar_conserva_la_primera_hora():
    e = _act(None, _cob(_b([M1, M2], T1), fallas=[_falla(M1)]))
    e = _act(e, _cob(_b([M1, M2], T2), incidencias=[_inc(M1)]))
    e = _act(e, _cob(_b([M1, M2], T3), fallas=[_falla(M1)]))
    assert e["sin_record"] == [] and e["no_medidas"][0]["desde_utc"] == T1


def test_otra_pasada_del_mismo_dia_no_hereda_la_hora():
    e = _act(None, _cob(_b([M1, M2], T1)))
    e = _act(e, _cob(_b([M1, M2], T3), fallas=[_falla(M2)]), records=())
    assert e["no_medidas"][0]["desde_utc"] == T3
    assert _lista(e) == [(M1, P, "sin_explicacion", T1)]


def test_cada_pasada_guarda_su_propia_hora():
    """Verificador de #1440: `desde_utc` de no_medidas es del día entero; una pasada no hereda ni pierde su hora por otra."""
    e = _act(None, _cob(_b([M1, M2], T1), fallas=[_falla(M1)]), records=())
    assert e["primera_hora"] == {P: {M1: T1}} and _lista(e) == [(M2, P, "sin_explicacion", T1)]
    e = _act({**e, "sin_record": []}, _cob(_b([M1, M2], T2), fallas=[_falla(M1), _falla(M2)]), records=())
    assert e["no_medidas"][0]["desde_utc"] == T1 and e["primera_hora"] == {P: {M1: T1, M2: T2}}
    e = _act(e, _cob(_b([M1, M2], T3)), records=())
    assert _lista(e) == [(M2, P, "sin_explicacion", T2), (M1, P, "sin_explicacion", T1)] and e["primera_hora"] == {}


def test_no_pierde_la_hora_si_otra_pasada_del_dia_fallo_antes():
    e = _act(None, _cob(_b([M1, M2], T1)), records=())
    e = _act({**e, "sin_record": [x for x in e["sin_record"] if x["minuto"] == M1]},
             _cob(_b([M1, M2], T2), fallas=[_falla(M2)]), records=())
    e = _act(e, _cob(_b([M1, M2], T3), fallas=[_falla(M1), _falla(M2)]), records=())
    assert e["primera_hora"] == {P: {M1: T1, M2: T2}}
    assert (M1, P, "sin_explicacion", T1) in _lista(_act(e, _cob(_b([M1, M2], T3)), records=()))


def test_si_el_procesador_la_leyo_cuenta_aunque_diga_que_no_se_procesa():
    e = _act(None, _cob(_b([M1, M2], no_procesa=[M1]), incidencias=[_inc(M1)]))
    assert [x["minuto"] for x in e["sin_record"]] == [M1]


def test_el_motivo_del_procesador_no_se_pierde_por_una_corrida_que_no_explica():
    e = _act(None, _cob(_b([M1, M2], T1), incidencias=[_inc(M1)]))
    assert _lista(_act(e, _cob(_b([M1, M2], T2)))) == [(M1, P, "otro", T1)]
    e = _act(None, _cob(_b([M1, M2], T1)))
    assert _lista(_act(e, _cob(_b([M1, M2], T2), incidencias=[_inc(M1)]))) == [(M1, P, "otro", T1)]


def test_el_record_la_retira_y_la_ventana_tambien():
    e = _act(None, _cob(_b([M1, M2])))
    con = _act(e, _cob(_b([M1, M2], T2)), records=(RECORD, {**RECORD, "datetime_utc": M1}))
    assert con["sin_record"] == []
    assert _act(e, {"busquedas": []}, ahora=datetime(2027, 1, 17, tzinfo=timezone.utc))["sin_record"]
    assert _act(e, {"busquedas": []}, ahora=datetime(2027, 1, 18, tzinfo=timezone.utc))["sin_record"] == []


# ── lo que no se sabe no se inventa ni se borra ─────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("b", [_b(None, T2), _b([], T2), _b(None, T2, ok=False)])
def test_sin_lo_ofrecido_queda_lo_anterior(b):
    e = _act(None, _cob(_b([M1, M2])))
    assert _lista(_act(e, _cob(b))) == [(M1, P, "sin_explicacion", T1)]
    assert _act(None, _cob(b))["sin_record"] == []


def test_records_ilegibles_no_marcan_todo_el_catalogo():
    assert _act(None, _cob(_b([M1, M2])), records=None)["sin_record"] == []
    e = _act(None, _cob(_b([M1, M2])))
    assert _lista(_act(e, _cob(_b([M1, M2], T2)), records=None)) == [(M1, P, "sin_explicacion", T1)]


def test_estado_anterior_a_s237_se_lee_igual():
    viejo = {"volcan": "Lascar", "no_medidas": [], "dias_cerrados": {D: [P]}}
    assert _lista(_act(viejo, _cob(_b([M1, M2])))) == [(M1, P, "sin_explicacion", T1)]


def test_cli_no_reescribe_si_nada_cambio(tmp_path):
    cob, arch, recs = (tmp_path / n for n in ("c.json", "a.json", "r.json"))
    recs.write_text(json.dumps({"records": [RECORD]}), encoding="utf-8")
    args = ["--entrada", str(cob), "--volcan", "Lascar", "--archivo", str(arch), "--records", str(recs)]
    cob.write_text(json.dumps(_cob(_b([M1, M2], T1))), encoding="utf-8")
    assert cp.main(args + ["--ahora", "2026-12-20T15:00:00Z"]) == 0
    antes = arch.read_text(encoding="utf-8")
    assert len(json.loads(antes)["sin_record"]) == 1
    cob.write_text(json.dumps(_cob(_b([M1, M2], T3))), encoding="utf-8")
    assert cp.main(args + ["--ahora", "2026-12-20T17:00:00Z"]) == 0
    assert arch.read_text(encoding="utf-8") == antes
