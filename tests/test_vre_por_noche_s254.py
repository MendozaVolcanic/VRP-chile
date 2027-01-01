"""VRE del tablero (S254): la energía se suma por noche, no por pasada.

POR QUÉ. La energía radiada es potencia por tiempo. Varias pasadas de la misma noche miran el mismo período: antes
cada una con calor sumaba 6 horas, así que ocho pasadas imputaban 48 horas a una sola noche.
"""
import json
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
MODULO = RAIZ / "frontend" / "vre.js"
IDX = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")


def por_noche(records):
    js = (f"const Vre=require({json.dumps(str(MODULO))});"
          f"console.log(JSON.stringify(Vre.porNoche({json.dumps(records)}, r => r.v)));")
    return json.loads(subprocess.check_output(["node", "-e", js], text=True, encoding="utf-8"))


def pasada(fecha_hora, v, motivo=None):
    r = {"datetime_utc": fecha_hora, "v": v}
    if motivo:
        r["diag_codigo_mirova"] = {"motivo_vacio": motivo}
    return r


def test_ocho_pasadas_de_una_noche_cuentan_24_horas():
    noches = por_noche([pasada(f"2026-10-01 0{h}:00", 10) for h in range(8)])
    assert len(noches) == 1
    assert noches[0]["gj"] == pytest.approx(10 * 24 * 3.6)


def test_la_pasada_medida_sin_calor_entra_en_el_promedio():
    noches = por_noche([pasada("2026-10-01 05:00", 10), pasada("2026-10-01 06:00", 0)])
    assert noches[0]["gj"] == pytest.approx(5 * 24 * 3.6)


def test_la_pasada_que_no_se_midio_no_entra():
    noches = por_noche([pasada("2026-10-01 05:00", 10), pasada("2026-10-01 06:00", 0, "escena_invalida")])
    assert noches[0]["gj"] == pytest.approx(10 * 24 * 3.6)


def test_noche_sin_ninguna_medida_no_aparece():
    assert por_noche([pasada("2026-10-01 05:00", 0, "escena_invalida")]) == []


def test_acumulado_en_orden_de_fecha():
    noches = por_noche([pasada("2026-10-02 05:00", 2), pasada("2026-10-01 05:00", 1)])
    assert [n["fecha"] for n in noches] == ["2026-10-01", "2026-10-02"]
    assert noches[-1]["acumulado"] == pytest.approx((1 + 2) * 24 * 3.6)


def test_la_caja_y_la_curva_usan_el_mismo_calculo():
    assert '<script src="vre.js"></script>' in IDX
    assert IDX.count("Vre.porNoche(") == 1
    assert IDX.count("nochesVre()") == 2   # la caja y la curva llaman al mismo
    assert "DT_HOURS" not in IDX


# S255 (auditoría Codex ronda 21, A-03 a A-05): cráter no visto, noches completas en una ventana corta y potencias saturadas.
def pasada_diag(fecha_hora, v, **diag):
    return {"datetime_utc": fecha_hora, "v": v, "diag_codigo_mirova": diag}


def texto(records, periodo):
    js = (f"const Vre=require({json.dumps(str(MODULO))});"
          f"console.log(JSON.stringify(Vre.texto(Vre.porNoche({json.dumps(records)}, r => r.v), {json.dumps(periodo)})));")
    return json.loads(subprocess.check_output(["node", "-e", js], text=True, encoding="utf-8"))


@pytest.mark.parametrize("diag", [{"px_mir_hueco_crater": 9}, {"crater_sin_posicion": True}])
def test_la_pasada_que_no_vio_el_crater_no_es_un_cero(diag):
    ciega = pasada_diag("2026-10-01 06:00", 0, **diag)
    assert por_noche([pasada("2026-10-01 05:00", 10), ciega])[0]["gj"] == pytest.approx(10 * 24 * 3.6)
    assert por_noche([ciega]) == []


def test_la_pasada_con_hueco_que_si_publica_calor_entra():
    noches = por_noche([pasada_diag("2026-10-01 06:00", 4, px_mir_hueco_crater=2), pasada("2026-10-01 05:00", 0)])
    assert noches[0]["gj"] == pytest.approx(2 * 24 * 3.6)


def test_la_saturacion_sola_si_midio_y_entra():
    noches = por_noche([pasada_diag("2026-10-01 06:00", 0, px_saturados_crater=3), pasada("2026-10-01 05:00", 10)])
    assert noches[0]["gj"] == pytest.approx(5 * 24 * 3.6)
    assert noches[0]["saturadas"] == 0   # sin potencia no aporta nada a la suma


def test_24_horas_con_dos_noches_lo_dice():
    dos = [pasada("2026-10-01 07:00", 1), pasada("2026-10-02 05:00", 1)]
    assert texto(dos, {"dias": 1}) == "172,8 GJ, suma de 2 noches completas"
    assert texto(dos[:1], {"dias": 1}) == "86,4 GJ"
    assert texto(dos, {"dias": 30}) == "172,8 GJ"
    assert texto(dos, {"dias": 0}) == "172,8 GJ"                                          # toda la historia
    assert texto(dos, {"desde": "2026-10-01", "hasta": "2026-10-02"}) == "172,8 GJ"       # fechas completas


def test_dice_cuantas_pasadas_saturadas_suma():
    sat = [pasada_diag(f"2026-10-01 0{h}:00", 50, px_saturados_crater=1) for h in (5, 6)]
    assert texto(sat[:1], {"dias": 30}) == "4320,0 GJ, incluye 1 pasada con el sensor saturado"
    assert texto(sat, {"dias": 30}) == "4320,0 GJ, incluye 2 pasadas con el sensor saturado"


def test_sin_calor_dice_sin_detecciones():
    assert texto([pasada("2026-10-01 05:00", 0)], {"dias": 1}) == "sin detecciones"
    assert texto([], {"dias": 1}) == "sin detecciones"


def test_la_caja_usa_el_texto_del_modulo_y_el_criterio_de_crater_no_medido():
    assert "Vre.texto(vreNoches, currentPeriodo)" in IDX
    assert IDX.index('src="crater_no_medido.js"') > 0
    assert "puede sumar dos noches completas" in IDX and "sensor saturado no es una medición" in IDX
