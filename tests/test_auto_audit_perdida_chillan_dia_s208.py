# -*- coding: utf-8 -*-
"""S208 (issue #1166): la tercera pérdida MODIS diurna de Nevados de Chillán, 2026-11-30 20:50 UTC (8,17 MW en la tabla
de MIROVA), queda en PERDIDAS_ACEPTADAS del audit semanal y en las pasadas juzgadas de la guardia MODIS, y ninguna otra.

POR QUÉ. La sonda L1B pre-registrada de S208 (experiments/_s208_l1b_chillan/INFORME.md, run 46748389633) reprodujo la vía
en 26 de 26 pasadas y ninguna variante de insumo (otra versión del gránulo, grilla corrida media celda, geolocalización
de 5 km, banda 21 primaria) recupera esta pérdida sin apagar alertas que MIROVA también ve. Nicolás la aceptó el
2026-12-02. Las decisiones de la guardia y del audit viven en dos registros distintos (lección de S207): se fijan los dos.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría sin el cambio? Sí: la clave no estaba en PERDIDAS_ACEPTADAS ni en el
JSON de juzgadas. (2) ¿Y si el registro aceptara de más? El gemelo exige que la pasada Terra del mismo día (12:30), el
mismo minuto en otro volcán y el mismo minuto en VIIRS 375 sigan marcadas.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import scripts.auto_audit_weekly as aa  # noqa: E402

FRONTERA = "2026-09-18"
WIN = ("2026-10-01", "2026-12-02")
CLAVE = ("NevadosDeChillan", "MODIS", "2026-11-30 20:50")


def _fila(vol, b, fecha, vrp, dist=None):
    return {"volcano": vol, "sensor_bucket": b, "fecha_utc": fecha, "vrp_mw": vrp, "tipo": "ALERTA_TERMICA",
            "source": "CONS", "dist_km": dist}


def _brec(vol, b, fecha, pub, sensor):
    dt = datetime.strptime(fecha, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    return {"vol": vol, "b": b, "dt": dt, "noche": fecha[:10], "pub": pub, "sha": "abc", "sensor": sensor}


def _protegidas(filas, recs):
    return aa.alertas_protegidas(filas, recs, WIN, FRONTERA, diurna=lambda *a: False)


def test_esta_en_el_registro_del_audit_con_su_issue():
    assert CLAVE in aa.PERDIDAS_ACEPTADAS
    assert "#1166" in aa.PERDIDAS_ACEPTADAS[CLAVE]


def test_no_es_flag_y_se_informa_como_aceptada():
    vol, b, minuto = CLAVE
    lista = _protegidas([_fila(vol, b, minuto + ":00", 8.17, dist=1.41)], [_brec(vol, b, minuto, False, "MODIS_AQUA")])
    assert [(p["estado"], p["perdida_aceptada"]) for p in lista] == [("sin_publicar", True)]
    assert aa.flags_protegidas(lista, "K") == []


@pytest.mark.parametrize("vol,b,fecha,sensor", [
    ("NevadosDeChillan", "MODIS", "2026-11-30 12:30:00", "MODIS_TERRA"),      # otra pasada del mismo día
    ("Villarrica", "MODIS", "2026-11-30 20:50:00", "MODIS_AQUA"),             # mismo minuto, otro volcán
    ("NevadosDeChillan", "VIIRS375", "2026-11-30 20:50:00", "VIIRS_NOAA21"),  # mismo minuto, otro sensor
])
def test_el_registro_no_acepta_ninguna_otra_pasada(vol, b, fecha, sensor):
    lista = _protegidas([_fila(vol, b, fecha, 1.5)], [_brec(vol, b, fecha[:16], False, sensor)])
    assert lista[0]["perdida_aceptada"] is False
    assert len(aa.flags_protegidas(lista, "K")) == 1


def test_esta_en_las_juzgadas_de_la_guardia_modis():
    d = json.load(open(RAIZ / "experiments/_s171_modd_adopcion/sombra_pasadas_juzgadas_modis.json", encoding="utf-8"))
    filas = d["pasadas"] if isinstance(d, dict) and "pasadas" in d else d
    filas = filas if isinstance(filas, list) else next(v for v in d.values() if isinstance(v, list))
    claves = {(f["volcano"], f["sensor"], f["fecha_utc"]) for f in filas}
    assert CLAVE in claves
    f = next(f for f in filas if (f["volcano"], f["sensor"], f["fecha_utc"]) == CLAVE)
    assert "#1166" in f["evidencia"] and f["fecha_decision"] == "2026-12-02"
