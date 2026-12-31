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
