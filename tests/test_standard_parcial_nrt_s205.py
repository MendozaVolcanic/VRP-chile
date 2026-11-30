# -*- coding: utf-8 -*-
"""S205 (issue #1146): un producto Standard publicado a medias no tapa las pasadas NRT del mismo día.

POR QUÉ. fetch.py busca en CMR el Standard primero y, si trae algo, no mira el NRT (S12). El 2026-11-26 el Standard
de Terra estaba publicado a medias (en la caja de Chillán sólo la pasada 02:10) y la pasada 13:10, que MIROVA publicó
con 26,87 MW, existía sólo como NRT: nunca entró al detector. Medido: 12 pasadas MODIS de los 11 Tier A del 25 y
26-nov. Plan: docs/superpowers/plans/2026-11-29-standard-parcial-complemento-nrt.md.

QUÉ FIJA. (1) En un día reciente con Standard parcial, la búsqueda suma las pasadas NRT cuyo minuto el Standard no
tiene, y en los minutos que sí tiene manda el Standard. (2) Controles: un día viejo (reproceso de historia), un
Standard completo y un día sin Standard dan lo mismo que antes. (3) La búsqueda por ventana (S157) da la misma lista
que la búsqueda por día. (4) Si CMR falla al buscar el complemento, se devuelve lo del Standard y la falla queda en la
cobertura. (5) Las versiones NRT se prueban en orden.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cada caso con complemento tiene su control sin él;
las mutaciones del plan (Task 3) deben caer por aserción. (2) ¿Y si la búsqueda muriera? El CMR simulado registra sus
llamadas y las pruebas exigen las consultas esperadas; la red real está prohibida.
"""
import copy
from datetime import datetime, timedelta

import pytest
from earthaccess.results import DataGranule
from requests.exceptions import ReadTimeout

import pipeline.fetch as fetch

LAT, LON, R = -36.86, -71.38, 25.0
def _hoy():
    """Hoy UTC a las 00:00, leído en cada prueba (una constante del módulo fallaría al cruzar la medianoche, H6)."""
    return datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)


def _fmt(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def _g(ur, ini, minutos=5):
    fin = ini + timedelta(minutes=minutos)
    return {"meta": {"concept-id": "G-" + ur, "provider-id": "X"},
            "umm": {"GranuleUR": ur,
                    "TemporalExtent": {"RangeDateTime": {"BeginningDateTime": _fmt(ini),
                                                         "EndingDateTime": _fmt(fin)}},
                    "RelatedUrls": [{"URL": f"https://x/{ur}.hdf", "Type": "GET DATA"}]}}


def _ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%fZ")


class FakeCMR:
    """earthaccess.search_data simulado (misma regla que el de S157): traslape con bordes, orden por inicio, `count`."""

    def __init__(self, catalogo, fallar=None):
        self.catalogo = catalogo
        self.llamadas = []
        self.fallar = fallar

    def __call__(self, short_name, version, bounding_box, temporal, count):
        self.llamadas.append((short_name, version, temporal))
        if self.fallar:
            self.fallar(short_name, version, temporal)
        lo = datetime.strptime(temporal[0], "%Y-%m-%d")
        hi = datetime.strptime(temporal[1], "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        sel = [g for g in self.catalogo.get((short_name, version), [])
               if _ts(g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"]) <= hi
               and _ts(g["umm"]["TemporalExtent"]["RangeDateTime"]["EndingDateTime"]) >= lo]
        sel.sort(key=lambda g: g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"])
        return [DataGranule(copy.deepcopy(g), cloud_hosted=False) for g in sel][:count]


def _pasadas(sn, dia, horas, sufijo=""):
    """Un gránulo por hora pedida ('HH:MM'), con un nombre que dice de qué colección viene."""
    out = []
    for h in horas:
        ini = dia.replace(hour=int(h[:2]), minute=int(h[3:]))
        out.append(_g(f"{sn}{sufijo}.{ini:%Y%j.%H%M}", ini))
    return out


def _urs(lista):
    return [g["umm"]["GranuleUR"] for g in lista]


def _red_prohibida(*a, **k):
    raise AssertionError("una prueba no puede tocar NASA (A71)")


@pytest.fixture(autouse=True)
def _limpio(monkeypatch):
    monkeypatch.setattr(fetch.earthaccess, "login", _red_prohibida)
    monkeypatch.setattr(fetch.earthaccess, "download", _red_prohibida)
    monkeypatch.setattr(fetch.earthaccess, "search_data", _red_prohibida)
    monkeypatch.setenv("VRP_LANCE_RESPALDO", "0")       # el respaldo LANCE tiene sus propias pruebas (S203)
    monkeypatch.delenv("VRP_BUSQUEDA_VENTANA", raising=False)
    monkeypatch.setattr(fetch, "ENABLE_CMR_SEARCH_BREAKER", True)
    monkeypatch.setattr(fetch, "_VENTANA_ESPERAS_S", [0, 0])
    monkeypatch.setattr(fetch, "_CMR_DIA_ESPERAS_S", [0, 0, 0], raising=False)
    fetch.reiniciar_ventana()
    fetch.limpiar_fallas()
    fetch._CMR_SEARCH_DOWN = False
    yield
    fetch.reiniciar_ventana()
    fetch.limpiar_fallas()
    fetch._CMR_SEARCH_DOWN = False


def _caso_chillan(dia):
    """El 26-nov en la caja de Chillán: Standard sólo con 02:10; NRT con 02:10 y 13:10."""
    return {("MOD021KM", "6.1"): _pasadas("MOD021KM", dia, ["02:10"], ".std"),
            ("MOD021KM", "6.1NRT"): _pasadas("MOD021KM", dia, ["02:10", "13:10"], ".nrt")}


def _buscar(fake, monkeypatch, producto, dia):
    monkeypatch.setattr(fetch.earthaccess, "search_data", fake)
    return _urs(fetch.search_granules(producto, LAT, LON, R, dia))


# ---------------------------------------------------------------- búsqueda por día

def test_dia_reciente_con_standard_parcial_suma_la_pasada_nrt(monkeypatch):
    dia = _hoy() - timedelta(days=3)
    out = _buscar(FakeCMR(_caso_chillan(dia)), monkeypatch, "MODIS_TERRA_L1B", dia)
    assert len(out) == 2, out
    assert out[0].endswith(".std." + f"{dia:%Y%j}.0210"), out      # en el minuto que tiene, manda el Standard
    assert out[1].endswith(".nrt." + f"{dia:%Y%j}.1310"), out      # la pasada que el Standard no tiene, del NRT


def test_dia_viejo_no_cambia(monkeypatch):
    # Reproceso de historia: fuera de los días que LANCE retiene, la búsqueda es la de antes (sólo el Standard).
    dia = _hoy() - timedelta(days=fetch.LANCE_DIAS + 20)
    fake = FakeCMR(_caso_chillan(dia))
    out = _buscar(fake, monkeypatch, "MODIS_TERRA_L1B", dia)
    assert out == [f"MOD021KM.std.{dia:%Y%j}.0210"]
    assert [c[1] for c in fake.llamadas] == ["6.1"]


def test_limite_de_dias_incluye_el_ultimo(monkeypatch):
    dia = _hoy() - timedelta(days=fetch.LANCE_DIAS)
    out = _buscar(FakeCMR(_caso_chillan(dia)), monkeypatch, "MODIS_TERRA_L1B", dia)
    assert len(out) == 2, out


def test_standard_completo_da_la_misma_lista(monkeypatch):
    dia = _hoy() - timedelta(days=3)
    cat = {("MOD021KM", "6.1"): _pasadas("MOD021KM", dia, ["02:10", "13:10"], ".std"),
           ("MOD021KM", "6.1NRT"): _pasadas("MOD021KM", dia, ["02:10", "13:10"], ".nrt")}
    out = _buscar(FakeCMR(cat), monkeypatch, "MODIS_TERRA_L1B", dia)
    assert out == [f"MOD021KM.std.{dia:%Y%j}.0210", f"MOD021KM.std.{dia:%Y%j}.1310"]


def test_sin_standard_da_el_nrt_entero(monkeypatch):
    dia = _hoy() - timedelta(days=1)
    cat = {("MOD021KM", "6.1NRT"): _pasadas("MOD021KM", dia, ["02:10", "13:10"], ".nrt")}
    out = _buscar(FakeCMR(cat), monkeypatch, "MODIS_TERRA_L1B", dia)
    assert out == [f"MOD021KM.nrt.{dia:%Y%j}.0210", f"MOD021KM.nrt.{dia:%Y%j}.1310"]


def test_geolocalizacion_standard_parea_con_l1b_nrt(monkeypatch):
    # El caso real: el L1B de las 13:10 sólo como NRT y su MOD03 sólo como Standard; el pareo es por hora de inicio.
    dia = _hoy() - timedelta(days=3)
    cat = _caso_chillan(dia)
    cat[("MOD03", "6.1")] = _pasadas("MOD03", dia, ["02:10", "13:10"], ".std")
    cat[("MOD03", "6.1NRT")] = _pasadas("MOD03", dia, ["02:10"], ".nrt")
    monkeypatch.setattr(fetch.earthaccess, "search_data", FakeCMR(cat))
    l1b = fetch.search_granules("MODIS_TERRA_L1B", LAT, LON, R, dia)
    geo = fetch.search_granules("MODIS_TERRA_GEO", LAT, LON, R, dia)
    pares = fetch._match_granules(l1b, geo)
    assert [(_urs([a])[0][-4:], _urs([b])[0]) for a, b in pares] == [
        ("0210", f"MOD03.std.{dia:%Y%j}.0210"), ("1310", f"MOD03.std.{dia:%Y%j}.1310")]


def test_versiones_nrt_en_orden(monkeypatch):
    # NOAA-20: el NRT se busca en 2.1 y, si viene vacío, en 2 (como el camino sin Standard).
    dia = _hoy() - timedelta(days=3)
    cat = {("VJ102IMG", "2.1"): _pasadas("VJ102IMG", dia, ["05:00"], ".std"),
           ("VJ102IMG_NRT", "2"): _pasadas("VJ102IMG_NRT", dia, ["05:00", "06:42"], ".v2")}
    fake = FakeCMR(cat)
    out = _buscar(fake, monkeypatch, "VIIRS_NOAA20_L1B", dia)
    assert out == [f"VJ102IMG.std.{dia:%Y%j}.0500", f"VJ102IMG_NRT.v2.{dia:%Y%j}.0642"]
    assert [(c[0], c[1]) for c in fake.llamadas] == [("VJ102IMG", "2.1"), ("VJ102IMG_NRT", "2.1"),
                                                     ("VJ102IMG_NRT", "2")]


def test_falla_de_cmr_en_el_complemento_devuelve_el_standard(monkeypatch):
    dia = _hoy() - timedelta(days=3)

    def falla_nrt(sn, ver, temporal):
        if ver == "6.1NRT":
            raise ReadTimeout("CMR lento")

    out = _buscar(FakeCMR(_caso_chillan(dia), fallar=falla_nrt), monkeypatch, "MODIS_TERRA_L1B", dia)
    assert out == [f"MOD021KM.std.{dia:%Y%j}.0210"]
    fallas = fetch.fallas_de_cobertura()
    assert len(fallas) == 1 and fallas[0]["producto"] == "MODIS_TERRA_L1B", fallas


# ---------------------------------------------------------------- búsqueda por ventana (S157): misma lista que por día

def test_ventana_da_la_misma_lista_que_por_dia(monkeypatch):
    dias = [_hoy() - timedelta(days=k) for k in (6, 5, 4, 3, 2)]
    cat = {("MOD021KM", "6.1"): [], ("MOD021KM", "6.1NRT"): []}
    for k, d in enumerate(dias):
        cat[("MOD021KM", "6.1NRT")] += _pasadas("MOD021KM", d, ["02:10", "13:10"], ".nrt")
        if k < 4:   # los 4 primeros con Standard; el tercero y el cuarto, a medias
            cat[("MOD021KM", "6.1")] += _pasadas("MOD021KM", d, ["02:10"] if k >= 2 else ["02:10", "13:10"], ".std")
    por_dia = {}
    for d in dias:
        fetch.reiniciar_ventana()
        por_dia[d.strftime("%Y-%m-%d")] = _buscar(FakeCMR(cat), monkeypatch, "MODIS_TERRA_L1B", d)
    fetch.reiniciar_ventana()
    fake = FakeCMR(cat)
    monkeypatch.setattr(fetch.earthaccess, "search_data", fake)
    assert fetch.configurar_ventana(dias, ahora=_hoy() + timedelta(hours=6))
    ventana = {d.strftime("%Y-%m-%d"): _urs(fetch.search_granules("MODIS_TERRA_L1B", LAT, LON, R, d)) for d in dias}
    assert ventana == por_dia
    d3 = dias[2]
    assert ventana[d3.strftime("%Y-%m-%d")] == [f"MOD021KM.std.{d3:%Y%j}.0210", f"MOD021KM.nrt.{d3:%Y%j}.1310"]
    assert all(t[0] != t[1] for _, _, t in fake.llamadas), fake.llamadas   # todo por ventana, nada por día


def test_error_503_en_el_complemento_devuelve_el_standard(monkeypatch):
    # Un 503 de CMR sale de earthaccess como RuntimeError, no como error de red (verificador S203, R-4).
    dia = _hoy() - timedelta(days=3)

    def falla_nrt(sn, ver, temporal):
        if ver == "6.1NRT":
            raise RuntimeError("503 Service Unavailable")

    out = _buscar(FakeCMR(_caso_chillan(dia), fallar=falla_nrt), monkeypatch, "MODIS_TERRA_L1B", dia)
    assert out == [f"MOD021KM.std.{dia:%Y%j}.0210"]
    fallas = fetch.fallas_de_cobertura()
    assert len(fallas) == 1 and "complemento NRT" in fallas[0]["motivo"], fallas


def test_ventana_con_dos_versiones_standard_llega_al_complemento(monkeypatch):
    # NOAA-20: si la primera versión Standard resuelve todos los días, la etapa NRT igual corre en los recientes.
    dias = [_hoy() - timedelta(days=k) for k in (4, 3, 2)]
    cat = {("VJ102IMG", "2.1"): [], ("VJ102IMG_NRT", "2.1"): []}
    for d in dias:
        cat[("VJ102IMG", "2.1")] += _pasadas("VJ102IMG", d, ["05:00"], ".std")
        cat[("VJ102IMG_NRT", "2.1")] += _pasadas("VJ102IMG_NRT", d, ["05:00", "06:42"], ".nrt")
    por_dia = {}
    for d in dias:
        fetch.reiniciar_ventana()
        por_dia[d.strftime("%Y-%m-%d")] = _buscar(FakeCMR(cat), monkeypatch, "VIIRS_NOAA20_L1B", d)
    fetch.reiniciar_ventana()
    monkeypatch.setattr(fetch.earthaccess, "search_data", FakeCMR(cat))
    assert fetch.configurar_ventana(dias, ahora=_hoy() + timedelta(hours=6))
    ventana = {d.strftime("%Y-%m-%d"): _urs(fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, d)) for d in dias}
    assert ventana == por_dia
    assert all(len(v) == 2 for v in ventana.values()), ventana


def test_ventana_de_historia_no_consulta_el_nrt(monkeypatch):
    # Reproceso de un mes viejo con Standard completo: una sola consulta, como antes de S205.
    dias = [_hoy() - timedelta(days=k) for k in range(60, 50, -1)]
    cat = {("MOD021KM", "6.1"): [g for d in dias for g in _pasadas("MOD021KM", d, ["02:10"], ".std")],
           ("MOD021KM", "6.1NRT"): [g for d in dias for g in _pasadas("MOD021KM", d, ["02:10", "13:10"], ".nrt")]}
    fake = FakeCMR(cat)
    monkeypatch.setattr(fetch.earthaccess, "search_data", fake)
    assert fetch.configurar_ventana(dias, ahora=_hoy())
    for d in dias:
        assert len(fetch.search_granules("MODIS_TERRA_L1B", LAT, LON, R, d)) == 1
    assert [(c[0], c[1]) for c in fake.llamadas] == [("MOD021KM", "6.1")]


# ---------------------------------------------------------------- hallazgos del verificador limpio S205 (H1, H4, H5)

def test_timeout_del_complemento_no_enciende_el_cortacircuito(monkeypatch):
    # H1: el complemento es opcional; si encendiera el cortacircuito, la búsqueda siguiente (hoy, otro sensor) daría [].
    dia = _hoy() - timedelta(days=3)

    def falla_nrt(sn, ver, temporal):
        if (sn, ver) == ("MOD021KM", "6.1NRT"):
            raise ReadTimeout("CMR lento")

    cat = _caso_chillan(dia)
    cat[("MYD021KM", "6.1NRT")] = _pasadas("MYD021KM", _hoy(), ["07:20"], ".nrt")
    monkeypatch.setattr(fetch.earthaccess, "search_data", FakeCMR(cat, fallar=falla_nrt))
    assert _urs(fetch.search_granules("MODIS_TERRA_L1B", LAT, LON, R, dia)) == [f"MOD021KM.std.{dia:%Y%j}.0210"]
    assert fetch._CMR_SEARCH_DOWN is False
    assert _urs(fetch.search_granules("MODIS_AQUA_L1B", LAT, LON, R, _hoy())) == [f"MYD021KM.nrt.{_hoy():%Y%j}.0720"]


@pytest.mark.parametrize("ventana", [False, True])
def test_credencial_muerta_en_el_complemento_aborta(monkeypatch, ventana):
    # H4 (a): un 401 en la consulta NRT, con el Standard ya en mano, aborta la corrida (no se esconde como falla).
    dias = [_hoy() - timedelta(days=k) for k in (4, 3, 2)]
    cat = {("MOD021KM", "6.1"): [g for d in dias for g in _pasadas("MOD021KM", d, ["02:10"], ".std")],
           ("MOD021KM", "6.1NRT"): [g for d in dias for g in _pasadas("MOD021KM", d, ["02:10", "13:10"], ".nrt")]}

    def rechazo(sn, ver, temporal):
        if ver == "6.1NRT":
            raise RuntimeError("401 Client Error: Unauthorized for url: https://cmr.earthdata.nasa.gov/search")

    monkeypatch.setattr(fetch.earthaccess, "search_data", FakeCMR(cat, fallar=rechazo))
    if ventana:
        assert fetch.configurar_ventana(dias, ahora=_hoy() + timedelta(hours=6))
    estado = "ok"
    try:
        fetch.search_granules("MODIS_TERRA_L1B", LAT, LON, R, dias[1])
    except fetch.EarthdataCredentialError:
        estado = "aborta"
    except Exception as e:   # noqa: BLE001
        estado = "otro: " + type(e).__name__
    assert estado == "aborta"


def _ventana_igual_a_por_dia(monkeypatch, cat, producto, dias):
    por_dia = {}
    for d in dias:
        fetch.reiniciar_ventana()
        por_dia[d.strftime("%Y-%m-%d")] = _buscar(FakeCMR(cat), monkeypatch, producto, d)
    fetch.reiniciar_ventana()
    monkeypatch.setattr(fetch.earthaccess, "search_data", FakeCMR(cat))
    assert fetch.configurar_ventana(dias, ahora=_hoy() + timedelta(hours=6))
    ventana = {d.strftime("%Y-%m-%d"): _urs(fetch.search_granules(producto, LAT, LON, R, d)) for d in dias}
    assert ventana == por_dia
    return ventana


def test_ventana_dia_con_standard_y_nrt_vacio_conserva_el_standard(monkeypatch):
    # H4 (b): un día reciente con Standard y sin nada en el NRT queda con su Standard (no vacío).
    dias = [_hoy() - timedelta(days=k) for k in (4, 3, 2)]
    cat = {("MOD021KM", "6.1"): [g for d in dias for g in _pasadas("MOD021KM", d, ["02:10"], ".std")],
           ("MOD021KM", "6.1NRT"): _pasadas("MOD021KM", dias[0], ["02:10", "13:10"], ".nrt")}
    v = _ventana_igual_a_por_dia(monkeypatch, cat, "MODIS_TERRA_L1B", dias)
    assert v[dias[1].strftime("%Y-%m-%d")] == [f"MOD021KM.std.{dias[1]:%Y%j}.0210"]
    assert len(v[dias[0].strftime("%Y-%m-%d")]) == 2


def test_ventana_pasada_nrt_a_medianoche_en_dia_con_standard(monkeypatch):
    # H4 (c): un gránulo NRT que termina a las 00:00 no se puede repartir: ese día va por día y da lo mismo.
    dias = [_hoy() - timedelta(days=k) for k in (4, 3, 2)]
    cat = {("MOD021KM", "6.1"): [g for d in dias for g in _pasadas("MOD021KM", d, ["02:10"], ".std")],
           ("MOD021KM", "6.1NRT"): [g for d in dias for g in _pasadas("MOD021KM", d, ["02:10", "23:55"], ".nrt")]}
    v = _ventana_igual_a_por_dia(monkeypatch, cat, "MODIS_TERRA_L1B", dias)
    assert any(u.endswith(".2355") for u in v[dias[1].strftime("%Y-%m-%d")]), v


def test_nrt_con_minuto_repetido_no_duplica(monkeypatch):
    # H5: dos gránulos NRT del mismo minuto (reprocesado de LANCE) entran una vez.
    dia = _hoy() - timedelta(days=3)
    cat = _caso_chillan(dia)
    cat[("MOD021KM", "6.1NRT")] += _pasadas("MOD021KM", dia, ["13:10"], ".nrt2")
    out = _buscar(FakeCMR(cat), monkeypatch, "MODIS_TERRA_L1B", dia)
    assert len(out) == 2, out
