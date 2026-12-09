# -*- coding: utf-8 -*-
"""S216 (issues #1216 y #1232): la pérdida MODIS diurna de Nevados de Chillán del 2026-12-06 21:20 UTC (Aqua, 18:20 en
Chile; 8,14 MW en la tabla latest.php de MIROVA, a 1,41 km) queda juzgada en la vigilancia de la guardia MODIS, y ninguna
otra pasada.

EL FENÓMENO. De día el contraste térmico de un foco chico contra su entorno soleado es débil, y la vía (el código de
MIROVA) exige que la celda supere a la vez el umbral contextual de NTI y el de ETI. En esta pasada la celda decisiva (pase
1, zona 2, fila 26, columna 24, la vecina al cráter de las tres pérdidas de la decisión 2 del acta S213) supera el de NTI
(cociente 1,060 con el gránulo NRT, 1,105 con el Standard) pero no el de ETI (0,882 y 0,919): ningún píxel alertado. Es la misma clase que las tres pasadas diurnas ya
juzgadas (2026-11-13, 11-29 y 11-30; experiments/_s214_chillan_dia/INFORME.md). Diagnóstico de S215 en los comentarios
de #1216 y #1232; Nicolás la aceptó como pérdida marginal el 2026-12-09 (decisión 5 del bloque de arranque S216).

POR QUÉ esta prueba. La vigilancia (scripts/vigilancia_guardia_modis.py) avisaba la pasada cada día en
`protegidas_sin_publicar_sin_aviso` (issue #1216). Una entrada en sombra_pasadas_juzgadas_modis.json la calla; la
prueba fija que la entrada existe con lo juzgado (VRP 8,14 MW, protegida) y que es ella, y no otra cosa, la que calla
el aviso.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría sin el cambio? Sí: sin la entrada `leer_juzgadas` no trae la clave y el
aviso sale (la prueba lo exige también con la lista real menos esta clave). (2) ¿Y si la juzgada callara de más? Los
gemelos exigen que la misma pasada releída con 0,01 MW más, la Terra del mismo día y el mismo minuto en otro volcán
sigan avisando.

El audit semanal (scripts/auto_audit_weekly.py) tiene su propio registro, PERDIDAS_ACEPTADAS, que no lee este JSON
(lección de S207); llevar la decisión allí queda fuera de este PR.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scripts.vigilancia_guardia_modis as vg  # noqa: E402

CLAVE = ("NevadosDeChillan", "MODIS", "2026-12-06 21:20")
ENC = "2026-11-05 22:10:00"
HOY, AHORA = "2026-12-09", "2026-12-09 12:00:00"


def _pasada(vol="NevadosDeChillan", fecha="2026-12-06 21:20", vrp=8.14):
    # Armada como la reporta la vigilancia del 2026-12-09 (data/audit_continuous/guardia_modis_latest.json,
    # protegidas_sin_publicar_sin_aviso): producción (la vía) la mira y calla, la guardia K no tiene la pasada.
    return {"volcano": vol, "sensor": "MODIS", "fecha_utc": fecha, "instante_utc": fecha + ":00",
            "vrp_mirova_mw": vrp, "protegida": True, "minima": False, "referencia_sospechosa": False,
            "prod_pub": False, "guardia_pub": None, "prod_via": True, "prod_caida_k": None}


def _avisadas(pasadas, juzgadas):
    d = vg.disparadores(pasadas, [], [], hoy=HOY, encendido=ENC, juzgadas=juzgadas, ahora=AHORA)
    return [(p["volcano"], p["fecha_utc"]) for p in d["protegidas_sin_publicar_sin_aviso"]], d


def test_esta_juzgada_con_lo_que_se_juzgo():
    juz = vg.leer_juzgadas()
    assert CLAVE in juz
    j = juz[CLAVE]
    assert j["vrp_mirova_mw"] == 8.14 and j["protegida"] is True
    assert j["fecha_decision"] == "2026-12-09"
    assert "#1216" in j["evidencia"] and "#1232" in j["evidencia"]


def test_con_la_juzgada_real_la_vigilancia_calla_y_sin_ella_avisa():
    juz = vg.leer_juzgadas()
    avisadas, d = _avisadas([_pasada()], juz)
    assert avisadas == [] and [p["fecha_utc"] for p in d["juzgadas"]] == ["2026-12-06 21:20"]
    sin = {k: v for k, v in juz.items() if k != CLAVE}
    avisadas, d = _avisadas([_pasada()], sin)
    assert avisadas == [("NevadosDeChillan", "2026-12-06 21:20")] and d["juzgadas"] == []


@pytest.mark.parametrize("pasada", [
    _pasada(vrp=8.15),                                   # MIROVA la relee con más VRP: ya no es lo juzgado
    _pasada(fecha="2026-12-06 14:55"),                   # otra pasada del mismo día
    _pasada(vol="Villarrica"),                           # mismo minuto, otro volcán
], ids=["releida_con_mas_vrp", "otra_pasada_del_dia", "otro_volcan"])
def test_la_juzgada_no_calla_ninguna_otra_pasada(pasada):
    avisadas, _ = _avisadas([pasada], vg.leer_juzgadas())
    assert avisadas == [(pasada["volcano"], pasada["fecha_utc"])]
