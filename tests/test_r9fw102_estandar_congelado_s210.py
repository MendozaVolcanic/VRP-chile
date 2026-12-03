# -*- coding: utf-8 -*-
"""S210 (auditoría de Codex, ronda 9, R9FW-102; CONFIRMADO por el verificador Claude limpio en gravedad 3,
D:\\codex-vrp\\_salida\\ronda9\\fw_r9_verificacion\\VEREDICTO.md; arreglo autorizado por Nicolás con el acta de la ronda 9,
docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA9_2026-12-02.md, decisión 1).

EL FENÓMENO. NASA publica primero la versión rápida de cada pasada (NRT) y días después la definitiva (Standard), que
llega por partes. Un día de 2 a 7 días de edad puede tener en CMR el Standard de sólo algunas pasadas; las demás están
sólo como NRT. Si además el catálogo CMR está congelado (su indexador caído, como del 26 al 28-nov), el NRT de CMR
tampoco lista las pasadas nuevas. LANCE, el servidor de archivos de NASA, sí las tiene.

EL DEFECTO. `_completar_con_lance` devolvía [] apenas veía Standard en la respuesta de CMR, antes de mirar si el catálogo
estaba congelado (límite H2 de S205). La pasada que sólo estaba en LANCE no se buscaba y no quedaba falla de cobertura:
la búsqueda salía «ok» y `scripts/cobertura_publicada.py` cerraba el día como medido. Una alerta en esa pasada se perdía
sin rastro.

EL ARREGLO. Con Standard en la respuesta y el catálogo congelado, LANCE se consulta y completa los minutos que el
Standard no tiene (nada de lo de CMR se quita); si LANCE no responde, queda falla de cobertura. Con CMR sano no cambia
nada: el Standard es la respuesta y LANCE no se consulta (lo que S203 selló para un catálogo sano).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Las dos primeras pruebas caen con main 6b518bcd6
(LANCE no se consulta: falta la 06:48 y no hay falla). (2) ¿Y si no hubiera nada que encontrar? Los controles exigen 0
consultas a LANCE con CMR sano y ningún duplicado ni respaldo cuando el Standard ya está completo.
"""
from datetime import datetime, timedelta

import pytest

from pipeline import fetch
from pipeline import lance_respaldo as L

HOY = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
D = HOY - timedelta(days=3)   # dentro de LANCE_DIAS y fuera de LANCE_DIAS_HUECO: sólo decide el congelamiento
DIA = D.strftime("%Y-%m-%d")


def item(producto, hhmm, file_id):
    doy = (D - datetime(D.year, 1, 1)).days + 1
    archivo = "%s.A%d%03d.%s.021.%d%03d090000.nc" % (producto, D.year, doy, hhmm.replace(":", ""), D.year, doy)
    return {"downloadsLink": "https://nrt3.modaps.eosdis.nasa.gov/api/v2/content/archives/" + archivo,
            "fileId": file_id, "name": archivo, "products": producto, "resourceType": "File",
            "start": "%s %s:00" % (DIA, hhmm), "status": "Online", "size": 1}


def gran_cmr(short, version, hhmm, ur):
    from earthaccess.results import DataGranule
    return DataGranule({"meta": {"concept-id": "G-" + ur, "provider-id": "LAADS"},
                        "umm": {"GranuleUR": ur, "CollectionReference": {"ShortName": short, "Version": version},
                                "TemporalExtent": {"RangeDateTime": {"BeginningDateTime": f"{DIA}T{hhmm}:00.000Z"}},
                                "RelatedUrls": [{"URL": "https://x/" + ur, "Type": "GET DATA"}]}})


def resultado(f):
    """("ok", valor) o ("error", excepción): la prueba cae por aserción y no por excepción."""
    try:
        return "ok", f()
    except Exception as e:   # noqa: BLE001
        return "error", e


@pytest.fixture
def entorno(monkeypatch):
    estado = {"cmr": [], "lance": [], "lance_caido": False, "congelado": False, "consultas": []}

    def cmr_falso(product_key, lat, lon, radius_km, date):
        return list(estado["cmr"])

    def lance_falso(short_name, bbox, fecha):
        estado["consultas"].append((short_name, fecha))
        if estado["lance_caido"]:
            raise L.LanceNoResponde("nrt3 y nrt4 caídos")
        return list(estado["lance"])

    def incompleto_prohibido(*a):
        raise AssertionError("día de hace 3 días: el hueco de LANCE no se mide")

    monkeypatch.setattr(fetch, "_buscar_en_cmr", cmr_falso)
    monkeypatch.setattr(L, "consultar", lance_falso)
    monkeypatch.setattr(L, "catalogo_congelado", lambda: estado["congelado"])
    monkeypatch.setattr(L, "catalogo_incompleto", incompleto_prohibido)
    monkeypatch.delenv("VRP_LANCE_RESPALDO", raising=False)
    fetch.limpiar_fallas()
    fetch.reiniciar_respaldos_lance()
    yield estado
    fetch.limpiar_fallas()
    fetch.reiniciar_respaldos_lance()


def _buscar():
    return fetch.search_granules("VIIRS_NOAA20_L1B", -36.86, -71.38, 25, D)


def _urs(res):
    return [g["umm"]["GranuleUR"] for g in res]


STD_0506 = ("VJ102IMG", "2.1", "05:06", "VJ102IMG.A.0506.std")


def test_estandar_a_medias_con_catalogo_congelado_lance_completa(entorno):
    """El caso de R9FW-102: Standard de la 05:06, la 06:48 sólo en LANCE, CMR congelado."""
    entorno["congelado"] = True
    entorno["cmr"] = [gran_cmr(*STD_0506)]
    entorno["lance"] = [item("VJ102IMG_NRT", "05:06", 1), item("VJ102IMG_NRT", "06:48", 2)]
    estado, val = resultado(_buscar)
    assert estado == "ok", val
    assert _urs(val) == ["VJ102IMG.A.0506.std", "LANCEMODIS:2"], _urs(val)   # el Standard se queda; sin duplicar
    assert entorno["consultas"] == [("VJ102IMG_NRT", DIA)]
    r = fetch.respaldos_lance()
    assert len(r) == 1 and r[0]["n"] == 1 and r[0]["pasadas"] == [f"{DIA} 06:48"] and r[0]["congelado"] is True, r


def test_estandar_con_catalogo_congelado_y_lance_caido_deja_falla(entorno):
    """Sin LANCE, lo de CMR congelado no prueba que el día esté medido: queda falla (R7FS-102 de S207)."""
    entorno["congelado"] = True
    entorno["lance_caido"] = True
    entorno["cmr"] = [gran_cmr(*STD_0506)]
    estado, val = resultado(_buscar)
    assert estado == "ok" and _urs(val) == ["VJ102IMG.A.0506.std"], (estado, val)
    fallas = list(fetch._FALLAS)
    assert any(f["fecha"] == DIA and "congelado" in f["motivo"] for f in fallas), fallas


def test_control_estandar_con_cmr_sano_no_consulta_lance(entorno):
    """Control del nulo: con el catálogo sano el Standard es la respuesta (decisión de S203 para CMR sano)."""
    entorno["cmr"] = [gran_cmr(*STD_0506)]
    entorno["lance"] = [item("VJ102IMG_NRT", "06:48", 2)]
    assert _urs(_buscar()) == ["VJ102IMG.A.0506.std"]
    assert entorno["consultas"] == []
    assert list(fetch._FALLAS) == [] and fetch.respaldos_lance() == []


def test_control_estandar_completo_con_catalogo_congelado_no_agrega_nada(entorno):
    """Control: si el Standard ya tiene todas las pasadas que LANCE tiene, no se agrega ni se duplica nada."""
    entorno["congelado"] = True
    entorno["cmr"] = [gran_cmr(*STD_0506), gran_cmr("VJ102IMG", "2.1", "06:48", "VJ102IMG.A.0648.std")]
    entorno["lance"] = [item("VJ102IMG_NRT", "05:06", 1), item("VJ102IMG_NRT", "06:48", 2)]
    assert _urs(_buscar()) == ["VJ102IMG.A.0506.std", "VJ102IMG.A.0648.std"]
    assert fetch.respaldos_lance() == [] and list(fetch._FALLAS) == []


# ── Verificador limpio de S210 (D:\vrp-trabajo\temporales\s210\v102\INFORME.md), hallazgo de la bolsa antigua ──────────
# Durante un congelamiento, las consultas nuevas de los días 4 a 7 con Standard gastaban la bolsa «antigua» (5 min) y
# dejaban sin respaldo a los días 2 y 3 sin Standard, donde LANCE más aporta. Se consultan con una bolsa propia.
import io
import json


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_con_estandar_lance_se_consulta_con_la_bolsa_propia(entorno, monkeypatch):
    bolsas = []
    monkeypatch.setattr(L, "consultar", lambda s, b, f: bolsas.append(L._BOLSA_FORZADA) or [])
    entorno["congelado"] = True
    entorno["cmr"] = [gran_cmr(*STD_0506)]
    _buscar()
    entorno["cmr"] = []
    _buscar()
    assert bolsas == ["estandar", None], bolsas
    assert L._BOLSA_FORZADA is None


def test_la_bolsa_propia_no_gasta_la_antigua(monkeypatch):
    L.reiniciar()
    try:
        monkeypatch.setattr(L, "_abrir", lambda url, timeout=None: _Resp(json.dumps({"content": []}).encode()))
        L._GASTADO["antiguo"] = L.PRESUPUESTO_ANTIGUO_S          # días 2 y 3 ya sin presupuesto
        with L.con_bolsa("estandar"):
            assert L.consultar("VJ102IMG_NRT", (-72, -37, -71, -36), DIA) == []
        assert L._GASTADO["antiguo"] == L.PRESUPUESTO_ANTIGUO_S
        L._GASTADO["antiguo"] = 0.0
        L._GASTADO["estandar"] = L.PRESUPUESTO_ESTANDAR_S         # bolsa propia agotada
        with pytest.raises(L.LanceNoResponde):
            with L.con_bolsa("estandar"):
                L.consultar("VJ102IMG_NRT", (-72, -37, -71, -36), DIA)
        assert L.consultar("VJ102IMG_NRT", (-72, -37, -71, -36), DIA) == []   # la antigua sigue disponible
    finally:
        L.reiniciar()


def test_reiniciar_limpia_la_bolsa_propia():
    L._GASTADO["estandar"] = L.PRESUPUESTO_ESTANDAR_S
    L.reiniciar()
    assert L._GASTADO["estandar"] == 0.0 and L._BOLSA_FORZADA is None
