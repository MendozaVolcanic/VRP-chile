# -*- coding: utf-8 -*-
"""S210 (auditoría de Codex, R8FU-106 de la ronda 8 y R10FX-101/105 de la ronda 10; verificador limpio de la ronda 10:
CONFIRMADO, gravedad 2, D:\\codex-vrp\\_salida\\ronda10\\fx_r10_verificacion\\VEREDICTO.md; acta de la ronda 10,
decisión 1, aprobada por Nicolás el 2026-12-03).

EL FENÓMENO. Cuando Nicolás juzga una pasada (una alerta marginal de MIROVA que la vía no reproduce, por ejemplo Chaitén
MODIS del 19-nov con 1,07 MW), la vigilancia deja de avisar por ella. MIROVA puede releer esa pasada después (su tabla
latest.php y el OCR se corrigen) y subirla de 1 a 50 MW: eso ya no es lo que se juzgó.

EL DEFECTO. La juzgada se reconocía sólo por volcán, sensor y minuto; la pasada releída seguía juzgada y la vigilancia de
la guardia callaba (igual las pérdidas aceptadas del audit semanal, `PERDIDAS_ACEPTADAS`). En los datos de hoy ninguna
cambió: las cinco tienen en la referencia el mismo VRP que dice su decisión.

EL ARREGLO. Cada juzgada guarda el VRP de MIROVA juzgado (el máximo de sus filas, el mismo que calcula la vigilancia) y
si era protegida; deja de valer si hoy MIROVA dice más VRP o la pasada pasó a protegida. `leer_juzgadas` exige los dos
campos: una juzgada nueva sin ellos hace caer el script (el workflow abre el issue «el script falló»). Lo mismo para
`PERDIDAS_ACEPTADAS` del audit semanal, con `PERDIDAS_ACEPTADAS_VRP`.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Las pruebas de la pasada releída caen con main
165b52c70 (la juzgada seguía callando). (2) ¿Y si no hubiera nada que encontrar? Con el mismo VRP la juzgada sigue
callando, y las cinco juzgadas reales siguen vigentes con la referencia de hoy.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scripts.vigilancia_guardia_modis as vg  # noqa: E402
import scripts.vigilancia_sombra as vs  # noqa: E402

ENC = "2026-11-05 22:10:00"
CLAVE = ("NevadosDeChillan", "MODIS", "2026-11-13 12:55")
JUICIO = {"decision": "no revertir", "vrp_mirova_mw": 10.26, "protegida": True}


def _pasada(vrp, protegida=True, fecha="2026-11-13 12:55"):
    return {"volcano": "NevadosDeChillan", "sensor": "MODIS", "fecha_utc": fecha, "instante_utc": fecha + ":00",
            "vrp_mirova_mw": vrp, "protegida": protegida, "minima": False, "referencia_sospechosa": False,
            "prod_pub": False, "guardia_pub": True, "prod_via": True}


def _disp(pas, juzgadas):
    return vg.disparadores(pas, [], [], hoy="2026-11-20", encendido=ENC, juzgadas=juzgadas,
                           ahora="2026-11-20 12:00:00")


def test_juzgada_con_el_mismo_vrp_sigue_callando():
    d = _disp([_pasada(10.26)], {CLAVE: JUICIO})
    assert d["veredicto"] == "VERDE" and len(d["juzgadas"]) == 1, d["veredicto"]


def test_pasada_releida_con_mas_vrp_vuelve_a_disparar():
    d = _disp([_pasada(50.0)], {CLAVE: JUICIO})
    assert d["veredicto"] != "VERDE" and d["juzgadas"] == [], d["veredicto"]
    assert [p["fecha_utc"] for p in d["reversion"] + d.get("fuera_de_plazo", [])] == ["2026-11-13 12:55"], d


def test_pasada_que_pasa_a_protegida_vuelve_a_disparar():
    juicio = {"decision": "muy bajo", "vrp_mirova_mw": 0.4, "protegida": False}
    p = _pasada(0.4, protegida=True)
    assert not vs.juzgada(p, {CLAVE: juicio})
    assert vs.juzgada(_pasada(0.4, protegida=False), {CLAVE: juicio})


def test_menos_vrp_no_reabre():
    assert vs.juzgada(_pasada(9.0), {CLAVE: JUICIO})


def test_juzgada_armada_sin_valor_vale_por_clave_como_antes():
    assert vs.juzgada(_pasada(50.0), {CLAVE: {"decision": "x"}})


def test_leer_juzgadas_exige_vrp_y_protegida(tmp_path):
    base = {"volcano": "NevadosDeChillan", "sensor": "MODIS", "fecha_utc": "2026-11-13 12:55"}
    ok = tmp_path / "ok.json"
    ok.write_text(json.dumps({"pasadas": [dict(base, vrp_mirova_mw=10.26, protegida=True)]}), encoding="utf-8")
    assert vs.leer_juzgadas(str(ok))[CLAVE]["vrp_mirova_mw"] == 10.26
    for falta in ({"protegida": True}, {"vrp_mirova_mw": 10.26}, {"vrp_mirova_mw": "10", "protegida": True}):
        malo = tmp_path / "malo.json"
        malo.write_text(json.dumps({"pasadas": [dict(base, **falta)]}), encoding="utf-8")
        with pytest.raises(ValueError):
            vs.leer_juzgadas(str(malo))


@pytest.mark.parametrize("ruta", [vs.JUZGADAS, vg.JUZGADAS,
                                  str(ROOT / "experiments" / "_s176_v375e_adopcion" / "sombra_pasadas_juzgadas_viirs.json")])
def test_los_archivos_reales_traen_vrp_y_protegida(ruta):
    juz = vs.leer_juzgadas(ruta)
    assert all(isinstance(j["vrp_mirova_mw"], (int, float)) and isinstance(j["protegida"], bool) for j in juz.values())


def test_sombra_tambien_reabre_la_releida():
    """vigilancia_sombra.disparadores (la sombra de K) usa la misma regla."""
    p = dict(_pasada(50.0), sensor="VIIRS750", fecha_utc="2026-10-10 05:54", instante_utc="2026-10-10 05:54:00",
             volcano="PuyehueCordonCaulle", sombra_pub=True, prod_pub=False)
    clave = ("PuyehueCordonCaulle", "VIIRS750", "2026-10-10 05:54")
    juicio = {"decision": "no revertir", "vrp_mirova_mw": 1.19, "protegida": True}
    assert not vs.juzgada(p, {clave: juicio})
    assert vs.juzgada(dict(p, vrp_mirova_mw=1.19), {clave: juicio})


def test_audit_semanal_perdida_aceptada_caduca_con_mas_vrp():
    import scripts.auto_audit_weekly as aw
    assert set(aw.PERDIDAS_ACEPTADAS) == set(aw.PERDIDAS_ACEPTADAS_VRP)
    k = ("Chaiten", "MODIS", "2026-11-19 02:30")
    assert aw.perdida_aceptada_vigente(k, 1.07) and aw.perdida_aceptada_vigente(k, 1.0)
    assert not aw.perdida_aceptada_vigente(k, 5.0)
    assert not aw.perdida_aceptada_vigente(("Lascar", "MODIS", "2026-11-19 02:30"), 1.0)
