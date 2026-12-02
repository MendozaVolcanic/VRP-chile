# -*- coding: utf-8 -*-
"""S208 (auditoría de Codex, ronda 7, cierre, R7C-101; CONFIRMADO por el verificador Claude limpio en gravedad 2,
D:\\codex-vrp\\_salida\\ronda7\\cierre_verificacion\\VEREDICTO.md; regresión del PR #1161).

EL FENÓMENO. NASA publica primero la versión rápida de cada pasada (NRT) y días después la definitiva (Standard), que
llega por partes. Un día de 2 a 7 días de edad puede tener en CMR el Standard de sólo algunas pasadas; las demás están
sólo como NRT. La búsqueda por ventana pide primero el Standard y después el NRT que lo completa. Si esa segunda consulta
falla (plazo de red agotado, 503 o ReadTimeout persistentes), el PR #1161 conserva el Standard ya recibido y pide el
complemento día por día; si ese también falla, `_completar_con_lance` ve Standard en la lista y no consultaba LANCE. Antes
de #1161 el día se buscaba desde cero, CMR daba [] y LANCE traía todas las pasadas. Resultado: las pasadas que sólo
estaban en NRT se perdían en esa corrida (quedaba falla de cobertura y la siguiente corrida las recuperaba, así que el
daño era un atraso, no una pérdida definitiva). Medido por el verificador: 0 ocurrencias en 176 procesos de producción
del 26 al 30-nov.

EL ARREGLO. Con Standard en la lista y una falla de CMR anotada en esta búsqueda (`fallo`), LANCE se consulta y completa
los minutos que el Standard no tiene; nada de lo que trajo CMR se quita. Con CMR sano (sin falla) no cambia nada: la
decisión sellada de S203 (test_estandar_de_cmr_no_consulta_lance) y el límite H2 aceptado por Nicolás el 2026-11-30
(Standard a medias y NRT de CMR sin la pasada, sin falla: LANCE no se consulta) siguen igual.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? La primera prueba cae con main 1d4cb57a4 (LANCE no
se consulta y falta la 06:50). (2) ¿Y si no hubiera nada que encontrar? El control con CMR sano exige 0 consultas a LANCE
y ninguna falla de cobertura. Base: la prueba del verificador, parches\\test_r7c101_lance_tras_complemento_fallido.py.
"""
from datetime import datetime, timedelta

import pytest

import pipeline.fetch as fetch
from pipeline import lance_respaldo as L

HOY = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
FECHAS = [HOY - timedelta(days=k) for k in range(7, -1, -1)]
D = HOY - timedelta(days=3)
LAT, LON, R = -36.86, -71.38, 25.0


def _g(short, ver, dia, hhmm):
    t = datetime.strptime(dia + " " + hhmm, "%Y-%m-%d %H:%M")
    return {"meta": {}, "umm": {
        "GranuleUR": f"{short}.A{t:%Y%j}.{t:%H%M}.{ver}.x.hdf",
        "CollectionReference": {"ShortName": short, "Version": ver},
        "TemporalExtent": {"RangeDateTime": {"BeginningDateTime": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                                             "EndingDateTime": (t + timedelta(minutes=5)).strftime(
                                                 "%Y-%m-%dT%H:%M:%S.000Z")}}}}


def _red(*a, **k):
    raise AssertionError("red real prohibida")


@pytest.fixture
def entorno(monkeypatch):
    cat = {("MYD021KM", "6.1"): [], ("MYD021KM", "6.1NRT"): []}
    for f in FECHAS:
        dia = f.strftime("%Y-%m-%d")
        cat[("MYD021KM", "6.1NRT")] += [_g("MYD021KM", "6.1NRT", dia, m) for m in ("05:10", "06:50")]
        if f <= HOY - timedelta(days=2):
            ms = ["05:10"] if f == D else ["05:10", "06:50"]   # Standard a medias en D
            cat[("MYD021KM", "6.1")] += [_g("MYD021KM", "6.1", dia, m) for m in ms]
    estado = {"reloj": 1000.0, "costo_std_ventana": 0.5, "lance": 0}

    def search_data(short_name, version, bounding_box, temporal, count):
        if (short_name, version, count >= 2000) == ("MYD021KM", "6.1", True):
            estado["reloj"] += estado["costo_std_ventana"]
        lo, hi = temporal
        return [g for g in cat[(short_name, version)]
                if lo <= g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"][:10] <= hi]

    def consultar(short_name, bbox, fecha):
        estado["lance"] += 1
        return [{"start": f"{fecha} {m}:00", "fileId": f"{short_name}{fecha}{m}", "resourceType": "File",
                 "products": short_name,
                 "downloadsLink": f"https://nrt3.modaps.eosdis.nasa.gov/x/{short_name}.{fecha}.{m}.NRT.hdf"}
                for m in ("05:10", "06:50")]

    monkeypatch.setattr(fetch.earthaccess, "search_data", search_data)
    monkeypatch.setattr(fetch.earthaccess, "login", _red)
    monkeypatch.setattr(fetch.earthaccess, "download", _red)
    monkeypatch.setattr(fetch, "_reloj_cmr", lambda: estado["reloj"])
    monkeypatch.setattr(fetch, "_VENTANA_ESPERAS_S", [0, 0])
    monkeypatch.setattr(fetch, "_CMR_DIA_ESPERAS_S", [0, 0])
    monkeypatch.setattr(fetch, "ENABLE_CMR_SEARCH_BREAKER", True)
    monkeypatch.setattr(L, "_abrir", _red)
    monkeypatch.setattr(L, "consultar", consultar)
    monkeypatch.setattr(L, "catalogo_congelado", lambda: False)
    monkeypatch.setattr(L, "catalogo_incompleto", lambda s, v, f: False)
    monkeypatch.setenv("VRP_LANCE_RESPALDO", "1")
    L.reiniciar()
    fetch.limpiar_fallas()
    fetch.reiniciar_ventana()
    fetch.reiniciar_plazo_cmr()
    fetch.reset_transient_breakers()
    assert fetch.configurar_ventana(FECHAS, ahora=HOY + timedelta(hours=6))
    yield estado
    fetch.reiniciar_ventana()
    fetch.reiniciar_plazo_cmr()
    fetch.limpiar_fallas()
    L.reiniciar()


def _minutos(gs):
    return sorted(fetch._minuto_granulo(g)[11:] for g in gs)


def test_plazo_agotado_tras_el_standard_lance_completa_el_dia(entorno):
    entorno["costo_std_ventana"] = 600.0   # la consulta Standard de la ventana gasta la bolsa antigua entera
    res = fetch.search_granules("MODIS_AQUA_L1B", LAT, LON, R, D)
    assert _minutos(res) == ["05:10", "06:50"], "la pasada 06:50 (sólo NRT) se pierde: LANCE no se consultó"
    assert entorno["lance"] == 1
    # el Standard ya recibido se conserva (R7FS-101) y LANCE agrega sólo el minuto que falta
    std = [g for g in res if (g["umm"].get("CollectionReference") or {}).get("Version") == "6.1"]
    assert _minutos(std) == ["05:10"]


def test_control_cmr_sano_con_standard_no_consulta_lance(entorno):
    res = fetch.search_granules("MODIS_AQUA_L1B", LAT, LON, R, D)
    assert _minutos(res) == ["05:10", "06:50"]   # Standard 05:10 más complemento NRT 06:50 por la ventana
    assert entorno["lance"] == 0
    assert not [f for f in fetch.fallas_de_cobertura() if f["fecha"] == D.strftime("%Y-%m-%d")]
