# -*- coding: utf-8 -*-
"""S206 (R6C-105, ronda 6 de Codex; opción (a) aprobada por Nicolás el 2026-11-30): plazo de red para CMR.

POR QUÉ. El cortacircuito de CMR (S116) salta con un tiempo de espera o un error de conexión, pero un 503 llega desde
earthaccess como RuntimeError y no lo enciende: cada búsqueda paga la respuesta lenta completa. La ronda 6 lo simuló
con 503 a los 60 s: 66 búsquedas, 81,6 min para un volcán, más que el paso de 50 min del NRT y que el job de 80. El paso
se corta, el volcán pierde la corrida entera y lo ya buscado o bajado no se guarda. El arreglo: un plazo total por
volcán y proceso para las búsquedas en CMR, en dos bolsas como el respaldo LANCE (#1147): hoy y ayer por un lado, los
días anteriores (hasta LANCE_DIAS) por otro. Al agotarse una bolsa, las búsquedas de esos días no salen a la red: se
anotan como falla de cobertura y, en los productos NRT, el respaldo LANCE puede completarlas con su propio plazo. Los
reprocesos de historia (días más viejos que LANCE_DIAS) no tienen plazo, como antes.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cada prueba de corte tiene su control (otra bolsa,
día viejo, plazo reiniciado) que exige que CMR sí se consulte. (2) ¿Y si la búsqueda muriera? El CMR simulado cuenta
sus llamadas y las pruebas exigen el número; la red real está prohibida.
"""
from datetime import datetime, timedelta

import pytest
from requests.exceptions import ReadTimeout

import pipeline.fetch as fetch

LAT, LON, R = -36.86, -71.38, 25.0


def _hoy():
    return datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)


class _Reloj:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class CMRLento:
    """earthaccess.search_data simulado: cada llamada avanza el reloj `paso` s y responde 503 (RuntimeError, como
    earthaccess) o una lista vacía."""

    def __init__(self, reloj, paso, error=True):
        self.reloj, self.paso, self.error = reloj, paso, error
        self.llamadas = []

    def __call__(self, short_name, version, bounding_box, temporal, count):
        self.llamadas.append((short_name, version, temporal))
        self.reloj.t += self.paso
        if self.error is True:
            raise RuntimeError("HTTP 503 Service Unavailable (CMR simulado)")
        if self.error:
            raise self.error
        return []


def _red_prohibida(*a, **k):
    raise AssertionError("una prueba no puede tocar NASA (A71)")


@pytest.fixture(autouse=True)
def _limpio(monkeypatch):
    monkeypatch.setattr(fetch.earthaccess, "login", _red_prohibida)
    monkeypatch.setattr(fetch.earthaccess, "download", _red_prohibida)
    monkeypatch.setattr(fetch.earthaccess, "search_data", _red_prohibida)
    monkeypatch.setenv("VRP_LANCE_RESPALDO", "0")
    monkeypatch.delenv("VRP_BUSQUEDA_VENTANA", raising=False)
    monkeypatch.setattr(fetch, "ENABLE_CMR_SEARCH_BREAKER", True)
    monkeypatch.setattr(fetch, "_VENTANA_ESPERAS_S", [0, 0])
    monkeypatch.setattr(fetch, "_CMR_DIA_ESPERAS_S", [0, 0])
    fetch.reiniciar_ventana()
    fetch.limpiar_fallas()
    fetch.reiniciar_plazo_cmr()
    fetch._CMR_SEARCH_DOWN = False
    yield
    fetch.reiniciar_ventana()
    fetch.limpiar_fallas()
    fetch.reiniciar_plazo_cmr()
    fetch._CMR_SEARCH_DOWN = False


def _buscar(producto, dia):
    """search_granules como lo llama fetch_for_volcano; un 503 que se propaga cuenta como «error»."""
    try:
        return "ok", fetch.search_granules(producto, LAT, LON, R, dia)
    except fetch.EarthdataCredentialError:
        raise
    except Exception as e:   # noqa: BLE001
        return "error", e


PRODUCTOS = ["MODIS_TERRA_L1B", "MODIS_AQUA_L1B", "VIIRS_NOAA20_L1B", "VIIRS_NOAA21_L1B",
             "VIIRS_NOAA20_MOD_L1B", "VIIRS_NOAA21_MOD_L1B"]


def _reloj_y_cmr(monkeypatch, paso, error=True):
    reloj = _Reloj()
    monkeypatch.setattr(fetch, "_reloj_cmr", reloj)
    cmr = CMRLento(reloj, paso, error)
    monkeypatch.setattr(fetch.earthaccess, "search_data", cmr)
    return reloj, cmr


# ---------------------------------------------------------------- el corte

def test_503_lentos_agotan_la_bolsa_antigua_y_cortan(monkeypatch):
    """El escenario de R6C-105: 503 a los 60 s en los días anteriores a ayer. Sin plazo serían 2 o más llamadas por
    producto y día; con plazo, el tiempo gastado no pasa del plazo más una llamada y las búsquedas siguientes no
    salen a la red."""
    reloj, cmr = _reloj_y_cmr(monkeypatch, 60.0)
    dias = [_hoy() - timedelta(days=k) for k in range(8, 1, -1)]
    for d in dias:
        fetch.reset_transient_breakers()   # run_pipeline lo hace por fecha: el plazo NO se reinicia con él
        for p in PRODUCTOS:
            _buscar(p, d)
    gastado = reloj.t - 1000.0
    assert gastado <= fetch.CMR_PLAZO_S["antiguo"] + 60.0, gastado
    n = len(cmr.llamadas)
    assert n == int(fetch.CMR_PLAZO_S["antiguo"] // 60.0) + (1 if fetch.CMR_PLAZO_S["antiguo"] % 60.0 else 0), n
    # Sin el plazo serían todas: control de que la prueba puede fallar.
    assert n < len(dias) * len(PRODUCTOS)


def test_sin_plazo_queda_como_falla_de_cobertura_y_no_enciende_el_cortacircuito(monkeypatch):
    _reloj_y_cmr(monkeypatch, 60.0)
    fetch._CMR_GASTADO["antiguo"] = fetch.CMR_PLAZO_S["antiguo"]
    dia = _hoy() - timedelta(days=3)
    estado, res = _buscar("MODIS_TERRA_L1B", dia)
    assert (estado, res) == ("ok", [])
    fallas = fetch.fallas_de_cobertura()
    assert len(fallas) == 1 and "SEARCH_SIN_PLAZO" in fallas[0]["motivo"], fallas
    assert fetch._CMR_SEARCH_DOWN is False


def test_dias_viejos_no_dejan_a_hoy_sin_plazo(monkeypatch):
    """Como el respaldo LANCE (I-1 del verificador del PR 1147): el NRT busca de lo más viejo a hoy."""
    _reloj, cmr = _reloj_y_cmr(monkeypatch, 60.0)
    fetch._CMR_GASTADO["antiguo"] = fetch.CMR_PLAZO_S["antiguo"]
    for k in (1, 0):
        _buscar("MODIS_TERRA_L1B", _hoy() - timedelta(days=k))
    assert {c[2][0] for c in cmr.llamadas} == {(_hoy() - timedelta(days=k)).strftime("%Y-%m-%d") for k in (1, 0)}


def test_hoy_y_ayer_tienen_su_propio_corte(monkeypatch):
    _reloj, cmr = _reloj_y_cmr(monkeypatch, 60.0)
    fetch._CMR_GASTADO["reciente"] = fetch.CMR_PLAZO_S["reciente"]
    assert _buscar("MODIS_TERRA_L1B", _hoy()) == ("ok", [])
    assert cmr.llamadas == []
    # control: un día anterior a ayer sí sale a la red (su bolsa está entera)
    _buscar("MODIS_TERRA_L1B", _hoy() - timedelta(days=2))
    assert len(cmr.llamadas) >= 1


def test_reproceso_de_historia_no_tiene_plazo(monkeypatch):
    """Días más viejos que LANCE_DIAS: la búsqueda es la de antes aunque las dos bolsas estén agotadas."""
    _reloj, cmr = _reloj_y_cmr(monkeypatch, 60.0)
    fetch._CMR_GASTADO.update({b: fetch.CMR_PLAZO_S[b] for b in fetch.CMR_PLAZO_S})
    estado, _ = _buscar("MODIS_TERRA_L1B", _hoy() - timedelta(days=fetch.LANCE_DIAS + 1))
    assert estado == "error" and len(cmr.llamadas) >= 1   # el 503 se propaga, como antes de S206
    assert fetch.fallas_de_cobertura() == []


def test_el_ultimo_dia_con_plazo_es_lance_dias(monkeypatch):
    _reloj, cmr = _reloj_y_cmr(monkeypatch, 60.0)
    fetch._CMR_GASTADO["antiguo"] = fetch.CMR_PLAZO_S["antiguo"]
    assert _buscar("MODIS_TERRA_L1B", _hoy() - timedelta(days=fetch.LANCE_DIAS)) == ("ok", [])
    assert cmr.llamadas == []


def test_respuestas_lentas_sin_error_tambien_gastan(monkeypatch):
    """Es un plazo de red, no un contador de errores: una respuesta lenta y vacía también usa el tiempo del paso."""
    reloj, cmr = _reloj_y_cmr(monkeypatch, 60.0, error=False)
    for _ in range(200):
        _buscar("MODIS_TERRA_L1B", _hoy() - timedelta(days=3))
    assert reloj.t - 1000.0 <= fetch.CMR_PLAZO_S["antiguo"] + 60.0
    assert len(cmr.llamadas) < 200


def test_la_espera_del_reintento_tambien_gasta(monkeypatch):
    """El reintento de un ReadTimeout espera antes de volver a preguntar (S190): esa espera es tiempo del paso."""
    reloj = _Reloj()
    monkeypatch.setattr(fetch, "_reloj_cmr", reloj)
    monkeypatch.setattr(fetch, "_CMR_DIA_ESPERAS_S", [0, 20])
    monkeypatch.setattr("time.sleep", lambda s: setattr(reloj, "t", reloj.t + s))
    cmr = CMRLento(reloj, 1.0, error=ReadTimeout("CMR lento"))
    monkeypatch.setattr(fetch.earthaccess, "search_data", cmr)
    _buscar("MODIS_TERRA_L1B", _hoy() - timedelta(days=3))
    assert len(cmr.llamadas) == 2
    assert fetch._CMR_GASTADO["antiguo"] == pytest.approx(22.0)


def test_reiniciar_devuelve_el_plazo(monkeypatch):
    _reloj, cmr = _reloj_y_cmr(monkeypatch, 60.0)
    fetch._CMR_GASTADO.update({b: fetch.CMR_PLAZO_S[b] for b in fetch.CMR_PLAZO_S})
    fetch.reiniciar_plazo_cmr()
    _buscar("MODIS_TERRA_L1B", _hoy() - timedelta(days=3))
    assert len(cmr.llamadas) >= 1


# ---------------------------------------------------------------- los otros caminos de búsqueda

def test_ventana_gasta_de_la_bolsa_antigua_y_al_agotarse_no_sale_a_la_red(monkeypatch):
    reloj, cmr = _reloj_y_cmr(monkeypatch, 60.0)
    fechas = [_hoy() - timedelta(days=k) for k in range(8, -1, -1)]
    assert fetch.configurar_ventana(fechas)
    for d in fechas[:-2]:
        fetch.reset_transient_breakers()
        for p in PRODUCTOS:
            _buscar(p, d)
    assert reloj.t - 1000.0 <= fetch.CMR_PLAZO_S["antiguo"] + 60.0
    n = len(cmr.llamadas)
    assert n < len(fechas[:-2]) * len(PRODUCTOS)


def test_ventana_que_cruza_lance_dias_gasta_de_su_dia_mas_reciente(monkeypatch):
    """Un reproceso cuya ventana empieza antes de LANCE_DIAS y termina en los días recientes: la consulta de la ventana
    (una sola, de lo a hi) gasta de la bolsa de su día más reciente; con esa bolsa agotada esa consulta no sale a la red.
    S207 (R7VS-101): los días sin plazo (más viejos que LANCE_DIAS) siguen por ventana, en una consulta que termina en
    el más reciente de ellos; antes la ventana se apagaba y se buscaban uno por uno."""
    _reloj, cmr = _reloj_y_cmr(monkeypatch, 60.0)
    fetch._CMR_GASTADO["antiguo"] = fetch.CMR_PLAZO_S["antiguo"]
    fechas = [_hoy() - timedelta(days=k) for k in range(fetch.LANCE_DIAS + 5, 1, -1)]
    assert fetch.configurar_ventana(fechas)
    _buscar("MODIS_TERRA_L1B", fechas[0])
    ultimo_viejo = (_hoy() - timedelta(days=fetch.LANCE_DIAS + 1)).strftime("%Y-%m-%d")
    # ninguna consulta que incluya un día con plazo salió a la red
    assert all(c[2][1] <= ultimo_viejo for c in cmr.llamadas), cmr.llamadas
    assert len(cmr.llamadas) >= 1   # control: el día viejo sí se buscó, sin plazo


def test_complemento_nrt_sin_plazo_devuelve_el_standard(monkeypatch):
    """El Standard llegó y la bolsa se agotó con esa misma respuesta: el complemento NRT (#1154) no sale a la red y lo
    del Standard se conserva."""
    from test_standard_parcial_nrt_s205 import FakeCMR, _caso_chillan, _urs
    reloj = _Reloj()
    monkeypatch.setattr(fetch, "_reloj_cmr", reloj)
    dia = _hoy() - timedelta(days=3)
    fake = FakeCMR(_caso_chillan(dia),
                   fallar=lambda sn, ver, t: setattr(reloj, "t", reloj.t + fetch.CMR_PLAZO_S["antiguo"]))
    monkeypatch.setattr(fetch.earthaccess, "search_data", fake)
    out = _urs(fetch.search_granules("MODIS_TERRA_L1B", LAT, LON, R, dia))
    assert out == [f"MOD021KM.std.{dia:%Y%j}.0210"]
    assert [c[1] for c in fake.llamadas] == ["6.1"]
    fallas = fetch.fallas_de_cobertura()
    assert len(fallas) == 1 and "SIN_PLAZO" in fallas[0]["motivo"], fallas


def test_sin_plazo_el_respaldo_lance_se_intenta(monkeypatch):
    """Con la bolsa de hoy agotada la búsqueda en CMR cuenta como falla, así que el respaldo LANCE (con su propio plazo,
    #1147) puede completar las pasadas NRT."""
    monkeypatch.setenv("VRP_LANCE_RESPALDO", "1")
    _reloj, cmr = _reloj_y_cmr(monkeypatch, 60.0)
    fetch._CMR_GASTADO["reciente"] = fetch.CMR_PLAZO_S["reciente"]
    vistos = []

    def completar(product_key, lat, lon, radius_km, date, nrt, res, fallo):
        vistos.append(fallo)
        return [], None

    monkeypatch.setattr(fetch, "_completar_con_lance", completar)
    assert _buscar("VIIRS_NOAA20_L1B", _hoy()) == ("ok", [])
    assert vistos == [True] and cmr.llamadas == []


# ---------------------------------------------------------------- dónde se reinicia

def test_run_pipeline_reinicia_el_plazo_por_volcan():
    """Un plazo por volcán: run_pipeline lo reinicia al empezar cada volcán, no por fecha."""
    import re
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "scripts" / "run_pipeline.py").read_text(encoding="utf-8")
    bloque = src[src.index("for volcano in volcanoes:"):src.index("for date in (sorted(dates")]
    # Sin comentarios: una llamada comentada no reinicia nada (verificador limpio S206, gravedad 1).
    codigo = "\n".join(linea.split("#", 1)[0] for linea in bloque.splitlines())
    assert re.search(r"^\s*fetch\.reiniciar_plazo_cmr\(\)\s*$", codigo, re.M), \
        "falta reiniciar el plazo al empezar cada volcán"
