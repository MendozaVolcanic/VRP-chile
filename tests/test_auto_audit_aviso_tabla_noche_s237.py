# -*- coding: utf-8 -*-
"""S237 (decisión 3, aprobada por Nicolás el 2026-12-24): el semanal avisa por la paridad pasada a pasada, tabla sola, de noche.

POR QUÉ: MIROVA y nosotros miramos la misma escena en cada pasada nocturna. Unas pocas pérdidas en el borde del umbral son
normales; muchas a la vez dicen que algo se rompió. El aviso cuenta esas pérdidas y se dispara sobre 17 en VIIRS 375, 14 en
VIIRS 750 y 7 en MODIS. Una referencia vacía, congelada o ilegible también da «pocas pérdidas»: ese cero no puede salir
VERDE. Las pruebas de siembra rompen una COPIA de la tabla real en una ventana fija ya cerrada, con records nuestros sanos armados
desde ella: así no dependen de la salud del NRT del día (verificador S237: un apagón dejaba rojo el CI de todo PR).
"""
import copy
import csv
import json
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scripts.auto_audit_weekly as aa  # noqa: E402
from tests.test_auto_audit_main_s156 import correr  # noqa: E402,F401

COORDS = aa._coords_por_volcan()
WIN = ("2026-10-22", "2026-12-21")
CH = "NevadosDeChillan"
TABLA_OK = {"dias": 61, "por_sensor": {s: {"dias_con_filas": 61, "ilegibles": 0} for s in aa.SENSORS}}


@pytest.fixture(autouse=True)
def _dia_desde_septiembre():
    from pipeline import profile
    clave = str(Path(aa.ROOT) / "data" / profile.DATA_SUBDIR)
    antes = dict(aa._INICIO_DIA_VIIRS)
    aa.fijar_inicio_dia_viirs(datetime(2026, 9, 1, tzinfo=timezone.utc), clave)
    yield
    aa._INICIO_DIA_VIIRS.clear()
    aa._INICIO_DIA_VIIRS.update(antes)


def _caso(sensor, n, perdidas, sin_record=0, source="CONS", hora="05:00"):
    """n pasadas de alerta, una por noche; las primeras `perdidas` no se publican y las últimas `sin_record` no tienen record."""
    d0 = datetime(2026, 10, 22)
    dias = [(d0 + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(n)]
    al = [{"volcano": CH, "sensor_bucket": sensor, "fecha_utc": f"{d} {hora}:02", "vrp_mw": 3.0, "source": source} for d in dias]
    pub = {(CH, sensor): [(f"{d} {hora}", i >= perdidas, 3.0) for i, d in enumerate(dias) if i < n - sin_record]}
    return al, pub


def _ev(al, pub, tabla=TABLA_OK, **kw):
    return aa.aviso_tabla_noche(al, pub, COORDS, WIN, tabla, **kw)


# ------------------------------------------------------------------ el umbral
@pytest.mark.parametrize("sensor,limite", [("VIIRS375", 17), ("VIIRS750", 14), ("MODIS", 7)])
def test_avisa_sobre_el_umbral_y_no_en_el(sensor, limite):
    v375 = [] if sensor == "VIIRS375" else _caso("VIIRS375", 1, 0)[0]   # una tabla sin VIIRS 375 sería sospechosa
    al, pub = _caso(sensor, 50, limite)
    en, flags, avisos = _ev(al + v375, pub)
    assert (en["por_sensor"][sensor]["estado"], flags, avisos) == ("en_banda", [], [])
    al, pub = _caso(sensor, 50, limite + 1)
    sobre, flags, avisos = _ev(al + v375, pub)
    assert sobre["por_sensor"][sensor]["estado"] == "avisa" and avisos == []
    assert len(flags) == 1 and sensor in flags[0] and f"{limite + 1} pérdidas de 50" in flags[0] and CH in flags[0]


def test_solo_la_tabla_y_solo_la_noche():
    """Las pérdidas que vienen sólo del OCR, o de día (18:42 UTC en Chillán), no cuentan."""
    for kw in ({"source": "OCR"}, {"hora": "18:42"}):
        r, flags, _ = _ev(*_caso("VIIRS375", 50, 40, **kw))
        assert flags == [] and r["por_sensor"]["VIIRS375"]["perdidas"] == 0 and r["perdidas"] == []
    al, pub = _caso("VIIRS375", 50, 40)
    r, _, _ = _ev(al, pub, incluir=lambda v, b, f: f < "2026-11-01")
    assert r["por_sensor"]["VIIRS375"]["n_pasadas"] == 10


# ------------------------------------------------------------------ lo que no se pudo juzgar no es «en banda»
def test_lo_que_no_miramos_no_se_lee_como_verde():
    """10 pérdidas y 8 pasadas sin record: podrían ser 18. Con 7 sin record, a lo más 17: se puede decir que está en banda."""
    r, flags, avisos = _ev(*_caso("VIIRS375", 50, 10, sin_record=8))
    assert r["por_sensor"]["VIIRS375"]["estado"] == "no_interpretable" and flags == []
    assert len(avisos) == 1 and "VIIRS375" in avisos[0] and "8 sin record" in avisos[0]
    r, flags, avisos = _ev(*_caso("VIIRS375", 50, 10, sin_record=7))
    assert (r["por_sensor"]["VIIRS375"]["estado"], flags, avisos) == ("en_banda", [], [])


def test_filas_ilegibles_o_tabla_a_medias_degradan():
    malo = copy.deepcopy(TABLA_OK)
    malo["por_sensor"]["MODIS"]["ilegibles"] = 8
    r, flags, avisos = _ev(*_caso("MODIS", 30, 0), tabla=malo)
    assert r["por_sensor"]["MODIS"]["estado"] == "no_interpretable" and any("8 filas ilegibles" in a for a in avisos)
    corto = copy.deepcopy(TABLA_OK)
    corto["por_sensor"]["MODIS"]["dias_con_filas"] = 48      # 78,7 % de 61
    r, flags, avisos = _ev(*_caso("MODIS", 30, 0), tabla=corto)
    assert r["por_sensor"]["MODIS"]["estado"] == "no_interpretable" and any("48 de 61 días" in a for a in avisos)
    justo = {"dias": 50, "por_sensor": {s: {"dias_con_filas": 40, "ilegibles": 0} for s in aa.SENSORS}}   # 80 % exacto pasa
    assert _ev(*_caso("MODIS", 30, 0), tabla=justo)[0]["por_sensor"]["MODIS"]["estado"] == "en_banda"
    r, flags, avisos = _ev(*_caso("MODIS", 30, 0), tabla=None)
    assert {c["estado"] for c in r["por_sensor"].values()} == {"no_interpretable"} and len(avisos) == 3


def test_con_pocas_pasadas_dice_sin_juzgar():
    """Con 7 alertas o menos MODIS no puede pasar de 7 pérdidas: no está en banda, no se juzgó."""
    v375, _ = _caso("VIIRS375", 1, 0)
    al, pub = _caso("MODIS", 7, 7)
    r, flags, avisos = _ev(al + v375, pub)
    assert (r["por_sensor"]["MODIS"]["estado"], flags, avisos) == ("sin_juzgar", [], [])
    assert _ev(*_caso("MODIS", 8, 0))[0]["por_sensor"]["MODIS"]["estado"] == "en_banda"
    # sin ninguna alerta de VIIRS 375 la tabla es sospechosa; que `incluir` las deje fuera (cambio de detector) no lo es
    assert _ev(al, pub)[0]["por_sensor"]["VIIRS375"]["estado"] == "no_interpretable"
    assert _ev(al + v375, pub, incluir=lambda *a: False)[2] == []
    assert "sin juzgar" in "\n".join(aa.lineas_aviso_tabla_noche(r))


# ------------------------------------------------------------------ lectura cruda de la tabla
def _csv(tmp_path, filas):
    p = tmp_path / "cons.csv"
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["Fecha_Satelite_UTC", "Volcan", "Sensor", "VRP_MW", "Tipo_Registro"])
        w.writeheader()
        w.writerows([dict(zip(w.fieldnames, x)) for x in filas])
    return str(p)


def test_lectura_de_la_tabla_cuenta_lo_ilegible(tmp_path):
    ok = ("2026-12-01 05:00:00", "Lascar", "MODIS", "0.0", "RUTINA")
    filas = [ok, ("2026-12-01 06:00:00", "Lascar", "MODIS", "NaN", "ALERTA_TERMICA"),
             ("2026-12-02 06:00:00", "Lascar", "MODIS", "1.0", "NaN"), ("2026-12-02 07:00:00", "NaN", "MODIS", "1.0", "RUTINA"),
             ("2026-12-02 07:00:00", "Lascar", "NaN", "1.0", "RUTINA"), ("NaN", "Lascar", "VIIRS375", "1.0", "RUTINA"),
             ("2026-12-02 08:00:00", "Lascar", "MODIS", "", "RUTINA"),            # VRP vacío: ilegible
             ("2026-12-02 09:00:00", "Lascar", "VIIRS375", "0.0", "ALERTA_TERMICA"),   # alerta de 0 MW: ilegible
             ("2026-12-02 08:00:00", "Volcan Nuevo", "MODIS", "0.0", "RUTINA"),   # otro volcán: legible, no es de los 11
             ("2026-01-05 07:00:00", "Lascar", "MODIS", "NaN", "NaN")]   # fuera de la ventana: no cuenta
    t = aa.lectura_tabla(WIN, _csv(tmp_path, filas))
    # el sensor ilegible puede ser cualquiera y la fecha ilegible puede caer en la ventana: suman donde pueden esconder algo
    assert {s: t["por_sensor"][s]["ilegibles"] for s in aa.SENSORS} == {"MODIS": 5, "VIIRS375": 3, "VIIRS750": 1}
    assert t["por_sensor"]["MODIS"]["dias_con_filas"] == 2
    assert aa.lectura_tabla(WIN, str(tmp_path / "no_existe.csv")) is None
    assert aa.lectura_tabla(WIN, _csv(tmp_path, [])) is None


def test_los_dias_se_miden_contra_la_fila_mas_nueva(tmp_path):
    """Que la tabla esté atrasada lo dice el aviso de frescura; aquí se mide si le falta un tramo por dentro."""
    filas = [(f"2026-11-{d:02d} 05:00:00", "Lascar", "MODIS", "0.0", "RUTINA") for d in range(1, 11)]
    t = aa.lectura_tabla(WIN, _csv(tmp_path, filas))
    assert (t["dias"], t["por_sensor"]["MODIS"]["dias_con_filas"]) == (20, 10)   # 22-oct a 10-nov


# ------------------------------------------------------------------ de punta a punta, escenario sintético
def test_main_decide_con_el_aviso(correr, monkeypatch, capsys):  # noqa: F811
    monkeypatch.setattr(aa, "lectura_tabla", lambda *a, **k: TABLA_OK)
    out, hist = correr()
    p = out["paridad_tabla_noche"]
    assert p["umbral_perdidas"] == {"VIIRS375": 17, "VIIRS750": 14, "MODIS": 7}
    assert (p["por_sensor"]["VIIRS375"]["n_pasadas"], p["por_sensor"]["VIIRS375"]["perdidas"]) == (16, 0)
    assert hist[-1]["perdidas_tabla_noche"] == {"MODIS": 0, "VIIRS750": 0, "VIIRS375": 0}
    texto = capsys.readouterr().out
    assert "TABLA SOLA, DE NOCHE" in texto and "VIIRS375: 0 pérdidas de 16 (avisa sobre 17)" in texto
    base = len(out["flags"])
    monkeypatch.setitem(aa.PERDIDAS_MAX_TABLA_NOCHE, "VIIRS375", -1)     # con el umbral abajo, 0 pérdidas ya lo pasa
    aa.main()
    d = json.loads((Path(aa.OUTDIR) / "latest.json").read_text(encoding="utf-8"))
    assert len(d["flags"]) == base + 1 and d["verdict"] == "FUERA_DE_BANDA"
    assert any(f.startswith("paridad pasada a pasada") for f in d["flags"])


def test_si_la_cuenta_se_cae_no_sale_verde(correr, monkeypatch):  # noqa: F811
    correr()

    def rota(*a, **k):
        raise RuntimeError("a propósito")
    monkeypatch.setattr(aa, "aviso_tabla_noche", rota)
    aa.main()
    d = json.loads((Path(aa.OUTDIR) / "latest.json").read_text(encoding="utf-8"))
    assert d["verdict"] == "DEGRADADO" and "RuntimeError: a propósito" in d["paridad_tabla_noche"]["error"]
    assert any("a propósito" in a for a in d["cobertura"]["avisos"])


# ------------------------------------------------------------------ siembra sobre datos reales
@pytest.fixture(scope="module")
def real():
    """La tabla real en la ventana de donde salen los umbrales, y un record nuestro que publica por cada alerta suya."""
    if not Path(aa.CONS).exists():
        pytest.skip("checkout sin la tabla de MIROVA")
    with open(aa.CONS, encoding="utf-8") as f:
        filas = [r for r in csv.DictReader(f) if WIN[0] <= r["Fecha_Satelite_UTC"][:10] <= WIN[1]]
    plat = {"MODIS": "MODIS_AQUA", "VIIRS750": "VIIRS_NOAA20_750", "VIIRS375": "VIIRS_NOAA20"}
    records = {v: [] for v in aa.VOLS}
    for a in aa.alertas_mirova(ocr=None, historico=None):
        if WIN[0] <= a["fecha_utc"][:10] <= WIN[1]:
            records[a["volcano"]].append({
                "datetime_utc": a["fecha_utc"][:16], "sensor": plat[a["sensor_bucket"]], "distance_class": "summit",
                "primary_cluster": {"vrp_mw": a["vrp_mw"] or 1.0, "centroid_dist_km": 0.5}, "anomaly_pixels": [{}],
                "via_codigo_mirova": True, "regimen": {"codigo_sha": "f" * 40}})
    return WIN, records, filas


def _medir(real, tmp_path, filas=None, records=None):
    win, rec0, filas0 = real
    filas = filas0 if filas is None else filas
    p = tmp_path / "tabla.csv"
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(filas0[0]))
        w.writeheader()
        w.writerows(filas)
    al = aa.aplicar_d9(aa.alertas_mirova(cons=str(p), ocr=None, historico=None))
    rec = rec0 if records is None else records
    via = {s: "2025-02-15" for s in aa.SENSORS}
    pub = aa.nuestros_por_noche(rec, win, "2025-02-15", via_modis=via)["pasadas_pub"]
    return aa.aviso_tabla_noche(al, pub, COORDS, win, aa.lectura_tabla(win, str(p)))


def test_real_sin_tocar_es_control(real, tmp_path):
    r, flags, avisos = _medir(real, tmp_path)
    assert (flags, avisos) == ([], []) and {c["estado"] for c in r["por_sensor"].values()} == {"en_banda"}
    assert r["por_sensor"]["VIIRS375"]["n_pasadas"] > 300


@pytest.mark.parametrize("columna", ["Tipo_Registro", "Fecha_Satelite_UTC", "Volcan", "Sensor", "VRP_MW"])
def test_real_con_nan_en_una_columna_no_sale_en_banda(real, tmp_path, columna):
    filas = [{**f, columna: "NaN"} if i % 2 else f for i, f in enumerate(real[2])]
    try:
        r, _, avisos = _medir(real, tmp_path, filas=filas)
    except ValueError:      # una fecha ilegible en una alerta hace caer la corrida entera: run en rojo, tampoco es verde
        assert columna == "Fecha_Satelite_UTC"
        r, _, avisos = aa.aviso_tabla_noche([], {}, COORDS, real[0], aa.lectura_tabla(real[0], str(tmp_path / "tabla.csv")))
    assert {c["estado"] for c in r["por_sensor"].values()} <= {"no_interpretable", "avisa"} and avisos


@pytest.mark.parametrize("cambio", [{"Tipo_Registro": "RUTINA"}, {"VRP_MW": "0.0"}])
def test_real_sin_ninguna_alerta_no_sale_en_banda(real, tmp_path, cambio):
    """Todo en RUTINA o con 0 MW: 60 días sin una alerta de VIIRS 375 en once volcanes no ha pasado nunca."""
    r, _, avisos = _medir(real, tmp_path, filas=[{**f, **cambio} for f in real[2]])
    assert r["por_sensor"]["VIIRS375"]["estado"] == "no_interpretable" and avisos
    if "VRP_MW" in cambio:      # una alerta de 0 MW es ilegible: los tres sensores quedan sin interpretar
        assert {c["estado"] for c in r["por_sensor"].values()} == {"no_interpretable"}


def test_real_con_la_tabla_vacia_o_cortada(real, tmp_path):
    assert {c["estado"] for c in _medir(real, tmp_path, filas=[])[0]["por_sensor"].values()} == {"no_interpretable"}
    corte = (datetime.fromisoformat(real[0][1]) - timedelta(days=20)).strftime("%Y-%m-%d")
    r, _, avisos = _medir(real, tmp_path, filas=[f for f in real[2] if f["Fecha_Satelite_UTC"][:10] >= corte])
    assert {c["estado"] for c in r["por_sensor"].values()} == {"no_interpretable"} and len(avisos) == 3


def test_real_con_nuestros_datos_vacios_o_con_nan(real, tmp_path):
    """Sin records, no es verde: no miramos. Con la potencia en NaN, cada pasada es una pérdida y avisa."""
    r, flags, avisos = _medir(real, tmp_path, records={v: [] for v in real[1]})
    assert flags == [] and r["por_sensor"]["VIIRS375"]["estado"] == "no_interpretable" and avisos
    nan = {v: [{**x, "primary_cluster": {**(x.get("primary_cluster") or {}), "vrp_mw": float("nan")}} for x in rs]
           for v, rs in real[1].items()}
    r, flags, _ = _medir(real, tmp_path, records=nan)
    assert r["por_sensor"]["VIIRS375"]["estado"] == "avisa" and any("VIIRS375" in f for f in flags)


def test_real_con_perdidas_sembradas_avisa(real, tmp_path):
    """Se apagan publicaciones nocturnas reales de VIIRS 375 hasta pasar de 17 pérdidas."""
    antes, flags, _ = _medir(real, tmp_path)
    assert not any("VIIRS375" in f for f in flags)
    rec = {v: [({**x, "primary_cluster": {}} if x["sensor"].startswith("VIIRS") and not x["sensor"].endswith("_750") else x)
               for x in rs] for v, rs in real[1].items()}
    r, flags, _ = _medir(real, tmp_path, records=rec)
    c = r["por_sensor"]["VIIRS375"]
    assert c["perdidas"] == c["n_pasadas"] > 17 and any("VIIRS375" in f for f in flags)
    assert Counter(p["sensor"] for p in r["perdidas"])["VIIRS750"] == Counter(p["sensor"] for p in antes["perdidas"])["VIIRS750"]


def test_el_issue_explica_la_banda_nueva():
    yml = (ROOT / ".github" / "workflows" / "audit-weekly.yml").read_text(encoding="utf-8")
    assert "paridad pasada a pasada contra la tabla de MIROVA, de noche: más de 17 pérdidas en VIIRS 375, 14 en VIIRS 750 o 7 en MODIS" in yml
