"""S237. El laboratorio NHI guarda y muestra las tomas que no dejaron punto, con su causa.

POR QUÉ: el satélite pasó, pero la escena no traía datos en toda el área o el archivo no se pudo leer. En el gráfico ese día
quedaba vacío, igual que un día sin pasada, y se podía leer como calma. Aprobado por Nicolás el 2026-12-24.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
EXP = RAIZ / "frontend" / "experimental"
ID = "S2A_19HBS_20240202_0_L1C"
ID1 = "S2A_19HBS_20240202_1_L1C"
RT, T1 = "LC09_L1TP_232087_20261201_20261201_02_RT", "LC09_L1TP_232087_20261201_20261215_02_T1"


class _Item:
    def __init__(self, i):
        self.id = i


def _area(i="prueba"):
    return {"id": i, "nombre": "P", "volcan": "Prueba", "tesela": "19HBS", "lat": -39.4, "lon": -71.9,
            "radio_m": 100, "recorte_m": 200, "desde": "2024-01-01"}


def _fila(i, completa=True, **extra):
    return {"id": i, "fecha_utc": "2024-02-02T14:43:55Z", "plataforma": "sentinel-2a", "tesela": "19HBS",
            "area_completa": completa, "sensor": "S2", **extra}


def _correr(tmp_path, monkeypatch, resultado, areas=None):
    """resultado: {id de toma: fila, None, excepción, o {área: fila}}."""
    from swir import laboratorio_nhi as lab
    areas = areas or [_area()]
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: [_Item(i) for i in resultado])

    def leer(item, areas_, cache, carpetas, cliente=None):
        r = resultado[item.id]
        if isinstance(r, Exception):
            raise r
        return {a["id"]: r[a["id"]] if isinstance(r, dict) and a["id"] in r else r for a in areas_}
    monkeypatch.setattr(lab, "procesar_toma_con_reintentos", leer)
    lab.correr_grupo(areas, "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    s = {a["id"]: json.loads((tmp_path / f"data/laboratorio_nhi/{a['id']}/serie.json").read_text(encoding="utf-8")) for a in areas}
    return s if len(areas) > 1 else s[areas[0]["id"]]


# ── El laboratorio guarda la causa ──
def test_area_incompleta_queda_anotada_con_su_hora_y_cuanto_vio(tmp_path, monkeypatch):
    s = _correr(tmp_path, monkeypatch, {ID: _fila(ID, False, pct_area_con_dato=62)})
    assert s["tomas"] == []
    assert s["tomas_descartadas"] == {ID: {"causa": "area_incompleta", "fecha_utc": "2024-02-02T14:43:55Z", "pct_area_con_dato": 62}}


def test_area_fuera_de_lo_leido_queda_anotada(tmp_path, monkeypatch):
    assert _correr(tmp_path, monkeypatch, {ID: None})["tomas_descartadas"] == {ID: {"causa": "fuera_de_ventana"}}


def test_la_version_repetida_dice_cual_quedo(tmp_path, monkeypatch):
    s = _correr(tmp_path, monkeypatch, {ID: _fila(ID), ID1: _fila(ID1)})
    assert [t["id"] for t in s["tomas"]] == [ID]
    assert s["tomas_descartadas"] == {ID1: {"causa": "repetida", "queda": ID}}


def test_una_toma_en_la_serie_no_esta_descartada(tmp_path, monkeypatch):
    assert _correr(tmp_path, monkeypatch, {ID: _fila(ID)})["tomas_descartadas"] == {}


def test_una_toma_con_error_va_a_fallidas_y_no_a_descartadas(tmp_path, monkeypatch):
    s = _correr(tmp_path, monkeypatch, {ID: RuntimeError("HTTP 404")})
    assert s["tomas_descartadas"] == {} and list(s["tomas_fallidas"]) == [ID]


def test_la_causa_sigue_en_las_corridas_siguientes(tmp_path, monkeypatch):
    a = _correr(tmp_path, monkeypatch, {ID: _fila(ID, False)})["tomas_descartadas"]
    s = _correr(tmp_path, monkeypatch, {ID: _fila(ID, False)})           # ya vista: no se vuelve a leer
    assert a and s["tomas_descartadas"] == a


def test_cada_area_del_grupo_guarda_lo_suyo(tmp_path, monkeypatch):
    s = _correr(tmp_path, monkeypatch, {ID: {"a1": _fila(ID), "a2": _fila(ID, False)}}, [_area("a1"), _area("a2")])
    assert s["a1"]["tomas_descartadas"] == {} and s["a2"]["tomas_descartadas"][ID]["causa"] == "area_incompleta"


def test_si_despues_llega_una_version_completa_la_incompleta_pasa_a_repetida(tmp_path, monkeypatch):
    _correr(tmp_path, monkeypatch, {ID: _fila(ID, False)})
    s = _correr(tmp_path, monkeypatch, {ID1: _fila(ID1)})
    assert s["tomas_descartadas"] == {ID: {"causa": "repetida", "queda": ID1}}


def test_el_rt_que_estaba_en_la_serie_y_reemplaza_su_t1_queda_como_repetido():
    from swir import laboratorio_nhi as lab
    s = {"tomas": [{"id": T1, "fecha_utc": "2026-12-01T14:30:00Z", "plataforma": "landsat-9"}]}
    lab.actualizar_descartadas(s, {RT: {"causa": "repetida"}, T1: {"causa": "repetida"}})
    assert s["tomas_descartadas"] == {RT: {"causa": "repetida", "queda": T1}}


def test_reemplazo_real_de_rt_por_t1_en_una_corrida(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    fila = lambda i, c: {**_fila(i), "fecha_utc": "2026-12-01T14:30:00Z", "plataforma": "landsat-9", "categoria": c, "sensor": "L9"}
    monkeypatch.setattr(lab, "procesar_toma_con_reintentos", lambda e, ar, c, k, cl=None: {a["id"]: fila(e["id_escena"], e["categoria"]) for a in ar})
    for ids in ([RT], [RT, T1]):
        monkeypatch.setattr(lab, "buscar_landsat", lambda *a, ids=ids: [
            {"id_escena": i, "entity_id": i, "fecha": "20261201", "categoria": i[-2:]} for i in ids])
        lab.correr_grupo([_area()], "2026-11-01", "2026-12-20", raiz=tmp_path, sensores=("landsat",), cliente=object())
    s = json.loads((tmp_path / "data/laboratorio_nhi/prueba/serie.json").read_text(encoding="utf-8"))
    assert [t["id"] for t in s["tomas"]] == [T1] and s["tomas_descartadas"] == {RT: {"causa": "repetida", "queda": T1}}


def test_la_version_landsat_que_no_se_leyo_por_repetida_dice_cual_quedo(tmp_path, monkeypatch):
    """RT y T1 en el mismo catálogo: sólo se lee el T1. Si el T1 no sirve, el RT no es una segunda causa ni un punto."""
    from swir import laboratorio_nhi as lab
    monkeypatch.setattr(lab, "buscar_landsat", lambda *a: [
        {"id_escena": i, "entity_id": i, "fecha": "20261201", "categoria": i[-2:]} for i in (RT, T1)])
    for i, (completa, esperado) in enumerate([(True, {RT: {"causa": "repetida", "queda": T1}}),
                                              (False, {RT: {"causa": "repetida"}, T1: {"causa": "area_incompleta", "fecha_utc": "2026-12-01T14:30:00Z"}})]):
        fila = {**_fila(T1, completa), "fecha_utc": "2026-12-01T14:30:00Z", "plataforma": "landsat-9", "categoria": "T1", "sensor": "L9"}
        monkeypatch.setattr(lab, "procesar_toma_con_reintentos", lambda e, ar, c, k, cl=None: {a["id"]: fila for a in ar})
        lab.correr_grupo([_area()], "2026-11-01", "2026-12-20", raiz=tmp_path / str(i), sensores=("landsat",), cliente=object())
        s = json.loads((tmp_path / str(i) / "data/laboratorio_nhi/prueba/serie.json").read_text(encoding="utf-8"))
        assert s["tomas_descartadas"] == esperado
    (h,) = _huecos(s)
    assert "toda el área" in h["texto"], "manda la causa de la versión que se leyó"


def test_la_causa_de_un_area_no_se_pierde_porque_la_toma_sirvio_en_otra(tmp_path, monkeypatch):
    """T1 completo en a1 e incompleto en a2: al rehacer, la búsqueda lo da por repetido (a1 lo tiene) y a2 conserva su causa."""
    from swir import laboratorio_nhi as lab
    base = {**_fila(T1), "fecha_utc": "2026-12-01T14:30:00Z", "plataforma": "landsat-9", "categoria": "T1", "sensor": "L9"}
    monkeypatch.setattr(lab, "buscar_landsat", lambda *a: [{"id_escena": T1, "entity_id": T1, "fecha": "20261201", "categoria": "T1"}])
    monkeypatch.setattr(lab, "procesar_toma_con_reintentos", lambda e, ar, c, k, cl=None: {a["id"]: {**base, "area_completa": a["id"] == "a1"} for a in ar})
    for _ in range(2):
        lab.correr_grupo([_area("a1"), _area("a2")], "2026-11-01", "2026-12-20", raiz=tmp_path, sensores=("landsat",), cliente=object(), rehacer=True)
    s = json.loads((tmp_path / "data/laboratorio_nhi/a2/serie.json").read_text(encoding="utf-8"))
    assert s["tomas_descartadas"][T1]["causa"] == "area_incompleta"


def test_lo_leido_hoy_manda_sobre_la_causa_anterior():
    from swir import laboratorio_nhi as lab
    s = {"tomas": [], "tomas_descartadas": {ID: {"causa": "fuera_de_ventana"}}}
    lab.actualizar_descartadas(s, {ID: {"causa": "area_incompleta", "pct_area_con_dato": 50}})
    assert s["tomas_descartadas"][ID]["causa"] == "area_incompleta"


def test_visor_repetida_cuya_pasada_no_esta_no_dice_que_es_antigua():
    (h,) = _huecos({"tomas": [], "tomas_descartadas": {T1: {"causa": "repetida"}}, "ids_vistos": [T1]})
    assert "24-dic" not in h["texto"] and "no se leyó para esta área" in h["texto"]


def test_visor_la_repetida_no_tapa_la_causa_de_la_que_se_leyo():
    (h,) = _huecos({"tomas": [], "tomas_descartadas": {RT: {"causa": "repetida"}, T1: {"causa": "fuera_de_ventana"}}})
    assert "fuera de lo que se leyó" in h["texto"]


def test_una_serie_vieja_sin_los_campos_se_sigue_leyendo(tmp_path, monkeypatch):
    d = tmp_path / "data/laboratorio_nhi/prueba"; d.mkdir(parents=True)
    (d / "serie.json").write_text(json.dumps({"esquema": "lab-nhi-v1", "tomas": [_fila(ID)], "ids_vistos": [ID, ID1], "vrp": {}}), encoding="utf-8")
    s = _correr(tmp_path, monkeypatch, {ID: _fila(ID), ID1: _fila(ID1)})
    assert [t["id"] for t in s["tomas"]] == [ID] and s["tomas_descartadas"] == {}, "no se inventa la causa de lo que no se leyó hoy"


def test_el_porcentaje_con_dato_nunca_llega_a_100_si_falta_algo():
    from swir import laboratorio_nhi as lab
    area = np.ones((20, 20), bool)
    casi = area.copy(); casi[0, 0] = False
    assert lab.pct_con_dato(casi, area) == 99 and lab.pct_con_dato(~area, area) == 0
    mitad = area.copy(); mitad[:10] = False
    assert lab.pct_con_dato(mitad, area) == 50


def test_la_lectura_real_escribe_el_porcentaje_solo_si_falta_algo(tmp_path):
    from swir import laboratorio_nhi as lab
    crs, x0, y0 = "EPSG:32719", 250000.0, 5630000.0
    from pyproj import Transformer
    lon, lat = Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform(x0 + 200, y0 - 200)
    a = {**_area(), "lat": lat, "lon": lon, "forma": "circulo"}
    def fila(hueco):
        rad = {b: np.full((20, 20), 5.0) for b in ("b703", "b800", "b1600", "b2200")}
        if hueco:
            rad["b2200"][:10] = np.nan
        return lab.procesar_radiancias(ID, {"datetime": "2024-02-02T14:43:55Z"}, rad, (x0, 20.0, 0.0, y0, 0.0, -20.0), crs, {"sensor": "S2"}, a, tmp_path)
    assert "pct_area_con_dato" not in fila(False)
    f = fila(True)
    assert f["area_completa"] is False and 40 <= f["pct_area_con_dato"] <= 60


# ── El visor las muestra ──
def _node(js):
    if not shutil.which("node"):
        pytest.skip("sin node")
    r = subprocess.run(["node", "-"], input=f'const X = require({json.dumps((EXP / "nhi_extra.js").as_posix())});\n'
                       f'const AHORA = Date.parse("2026-12-24T12:00:00Z");\nconsole.log(JSON.stringify((() => {{ {js} }})()));',
                       capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout)


def _huecos(serie):
    return _node(f"return X.pasosSinPunto({json.dumps(serie)}, AHORA);")


INC = {ID: {"causa": "area_incompleta", "fecha_utc": "2024-02-02T14:43:55Z", "pct_area_con_dato": 62}}
FALLA = {"primera_utc": "2026-12-20T12:00:00Z", "ultima_utc": "2026-12-24T11:00:00Z", "dias": 5, "error": "RuntimeError('HTTP 404')"}


def test_visor_una_serie_vieja_no_rompe():
    assert _huecos({"tomas": [_fila(ID)]}) == [] and _huecos({}) == []


def test_visor_descartada_sin_punto():
    (h,) = _huecos({"tomas": [], "tomas_descartadas": INC, "ids_vistos": [ID]})
    assert (h["fecha"], h["plataforma"], h["landsat"]) == ("2024-02-02", "Sentinel-2A", False)
    assert "62 %" in h["texto"] and "área" in h["texto"]


def test_visor_repetida_no_es_un_hueco():
    assert _huecos({"tomas": [_fila(ID)], "tomas_descartadas": {ID1: {"causa": "repetida", "queda": ID}}, "ids_vistos": [ID, ID1]}) == []


def test_visor_vista_sin_causa_en_una_serie_vieja_se_dice():
    (h,) = _huecos({"tomas": [], "ids_vistos": [ID]})
    assert "no se guardaba la causa" in h["texto"]


def test_visor_un_solo_hueco_por_pasada_y_manda_la_que_fallo():
    (h,) = _huecos({"tomas": [], "tomas_descartadas": INC, "tomas_fallidas": {ID1: FALLA}, "ids_vistos": [ID]})
    assert "no se pudo leer" in h["texto"]


def test_visor_otro_satelite_del_mismo_dia_no_tapa_el_hueco():
    (h,) = _huecos({"tomas": [{**_fila("S2B_19HBS_20240202_0_L1C"), "plataforma": "sentinel-2b"}], "tomas_descartadas": INC})
    assert h["plataforma"] == "Sentinel-2A"


def test_visor_landsat():
    (h,) = _huecos({"tomas": [], "tomas_descartadas": {T1: {"causa": "fuera_de_ventana"}}})
    assert (h["fecha"], h["plataforma"], h["landsat"]) == ("2026-12-01", "Landsat 9", True)


@pytest.mark.parametrize("toma,ultima,sigue", [
    ("S2A_19HBS_20261220_0_L1C", "2026-12-24T11:00:00Z", True), ("S2A_19HBS_20261220_0_L1C", "2026-12-22T11:00:00Z", True),
    ("S2A_19HBS_20261211_0_L1C", "2026-12-14T11:00:00Z", False),
    (ID, "2026-12-24T11:00:00Z", False),                                     # carga histórica: la diaria no mira tan atrás
    ("S2A_19HBS_20261204_0_L1C", "2026-12-24T11:00:00Z", False), (T1, "2026-12-24T11:00:00Z", True),   # 15 y 30 días
    (T1.replace("20261201", "20261120"), "2026-12-24T11:00:00Z", False)])
def test_visor_dice_si_se_sigue_intentando(toma, ultima, sigue):
    (h,) = _huecos({"tomas": [], "tomas_fallidas": {toma: {**FALLA, "ultima_utc": ultima}}})
    assert ("se vuelve a intentar" in h["texto"]) is sigue and ("ya no se intenta" in h["texto"]) is not sigue


def test_el_plazo_de_reintento_del_visor_es_el_de_la_compuerta():
    from swir import frescura_nhi as fr
    assert _node("return [X.DIAS_SIN_REINTENTO, X.DIAS_VENTANA];") == [fr.DIAS_SIN_REINTENTO, {"s2": fr.DIAS_VENTANA_S2, "landsat": fr.DIAS_VENTANA_LANDSAT}]


@pytest.mark.parametrize("error,palabras", [
    ("RuntimeError('HTTP 404')", "no está en el servidor"),
    ("RuntimeError('S2A: banda vacía con las otras con datos (lectura rota): b800')", "llegó incompleto"),
    ("RuntimeError('LC09: USGS no entregó [\\'b400\\']')", "no entregó todos los archivos"),
    ("RuntimeError('M2M download-request: HTTP 500')", "falló la conexión con el servidor"),
    ("ConnectTimeout('timed out')", "falló la conexión con el servidor"),
    ("URLError(gaierror(11001, 'getaddrinfo failed'))", "falló la conexión con el servidor"),
    ("<HTTPError 404: 'Not Found'>", "no está en el servidor"),
    ("<HTTPError 503: 'Service Unavailable'>", "falló la conexión con el servidor"),
    ("<HTTPError 403: 'Forbidden'>", "no autorizó la descarga"),
    ("RasterioIOError('HTTP response code: 404')", "no está en el servidor"),
    ("RasterioIOError('HTTP response code: 503')", "falló la conexión con el servidor"),
    ("RuntimeError('M2M download-options: HTTP 403 (AUTH)')", "no autorizó la descarga"),
    ("RasterioIOError('CURL error: Could not resolve host: sentinel-s2-l1c')", "falló la conexión con el servidor"),
    ("RasterioIOError('Read failed. See previous exception for details.')", "error de lectura"),
    ("KeyError('<img src=x>')", "error de lectura"),
    (None, "error de lectura")])
def test_visor_la_causa_va_en_palabras_corrientes(error, palabras):
    (h,) = _huecos({"tomas": [], "tomas_fallidas": {ID: {**FALLA, "error": error}}})
    assert palabras in h["texto"] and "Error(" not in h["texto"] and "<" not in h["texto"]


def test_visor_orden_por_fecha():
    r = _huecos({"tomas": [], "tomas_descartadas": {T1: {"causa": "fuera_de_ventana"}, **INC}})
    assert [h["fecha"] for h in r] == ["2024-02-02", "2026-12-01"]


# ── La página: corre el nhi.js real con el DOM mínimo de S235 ──
def _pagina(prueba):
    from tests.test_lab_nhi_visor_no_mezcla_r18_s235 import _node as correr
    prep = ('const V = "S2A_T_20261207_0_L1C"; series.b.tomas = [toma("b1", "2026-12-03T14:00:00Z", 5, 0), toma("b2", "2026-12-10T14:00:00Z", 0, 0)];'
            'series.b.tomas_descartadas = { [V]: { causa: "area_incompleta", fecha_utc: "2026-12-07T14:40:00Z", pct_area_con_dato: 30 } };'
            f'series.b.tomas_fallidas = {{ "{T1}": {json.dumps({**FALLA})} }};'
            'const marca = () => graficos["g-pix"].data.datasets.filter((d) => d.label.startsWith("sin medición")).map((d) => d.data.map((p) => new Date(p.x).toISOString().slice(0, 10)));'
            'await elegir("b");')
    return correr(prep + prueba)


def test_pagina_ficha_y_marca_de_la_toma_sin_medicion():
    r = _pagina('return [fichas(), marca(), els["tit-mosaico"].textContent, els["mosaico"].hijos.map((d) => d.className)];')
    assert len(r[0]) == 3 and "sin medición" in r[0][1] and "2026-12-07" in r[0][1] and "30 %" in r[0][1]
    assert "px" not in r[0][1] and "sinmedir" in r[3][1]
    assert r[1] == [["2026-12-07"]]
    assert "1 con calor" in r[2] and "1 sin medición" in r[2]


def test_pagina_el_filtro_de_satelite_y_de_periodo_vale_para_las_sin_medicion():
    r = _pagina('els["sel-sensor"].onchange({ target: { value: "landsat" } }); const l = marca(); els["sel-sensor"].onchange({ target: { value: "ambos" } });'
                'const a = marca(); els["sel-periodo"].value = "15"; vm.runInContext("filtrar()", ctx); return [l, a, marca()];')
    assert r == [[["2026-12-01"]], [["2026-12-01", "2026-12-07"]], []]


def test_pagina_solo_tomas_con_pixeles_saca_la_ficha_pero_deja_la_marca():
    r = _pagina('els["chk-solo-nhi"].checked = true; vm.runInContext("filtrar()", ctx); return [fichas().length, marca()];')
    assert r == [1, [["2026-12-07"]]]


def test_pagina_clic_en_el_dia_sin_medicion_no_abre_otra_toma():
    r = _pagina('const g = graficos["g-pix"], clic = async (f) => { g.options.onClick({ x: 0 }, [], { scales: { x: { getValueForPixel: () => Date.parse(f) } } }); await dormir(5); return [els["m-det"]._h, els["m-canvas"].width]; };'
                'const h = await clic("2026-12-07T10:00:00Z"); els["m-pintar"].onclick(); await dormir(5); const p = els["m-det"]._h; els["m-ant"].onclick(); await dormir(5); const ant = els["m-det"]._h;'
                'await clic("2026-12-07T10:00:00Z"); els["m-sig"].onclick(); await dormir(5); return [h, p, ant, els["m-det"]._h];')
    assert "Sin medición" in r[0][0] and "30 %" in r[0][0] and r[0][1] == 0
    assert r[1] == r[0][0], "pintar no hace nada donde no hay imagen"
    assert "2026-12-03" in r[2] and "2026-12-10" in r[3]


def test_pagina_clic_elige_la_pasada_sin_medicion_mas_cercana():
    r = _pagina('series.b.tomas = [toma("b2", "2026-12-20T14:00:00Z", 0, 0)]; await elegir("b"); els["sel-sensor"].onchange({ target: { value: "ambos" } }); const g = graficos["g-pix"], out = [];'
                'for (const f of ["2026-12-01T10:00:00Z", "2026-12-07T10:00:00Z", "2026-12-19T14:00:00Z"]) { g.options.onClick({ x: 0 }, [], { scales: { x: { getValueForPixel: () => Date.parse(f) } } }); await dormir(5); out.push(els["m-det"]._h); } return out;')
    assert "2026-12-01" in r[0] and "2026-12-07" in r[1] and "2026-12-20" in r[2] and "Sin medición" not in r[2]


def test_pagina_anterior_incluye_la_toma_de_otro_satelite_del_mismo_dia():
    r = _pagina('series.b.tomas.push(toma("b3", "2026-12-07T15:00:00Z", 1, 0)); series.b.tomas[2].plataforma = "sentinel-2b"; await elegir("b");'
                'els["mosaico"].hijos.find((d) => d.className.includes("sinmedir")).onclick(); els["m-ant"].onclick(); await dormir(5); return els["m-det"]._h;')
    assert "2026-12-07 15:00" in r


def test_pagina_al_cambiar_de_area_cambian_las_marcas():
    r = _pagina('const b = marca(); await elegir("a"); const a = marca(); return [b.length, a.length, fichas().some((f) => f.includes("sin medición"))];')
    assert r == [1, 0, False]


def test_pagina_el_globo_del_rombo_no_dice_cero():
    r = _pagina('const g = graficos["g-pix"], d = g.data.datasets.find((x) => x.label === "sin medición"), f = g.options.plugins.tooltip.callbacks.label;'
                't = g.options.plugins.tooltip.callbacks.title;'
                'return [f({ raw: d.data[0] }), f({ raw: { x: 1, y: 0 } }) === undefined, t([{ raw: d.data[0] }]), t([{ raw: { x: 1 } }]) === undefined, t([]) === undefined];')
    assert r == ["sin medición: Sentinel-2A", True, "2026-12-07", True, True], "sólo el día: la hora de esa toma no se conoce"


def test_pagina_solo_huecos_en_el_periodo_no_dice_que_no_hubo_tomas():
    r = _pagina('series.b.tomas = []; await elegir("b"); return [els["mosaico"]._h, fichas().length];')
    assert r == ["", 1]


def test_la_pagina_explica_la_marca():
    html = " ".join((EXP / "nhi.html").read_text(encoding="utf-8").split())
    assert "sin medición" in html and "no quiere decir que el volcán estuviera en calma" in html
    assert "«sólo tomas con píxeles NHI»" in html and "antes de la carga" in html, "un día sin nada tiene más causas que «no hubo pasada»"


def test_las_series_publicadas_se_leen():
    """Toda pasada que el visor da por no medida falta de verdad en la serie."""
    series = sorted((RAIZ / "data" / "laboratorio_nhi").glob("*/serie.json"))
    if not series:
        pytest.skip("sin data/laboratorio_nhi en este checkout (sparse)")
    r = _node(f"const fs = require('fs'); return {json.dumps([p.as_posix() for p in series])}.map((p) => {{ const s = JSON.parse(fs.readFileSync(p, 'utf-8'));"
              "const ya = new Set(s.tomas.map((t) => t.fecha_utc.slice(0, 10) + t.plataforma)); const h = X.pasosSinPunto(s, AHORA);"
              "return [h.length, h.some((x) => ya.has(x.clave)), h.some((x) => !x.texto || x.texto.includes('undefined'))]; });")
    assert not any(b or c for _, b, c in r), r
