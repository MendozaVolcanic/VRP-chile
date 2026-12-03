# -*- coding: utf-8 -*-
"""S210 (auditoría de Codex, ronda 9, R9FW-103; CONFIRMADO por el verificador Claude limpio en gravedad 2,
D:\\codex-vrp\\_salida\\ronda9\\fw_r9_verificacion\\VEREDICTO.md; arreglo aprobado con el acta de la ronda 9, decisión 4).

EL FENÓMENO. Una pasada que se midió y no dejó record (casi siempre el descarte de borde legítimo, 171-01) cierra su
día: la corrida que la buscó después del fin del día más la latencia de LANCE la midió entera. El barrido semanal vuelve
a bajar cada pasada sin record (`--solo-sin-record`), y también puede aparecer en el catálogo una pasada que NASA publicó
tarde. Si esa descarga falla, la pasada no se midió.

EL DEFECTO. `scripts/cobertura_publicada.actualizar` saltaba entero el día-plataforma cerrado, así que la falla de
descarga posterior no llegaba a data/cobertura ni al tablero: la pasada quedaba como «sin anomalía».

EL ARREGLO. Un día cerrado sigue sin reabrirse por una caída de CMR (búsqueda fallida sin pasadas: el motivo del cierre,
que cada caída no vuelva a marcar los 8 días de la ventana del NRT). Pero si la corrida nueva trae una pasada que no se
pudo medir, se publica como `pasadas_no_medidas` con su minuto, y se borra cuando una corrida posterior la mide o su record
aparece. El día sigue cerrado.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? La primera prueba cae con main 6b518bcd6 (no_medidas
vacío). (2) ¿Y si no hubiera nada que encontrar? El control exige que una caída de CMR sobre el día cerrado siga sin
publicar nada, y que una corrida limpia borre la pasada pendiente.
"""
import importlib.util
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("cobertura_publicada_s210", ROOT / "scripts" / "cobertura_publicada.py")
cp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cp)

UTC = timezone.utc
AHORA = datetime(2026, 11, 29, 21, 0, tzinfo=UTC)
F, P = "2026-11-20", "MODIS_AQUA"
MIN = "2026-11-20 09:05"


def _cob(busquedas=(), fallas=()):
    return {"busquedas": list(busquedas), "fallas": list(fallas), "incidencias": [],
            "generado_utc": "2026-11-29T20:43:00Z"}


def _b(ok, utc):
    return {"volcan": "Lascar", "fecha": F, "plataforma": P, "ok": ok, "utc": utc}


def _fb():
    return {"volcan": "Lascar", "fecha": F, "plataforma": P, "etapa": "busqueda", "producto": "X", "motivo": "m"}


def _fd(minuto=MIN):
    return {"volcan": "Lascar", "fecha": F, "plataforma": P, "etapa": "descarga", "producto": "X", "motivo": "m",
            "pasada": minuto}


def _act(estado, cob, records=None):
    return cp.actualizar(estado, cob, "Lascar", AHORA, records=records)


def _cerrado():
    """Corrida 1: la pasada se midió sin record después del cierre del día: el día queda cerrado."""
    e = _act(None, _cob([_b(True, "2026-11-22T04:00:00Z")]))
    assert e["no_medidas"] == [] and e["dias_cerrados"] == {F: [P]}
    return e


def _resumen(e):
    return [(i["fecha"], i["plataforma"], i["motivo"], [p["minuto"] for p in i["pasadas"]]) for i in e["no_medidas"]]


def test_descarga_fallida_sobre_un_dia_cerrado_se_publica():
    e = _act(_cerrado(), _cob([_b(True, "2026-11-29T20:43:00Z")], [_fd()]))
    assert _resumen(e) == [(F, P, "pasadas_no_medidas", [MIN])], _resumen(e)
    assert e["dias_cerrados"] == {F: [P]}              # el día sigue cerrado


def test_la_pasada_pendiente_se_borra_cuando_una_corrida_la_mide():
    e = _act(_cerrado(), _cob([_b(True, "2026-11-29T20:43:00Z")], [_fd()]))
    assert len(e["no_medidas"]) == 1
    e = _act(e, _cob([_b(True, "2026-11-29T22:43:00Z")]))
    assert e["no_medidas"] == [] and e["dias_cerrados"] == {F: [P]}, e


def test_la_pasada_pendiente_se_borra_cuando_aparece_su_record():
    e = _act(_cerrado(), _cob([_b(True, "2026-11-29T20:43:00Z")], [_fd()]))
    e = _act(e, _cob(), records=[{"sensor": P, "datetime_utc": MIN + ":00"}])
    assert e["no_medidas"] == [], e


def test_busqueda_fallida_con_pasada_fallida_sobre_dia_cerrado_publica_la_pasada():
    """Lo que se publica es la pasada sin medir, no una búsqueda caída: el día ya se había buscado entero."""
    e = _act(_cerrado(), _cob([_b(False, "2026-11-29T20:43:00Z")], [_fb(), _fd()]))
    assert _resumen(e) == [(F, P, "pasadas_no_medidas", [MIN])], _resumen(e)


def test_control_caida_de_cmr_sobre_dia_cerrado_no_publica_nada():
    e = _act(_cerrado(), _cob([_b(False, "2026-11-29T20:43:00Z")], [_fb()]))
    assert e["no_medidas"] == [] and e["dias_cerrados"] == {F: [P]}, e


def test_control_una_caida_de_cmr_no_borra_la_pasada_pendiente():
    e = _act(_cerrado(), _cob([_b(True, "2026-11-29T20:43:00Z")], [_fd()]))
    e = _act(e, _cob([_b(False, "2026-11-29T22:43:00Z")], [_fb()]))
    assert _resumen(e) == [(F, P, "pasadas_no_medidas", [MIN])], _resumen(e)


# Verificador limpio de S210 (D:\vrp-trabajo\temporales\s210\v103\INFORME.md): V103-1 y V103-3.
MIN2 = "2026-11-20 10:45"


def _fg_sin_minuto():
    """La incidencia agregada de pipeline/fetch.py («N de M L1B sin su geolocalización»), sin minuto."""
    return {"volcan": "Lascar", "fecha": F, "plataforma": P, "etapa": "geolocalizacion", "producto": "X",
            "motivo": "1 de 2 L1B sin su geolocalización"}


def test_pasada_sin_minuto_sobre_dia_cerrado_no_se_publica():
    """V103-1: sin minuto no se sabe cuál pasada es ni su record la puede borrar; el día ya se midió entero."""
    e = _act(_cerrado(), _cob([_b(True, "2026-11-29T20:43:00Z")], [_fg_sin_minuto()]))
    assert e["no_medidas"] == [] and e["dias_cerrados"] == {F: [P]}, e


def test_pasada_sin_minuto_no_cuenta_como_corrida_limpia():
    e = _act(_cerrado(), _cob([_b(True, "2026-11-29T20:43:00Z")], [_fd()]))
    e = _act(e, _cob([_b(True, "2026-11-29T22:43:00Z")], [_fg_sin_minuto()]))
    assert _resumen(e) == [(F, P, "pasadas_no_medidas", [MIN])], _resumen(e)


def test_dos_pasadas_fallidas_se_publican_las_dos_sin_duplicar():
    e = _act(_cerrado(), _cob([_b(True, "2026-11-29T20:43:00Z")], [_fd(MIN2), _fd(), _fd()]))
    assert _resumen(e) == [(F, P, "pasadas_no_medidas", [MIN, MIN2])], _resumen(e)


def test_la_corrida_siguiente_deja_sola_la_pasada_que_sigue_sin_medirse_y_conserva_desde_utc():
    e = _act(_cerrado(), _cob([_b(True, "2026-11-29T20:43:00Z")], [_fd(), _fd(MIN2)]))
    e = _act(e, _cob([_b(True, "2026-11-29T22:43:00Z")], [_fd(MIN2)]))
    assert _resumen(e) == [(F, P, "pasadas_no_medidas", [MIN2])], _resumen(e)
    assert e["no_medidas"][0]["desde_utc"] == "2026-11-29T20:43:00Z", e["no_medidas"][0]


def test_control_en_dia_abierto_la_pasada_sin_minuto_si_se_publica():
    """El filtro de minuto es sólo para el día cerrado: en uno abierto la incidencia sin minuto sigue publicándose (S199)."""
    e = _act(None, _cob([_b(True, "2026-11-20T10:00:00Z")], [_fg_sin_minuto()]))
    assert _resumen(e) == [(F, P, "pasadas_no_medidas", [None])], _resumen(e)
    assert e["dias_cerrados"] == {}
