# -*- coding: utf-8 -*-
"""S238: recall de noche y de día por separado, consumo uno a uno y records sobre el tope marcados en la auditoría semanal.

Decisión 5 del acta 16 (R16FAD-104) y decisiones 3 y 5 del acta 17 (B-03, B-06) de las rondas de Codex, aprobado por Nicolás
el 2026-12-25; el mismo día quedó aprobado que la semanal juzga las dos luces, con la noche en su límite de siempre y el día
sólo informado hasta que se fije el suyo.

EL FENÓMENO. De día el Sol reflejado obliga a un umbral mucho más alto que de noche. La cuenta por fecha UTC junta las dos
cosas: un acierto de noche tapaba la alerta de día perdida, y una pérdida de día podía sacar de banda a la noche.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Contra main sin el arreglo, los casos de luz, de consumo y de tope caen. (2) Los
controles (sólo noche, un record por pasada, tope sin marcar) dan lo mismo que siempre.
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import scripts.auto_audit_weekly as aa  # noqa: E402

V, CH = "Villarrica", "NevadosDeChillan"
WIN = ("2026-10-26", "2026-12-25")
NOCHE, DIA = "05:00", "18:00"      # UTC; en Chile, madrugada y tarde
VIA = {"MODIS": "2026-09-01", "VIIRS375": "2026-09-01", "VIIRS750": "2026-09-01"}


@pytest.fixture(autouse=True)
def _sin_frontera_del_dia(monkeypatch):
    monkeypatch.setattr(aa, "es_pasada_diurna_descartada", lambda *a: False)


def _al(fecha, vrp=3.0, vol=V, b="MODIS"):
    return {"volcano": vol, "sensor_bucket": b, "fecha_utc": fecha + ":02", "vrp_mw": vrp, "source": "CONS"}


def _rec(fecha, mw, sensor="MODIS_AQUA", **extra):
    return {"datetime_utc": fecha, "sensor": sensor, "via_codigo_mirova": True, "distance_class": "summit",
            "regimen": {"codigo_sha": "x"}, "vrp_mw": mw, "primary_cluster": {"vrp_mw": mw, "centroid_dist_km": 0.5}, **extra}


def _fechas(n):
    return [(datetime(2026, 11, 1) + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(n)]


def _luz(alertas, records):
    return aa.recall_por_luz(alertas, records, aa._coords_por_volcan(), WIN, "2026-09-18", VIA, {}, "K")


def _ev(por_luz, junto=None):
    vacio = {s: {"n_noches": 0, "recall_crater_pct": None} for s in aa.SENSORS}
    return {"recall": junto or vacio, "recall_por_luz": por_luz, "magnitud_publicada_by_vol_sensor": {}, "detector": "VIA_MODIS"}


def test_un_acierto_de_noche_no_tapa_la_perdida_de_dia():
    f = "2026-11-10"
    r = _luz([_al(f"{f} {NOCHE}"), _al(f"{f} {DIA}")], {V: [_rec(f"{f} {NOCHE}", 3.0), _rec(f"{f} {DIA}", 0.0)]})
    assert (r["noche"]["MODIS"]["n_noches"], r["noche"]["MODIS"]["recall_crater_pct"]) == (1, 100.0)
    assert (r["dia"]["MODIS"]["n_noches"], r["dia"]["MODIS"]["recall_crater_pct"]) == (1, 0.0)


def test_un_acierto_de_dia_no_tapa_la_perdida_de_noche():
    f = "2026-11-10"
    r = _luz([_al(f"{f} {NOCHE}")], {V: [_rec(f"{f} {NOCHE}", 0.0), _rec(f"{f} {DIA}", 3.0)]})
    assert r["noche"]["MODIS"]["recall_crater_pct"] == 0.0 and r["dia"]["MODIS"]["n_noches"] == 0


def test_un_record_de_dia_no_marca_la_noche_como_mirada():
    """Sin pasada nuestra de noche no miramos de noche, aunque haya record de día (S150)."""
    f = "2026-11-10"
    r = _luz([_al(f"{f} {NOCHE}")], {V: [_rec(f"{f} {DIA}", 3.0)]})["noche"]["MODIS"]
    assert (r["n_noches"], r["noches_sin_datos"]) == (0, 1)


def test_las_perdidas_de_dia_no_avisan_y_las_de_noche_si():
    fs = _fechas(16)
    de_dia = _luz([_al(f"{f} {h}") for f in fs for h in (NOCHE, DIA)],
                  {V: [_rec(f"{f} {NOCHE}", 3.0) for f in fs] + [_rec(f"{f} {DIA}", 0.0) for f in fs]})
    assert de_dia["dia"]["MODIS"]["recall_crater_pct"] == 0.0 and aa.flags_de_evaluacion(_ev(de_dia)) == []
    de_noche = _luz([_al(f"{f} {h}") for f in fs for h in (NOCHE, DIA)],
                    {V: [_rec(f"{f} {NOCHE}", 3.0 * (i > 0)) for i, f in enumerate(fs)] + [_rec(f"{f} {DIA}", 3.0) for f in fs]})
    assert aa.flags_de_evaluacion(_ev(de_noche)) == ["recall MODIS 93.8% < banda 95.0% (de noche, 15 de 16 noches, detector VIA_MODIS; ninguna descontada por pérdida ya aceptada)"]


def test_el_descuento_de_aceptadas_va_por_luz():
    """Chillán 2026-12-06 21:20 está aceptada y es de día: sale del día y no de la noche, que ese día acertó."""
    al = [_al("2026-12-06 21:20", 8.14, CH), _al("2026-12-06 08:10", 3.0, CH)]
    r = _luz(al, {CH: [_rec("2026-12-06 21:20", 0.0), _rec("2026-12-06 08:10", 3.0)]})
    assert r["dia"]["MODIS"]["noches_descontadas"] == 1
    assert "noches_descontadas" not in r["noche"]["MODIS"] and r["noche"]["MODIS"]["recall_crater_pct"] == 100.0


def test_fecha_ilegible_no_bota_la_auditoria():
    r = _luz([_al("2026-11-10 " + NOCHE), dict(_al("x"), fecha_utc=None)], {V: [_rec("2026-11-10 " + NOCHE, 3.0)]})
    assert r["noche"]["MODIS"]["n_noches"] == 1


def test_sin_por_luz_decide_la_cuenta_de_siempre():
    ev = _ev(None, {s: {"n_noches": 20, "recall_crater_pct": 50.0} for s in aa.SENSORS})
    assert len(aa.flags_de_evaluacion(ev)) == 3 and "de noche" not in aa.flags_de_evaluacion(ev)[0]


# ── B-03: cada record se usa una vez ──
def _pasada(instantes, nuestras):
    k = (V, "MODIS")
    mir = {(*k, t[:10]): 3.0 for t in instantes}
    return aa.recall_por_pasada(mir, {k: instantes}, {k: nuestras}, set(mir), aa.SENSORS, set(aa.VOLS))["por_sensor"]["MODIS"]


def test_un_record_no_cubre_dos_pasadas():
    r = _pasada(["2026-11-10 05:00:00", "2026-11-10 05:04:00"], [("2026-11-10 05:02", True)])
    assert (r["n_pasadas"], r["pasadas_sin_record"], r["recall_pasada_pct"]) == (1, 1, 100.0)


def test_un_record_sin_calor_mas_cercano_no_tapa_al_que_publica():
    r = _pasada(["2026-11-10 05:00:00"], [("2026-11-10 05:00", False), ("2026-11-10 05:01", True)])
    assert (r["n_pasadas"], r["recall_pasada_pct"]) == (1, 100.0)


def test_control_una_a_una_como_siempre():
    r = _pasada(["2026-11-10 05:00:00", "2026-11-10 06:40:00"], [("2026-11-10 05:00", True), ("2026-11-10 06:41", False)])
    assert (r["n_pasadas"], r["pasadas_sin_record"], r["recall_pasada_pct"]) == (2, 0, 50.0)


def test_parear_sin_preferencia_no_cambia():
    assert aa.parear_uno_a_uno([0], [0, 60], 120) == [(0, 0)]
    assert aa.parear_uno_a_uno([0], [0, 60], 120, preferir=[False, True]) == [(0, 1)]


def test_la_paridad_que_informa_prefiere_la_publicada_y_la_que_avisa_no_cambia():
    pas = {(V, "MODIS"): [(datetime(2026, 11, 10, 5, 0), 3.0, 3.0)]}
    pub = {(V, "MODIS"): [("2026-11-10 05:00", False, None), ("2026-11-10 05:01", True, 6.0)]}
    c = aa._coords_por_volcan()
    informa = aa.paridad_por_pasada(pas, pub, c, preferir_publicada=True)["por_sensor"]["MODIS"]["noche"]
    avisa = aa.paridad_por_pasada(pas, pub, c)["por_sensor"]["MODIS"]["noche"]
    assert (informa["publicadas"], informa["razon_mediana"], avisa["publicadas"]) == (1, 2.0, 0)


# ── B-06: el record sobre 50.000 MW que el tablero publica marcado ──
@pytest.mark.parametrize("marca,entra", [(True, True), (False, False), (None, False), ("true", False), (1, False)])
def test_record_sobre_el_tope_entra_solo_con_la_marca(marca, entra):
    f = "2026-11-10 " + NOCHE
    extra = {} if marca is None else {"vrp_exceeds_sanity_cap": marca}
    n = aa.nuestros_por_noche({V: [_rec(f, 60000.0, **extra)]}, WIN, "2026-09-18", via_modis=VIA)
    o = n["ours"].get((V, "MODIS", f[:10]))
    assert (o is not None and o["pub"] == [60000.0] and o["crater"] == [60000.0]) == entra
    assert n["pasadas"][(V, "MODIS")] == [(f, entra)]
    assert n["pasadas_pub"][(V, "MODIS")] == [(f, entra, 60000.0 if entra else None)]


from tests.test_auto_audit_main_s156 import correr  # noqa: E402,F401


def test_main_escribe_las_dos_luces(correr):  # noqa: F811
    out, hist = correr()
    assert set(out["recall_por_luz"]) == {"noche", "dia"}
    assert set(out["recall_por_luz"]["noche"]) == set(aa.SENSORS)
    assert hist[-1]["recall_por_luz"]["noche"]["VIIRS375"] == out["recall_por_luz"]["noche"]["VIIRS375"]["recall_crater_pct"]


def test_si_la_cuenta_por_luz_falla_decide_la_de_siempre_y_queda_degradado(correr, monkeypatch):  # noqa: F811
    def cae(*a, **k):
        raise ValueError("a propósito")
    monkeypatch.setattr(aa, "recall_por_luz", cae)
    out, _ = correr()
    assert out["recall_por_luz"] is None
    assert any("por luz" in a and "a propósito" in a for a in out["cobertura"]["avisos"])


# ── Casos que pidió el verificador limpio ──
def test_el_borde_del_dia_es_el_horizonte():
    """Con el Sol bajo el horizonte ya no hay reflejo que confunda: el crepúsculo es noche."""
    c = aa._coords_por_volcan()[V]
    t0 = datetime(2026, 11, 10, 8, 0)
    elev = {t0 + timedelta(minutes=m): aa._solar_elevation(*c, (t0 + timedelta(minutes=m)).replace(tzinfo=aa.timezone.utc))
            for m in range(0, 180, 2)}
    crepusculo = next(t for t, e in elev.items() if -4 < e < -1)
    amanecido = next(t for t, e in elev.items() if e > 0.2)
    assert aa._luz(c, crepusculo.strftime("%Y-%m-%d %H:%M")) == "noche"
    assert aa._luz(c, amanecido.strftime("%Y-%m-%d %H:%M")) == "dia"


def test_cada_luz_se_juzga_desde_el_cese():
    al = [_al(f"2026-11-{d} {NOCHE}") for d in (10, 20)]
    recs = {V: [_rec(f"2026-11-{d} {NOCHE}", 3.0) for d in (10, 20)]}
    r = aa.recall_por_luz(al, recs, aa._coords_por_volcan(), WIN, "2026-09-18", VIA, {"MODIS": "2026-11-15"}, "K")
    assert r["noche"]["MODIS"]["n_noches"] == 1


def test_sin_juzgar_nombra_el_cese_cuando_la_via_ya_corria():
    ceses = [{"plataforma": "Terra", "sensores": ["MODIS"], "primer_dia_sin": "2026-12-02"}]
    rec = {s: {"n_noches": 12 if s == "MODIS" else 40} for s in aa.SENSORS}
    sj = aa.sensores_sin_juzgar(rec, {"MODIS": "2026-12-02"}, ceses, {}, via_modis={"MODIS": "2025-02-15"}, de_noche=True)
    assert "desde el cese de Terra" in sj["MODIS"]["aviso"] and "12 noches con alerta nocturna" in sj["MODIS"]["aviso"]
    assert "cambio de detector" not in sj["MODIS"]["aviso"]
    # control: si la vía llegó después del cese, la causa sigue siendo el cambio de detector
    sj = aa.sensores_sin_juzgar(rec, {"MODIS": "2026-12-02"}, ceses, {}, via_modis={"MODIS": "2026-12-10"})
    assert "cambio de detector" in sj["MODIS"]["aviso"]


def test_main_mira_la_noche_en_sin_juzgar_historial_y_paridad(correr, monkeypatch):  # noqa: F811
    """La noche tiene 3 fechas y un descuento propio; la junta, 16 y ninguno. Tiene que mandar la noche en las dos salidas."""
    visto, llamadas = {}, []
    real_sj, real_p = aa.sensores_sin_juzgar, aa.paridad_por_pasada
    monkeypatch.setattr(aa, "sensores_sin_juzgar", lambda r, *a, **k: visto.update(r=r, k=k) or real_sj(r, *a, **k))
    monkeypatch.setattr(aa, "paridad_por_pasada", lambda *a, **k: llamadas.append(k.get("preferir_publicada", False)) or real_p(*a, **k))
    fijo = {s: {"n_noches": 3, "noches_sin_datos": 0, "recall_crater_pct": 100.0, "recall_dash_pct": 100.0,
                "noches_descontadas": 1, "recall_crater_sin_aceptadas_pct": 100.0} for s in aa.SENSORS}
    dia = {s: dict(c, noches_descontadas=2) for s, c in fijo.items()}
    monkeypatch.setattr(aa, "recall_por_luz", lambda *a, **k: {"noche": fijo, "dia": dia})
    _, hist = correr()
    assert visto["r"] is fijo and visto["k"]["de_noche"] is True
    assert hist[-1]["noches_descontadas"] == {s: 1 for s in aa.SENSORS}
    assert sorted(llamadas) == [False, True, True, True]   # sólo la de la tabla de noche (S237) no prefiere
