# -*- coding: utf-8 -*-
"""S237: las cuatro alertas diurnas VIIRS de Nevados de Chillán aceptadas como límite (D39) quedan juzgadas, y ninguna otra.

POR QUÉ: de día el Sol reflejado obliga a un umbral alto y un foco chico queda en el borde. MIROVA alertó en estas cuatro y
la vía no; la causa no se conoce (docs/MIROVA_DIVERGENCES.md, D39). Aprobado por Nicolás el 2026-12-24 como límite. Sin esta anotación la
auditoría semanal y la guardia K vuelven a avisar lo ya decidido. Lo que se vigila aquí es lo contrario: que callar estas
cuatro no calle una diurna nueva. Se prueban las dos caras, con y sin la entrada, en los dos lectores del registro.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scripts.auto_audit_weekly as aw  # noqa: E402
import scripts.perdidas_aceptadas as pa  # noqa: E402
import scripts.vigilancia_guardia_modis as vg  # noqa: E402
import scripts.vigilancia_guardia_viirs as vv  # noqa: E402

CH = "NevadosDeChillan"
CUATRO = {(CH, "VIIRS750", "2026-10-24 18:12"): 8.41, (CH, "VIIRS375", "2026-11-04 18:48"): 4.4,
          (CH, "VIIRS750", "2026-11-18 18:42"): 3.36, (CH, "VIIRS375", "2026-11-28 18:54"): 3.58}
ANTES = {("PuyehueCordonCaulle", "VIIRS750", "2026-10-10 05:54"): 1.19, ("Chaiten", "MODIS", "2026-11-19 02:30"): 1.07,
         (CH, "MODIS", "2026-11-13 12:55"): 10.26, (CH, "MODIS", "2026-11-29 21:50"): 3.46,
         (CH, "MODIS", "2026-11-30 20:50"): 8.17, (CH, "MODIS", "2026-12-06 21:20"): 8.14}
PLAT = {"VIIRS375": "VIIRS_NOAA20", "VIIRS750": "VIIRS_NOAA20_750"}


def test_el_registro_calla_estas_diez_pasadas_y_ninguna_mas():
    assert aw.PERDIDAS_ACEPTADAS_VRP == {**ANTES, **CUATRO}
    assert set(vv.leer_juzgadas()) == set(CUATRO)
    assert set(vg.leer_juzgadas()) == {k for k in ANTES if k[1] == "MODIS"}


# ------------------------------------------------------------------ la guardia K (avisa a diario)
def _guardia(vol, b, fecha, vrp, juzgadas):
    p = {"volcano": vol, "sensor": b, "fecha_utc": fecha, "instante_utc": fecha + ":00", "vrp_mirova_mw": vrp,
         "protegida": True, "minima": False, "referencia_sospechosa": False, "prod_pub": False, "guardia_pub": None,
         "prod_via": True, "prod_caida_k": None}
    d = vg.disparadores([p], [], [], hoy="2026-12-25", encendido="2026-10-01 00:00:00", juzgadas=juzgadas,
                        ahora="2026-12-25 12:00:00", sensor=b)
    return len(d["protegidas_sin_publicar_sin_aviso"])


# ------------------------------------------------------------------ la auditoría semanal
def _audit(vol, b, fecha, vrp):
    dt = datetime.strptime(fecha, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    fila = {"volcano": vol, "sensor_bucket": b, "fecha_utc": fecha + ":00", "vrp_mw": vrp, "tipo": "ALERTA_TERMICA",
            "source": "CONS", "dist_km": 0.5}
    rec = {"vol": vol, "b": b, "dt": dt, "noche": fecha[:10], "pub": False, "sha": "abc", "sensor": PLAT[b]}
    return len(aw.flags_protegidas(aw.alertas_protegidas([fila], [rec], ("2026-10-10", "2026-12-31"), "2026-09-18",
                                                         diurna=lambda *a: False), "K"))


@pytest.mark.parametrize("clave", sorted(CUATRO), ids=lambda k: f"{k[1]}_{k[2][:10]}")
def test_calla_la_juzgada_y_es_la_entrada_la_que_la_calla(clave, monkeypatch):
    juz = vv.leer_juzgadas()
    assert _guardia(*clave, CUATRO[clave], juz) == 0 and _audit(*clave, CUATRO[clave]) == 0
    assert _guardia(*clave, CUATRO[clave], {k: v for k, v in juz.items() if k != clave}) == 1
    monkeypatch.delitem(aw.PERDIDAS_ACEPTADAS, clave)
    assert _audit(*clave, CUATRO[clave]) == 1


@pytest.mark.parametrize("vol,b,fecha,vrp", [
    (CH, "VIIRS375", "2026-12-24 18:54", 1.0), (CH, "VIIRS750", "2026-12-24 18:54", 3.0),   # diurnas nuevas
    (CH, "VIIRS375", "2026-11-04 18:48", 4.41),        # MIROVA la relee con más potencia
    (CH, "VIIRS750", "2026-11-04 18:48", 4.4),         # misma pasada, otro sensor
    (CH, "VIIRS375", "2026-11-04 19:36", 4.4),         # otra pasada del mismo día
    ("Villarrica", "VIIRS375", "2026-11-04 18:48", 4.4)])
def test_cualquier_otra_diurna_de_1_mw_o_mas_sigue_avisando(vol, b, fecha, vrp):
    assert _guardia(vol, b, fecha, vrp, vv.leer_juzgadas()) == 1
    assert _audit(vol, b, fecha, vrp) == 1


# ------------------------------------------------------------------ cómo se anota la aprobación (el repo es público)
def _pasadas():
    return [(Path(f).name, p) for f in pa.FUENTES for p in json.loads(Path(f).read_text(encoding="utf-8"))["pasadas"]]


def test_la_aprobacion_va_con_fecha_y_sin_citas():
    vistos = _pasadas()
    assert len(vistos) == 10
    for nombre, p in vistos:
        assert p["quien"] in (f"aprobado por Nicolás el {p['fecha_decision']}", "Nicolás Mendoza"), (nombre, p["quien"])
        for campo in ("quien", "decision", "motivo_audit"):
            assert not re.search(r"[«»“”]", p[campo]), (nombre, campo, p[campo])
