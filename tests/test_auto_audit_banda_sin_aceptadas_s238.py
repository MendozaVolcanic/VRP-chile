# -*- coding: utf-8 -*-
"""S238: la banda de recall por fecha descuenta las pérdidas ya aceptadas. Aprobado por Nicolás el 2026-12-25.

POR QUÉ: con 15 noches de alerta, una sola perdida deja el recall en 93,3 % y saca de banda a MODIS. Si esa pérdida ya se juzgó y
aceptó (Chillán 2026-12-06 21:20, de día), el aviso vuelve cada semana sin decir nada nuevo. La noche sale de la cuenta sólo si
cuenta como perdida y TODAS sus alertas de MIROVA están aceptadas: sacar una noche acertada en otra pasada bajaría el recall solo.
Una pérdida nueva sigue avisando, y el n mínimo (15) se mira antes de descontar para que el descuento no pueda callarla.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scripts.auto_audit_weekly as aa  # noqa: E402

CH, V = "NevadosDeChillan", "Villarrica"
ACEPTADA = (CH, "MODIS", "2026-12-06 21:20")       # 8,14 MW en el registro real
WIN = ("2026-10-26", "2026-12-25")


@pytest.fixture(autouse=True)
def _sin_frontera_del_dia(monkeypatch):
    monkeypatch.setattr(aa, "es_pasada_diurna_descartada", lambda *a: False)


def _al(fecha, vrp=3.0, vol=V, b="MODIS", source="CONS"):
    return {"volcano": vol, "sensor_bucket": b, "fecha_utc": fecha, "vrp_mw": vrp, "source": source}


def _caso(buenas, perdidas, vistas_extra=()):
    """`buenas` noches de Villarrica acertadas; `perdidas`: alertas de MIROVA que no publicamos."""
    d0 = datetime(2026, 11, 1)
    dias = [(d0 + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(buenas)]
    al = [_al(d + " 05:00:02") for d in dias] + list(perdidas)
    mir = aa.noches_mirova(al, aa._coords_por_volcan(), WIN)[0]
    ours = {(V, "MODIS", d): {"crater": [3.0], "dash": [3.0]} for d in dias}
    ours.update({k: {"crater": [2.0], "dash": [2.0]} for k in vistas_extra})
    ac = aa.noches_aceptadas(al, aa._coords_por_volcan(), WIN)
    r = aa.recall_por_sensor(mir, set(mir), ours, aa.SENSORS, set(aa.VOLS), ac)
    ev = {"recall": r, "magnitud_publicada_by_vol_sensor": {}, "detector": "VIA_MODIS"}
    return r["MODIS"], aa.flags_de_evaluacion(ev), ac


def test_la_semana_del_25_de_diciembre_no_avisa_por_lo_aceptado():
    r, flags, _ = _caso(14, [_al("2026-12-06 21:20:00", 8.14, CH)])
    assert flags == []
    assert (r["n_noches"], r["recall_crater_pct"]) == (15, 93.3)      # lo de siempre no cambia: la serie se puede comparar
    assert (r["noches_descontadas"], r["recall_crater_sin_aceptadas_pct"]) == (1, 100.0)


def test_una_perdida_nueva_sigue_avisando_con_n_de_15():
    _, flags, _ = _caso(14, [_al("2026-12-10 05:00:00")])
    assert flags == ["recall MODIS 93.3% < banda 95.0% (n=15, detector VIA_MODIS)"]
    # con una aceptada al lado quedan 14 noches tras el descuento: el mínimo se mira antes y la nueva avisa igual
    r, flags, _ = _caso(13, [_al("2026-12-06 21:20:00", 8.14, CH), _al("2026-12-10 05:00:00")])
    assert r["noches_descontadas"] == 1 and len(flags) == 1
    assert "92.9%" in flags[0] and "n=14" in flags[0] and "1 noche descontada por pérdida ya aceptada" in flags[0]


def test_con_menos_de_15_noches_no_juzga():
    assert _caso(12, [_al("2026-12-10 05:00:00")])[1] == []


@pytest.mark.parametrize("otra", [
    _al("2026-12-06 08:10:00", 1.0, CH),            # otra alerta de MIROVA esa fecha, sin aceptar
    _al("2026-12-06 21:20:00", 8.15, CH),           # MIROVA la releyó con más potencia
    _al("2026-12-06 21:20:00", 8.14, "Copahue")])   # mismo minuto, otro volcán
def test_solo_si_todas_las_alertas_de_la_noche_estan_aceptadas(otra):
    base = [] if otra["vrp_mw"] == 8.15 or otra["volcano"] != CH else [_al("2026-12-06 21:20:00", 8.14, CH)]
    r, flags, ac = _caso(14, base + [otra])
    assert ac == set() and "noches_descontadas" not in r and len(flags) == 1


def test_una_noche_acertada_en_otra_pasada_no_se_descuenta():
    r, _, ac = _caso(14, [_al("2026-12-06 21:20:00", 8.14, CH)], vistas_extra=[(CH, "MODIS", "2026-12-06")])
    assert ac == {(CH, "MODIS", "2026-12-06")} and r["n_noches"] == 15 and "noches_descontadas" not in r


def test_la_tabla_y_el_ocr_de_la_misma_pasada_son_una_sola_alerta():
    """El OCR cae a segundos, a veces en el minuto anterior: no es otra alerta sin aceptar."""
    _, flags, ac = _caso(14, [_al("2026-12-06 21:19:40", 8.0, CH, source="OCR"), _al("2026-12-06 21:20:00", 8.14, CH)])
    assert flags == [] and len(ac) == 1


def test_varias_descontadas_se_cuentan_en_plural(monkeypatch):
    k = (CH, "MODIS", "2026-11-29 21:50")
    assert k in aa.PERDIDAS_ACEPTADAS
    _, flags, _ = _caso(14, [_al("2026-12-06 21:20:00", 8.14, CH), _al("2026-11-29 21:50:00", 3.46, CH), _al("2026-12-10 05:00:00")])
    assert "2 noches descontadas por pérdida ya aceptada" in flags[0]


def test_sin_aceptadas_la_salida_es_la_de_siempre():
    r, _, _ = _caso(14, [_al("2026-12-10 05:00:00")])
    assert set(r) == {"n_noches", "noches_sin_datos", "recall_crater_pct", "recall_dash_pct"}


def test_si_todo_lo_perdido_y_visto_es_aceptado_no_divide_por_cero():
    r, flags, _ = _caso(0, [_al("2026-12-06 21:20:00", 8.14, CH)])
    assert r["recall_crater_sin_aceptadas_pct"] is None and flags == []


def test_se_descuenta_por_crater_y_no_por_publicado():
    """La banda juzga «cráter»: una noche con calor en el cráter que el tablero no publicó cuenta como acertada y no se saca."""
    k = (CH, "MODIS", "2026-12-06")
    ours = {k: {"crater": [2.0], "dash": []}}
    r = aa.recall_por_sensor({k: 8.14}, {k}, ours, aa.SENSORS, set(aa.VOLS), {k})["MODIS"]
    assert r["recall_crater_pct"] == 100.0 and "noches_descontadas" not in r


# ------------------------------------------------------------------ de punta a punta
from tests.test_auto_audit_main_s156 import correr  # noqa: E402,F401


def test_main_lo_aplica_y_lo_imprime(correr, monkeypatch, capsys):  # noqa: F811
    """Con el escenario de S156: se acepta una noche que se pierde a propósito y el flag desaparece; sin aceptarla, está."""
    correr()
    hoy = datetime.now(timezone.utc).date()
    perdida = f"{(hoy - timedelta(days=2)).isoformat()} 05:00"
    orig = aa.nuestros_por_noche

    def sin_esa(*a, **k):
        n = orig(*a, **k)
        n["ours"].pop((V, "VIIRS375", perdida[:10]))
        return n
    monkeypatch.setattr(aa, "nuestros_por_noche", sin_esa)
    monkeypatch.setitem(aa.RECALL_MIN, "VIIRS375", 95.0)
    aa.main()
    antes = capsys.readouterr().out
    assert "recall VIIRS375 93.8% < banda 95.0%" in antes and "descontada" not in antes
    monkeypatch.setitem(aa.PERDIDAS_ACEPTADAS, (V, "VIIRS375", perdida), "prueba")
    aa.main()
    despues = capsys.readouterr().out
    assert "< banda 95.0%" not in despues and "VIIRS375: 1 noche descontada por pérdida ya aceptada" in despues
    d = json.loads((Path(aa.OUTDIR) / "latest.json").read_text(encoding="utf-8"))
    # el control de D-9 compara el recall de siempre: el descuento no lo puede dar por roto (verificador de #1447)
    assert d["variantes_d9"]["control"]["decidida_reproduce_recall"] is True
    h = [json.loads(x) for x in (Path(aa.OUTDIR) / "history.jsonl").read_text(encoding="utf-8").splitlines()]
    assert h[-1]["noches_descontadas"] == {"VIIRS375": 1} and "noches_descontadas" not in h[-2]
    assert h[-1]["recall"] == h[-2]["recall"]


def test_una_alerta_minima_la_misma_noche_no_impide_el_descuento(correr, monkeypatch, capsys):  # noqa: F811
    """main() pasa las alertas con D-9: una de 0,04 MW no es alerta y no puede dejar sin descontar la noche aceptada."""
    vistas = []
    monkeypatch.setattr(aa, "noches_aceptadas", lambda al, *a: vistas.append(al) or set())
    correr()
    assert vistas and all(a["vrp_mw"] > 0.05 for a in vistas[0])


def test_si_el_descuento_falla_la_auditoria_sigue_sin_descontar(correr, monkeypatch, capsys):  # noqa: F811
    """Una fecha ilegible en la tabla no puede dejar la semana sin latest.json; sin descuento hay más avisos, no menos."""
    def rota(*a, **k):
        raise ValueError("a propósito")
    monkeypatch.setattr(aa, "noches_aceptadas", rota)
    out, _ = correr()
    assert out["recall"]["VIIRS375"]["n_noches"] == 16
    assert "::warning::no se pudieron descontar las pérdidas aceptadas: ValueError" in capsys.readouterr().out
