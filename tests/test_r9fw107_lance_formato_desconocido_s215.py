# -*- coding: utf-8 -*-
"""S215 (auditoría de Codex, ronda 9, R9FW-107, gravedad 2): un respaldo LANCE que no reconoce ningún ítem deja falla.

POR QUÉ. Con el catálogo de CMR congelado (como del 26 al 29 de noviembre de 2026), las pasadas nuevas sólo están en
LANCE, y `_completar_con_lance` (pipeline/fetch.py) las convierte en gránulos. Si LANCE cambiara el formato de sus ítems
(otro nombre para la hora de inicio o el enlace), cada ítem caía en LANCE_RESPALDO_ITEM_ILEGIBLE, el respaldo volvía
vacío y la búsqueda quedaba «ok»: scripts/cobertura_publicada.py cerraba el día como medido y una pasada con anomalía
se perdía en silencio. Ahora, si LANCE respondió con ítems y no se pudo leer ninguno, queda falla de cobertura con su
motivo (como cuando LANCE no responde, R7FS-102). Controles: un ítem legible entre ilegibles sigue entrando y no deja
falla; LANCE vacío tampoco.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? La primera prueba cae sobre origin/main (salida
roja en D:/vrp-trabajo/temporales/s215/s215-vigentes/pr4/) y las mutaciones anotadas en el INFORME de s215-vigentes
mueren. (2) ¿Y si la búsqueda muriera? Cada prueba exige que LANCE se haya consultado y la red real está prohibida.
"""
import pytest

import pipeline.fetch as fetch
from pipeline import lance_respaldo as L
from test_fetch_respaldo_lance_s203 import item  # noqa: E402
from test_standard_parcial_nrt_s205 import LAT, LON, R, _hoy, _red_prohibida  # noqa: E402

# Lo que devolvería LANCE si renombrara sus campos: ni «start» ni «downloadsLink».
ILEGIBLE = {"fileId": 1, "name": "VJ102IMG_NRT.A2026342.0506.021.nc", "products": "VJ102IMG_NRT",
            "startTime": "2026-12-08T05:06:00Z", "links": {"download": "https://nrt3.modaps.eosdis.nasa.gov/x.nc"}}


@pytest.fixture
def lance(monkeypatch):
    estado = {"items": [], "consultas": []}

    def consultar(short_name, bbox, fecha):
        estado["consultas"].append((short_name, fecha))
        return list(estado["items"])

    monkeypatch.setattr(fetch.earthaccess, "login", _red_prohibida)
    monkeypatch.setattr(fetch.earthaccess, "download", _red_prohibida)
    monkeypatch.setattr(fetch.earthaccess, "search_data", _red_prohibida)
    monkeypatch.setattr(fetch, "_buscar_en_cmr", lambda *a, **k: [])
    monkeypatch.setattr(L, "consultar", consultar)
    monkeypatch.setattr(L, "catalogo_congelado", lambda: True)
    monkeypatch.setattr(L, "catalogo_incompleto", lambda s, v, f: False)
    monkeypatch.delenv("VRP_LANCE_RESPALDO", raising=False)
    fetch.limpiar_fallas()
    fetch.reiniciar_respaldos_lance()
    yield estado
    fetch.limpiar_fallas()
    fetch.reiniciar_respaldos_lance()


def test_lance_con_formato_desconocido_deja_falla_de_cobertura(lance):
    lance["items"] = [ILEGIBLE, dict(ILEGIBLE, fileId=2)]
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    assert lance["consultas"], "LANCE no se consultó"
    fallas = fetch.fallas_de_cobertura()
    assert len(fallas) == 1, fallas
    f = fallas[0]
    assert f["etapa"] == "busqueda" and f["producto"] == "VIIRS_NOAA20_L1B"
    assert "LANCE respondió 2 ítem(s) y ninguno legible" in f["motivo"] and "congelado" in f["motivo"], f["motivo"]


def test_un_item_legible_entre_ilegibles_entra_y_no_deja_falla(lance):
    """Control: el formato se reconoce (un ítem roto suelto no es un cambio de formato); la pasada legible entra."""
    lance["items"] = [ILEGIBLE, item("VJ102IMG_NRT", "05:06", 3, dia=_hoy().strftime("%Y-%m-%d"))]
    res = fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy())
    assert lance["consultas"] and len(res) == 1
    assert fetch.fallas_de_cobertura() == []


def test_lance_vacio_no_deja_falla(lance):
    """Control: LANCE respondió sin ítems: el día se midió (igual que R7FS-102)."""
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    assert lance["consultas"] and fetch.fallas_de_cobertura() == []


def test_item_legible_fuera_de_la_caja_cuenta_como_leido(lance):
    """Control: LANCE se leyó (un ítem con polígono legible que no toca el volcán), aunque otro venga roto: el formato
    se reconoce, no hay pasada que recuperar y no hay falla."""
    from test_fetch_respaldo_lance_s203 import ITEM_VJ1
    assert not L.toca_caja(ITEM_VJ1, LAT, LON, R + L.TOLERANCIA_KM), "el control necesita un ítem fuera de la caja"
    lance["items"] = [ILEGIBLE, ITEM_VJ1]
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    assert lance["consultas"] and fetch.fallas_de_cobertura() == []


def test_legible_que_cmr_ya_tenia_cuenta_como_leido(monkeypatch, lance):
    """Control: LANCE trae una pasada legible que CMR ya listó y otro ítem roto. El formato se reconoce y el día está
    medido: no hay falla y la pasada de CMR queda."""
    it = item("VJ102IMG_NRT", "05:06", 4, dia=_hoy().strftime("%Y-%m-%d"))
    nrt = fetch.PRODUCTS["VIIRS_NOAA20_L1B"]["nrt"]
    version = nrt["versions"][0] if isinstance(nrt.get("versions"), list) else nrt["version"]
    de_cmr = L.a_granulo(it, nrt["short_name"], version)
    monkeypatch.setattr(fetch, "_buscar_en_cmr", lambda *a, **k: [de_cmr])
    lance["items"] = [ILEGIBLE, it]
    res = fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy())
    assert lance["consultas"] and len(res) == 1
    assert fetch.fallas_de_cobertura() == []


def test_con_falla_de_cmr_ya_anotada_no_se_duplica(monkeypatch, lance):
    """Con la búsqueda de CMR ya anotada como falla (por ejemplo SEARCH_SKIP), LANCE ilegible no agrega otra: la del
    día ya está, y una segunda contaría dos veces el mismo hueco."""
    def cmr_con_falla(product_key, lat, lon, radius_km, date):
        fetch._registrar_falla(product_key, date.strftime("%Y-%m-%d"), "SEARCH_SKIP: CMR degradada (simulado)")
        return []

    monkeypatch.setattr(fetch, "_buscar_en_cmr", cmr_con_falla)
    lance["items"] = [ILEGIBLE]
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    fallas = fetch.fallas_de_cobertura()
    assert lance["consultas"] and len(fallas) == 1 and "SEARCH_SKIP" in fallas[0]["motivo"], fallas


# ---------------------------------------------------------------- verificador limpio S215 (dos huecos)

def _renombrar_start(it):
    it = dict(it)
    it["inicio"] = it.pop("start")
    return it


def test_formato_nuevo_con_un_item_lejano_igual_deja_falla(lance):
    """Hueco 1: LANCE devuelve de rutina ítems lejanos (TOLERANCIA_KM). Si renombra `start` en todos, uno lejano con el
    polígono intacto no prueba que el formato se lea: «leído» es sólo lo que a_granulo pudo convertir."""
    from test_fetch_respaldo_lance_s203 import ITEM_VJ1
    cerca = _renombrar_start(item("VJ102IMG_NRT", "05:06", 3, dia=_hoy().strftime("%Y-%m-%d")))
    lejos = _renombrar_start(ITEM_VJ1)
    assert not L.toca_caja(lejos, LAT, LON, R + L.TOLERANCIA_KM), "el control necesita un ítem fuera de la caja"
    lance["items"] = [cerca, dict(cerca, fileId=77), lejos]
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    fallas = fetch.fallas_de_cobertura()
    assert len(fallas) == 1 and "LANCE respondió 3 ítem(s) y ninguno legible" in fallas[0]["motivo"], fallas


@pytest.fixture
def lance_http(monkeypatch):
    """LANCE de verdad (lance_respaldo.consultar) con la respuesta HTTP simulada: estado["content"] es lo que devuelve."""
    import contextlib
    import io
    import json
    estado = {"content": [], "pedidos": 0}

    @contextlib.contextmanager
    def respuesta(url, timeout, bolsa="reciente"):
        estado["pedidos"] += 1
        host = url.split("/")[2]
        contenido = estado.get(host, estado["content"])   # estado[<host>]: respuesta propia de ese espejo
        yield io.BytesIO(json.dumps({"content": contenido}).encode("utf-8"))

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


def test_respuesta_sin_ningun_file_del_producto_es_formato_desconocido(lance_http):
    """Hueco 2: consultar se queda con resourceType == "File" y products == el pedido. Si LANCE renombra esos campos,
    la respuesta trae ítems y ninguno pasa el filtro: antes salía [] como «LANCE no tiene nada» y el día quedaba medido.
    Las respuestas guardadas de la API details (S203: q1 a q4 y q8 de verif_lance) traen sólo File del producto
    pedido, así que una respuesta con ítems y ninguno así es un formato que no se reconoce."""
    ok = item("VJ102IMG_NRT", "05:06", 3, dia=_hoy().strftime("%Y-%m-%d"))
    roto = dict(ok)
    roto["type"], roto["productName"] = roto.pop("resourceType"), roto.pop("products")
    lance_http["content"] = [roto, dict(roto, fileId=9)]
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    fallas = fetch.fallas_de_cobertura()
    assert lance_http["pedidos"] >= 1
    assert len(fallas) == 1 and "formato desconocido" in fallas[0]["motivo"] and "2 ítem(s)" in fallas[0]["motivo"], \
        fallas
    # S216 (verificador limpio de #1241, mutante M11): si LanceFormatoDesconocido heredara de LanceNoResponde, el
    # `except LanceNoResponde` de fetch la atraparía primero y la falla diría «LANCE sin respuesta», que es otra cosa
    # (en lance_respaldo, catalogo_incompleto la trataría además como LANCE caído). LANCE respondió: la etiqueta lo dice.
    assert "sin respuesta" not in fallas[0]["motivo"], fallas
    assert not issubclass(L.LanceFormatoDesconocido, L.LanceNoResponde)
    assert L._CAIDO is False, "un formato que no se reconoce no es LANCE caído"


def test_respuesta_vacia_de_verdad_no_deja_falla(lance_http):
    """Control: `content` vacío es «LANCE no tiene nada»: el día se midió."""
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    assert lance_http["pedidos"] >= 1 and fetch.fallas_de_cobertura() == []


def test_respuesta_con_un_file_del_producto_entra(lance_http):
    """Control: el formato de siempre por la API simulada; la pasada entra y no hay falla."""
    lance_http["content"] = [item("VJ102IMG_NRT", "05:06", 3, dia=_hoy().strftime("%Y-%m-%d"))]
    assert len(fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy())) == 1
    assert fetch.fallas_de_cobertura() == []


def _roto():
    ok = item("VJ102IMG_NRT", "05:06", 3, dia=_hoy().strftime("%Y-%m-%d"))
    roto = dict(ok)
    roto["type"], roto["productName"] = roto.pop("resourceType"), roto.pop("products")
    return roto


def test_formato_desconocido_en_un_espejo_gana_al_vacio_del_otro(lance_http):
    """nrt3 responde con ítems que no reconoce y nrt4 vacío: ante la duda, falla (el vacío de nrt4 no prueba que no
    haya pasadas, porque nrt3 sí tenía algo)."""
    lance_http[L.HOSTS[0]] = [_roto()]
    lance_http[L.HOSTS[1]] = []
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    fallas = fetch.fallas_de_cobertura()
    assert lance_http["pedidos"] == 2 and len(fallas) == 1 and "formato desconocido" in fallas[0]["motivo"], fallas


def test_formato_desconocido_con_falla_de_cmr_ya_anotada_no_se_duplica(monkeypatch, lance_http):
    def cmr_con_falla(product_key, lat, lon, radius_km, date):
        fetch._registrar_falla(product_key, date.strftime("%Y-%m-%d"), "SEARCH_SKIP: CMR degradada (simulado)")
        return []

    monkeypatch.setattr(fetch, "_buscar_en_cmr", cmr_con_falla)
    lance_http["content"] = [_roto()]
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    fallas = fetch.fallas_de_cobertura()
    assert lance_http["pedidos"] >= 1 and len(fallas) == 1 and "SEARCH_SKIP" in fallas[0]["motivo"], fallas
