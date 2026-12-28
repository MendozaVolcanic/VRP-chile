# -*- coding: utf-8 -*-
"""S245 (R19-A-01 y V19-A1-701 de la ronda 19 de Codex; aprobado por Nicolás el 2026-12-27): el aviso de los preliminares
cuenta también la pasada que NASA ofreció y no dejó record.

EL FENÓMENO. El satélite pasó de noche sobre el volcán, NASA publicó la imagen y aquí no quedó nada: nadie sabe si había
calor. El aviso de los 11 ya la contaba; el de los preliminares sólo miraba lo que no se pudo bajar. Peor: una pasada que
estaba avisada, y que al volver a bajarla no dejó record, salía del aviso como «medida» y el issue se cerraba.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cobertura_publicada as CP  # noqa: E402
import vigilar_sombra_34 as VG  # noqa: E402

FMT = "%Y-%m-%dT%H:%M:%SZ"
AHORA = datetime(2026, 12, 23, 23, 30, tzinfo=timezone.utc)
V, P, D = "Hudson", "VIIRS_NOAA20", "2026-12-20"
M = D + " 07:12"


def _iso(horas):
    return (AHORA - timedelta(hours=horas)).strftime(FMT)


def _rec(minuto, sensor, **diag):
    return {"via_codigo_mirova": True, "regimen": {"perfil": "sombra_34"}, "sensor": sensor, "datetime_utc": minuto,
            "diag_codigo_mirova": {"motivo_vacio": None, **diag}}


def _records(extra=()):
    """Las dos familias VIIRS todos los días, con otro satélite: el día nunca queda vacío."""
    dias = [(AHORA - timedelta(days=k)).strftime("%Y-%m-%d") for k in range(34)]
    return [_rec(d + " 05:30", s) for d in dias for s in ("MODIS_AQUA", "VIIRS_NOAA21", "VIIRS_NOAA21_750")] + list(extra)


def _vig(tmp, no_medidas=(), sin_record=(), extra=(), records=None, **cob):
    datos, c = tmp / "sombra_34", tmp / "cobertura"
    datos.mkdir(exist_ok=True); c.mkdir(exist_ok=True)
    (datos / f"{V}.json").write_text(records or json.dumps({"records": _records(extra)}), encoding="utf-8")
    (c / f"{V}.json").write_text(json.dumps({"no_medidas": list(no_medidas), "sin_record": list(sin_record), **cob}), encoding="utf-8")
    return VG.vigilar(datos, [V], AHORA, dir_cobertura=c)


def _falla(horas=60, minutos=(M,)):
    return {"fecha": D, "plataforma": P, "motivo": "pasadas_no_medidas", "desde_utc": _iso(horas),
            "pasadas": [{"minuto": m, "etapa": "descarga"} for m in minutos]}


def _sin(motivo="otro", horas=60, minuto=M, plataforma=P):
    return {"minuto": minuto, "plataforma": plataforma, "motivo": motivo, "desde_utc": _iso(horas)}


def test_control_sin_nada_pendiente(tmp_path):
    assert _vig(tmp_path)["veredicto"] == "OK"


@pytest.mark.parametrize("motivo", ["otro", "sin_explicacion", "motivo_nuevo"])
def test_la_ofrecida_sin_record_avisa_despues_de_30_h(tmp_path, motivo):
    d = _vig(tmp_path, sin_record=[_sin(motivo)])
    assert d["veredicto"] == "PERDIDA" and [(p["plataforma"], p["pasadas"]) for p in d["perdidas"]] == [(P, [M])]
    d = _vig(tmp_path, sin_record=[_sin(motivo, 29)])
    assert d["veredicto"] == "OK" and [p["pasadas"] for p in d["recientes"]] == [[M]]


def test_el_satelite_paso_de_lado_no_avisa(tmp_path):
    assert _vig(tmp_path, sin_record=[_sin("borde")])["veredicto"] == "OK"


def test_medida_en_el_archivo_vecino_no_avisa(tmp_path):
    """Los dos casos reales del 2026-12-27: Antuco 25-dic 06:30 y Fui 21-dic 07:25, en la juntura de dos archivos."""
    k = {"sin_record": [_sin()]}
    assert _vig(tmp_path, **k, extra=[_rec(D + " 07:06", P)])["veredicto"] == "OK"
    assert _vig(tmp_path, **k, extra=[_rec(D + " 07:06", P, crater_sin_posicion=True)])["veredicto"] == "PERDIDA"
    assert _vig(tmp_path, **k, extra=[_rec(D + " 07:06", P, motivo_vacio="escena_invalida")])["veredicto"] == "PERDIDA"


def _aviso(d, previo=None):
    return VG.componer_aviso(d, previo, previo is not None, "RUN")


@pytest.mark.parametrize("incidencia", [[], [{"tipo": "sin_record", "volcan": V, "fecha": D, "plataforma": P, "pasada": M,
                                             "geometria": "no_borde"}]])
def test_reintentada_sin_dejar_record_no_se_da_por_medida(tmp_path, incidencia):
    """La secuencia entera con el código que escribe la cobertura: falla, aviso, reintento que no deja record."""
    antes = CP.actualizar(None, {"generado_utc": _iso(60), "busquedas": [
        {"volcan": V, "fecha": D, "plataforma": P, "ok": True, "utc": _iso(60), "ofrecidas": [M]}],
        "fallas": [{"volcan": V, "fecha": D, "plataforma": P, "etapa": "descarga", "pasada": M}]}, V, AHORA, records=[])
    d = _vig(tmp_path, **{k: antes[k] for k in ("no_medidas", "sin_record", "primera_hora")})
    aviso = _aviso(d)
    assert aviso["accion"] == "crear"
    luego = CP.actualizar(antes, {"generado_utc": _iso(2), "incidencias": incidencia, "busquedas": [
        {"volcan": V, "fecha": D, "plataforma": P, "ok": True, "utc": _iso(2), "ofrecidas": [M]}]}, V, AHORA, records=[])
    assert luego["no_medidas"] == [] and len(luego["sin_record"]) == 1, "la pasada cambió de lista"
    k = {x: luego[x] for x in ("no_medidas", "sin_record", "primera_hora")}
    a = _aviso(_vig(tmp_path, **k), aviso["cuerpo"])
    assert a["accion"] == "refrescar" and a["comentario"] is None and "Siguen pendientes: 1" in a["cuerpo"]
    # control: con su record sí se cierra, y dice medida
    a = _aviso(_vig(tmp_path, extra=[_rec(M, P)]), aviso["cuerpo"])
    assert a["accion"] == "cerrar" and "Medidas, o de borde, desde el aviso anterior: 1" in a["comentario"]


def test_cada_pasada_cuenta_desde_su_propia_hora(tmp_path):
    otra = D + " 08:54"
    d = _vig(tmp_path, [_falla(60, (M, otra))], primera_hora={P: {M: _iso(60), otra: _iso(4)}})
    assert [p["pasadas"] for p in d["perdidas"]] == [[M]] and [p["pasadas"] for p in d["recientes"]] == [[otra]]


def test_sin_poder_leer_los_records_la_pasada_sigue_faltando(tmp_path):
    """El volcán queda ciego, y además lo anotado sin medir no se olvida: sin records no hay vecino que lo excuse."""
    d = _vig(tmp_path, sin_record=[_sin()], records="{")
    assert d["veredicto"] == "CIEGA" and [p["pasadas"] for p in d["perdidas"]] == [[M]]


def test_una_cobertura_vieja_no_repite_el_aviso_de_la_vigilancia_de_cadencia(tmp_path):
    """La sombra mide una vez al día: que la cobertura no se publique lo vigila otro flujo, no este aviso."""
    assert _vig(tmp_path, actualizado_utc=_iso(60))["veredicto"] == "OK"


def test_el_texto_dice_que_cuenta(tmp_path):
    cuerpo = _aviso(_vig(tmp_path, sin_record=[_sin()]))["cuerpo"]
    assert "NASA ofreció" in cuerpo and "sin VIIRS" in cuerpo and "sólo las que no se pudieron bajar" in cuerpo
    assert "se bajó y no dejó record" in cuerpo
