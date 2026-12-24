# -*- coding: utf-8 -*-
"""S235 (B-01, B-03 y B-05 de la ronda 17 de Codex): la auditoría semanal mide la paridad con la vara vigente.

POR QUÉ: el recall que decide la banda cuenta por fecha UTC, y un acierto a otra hora tapa la pérdida de una pasada;
la razón de magnitud divide el máximo nuestro de la fecha por el máximo de MIROVA, y dos errores opuestos en dos
pasadas se cancelan. `paridad_por_pasada` compara cada pasada de MIROVA con NUESTRO record de esa misma pasada, usa cada
record una sola vez y separa día y noche. Por ahora sólo informa: ni la banda ni los avisos cambian.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scripts.auto_audit_weekly as aa  # noqa: E402
from tests.test_auto_audit_main_s156 import correr  # noqa: E402,F401

COORDS = aa._coords_por_volcan()
FR = "2026-09-18"
WIN = ("2026-11-01", "2026-11-30")
CH = ("NevadosDeChillan", "VIIRS750")


def _al(fecha, vrp, source="CONS", k=CH):
    return {"volcano": k[0], "sensor_bucket": k[1], "fecha_utc": fecha, "vrp_mw": vrp, "source": source}


def _paridad(alertas, nuestras, k=CH, **kw):
    pm = aa.pasadas_mirova_con_vrp(alertas, COORDS, WIN)
    return aa.paridad_por_pasada(pm, {k: nuestras}, COORDS, **kw)


# ------------------------------------------------------------------ recall: la pasada, no la fecha
def test_un_acierto_a_otra_hora_no_tapa_la_perdida():
    """Dos alertas la misma fecha, de noche; publicamos una. Por fecha es 1 de 1; por pasada, 1 de 2."""
    r = _paridad([_al("2026-11-10 05:00:02", 3.0), _al("2026-11-10 06:00:02", 4.0)],
                 [("2026-11-10 05:00", True, 3.0), ("2026-11-10 06:00", False, None)])
    n = r["por_sensor"]["VIIRS750"]["noche"]
    assert (n["n_pasadas"], n["publicadas"], n["recall_pct"]) == (2, 1, 50.0)
    assert r["perdidas"] == [{"volcano": CH[0], "sensor": CH[1], "luz": "noche", "fecha_utc": "2026-11-10 06:00",
                              "vrp_mirova_mw": 4.0}]


def test_dia_y_noche_van_separados():
    """Chillán a las 18:42 UTC es de día y a las 05:18 de noche: la pérdida diurna no baja el recall nocturno."""
    r = _paridad([_al("2026-11-18 05:18:02", 9.0), _al("2026-11-18 18:42:02", 3.36)],
                 [("2026-11-18 05:18", True, 9.0), ("2026-11-18 18:42", False, None)])
    s = r["por_sensor"]["VIIRS750"]
    assert (s["noche"]["recall_pct"], s["noche"]["n_pasadas"]) == (100.0, 1)
    assert (s["dia"]["recall_pct"], s["dia"]["n_pasadas"]) == (0.0, 1)
    assert r["por_volcan_sensor"]["NevadosDeChillan|VIIRS750"]["dia"]["perdidas"] == 1


def test_la_pasada_sin_record_va_aparte_y_no_baja_el_recall():
    r = _paridad([_al("2026-11-10 05:00:02", 3.0), _al("2026-11-12 05:00:02", 3.0)], [("2026-11-10 05:00", True, 3.0)])
    n = r["por_sensor"]["VIIRS750"]["noche"]
    assert (n["n_pasadas"], n["pasadas_sin_record"], n["recall_pct"]) == (1, 1, 100.0)
    vacio = r["por_sensor"]["MODIS"]["dia"]
    assert (vacio["n_pasadas"], vacio["recall_pct"], vacio["razon_mediana"]) == (0, None, None)


# ------------------------------------------------------------------ consumo uno a uno
def test_un_record_no_cubre_dos_pasadas_de_mirova():
    """Dos alertas a 3 minutos con un solo record a menos de 120 s de ambas: una queda sin record."""
    r = _paridad([_al("2026-11-10 05:00:00", 3.0), _al("2026-11-10 05:03:00", 4.0)], [("2026-11-10 05:02", True, 4.0)])
    n = r["por_sensor"]["VIIRS750"]["noche"]
    assert (n["n_pasadas"], n["pasadas_sin_record"], n["publicadas"]) == (1, 1, 1)
    assert n["razon_mediana"] == 1.0       # se queda con la más cercana en hora (05:03), no con la primera


def test_el_pareo_no_pierde_pares_por_tomar_primero_el_mas_cercano():
    """0 y 100 s contra -90 y 40 s: el más cercano primero (0 con 40) deja una pasada sin par; hay dos pares."""
    assert sorted(aa.parear_uno_a_uno([0, 100], [-90, 40], 120)) == [(0, 0), (1, 1)]
    assert aa.parear_uno_a_uno([0], [-120, 100], 120) == [(0, 1)]
    assert aa.parear_uno_a_uno([0], [121], 120) == [] == aa.parear_uno_a_uno([], [5], 120)
    assert aa.parear_uno_a_uno([0], [120], 120) == [(0, 0)]


# ------------------------------------------------------------------ magnitud por pasada pareada
def test_dos_errores_opuestos_no_se_cancelan():
    """MIROVA 10 y 2, nosotros 2 y 10: la razón de máximos por fecha es 1,0; por pasada, 0,2 y 5."""
    r = _paridad([_al("2026-11-10 05:00:02", 10.0), _al("2026-11-10 06:00:02", 2.0)],
                 [("2026-11-10 05:00", True, 2.0), ("2026-11-10 06:00", True, 10.0)])
    n = r["por_sensor"]["VIIRS750"]["noche"]
    assert (n["n_razones"], n["razon_min"], n["razon_max"], n["fuera_banda_individual"]) == (2, 0.2, 5.0, 2)
    assert n["dentro_banda_mediana_pct"] == 0.0


def test_el_piso_del_ocr_cuenta_en_recall_y_no_en_magnitud():
    """El VRP del OCR de VIIRS 750 viene truncado a entero (decisión 9 de S175): sirve para saber que alertó, no para dividir."""
    r = _paridad([_al("2026-11-10 05:00:02", 3.0, source="OCR")], [("2026-11-10 05:00", True, 3.9)])
    n = r["por_sensor"]["VIIRS750"]["noche"]
    assert (n["recall_pct"], n["n_razones"], n["razones_vrp_piso"]) == (100.0, 0, 1)


def test_filtro_de_pasadas_juzgadas():
    """`incluir` recorta la población (el tramo posterior a un cese de plataforma) sin tocar el pareo."""
    r = _paridad([_al("2026-11-10 05:00:02", 3.0), _al("2026-11-12 05:00:02", 3.0)],
                 [("2026-11-10 05:00", True, 3.0), ("2026-11-12 05:00", False, None)],
                 incluir=lambda vol, b, fecha: fecha >= "2026-11-12")
    assert r["por_sensor"]["VIIRS750"]["noche"]["recall_pct"] == 0.0


def test_nuestros_por_noche_entrega_la_magnitud_publicada_de_cada_pasada():
    """VIIRS 375 lleva el núcleo F5 cuando existe, igual que la magnitud por noche; un `far` va sin magnitud."""
    def rec(hora, sensor, dc="summit", core=None):
        return {"datetime_utc": "2026-11-10 " + hora, "sensor": sensor, "distance_class": dc, "f5_core_vrp_mw": core,
                "primary_cluster": {"vrp_mw": 2.0, "centroid_dist_km": 1.0}, "regimen": {"codigo_sha": "x"}}
    nu = aa.nuestros_por_noche({"Lascar": [rec("05:30", "VIIRS_NOAA20", core=1.5), rec("06:20", "VIIRS_NOAA21", dc="far")]},
                               WIN, FR)
    assert nu["pasadas_pub"] == {("Lascar", "VIIRS375"): [("2026-11-10 05:30", True, 1.5), ("2026-11-10 06:20", False, None)]}


# ------------------------------------------------------------------ de punta a punta: se muestra y no decide
def test_main_la_publica_y_la_imprime_sin_mover_el_veredicto(correr, monkeypatch, capsys):  # noqa: F811
    out, _ = correr()
    texto = capsys.readouterr().out
    v = out["paridad_por_pasada"]["ventana"]["por_sensor"]["VIIRS375"]["noche"]
    assert (v["n_pasadas"], v["recall_pct"], v["razon_mediana"]) == (16, 100.0, 1.0)   # sólo K, con D-9
    assert set(out["paridad_por_pasada"]["decide"]) == {"recall", "magnitud"}
    assert not any(out["paridad_por_pasada"]["decide"].values())
    assert "PARIDAD POR PASADA" in texto and "VIIRS375 noche" in texto

    def rota(*a, **k):
        raise RuntimeError("a propósito")
    monkeypatch.setattr(aa, "paridad_por_pasada", rota)
    aa.main()
    roto = json.loads((Path(aa.OUTDIR) / "latest.json").read_text(encoding="utf-8"))
    assert roto["paridad_por_pasada"] == {"error": "RuntimeError: a propósito"}
    fuera = ("paridad_por_pasada", "generated_utc")
    assert {k: x for k, x in roto.items() if k not in fuera} == {k: x for k, x in out.items() if k not in fuera}


def test_una_perdida_por_pasada_no_crea_flags(correr, monkeypatch):  # noqa: F811
    """El recall por pasada en 0 no puede cambiar flags ni veredicto mientras el dueño no decida que mande."""
    antes, _ = correr()
    cero = {"por_sensor": {s: {z: {"n_pasadas": 99, "recall_pct": 0.0} for z in ("noche", "dia")} for s in aa.SENSORS},
            "por_volcan_sensor": {}, "perdidas": []}
    monkeypatch.setattr(aa, "paridad_por_pasada", lambda *a, **k: cero)
    monkeypatch.setattr(aa, "lineas_paridad_por_pasada", lambda *a, **k: [])
    aa.main()
    despues = json.loads((Path(aa.OUTDIR) / "latest.json").read_text(encoding="utf-8"))
    assert (despues["flags"], despues["verdict"]) == (antes["flags"], antes["verdict"])
