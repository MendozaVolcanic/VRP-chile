# -*- coding: utf-8 -*-
"""S238: el recall de día decide, por pasada y con su propio límite. Límites y mínimo aprobados por Nicolás el 2026-12-25:
MODIS 70 %, VIIRS 375 80 % y VIIRS 750 80 %, con 15 pasadas o más, tras descontar las pérdidas ya aceptadas.

EL FENÓMENO. De día el Sol reflejado obliga a un umbral más alto que de noche y se pierden más focos chicos: el día no puede
juzgarse con la vara de la noche, pero tampoco quedar sin vara. Con pocas alertas una sola pérdida mueve mucho el porcentaje;
bajo 15 pasadas el resultado dice «sin juzgar» con su cuenta y su motivo, que no es «en banda».

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Avisa cuando debe? Un caso bajo el límite avisa y el que está justo en él no. (2) ¿Un
verde sin datos es posible? No: sin records de día el veredicto queda DEGRADADO.
"""
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import scripts.auto_audit_weekly as aa  # noqa: E402

V, CH = "Villarrica", "NevadosDeChillan"
WIN = ("2026-10-26", "2026-12-25")
HOY = date(2026, 12, 25)


@pytest.fixture(autouse=True)
def _sin_frontera_del_dia(monkeypatch):
    monkeypatch.setattr(aa, "es_pasada_diurna_descartada", lambda *a: False)


def _medir(buenas, malas, s="VIIRS375", sin_record=0, extra=(), hora="18:00"):
    """`buenas` pasadas de día publicadas, `malas` miradas y no publicadas, `sin_record` que no miramos."""
    n = buenas + malas + sin_record
    ts = [f"{(datetime(2026, 11, 1) + timedelta(days=i)).strftime('%Y-%m-%d')} {hora}" for i in range(n)]
    al = [{"volcano": V, "sensor_bucket": s, "fecha_utc": t + ":00", "vrp_mw": 3.0, "source": "CONS"} for t in ts]
    pub = {(V, s): [(t, i < buenas, 3.0 if i < buenas else None) for i, t in enumerate(ts[:buenas + malas])]}
    for vol, b, t, mw in extra:
        al.append({"volcano": vol, "sensor_bucket": b, "fecha_utc": t + ":00", "vrp_mw": mw, "source": "CONS"})
        pub.setdefault((vol, b), []).append((t, False, None))
    bloque, flags, avisos = aa.aviso_recall_dia(al, pub, aa._coords_por_volcan(), WIN)
    return bloque["por_sensor"][s], flags, avisos


def test_los_limites_son_los_aprobados():
    assert aa.RECALL_DIA_MIN == {"MODIS": 70.0, "VIIRS375": 80.0, "VIIRS750": 80.0} and aa.MIN_N_DIA == 15


@pytest.mark.parametrize("s,buenas,malas,avisa", [
    ("VIIRS375", 12, 3, False), ("VIIRS375", 11, 4, True), ("VIIRS750", 16, 4, False), ("VIIRS750", 15, 5, True),
    ("MODIS", 14, 6, False), ("MODIS", 13, 7, True)])
def test_justo_en_el_limite_no_avisa_y_bajo_el_si(s, buenas, malas, avisa):
    r, flags, avisos = _medir(buenas, malas, s)
    assert (r["estado"], bool(flags), avisos) == ("avisa" if avisa else "en_banda", avisa, [])


def test_el_aviso_dice_luz_sensor_cuenta_y_descuento():
    _, flags, _ = _medir(9, 6)
    assert flags == ["recall VIIRS375 60.0% < banda 80.0% (de día, 9 de 15 pasadas; ninguna descontada por pérdida ya aceptada)"]


@pytest.mark.parametrize("n,estado", [(14, "sin_juzgar"), (15, "avisa")])
def test_minimo_de_15(n, estado):
    r, flags, avisos = _medir(5, n - 5)
    assert r["estado"] == estado and bool(flags) == (n == 15) and avisos == []
    if n == 14:
        assert "5 de 14" in r["motivo"] and "mínimo de 15" in r["motivo"]


ACEPTADAS = [(CH, "MODIS", "2026-11-29 21:50", 3.46), (CH, "MODIS", "2026-11-30 20:50", 8.17), (CH, "MODIS", "2026-12-06 21:20", 8.14)]


def test_las_aceptadas_se_descuentan():
    assert all(a[:3] in aa.PERDIDAS_ACEPTADAS for a in ACEPTADAS)
    r, flags, _ = _medir(12, 3, "MODIS", extra=ACEPTADAS)      # 12 de 18 = 66,7 % crudo; 12 de 15 = 80 % sin las aceptadas
    assert (r["n_pasadas"], r["descontadas"], r["recall_pct"], r["estado"], flags) == (18, 3, 80.0, "en_banda", [])
    r, flags, _ = _medir(9, 6, "MODIS", extra=ACEPTADAS)
    assert flags == ["recall MODIS 60.0% < banda 70.0% (de día, 9 de 15 pasadas; 3 descontadas por pérdida ya aceptada)"]


def test_el_minimo_se_mira_antes_de_descontar():
    """Igual que de noche (#1447): aceptar una pérdida no puede dejar la cuenta en 14 y callar las nuevas."""
    r, flags, _ = _medir(7, 5, "MODIS", extra=ACEPTADAS)       # 15 pasadas, 12 tras el descuento
    assert r["n_pasadas"] == 15 and len(flags) == 1 and "7 de 12 pasadas" in flags[0]


def test_releida_con_mas_potencia_no_se_descuenta():
    r, _, _ = _medir(12, 3, "MODIS", extra=[(CH, "MODIS", "2026-12-06 21:20", 8.15)])
    assert r["descontadas"] == 0


def test_todas_aceptadas_no_divide_por_cero(monkeypatch):
    monkeypatch.setattr(aa, "_pasada_aceptada", lambda *a: True)
    r, flags, avisos = _medir(0, 16)
    assert (r["estado"], r["recall_pct"], flags, avisos) == ("sin_juzgar", None, [], [])
    assert "ya aceptadas" in r["motivo"]


def test_una_aceptada_de_noche_no_descuenta_del_dia(monkeypatch):
    monkeypatch.setattr(aa, "_pasada_aceptada", lambda vol, *a: vol == CH)
    r, flags, _ = _medir(11, 4, extra=[(CH, "VIIRS375", "2026-12-06 05:30", 1.0)])
    assert (r["n_pasadas"], r["descontadas"], len(flags)) == (15, 0, 1)


def test_las_pasadas_de_noche_no_cuentan():
    r, flags, _ = _medir(2, 18, hora="05:00")
    assert (r["n_pasadas"], r["estado"], flags) == (0, "sin_juzgar", [])


def test_sin_records_de_dia_no_es_verde():
    r, flags, avisos = _medir(0, 0, sin_record=20)
    assert (r["estado"], flags, len(avisos)) == ("no_interpretable", [], 1) and "20" in avisos[0] and "de día" in avisos[0]
    assert _medir(0, 0, sin_record=3)[0]["estado"] == "no_interpretable"          # aunque sean pocas: no miramos ninguna


def test_un_apagon_a_medias_que_puede_tapar_el_aviso_degrada():
    assert _medir(13, 2, sin_record=5)[0]["estado"] == "no_interpretable"         # 13 de 20 si esas 5 se hubieran perdido
    assert _medir(19, 1, sin_record=1)[0]["estado"] == "en_banda"                 # control: una suelta no cambia nada


# ── Casos que pidió el verificador limpio ──
def test_si_faltan_mas_pasadas_de_las_que_miramos_no_es_verde():
    r, _, avisos = _medir(1, 0, sin_record=13)
    assert r["estado"] == "no_interpretable" and len(avisos) == 1 and "13" in avisos[0]
    r, _, avisos = _medir(5, 1, sin_record=2)
    assert r["estado"] == "sin_juzgar" and avisos == [] and "2 más sin record nuestro" in r["motivo"]


def test_el_apagon_cuenta_para_el_minimo():
    assert _medir(9, 1, sin_record=5)[0]["estado"] == "no_interpretable"      # 10 miradas y 5 que faltan: 9 de 15


def test_un_record_sin_calor_no_tapa_al_que_publica():
    t = "2026-11-10 18:00"
    al = [{"volcano": V, "sensor_bucket": "MODIS", "fecha_utc": t + ":00", "vrp_mw": 3.0, "source": "CONS"}]
    pub = {(V, "MODIS"): [(t, False, None), ("2026-11-10 18:01", True, 3.0)]}
    assert aa.aviso_recall_dia(al, pub, aa._coords_por_volcan(), WIN)[0]["por_sensor"]["MODIS"]["publicadas"] == 1


def test_modis_sin_ningun_record_de_dia_avisa():
    recs = {V: [{"sensor": "MODIS_AQUA", "datetime_utc": "2026-12-10 05:00"}]}
    c = aa._coords_por_volcan()
    assert len(aa.avisos_dia_modis_sin_records(recs, WIN, HOY, c, flag=True)) == 1
    recs[V].append({"sensor": "MODIS_AQUA", "datetime_utc": "2026-10-20 18:00"})      # de día, pero fuera de la ventana
    assert len(aa.avisos_dia_modis_sin_records(recs, WIN, HOY, c, flag=True)) == 1
    recs[V].append({"sensor": "MODIS_AQUA", "datetime_utc": "2026-12-10 18:00"})
    assert aa.avisos_dia_modis_sin_records(recs, WIN, HOY, c, flag=True) == []
    assert aa.avisos_dia_modis_sin_records({}, WIN, HOY, c, flag=False) == []
    assert aa.avisos_dia_modis_sin_records({}, WIN, date(2026, 1, 1), c, flag=True) == []      # antes de encender el día


# ------------------------------------------------------------------ de punta a punta
from tests.test_auto_audit_main_s156 import correr  # noqa: E402,F401


def _con_bloque(monkeypatch, estado, flags=(), avisos=()):
    fila = {"n_pasadas": 3, "publicadas": 2, "descontadas": 1, "pasadas_sin_record": 0, "recall_pct": 100.0, "limite_pct": 70.0,
            "minimo": 15, "estado": estado, "motivo": "2 de 3 pasadas, bajo el mínimo de 15" if estado == "sin_juzgar" else None}
    monkeypatch.setattr(aa, "aviso_recall_dia", lambda *a, **k: ({"por_sensor": {s: dict(fila) for s in aa.SENSORS}}, list(flags), list(avisos)))


def test_main_muestra_lo_que_quedo_sin_juzgar(correr, monkeypatch, capsys):  # noqa: F811
    _con_bloque(monkeypatch, "sin_juzgar")
    out, hist = correr()
    dia = [x for x in out["sin_juzgar"] if x["luz"] == "dia"]
    assert {x["sensor"] for x in dia} == set(aa.SENSORS) and all("2 de 3 pasadas" in x["aviso"] for x in dia)
    assert any(x["luz"] == "noche" and x["sensor"] == "MODIS" for x in out["sin_juzgar"])      # el escenario no trae MODIS
    assert "MODIS de día (3 de 15)" in hist[-1]["sin_juzgar"]
    veredicto = next(x for x in capsys.readouterr().out.splitlines() if x.startswith("VEREDICTO"))
    assert "sin juzgar" in veredicto and "MODIS de día (3 de 15)" in veredicto


def test_main_el_dia_decide(correr, monkeypatch):  # noqa: F811
    _con_bloque(monkeypatch, "avisa", flags=["recall MODIS 60.0% < banda 70.0% (de día)"])
    out, _ = correr()
    assert "recall MODIS 60.0% < banda 70.0% (de día)" in out["flags"]
    _con_bloque(monkeypatch, "no_interpretable", avisos=["recall de día MODIS sin interpretar"])
    out, _ = correr()
    assert out["verdict"] == "DEGRADADO" and "recall de día MODIS sin interpretar" in out["cobertura"]["avisos"]


def test_main_si_la_cuenta_del_dia_falla_no_es_verde(correr, monkeypatch):  # noqa: F811
    def cae(*a, **k):
        raise ValueError("a propósito")
    monkeypatch.setattr(aa, "aviso_recall_dia", cae)
    out, _ = correr()
    assert out["verdict"] == "DEGRADADO" and "error" in out["recall_dia"]


def test_main_juzga_el_dia_desde_el_cese_y_vigila_modis(correr, monkeypatch):  # noqa: F811
    """El recorte por cese es el de la noche, y la ceguera de MODIS llega al veredicto."""
    visto, real = {}, aa.aviso_recall_dia
    monkeypatch.setattr(aa, "aviso_recall_dia", lambda *a, **k: visto.update(k) or real(*a, **k))
    hoy = aa.datetime.now(aa.timezone.utc).date()
    corte = (hoy - timedelta(days=10)).isoformat()
    original = aa.main

    def con_cese():
        monkeypatch.setattr(aa, "juzga_desde", lambda ceses, h: {"MODIS": None, "VIIRS750": None, "VIIRS375": corte})
        monkeypatch.setattr(aa, "avisos_dia_modis_sin_records", lambda *a, **k: ["MODIS ciego de día"])
        original()
    monkeypatch.setattr(aa, "main", con_cese)
    out, hist = correr()
    dentro, antes = (hoy - timedelta(days=5)).isoformat(), (hoy - timedelta(days=11)).isoformat()
    assert visto["incluir"](V, "VIIRS375", dentro) is True and visto["incluir"](V, "VIIRS375", antes) is False
    assert out["verdict"] == "DEGRADADO" and "MODIS ciego de día" in out["cobertura"]["avisos"]
    assert set(hist[-1]["recall_dia"].values()) == {None}


def test_la_lista_conserva_el_motivo_del_cese():
    rec = {s: {"n_noches": 3} for s in aa.SENSORS}
    x = aa.lista_sin_juzgar(rec, {"MODIS": {"aviso": "MODIS sin juzgar: cese de Terra"}}, {})
    assert [i["aviso"] for i in x if i["sensor"] == "MODIS"] == ["MODIS sin juzgar: cese de Terra"]
    assert "3 noches" in next(i["aviso"] for i in x if i["sensor"] == "VIIRS375")
