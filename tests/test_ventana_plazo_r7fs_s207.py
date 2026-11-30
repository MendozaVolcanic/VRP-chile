# -*- coding: utf-8 -*-
"""S207 (auditoría de Codex, ronda 7, frente S; CONFIRMADOS por el verificador Claude limpio,
D:\\codex-vrp\\_salida\\ronda7\\fs_r7_verificacion\\VEREDICTO.md): tres defectos de la búsqueda de gránulos.

R7FS-101 (gravedad 2). La búsqueda por ventana (S157) pide a CMR toda la ventana de una vez: primero el Standard y
después el NRT que completa lo que el Standard aún no publica (S205). Si la etapa NRT fallaba (plazo de CMR agotado
entre las dos consultas, o un 503), la excepción botaba la ventana entera, también el Standard ya recibido, y cada día
se volvía a buscar uno por uno; con el plazo agotado, esos días quedaban en [] con SEARCH_SIN_PLAZO. LANCE repone lo
NRT, pero el Standard ya recibido se perdía. Ahora la falla de una etapa conserva lo que la ventana ya resolvió: los días
con Standard lo guardan y piden su complemento día por día (como en la búsqueda por día, #1146), y los días sin nada van
por día como antes.

R7VS-101 (gravedad 2, regresión de #1157). En el barrido de huecos (días 30 a 9) la consulta de la ventana gastaba de la
bolsa de su día más reciente (edad 9, «antiguo»). Al agotarse, la ventana se apagaba para todo el proceso y los días 11
a 30, que no tienen plazo, se buscaban uno por uno: 53 min de búsqueda contra 16 a 30 s por consulta. Ahora, si el plazo
se acaba, la ventana sigue para los días sin plazo y sólo los días con plazo pasan a la búsqueda por día.

R7FS-102 (gravedad 2). Con el catálogo de CMR congelado (responde sin error, pero viejo) y LANCE sin respuesta, la
búsqueda quedaba «ok» y scripts/cobertura_publicada.py cerraba el día como medido. Ahora LANCE sin respuesta, cuando se
lo consultó porque CMR no era de fiar, deja falla de cobertura.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Cada prueba corre también contra main en la
descripción del PR (todas caen) y cada una tiene su control. (2) ¿Y si la búsqueda muriera? El CMR simulado cuenta sus
llamadas y las pruebas exigen el número; la red real está prohibida.
"""
from datetime import timedelta

import pytest

import pipeline.fetch as fetch
from pipeline import lance_respaldo as L
from test_standard_parcial_nrt_s205 import FakeCMR, LAT, LON, R, _hoy, _pasadas, _red_prohibida, _urs  # noqa: E402


class _Reloj:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class CMRConCosto(FakeCMR):
    """FakeCMR que avanza el reloj del plazo `costo(short_name, version, temporal)` segundos por llamada."""

    def __init__(self, catalogo, reloj, costo, fallar=None):
        super().__init__(catalogo, fallar=fallar)
        self.reloj, self.costo = reloj, costo

    def __call__(self, short_name, version, bounding_box, temporal, count):
        self.reloj.t += self.costo(short_name, version, temporal)
        return super().__call__(short_name, version, bounding_box, temporal, count)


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
    reloj = _Reloj()
    monkeypatch.setattr(fetch, "_reloj_cmr", reloj)
    fetch.reiniciar_ventana()
    fetch.limpiar_fallas()
    fetch.reiniciar_plazo_cmr()
    fetch.reiniciar_respaldos_lance()
    fetch._CMR_SEARCH_DOWN = False
    yield reloj
    fetch.reiniciar_ventana()
    fetch.limpiar_fallas()
    fetch.reiniciar_plazo_cmr()
    fetch.reiniciar_respaldos_lance()
    fetch._CMR_SEARCH_DOWN = False


def _s(d):
    return d.strftime("%Y-%m-%d")


def _por_ventana(monkeypatch, cmr, producto, dias):
    monkeypatch.setattr(fetch.earthaccess, "search_data", cmr)
    assert fetch.configurar_ventana(dias, ahora=_hoy() + timedelta(hours=6))
    return {_s(d): _urs(fetch.search_granules(producto, LAT, LON, R, d)) for d in dias}


def _catalogo_nrt(dias, con_std):
    """MODIS Terra: NRT con 02:10 y 13:10 cada día; Standard sólo con 02:10 (a medias) en los días `con_std`."""
    cat = {("MOD021KM", "6.1"): [], ("MOD021KM", "6.1NRT"): []}
    for d in dias:
        cat[("MOD021KM", "6.1NRT")] += _pasadas("MOD021KM", d, ["02:10", "13:10"], ".nrt")
        if d in con_std:
            cat[("MOD021KM", "6.1")] += _pasadas("MOD021KM", d, ["02:10"], ".std")
    return cat


# ---------------------------------------------------------------- R7FS-101

def test_plazo_agotado_en_la_etapa_nrt_conserva_el_standard(monkeypatch, _limpio):
    """La consulta Standard de la ventana gasta todo el plazo «antiguo»; la etapa NRT ya no sale a la red. Los días con
    Standard lo conservan (con falla de complemento); los días sin Standard quedan sin plazo, como antes."""
    dias = [_hoy() - timedelta(days=k) for k in (6, 5, 4, 3, 2)]
    con_std = dias[:3]
    cmr = CMRConCosto(_catalogo_nrt(dias, con_std), _limpio,
                      lambda sn, v, t: fetch.CMR_PLAZO_S["antiguo"] + 1 if v == "6.1" else 1.0)
    out = _por_ventana(monkeypatch, cmr, "MODIS_TERRA_L1B", dias)
    for d in con_std:
        assert out[_s(d)] == [f"MOD021KM.std.{d:%Y%j}.0210"], out   # antes: [] (el Standard recibido se botaba)
    for d in dias[3:]:
        assert out[_s(d)] == [], out
    assert len(cmr.llamadas) == 1, cmr.llamadas   # sin plazo, nada más sale a la red
    fallas = fetch.fallas_de_cobertura()
    por_fecha = {f["fecha"]: f["motivo"] for f in fallas}
    for d in con_std:
        assert "complemento NRT" in por_fecha[_s(d)] and "SEARCH_SIN_PLAZO" in por_fecha[_s(d)], por_fecha
    for d in dias[3:]:
        assert "SEARCH_SIN_PLAZO" in por_fecha[_s(d)], por_fecha
    assert len(fallas) == len(dias), fallas


def test_503_en_la_etapa_nrt_da_la_misma_lista_que_por_dia(monkeypatch, _limpio):
    """Un 503 en la consulta NRT de la ventana (y sólo en esa): cada día se completa por día y la lista es la misma que
    da la búsqueda por día. Control: la búsqueda por día sin fallas."""
    dias = [_hoy() - timedelta(days=k) for k in (6, 5, 4, 3, 2)]
    cat = _catalogo_nrt(dias, dias[:3])
    por_dia = {}
    for d in dias:
        fetch.reiniciar_ventana()
        monkeypatch.setattr(fetch.earthaccess, "search_data", FakeCMR(cat))
        por_dia[_s(d)] = _urs(fetch.search_granules("MODIS_TERRA_L1B", LAT, LON, R, d))
    fetch.reiniciar_ventana()
    fetch.limpiar_fallas()

    def falla_ventana_nrt(sn, v, t):
        if v == "6.1NRT" and t[0] != t[1]:
            raise RuntimeError("HTTP 503 Service Unavailable (CMR simulado)")

    cmr = CMRConCosto(cat, _limpio, lambda sn, v, t: 1.0, fallar=falla_ventana_nrt)
    out = _por_ventana(monkeypatch, cmr, "MODIS_TERRA_L1B", dias)
    assert out == por_dia
    d = dias[0]
    assert out[_s(d)] == [f"MOD021KM.std.{d:%Y%j}.0210", f"MOD021KM.nrt.{d:%Y%j}.1310"], out
    # El Standard ya recibido no se vuelve a pedir: los días con Standard no tienen consulta Standard por día (antes, 1
    # por día); los días sin Standard sí van por día, como antes.
    std_por_dia = {t[0] for sn, v, t in cmr.llamadas if v == "6.1" and t[0] == t[1]}
    assert std_por_dia == {_s(d) for d in dias[3:]}, cmr.llamadas
    assert fetch.fallas_de_cobertura() == []


def test_503_en_una_version_standard_posterior_no_pierde_el_complemento(monkeypatch, _limpio):
    """Hallazgo V1 del verificador limpio de S207: NOAA-20 tiene tres versiones Standard. Si la ventana de la versión 2
    falla, los días que la 2.1 ya resolvió no llegan a la etapa NRT: tienen que pedir su complemento por día (en main
    lo hacían porque toda la ventana caía a la búsqueda por día). Control: los días sin Standard van por día."""
    dias = [_hoy() - timedelta(days=k) for k in (6, 5, 4, 3, 2)]
    d0 = dias[0]
    cat = {("VJ102IMG", "2.1"): _pasadas("VJ102IMG", d0, ["02:10"], ".std"),
           ("VJ102IMG", "2"): [], ("VJ102IMG", "1"): [],
           ("VJ102IMG_NRT", "2.1"): [g for d in dias for g in _pasadas("VJ102IMG_NRT", d, ["02:10", "13:10"], ".nrt")],
           ("VJ102IMG_NRT", "2"): []}

    def falla_v2(sn, v, t):
        if sn == "VJ102IMG" and v == "2" and t[0] != t[1]:
            raise RuntimeError("HTTP 503 Service Unavailable (CMR simulado)")

    cmr = CMRConCosto(cat, _limpio, lambda sn, v, t: 1.0, fallar=falla_v2)
    out = _por_ventana(monkeypatch, cmr, "VIIRS_NOAA20_L1B", dias)
    assert out[_s(d0)] == [f"VJ102IMG.std.{d0:%Y%j}.0210", f"VJ102IMG_NRT.nrt.{d0:%Y%j}.1310"], out
    for d in dias[1:]:
        assert out[_s(d)] == [f"VJ102IMG_NRT.nrt.{d:%Y%j}.0210", f"VJ102IMG_NRT.nrt.{d:%Y%j}.1310"], out
    assert fetch.fallas_de_cobertura() == []


# ---------------------------------------------------------------- R7VS-101

def _catalogo_barrido(dias, sin_std):
    cat = {("MOD021KM", "6.1"): [], ("MOD021KM", "6.1NRT"): [],
           ("MYD021KM", "6.1"): [], ("MYD021KM", "6.1NRT"): []}
    for sn in ("MOD021KM", "MYD021KM"):
        for d in dias:
            if d in sin_std:
                cat[(sn, "6.1NRT")] += _pasadas(sn, d, ["03:00"], ".nrt")
            else:
                cat[(sn, "6.1")] += _pasadas(sn, d, ["03:00"], ".std")
    return cat


def test_barrido_con_plazo_agotado_sigue_la_ventana_en_los_dias_viejos(monkeypatch, _limpio):
    """Barrido de huecos: días 30 a 9. La consulta Standard de MODIS Terra agota la bolsa «antiguo». Los días 11 a 30
    no tienen plazo: siguen por ventana (antes: uno por uno). Los días 9 y 10 sí lo tienen: quedan como falla, sin red.
    Aqua, segundo producto, llega con la bolsa agotada y también va por ventana en sus días viejos."""
    dias = [_hoy() - timedelta(days=k) for k in range(30, 8, -1)]
    viejos = [d for d in dias if (_hoy() - d).days > fetch.LANCE_DIAS]
    con_plazo = [d for d in dias if d not in viejos]
    assert len(con_plazo) == 2 and len(viejos) == 20
    sin_std = [dias[-5], dias[-4]] + con_plazo   # días 13 y 12 sólo en NRT (llegan por la etapa NRT de la ventana)
    cmr = CMRConCosto(_catalogo_barrido(dias, sin_std), _limpio,
                      lambda sn, v, t: fetch.CMR_PLAZO_S["antiguo"] + 1)
    monkeypatch.setattr(fetch.earthaccess, "search_data", cmr)
    assert fetch.configurar_ventana(dias, ahora=_hoy() + timedelta(hours=6))
    out = {}
    for p in ("MODIS_TERRA_L1B", "MODIS_AQUA_L1B"):
        for d in dias:
            out[(p, _s(d))] = _urs(fetch.search_granules(p, LAT, LON, R, d))
    for p, sn in (("MODIS_TERRA_L1B", "MOD021KM"), ("MODIS_AQUA_L1B", "MYD021KM")):
        for d in viejos:
            tipo = ".nrt" if d in sin_std else ".std"
            assert out[(p, _s(d))] == [f"{sn}{tipo}.{d:%Y%j}.0300"], (p, _s(d), out[(p, _s(d))])
        for d in con_plazo:
            assert out[(p, _s(d))] == [], (p, _s(d))
    # Ninguna consulta de un solo día: todo lo viejo salió por ventana.
    assert all(t[0] != t[1] for _, _, t in cmr.llamadas), cmr.llamadas
    assert len(cmr.llamadas) <= 6, cmr.llamadas
    por = {(f["producto"], f["fecha"]) for f in fetch.fallas_de_cobertura()}
    assert por == {(p, _s(d)) for p in ("MODIS_TERRA_L1B", "MODIS_AQUA_L1B") for d in con_plazo}, por


def test_barrido_con_plazo_holgado_igual_que_antes(monkeypatch, _limpio):
    """Control: con CMR rápido nada cambia (ventana entera, ninguna falla)."""
    dias = [_hoy() - timedelta(days=k) for k in range(30, 8, -1)]
    con_plazo = [d for d in dias if (_hoy() - d).days <= fetch.LANCE_DIAS]
    cmr = CMRConCosto(_catalogo_barrido(dias, con_plazo), _limpio, lambda sn, v, t: 1.0)
    out = _por_ventana(monkeypatch, cmr, "MODIS_TERRA_L1B", dias)
    assert all(len(v) == 1 for v in out.values()), out
    assert fetch.fallas_de_cobertura() == []
    assert all(t[0] != t[1] for _, _, t in cmr.llamadas), cmr.llamadas


# ---------------------------------------------------------------- R7FS-102

@pytest.fixture
def lance(monkeypatch):
    estado = {"congelado": False, "caido": False, "consultas": []}

    def consultar(short_name, bbox, fecha):
        estado["consultas"].append((short_name, fecha))
        if estado["caido"]:
            raise L.LanceNoResponde("presupuesto de 600 s agotado (simulado)")
        return []

    monkeypatch.setattr(fetch, "_buscar_en_cmr", lambda *a, **k: [])
    monkeypatch.setattr(L, "consultar", consultar)
    monkeypatch.setattr(L, "catalogo_congelado", lambda: estado["congelado"])
    monkeypatch.setattr(L, "catalogo_incompleto", lambda s, v, f: False)
    monkeypatch.delenv("VRP_LANCE_RESPALDO", raising=False)
    return estado


def test_cmr_congelado_y_lance_sin_respuesta_deja_falla(lance):
    lance["congelado"], lance["caido"] = True, True
    n = len(fetch.fallas_de_cobertura())
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    assert lance["consultas"], "LANCE no se consultó"
    fallas = fetch.fallas_de_cobertura()[n:]
    assert len(fallas) == 1 and fallas[0]["etapa"] == "busqueda" and "LANCE" in fallas[0]["motivo"], fallas


def test_cmr_congelado_y_lance_vacio_no_deja_falla(lance):
    """Control: LANCE respondió (vacío): el día se midió."""
    lance["congelado"] = True
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    assert lance["consultas"] and fetch.fallas_de_cobertura() == []


def test_cmr_sano_no_consulta_lance_ni_deja_falla(lance):
    """Control: CMR sano y completo; LANCE caído no importa porque no se consulta."""
    lance["caido"] = True
    assert fetch.search_granules("VIIRS_NOAA20_L1B", LAT, LON, R, _hoy()) == []
    assert lance["consultas"] == [] and fetch.fallas_de_cobertura() == []
