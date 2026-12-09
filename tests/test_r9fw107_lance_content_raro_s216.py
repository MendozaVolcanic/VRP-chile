# -*- coding: utf-8 -*-
"""S216 (seguimiento de R9FW-107, verificador limpio de #1241): una respuesta de LANCE con forma rara deja falla.

POR QUÉ. Con el catálogo de CMR congelado, las pasadas nuevas sólo están en LANCE. #1241 dejó como falla de cobertura
una respuesta cuyos ítems no se reconocen, pero quedaban tres caminos por los que un cambio de formato de LANCE volvía a
leerse como «no había nada» y cerraba el día como medido, sin falla y con una pasada perdida invisible:
1. `content` null, un objeto, un texto o una lista de textos: `consultar` reventaba con TypeError o AttributeError y el
   `except Exception` de search_granules (R-5) lo tragaba sin anotar falla (verificador de #1241: res=[] fallas=[]).
2. Una respuesta sin la clave `content`: se leía como vacía. Muestras reales del 2026-12-09 (nrt3 y nrt4, días 341, 343
   y 365, D:/vrp-trabajo/temporales/s216/lance2/muestras_lance_vacias.txt) traen siempre `content` como lista, también
   vacía; su ausencia es un formato nuevo, no un vacío.
3. Un ítem con `downloadsLink` que no es texto (por ejemplo un objeto): a_granulo levanta AttributeError, que el
   `except` por ítem no atrapaba, y se perdía todo el respaldo de esa búsqueda, también los ítems buenos.
Controles: `content: []` (con las otras claves que trae la respuesta real) sigue siendo vacío legítimo, sin falla.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Las pruebas de forma rara caen sobre origin/main
(D:/vrp-trabajo/temporales/s216/lance2/rojo_antes.txt) y las mutaciones del INFORME de esa carpeta mueren. (2) ¿Y si la
búsqueda muriera? Cada prueba exige que LANCE se haya consultado y la red real está prohibida.
"""
import contextlib
import io
import json

import pytest

import pipeline.fetch as fetch
from pipeline import lance_respaldo as L
from test_fetch_respaldo_lance_s203 import gran_cmr, item  # noqa: E402
from test_standard_parcial_nrt_s205 import LAT, LON, R, _hoy, _red_prohibida  # noqa: E402

# Las claves de la respuesta real vacía (nrt3 y nrt4, 2026-12-09), salvo `content`.
CABECERA_REAL = {"downloadsLink": "", "mtime": 0, "n_pages": 1, "name": "", "page": 1, "resourceType": "Directory",
                 "self": "", "size": 0, "status": "Online"}


def _ok():
    return item("VJ102IMG_NRT", "05:06", 3, dia=_hoy().strftime("%Y-%m-%d"))


@pytest.fixture
def lance_raw(monkeypatch):
    """LANCE de verdad (lance_respaldo.consultar) con el cuerpo HTTP entero simulado: estado["cuerpo"] (o
    estado[<host>]) es el JSON que devuelve el espejo, raíz incluida."""
    estado = {"cuerpo": {"content": []}, "pedidos": 0}

    @contextlib.contextmanager
    def respuesta(url, timeout, bolsa="reciente"):
        estado["pedidos"] += 1
        host = url.split("/")[2]
        yield io.BytesIO(json.dumps(estado.get(host, estado["cuerpo"])).encode("utf-8"))

    monkeypatch.setattr(fetch.earthaccess, "login", _red_prohibida)
    monkeypatch.setattr(fetch.earthaccess, "download", _red_prohibida)
    monkeypatch.setattr(fetch.earthaccess, "search_data", _red_prohibida)
    monkeypatch.setattr(fetch, "_buscar_en_cmr", lambda *a, **k: [])
    monkeypatch.setattr(L, "_con_presupuesto", respuesta)
    monkeypatch.setattr(L, "_CAIDO", False)
    monkeypatch.setattr(L, "_ORDEN", list(L.HOSTS))
    monkeypatch.setattr(L, "catalogo_congelado", lambda: True)
    monkeypatch.setattr(L, "catalogo_incompleto", lambda s, v, f: False)
    monkeypatch.delenv("VRP_LANCE_RESPALDO", raising=False)
    fetch.limpiar_fallas()
    fetch.reiniciar_respaldos_lance()
    yield estado
    fetch.limpiar_fallas()
    fetch.reiniciar_respaldos_lance()


RAROS = {
    "content_null": dict(CABECERA_REAL, content=None),
    "content_objeto": dict(CABECERA_REAL, content={"a": 1}),
    "content_texto": dict(CABECERA_REAL, content="texto"),
    "content_lista_de_textos": dict(CABECERA_REAL, content=["texto", "otro"]),
    "sin_clave_content": dict(CABECERA_REAL),
    "raiz_lista": [{"resourceType": "File"}],
}


@pytest.mark.parametrize("nombre", sorted(RAROS))
def test_content_con_forma_rara_deja_falla_de_formato(lance_raw, nombre):
    lance_raw["cuerpo"] = RAROS[nombre]
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    assert lance_raw["pedidos"] == 2, "se pregunta a los dos espejos antes de concluir"
    fallas = fetch.fallas_de_cobertura()
    assert len(fallas) == 1, (nombre, fallas)
    motivo = fallas[0]["motivo"]
    assert fallas[0]["etapa"] == "busqueda" and fallas[0]["producto"] == "VIIRS_NOAA20_L1B"
    assert "formato desconocido" in motivo and "congelado" in motivo, motivo
    assert "sin respuesta" not in motivo, "LANCE respondió: no es «sin respuesta» (M11)"
    assert L._CAIDO is False, "una forma rara no es LANCE caído"


def test_consultar_con_content_null_levanta_formato_desconocido(lance_raw):
    """En el módulo: la forma rara es LanceFormatoDesconocido, no un TypeError cualquiera ni LanceNoResponde."""
    lance_raw["cuerpo"] = RAROS["content_null"]
    with pytest.raises(L.LanceFormatoDesconocido) as ex:
        L.consultar("VJ102IMG_NRT", (-72, -37, -71, -36), _hoy().strftime("%Y-%m-%d"))
    assert not isinstance(ex.value, L.LanceNoResponde), "formato desconocido no es LANCE sin respuesta (M11)"
    assert "content" in str(ex.value) and L._CAIDO is False, str(ex.value)


def test_content_vacio_real_no_deja_falla(lance_raw):
    """Control: la respuesta vacía real (todas sus claves, `content: []`) es «LANCE no tiene nada»: el día se midió."""
    lance_raw["cuerpo"] = dict(CABECERA_REAL, content=[])
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    assert lance_raw["pedidos"] >= 1 and fetch.fallas_de_cobertura() == []


def test_un_espejo_raro_y_el_otro_con_la_pasada_entra_sin_falla(lance_raw):
    """Control: nrt3 con `content` null y nrt4 con la pasada: entra la pasada y no queda falla."""
    lance_raw[L.HOSTS[0]] = dict(CABECERA_REAL, content=None)
    lance_raw[L.HOSTS[1]] = dict(CABECERA_REAL, content=[_ok()])
    assert len(fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy())) == 1
    assert fetch.fallas_de_cobertura() == []


def test_lista_con_un_texto_y_un_item_bueno_entra_sin_falla(lance_raw):
    """Control: un elemento raro suelto entre ítems buenos no es un cambio de formato (como un ítem roto, R-5)."""
    lance_raw["cuerpo"] = dict(CABECERA_REAL, content=["texto", _ok()])
    assert len(fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy())) == 1
    assert fetch.fallas_de_cobertura() == []


def _enlace_objeto(it):
    """Lo que devolvería LANCE si `downloadsLink` pasara a ser un objeto."""
    return dict(it, downloadsLink={"href": it["downloadsLink"]})


def test_enlace_que_no_es_texto_deja_falla_de_ilegibles(lance_raw):
    """Hueco 3: a_granulo levanta AttributeError con un enlace que no es texto; antes escapaba del `except` por ítem
    y el R-5 de search_granules lo tragaba sin falla."""
    lance_raw["cuerpo"] = dict(CABECERA_REAL, content=[_enlace_objeto(_ok()), _enlace_objeto(dict(_ok(), fileId=4))])
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    fallas = fetch.fallas_de_cobertura()
    assert len(fallas) == 1 and "LANCE respondió 2 ítem(s) y ninguno legible" in fallas[0]["motivo"], fallas
    assert "AttributeError" in fallas[0]["motivo"], fallas


def test_un_enlace_raro_no_tumba_la_pasada_buena(lance_raw):
    """Control del hueco 3 (R-5): un ítem con enlace raro se salta y la pasada buena entra, sin falla."""
    otro = item("VJ102IMG_NRT", "06:48", 5, dia=_hoy().strftime("%Y-%m-%d"))
    lance_raw["cuerpo"] = dict(CABECERA_REAL, content=[_enlace_objeto(_ok()), otro])
    res = fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy())
    assert [g["umm"]["GranuleUR"] for g in res] == ["LANCEMODIS:5"], res
    assert fetch.fallas_de_cobertura() == []


def test_excepcion_inesperada_de_consultar_deja_falla_y_conserva_cmr(monkeypatch, lance_raw):
    """Red de seguridad: cualquier otra excepción de consultar (LANCE se consultó y no se sabe qué respondió) deja
    falla, y lo que CMR trajo sigue (R-5)."""
    monkeypatch.setattr(fetch, "_buscar_en_cmr",
                        lambda *a, **k: [gran_cmr("VJ102IMG_NRT", "2.1", _hoy().strftime("%Y-%m-%dT05:06:00.000Z"),
                                                  "LANCEMODIS:1")])

    def revienta(*a, **k):
        raise AttributeError("forma que nadie previó")

    monkeypatch.setattr(L, "consultar", revienta)
    res = fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy())
    assert [g["umm"]["GranuleUR"] for g in res] == ["LANCEMODIS:1"], res
    fallas = fetch.fallas_de_cobertura()
    assert len(fallas) == 1, fallas
    assert "AttributeError" in fallas[0]["motivo"] and "sin respuesta" not in fallas[0]["motivo"], fallas


def test_excepcion_inesperada_con_falla_de_cmr_ya_anotada_no_se_duplica(monkeypatch, lance_raw):
    def cmr_con_falla(product_key, lat, lon, radius_km, date):
        fetch._registrar_falla(product_key, date.strftime("%Y-%m-%d"), "SEARCH_SKIP: CMR degradada (simulado)")
        return []

    def revienta(*a, **k):
        raise AttributeError("forma que nadie previó")

    monkeypatch.setattr(fetch, "_buscar_en_cmr", cmr_con_falla)
    monkeypatch.setattr(L, "consultar", revienta)
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    fallas = fetch.fallas_de_cobertura()
    assert len(fallas) == 1 and "SEARCH_SKIP" in fallas[0]["motivo"], fallas
