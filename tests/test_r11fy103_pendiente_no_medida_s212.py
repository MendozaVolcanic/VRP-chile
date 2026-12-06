# -*- coding: utf-8 -*-
"""S212 (auditoría de Codex, ronda 11, R11FY-103 y R11FY-V201; CONFIRMADOS por el verificador Claude limpio en gravedad
2, D:\\codex-vrp\\_salida\\ronda11\\fy_r11_verificacion\\VEREDICTO.md; acta de la ronda 11, decisión 2).

EL FENÓMENO. Cuando el NRT no puede bajar o leer una pasada, `scripts/cobertura_publicada.py` la deja en
data/cobertura/<volcán>.json y el tablero la muestra como «no medida», distinta de «sin anomalía». El aviso debe durar
hasta que la pasada se mida de verdad (una corrida la baja y la procesa) o hasta que su record aparezca.

EL DEFECTO. El aviso se borraba sin que la pasada se midiera, por dos caminos:
  R11FY-103: una corrida posterior cuya búsqueda falló en parte (cae el complemento NRT de CMR) y que además no pudo
             bajar OTRA pasada reemplazaba la lista de pendientes por la suya: la primera pasada desaparecía.
  R11FY-V201: una corrida «limpia» cuyo catálogo no listó la pasada pendiente (CMR con huecos) la borraba y además
             cerraba el día como medido entero.
En los dos casos la corrida no vio la pasada, así que no pudo medirla.

EL ARREGLO. Cada búsqueda anota qué pasadas ofreció el catálogo (`ofrecidas`, minutos de los L1B que devolvió,
pipeline/fetch.py). Una pasada pendiente sólo se da por medida si la búsqueda respondió bien y la ofreció, y la corrida no
la volvió a perder; si la búsqueda falló, o no la ofreció, sigue pendiente, y un día con una pasada pendiente no se
cierra. Sin `ofrecidas` (cobertura de antes de este cambio) una búsqueda que respondió bien vale como hoy.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Las pruebas de los dos defectos caen con main
7170d4eb7 (la pasada 06:50 desaparece). (2) ¿Y si no hubiera nada que encontrar? Los controles exigen que una corrida
que SÍ ofreció y midió la pasada la borre y cierre el día, y que sin `ofrecidas` todo siga como antes.
"""
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location("cobertura_publicada_s212", ROOT / "scripts" / "cobertura_publicada.py")
cp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cp)

UTC = timezone.utc
AHORA = datetime(2026, 11, 29, 21, 0, tzinfo=UTC)
F, P = "2026-11-20", "MODIS_AQUA"
M1, M2 = "2026-11-20 06:50", "2026-11-20 07:30"
ANTES_DEL_CIERRE = "2026-11-21T01:00:00Z"
TRAS_EL_CIERRE = "2026-11-22T04:00:00Z"


def _cob(busquedas=(), fallas=()):
    return {"busquedas": list(busquedas), "fallas": list(fallas), "incidencias": [],
            "generado_utc": "2026-11-29T20:43:00Z"}


def _b(ok, utc, ofrecidas="sin_clave"):
    b = {"volcan": "Lascar", "fecha": F, "plataforma": P, "ok": ok, "utc": utc}
    if ofrecidas != "sin_clave":
        b["ofrecidas"] = ofrecidas
    return b


def _fb():
    return {"volcan": "Lascar", "fecha": F, "plataforma": P, "etapa": "busqueda", "producto": "X", "motivo": "m"}


def _fd(minuto):
    return {"volcan": "Lascar", "fecha": F, "plataforma": P, "etapa": "descarga", "producto": "X", "motivo": "m",
            "pasada": minuto}


def _act(estado, cob, records=None):
    return cp.actualizar(estado, cob, "Lascar", AHORA, records=records)


def _pendiente_m1():
    """Corrida 1, antes del cierre del día: el catálogo ofreció 06:50 y su descarga falló."""
    e = _act(None, _cob([_b(True, ANTES_DEL_CIERRE, [M1])], [_fd(M1)]))
    assert _minutos(e) == [M1] and e["dias_cerrados"] == {}
    return e


def _minutos(e):
    return [p["minuto"] for it in e["no_medidas"] for p in it["pasadas"]]


# ── R11FY-103: una búsqueda que falló no borra lo que no vio ───────────────────────────────────────────────────────

def test_103_busqueda_fallida_con_otra_pasada_perdida_conserva_la_primera():
    e = _act(_pendiente_m1(), _cob([_b(False, "2026-11-21T02:00:00Z", None)], [_fb(), _fd(M2)]))
    assert sorted(_minutos(e)) == [M1, M2], e["no_medidas"]


def test_103_sin_clave_ofrecidas_tambien_conserva_si_la_busqueda_fallo():
    # Una cobertura de antes de este cambio: la búsqueda falló, nada dice que la corrida haya visto 06:50.
    e = _act(_pendiente_m1(), _cob([_b(False, "2026-11-21T02:00:00Z")], [_fb(), _fd(M2)]))
    assert sorted(_minutos(e)) == [M1, M2], e["no_medidas"]


def test_103_busqueda_ok_que_ofrecio_y_midio_la_primera_deja_sola_la_nueva():
    # Control: la corrida vio 06:50, la bajó bien (no está en sus fallas) y perdió 07:30.
    e = _act(_pendiente_m1(), _cob([_b(True, "2026-11-21T02:00:00Z", [M1, M2])], [_fd(M2)]))
    assert _minutos(e) == [M2], e["no_medidas"]


def test_103_busqueda_ok_que_no_ofrecio_la_primera_la_conserva():
    e = _act(_pendiente_m1(), _cob([_b(True, "2026-11-21T02:00:00Z", [M2])], [_fd(M2)]))
    assert sorted(_minutos(e)) == [M1, M2], e["no_medidas"]


# ── R11FY-V201: una corrida limpia que no vio la pasada no la borra ni cierra el día ───────────────────────────────

def test_v201_corrida_limpia_sin_la_pasada_en_el_catalogo_la_conserva_y_no_cierra_el_dia():
    e = _act(_pendiente_m1(), _cob([_b(True, TRAS_EL_CIERRE, [M2])]))
    assert _minutos(e) == [M1], e["no_medidas"]
    assert e["dias_cerrados"] == {}, "un día con una pasada sin medir no está medido entero"


def test_v201_catalogo_vacio_tampoco_borra_la_pendiente():
    e = _act(_pendiente_m1(), _cob([_b(True, TRAS_EL_CIERRE, [])]))
    assert _minutos(e) == [M1] and e["dias_cerrados"] == {}


def test_v201_control_corrida_limpia_que_ofrecio_la_pasada_la_borra_y_cierra():
    e = _act(_pendiente_m1(), _cob([_b(True, TRAS_EL_CIERRE, [M1, M2])]))
    assert e["no_medidas"] == [] and e["dias_cerrados"] == {F: [P]}, e


def test_v201_control_sin_clave_ofrecidas_vale_como_antes():
    e = _act(_pendiente_m1(), _cob([_b(True, TRAS_EL_CIERRE)]))
    assert e["no_medidas"] == [] and e["dias_cerrados"] == {F: [P]}, e


def test_v201_la_pendiente_conservada_se_borra_cuando_aparece_su_record():
    e = _act(_pendiente_m1(), _cob([_b(True, TRAS_EL_CIERRE, [M2])]))
    e = _act(e, _cob(), records=[{"sensor": P, "datetime_utc": M1}])
    assert e["no_medidas"] == [], e


def test_v201_sobre_dia_cerrado_la_corrida_limpia_que_no_la_ofrecio_no_la_borra():
    # Día cerrado (S210, R9FW-103): una pasada que NASA publicó tarde falló al bajarse; la corrida limpia siguiente no
    # la tiene en su catálogo.
    e = _act(None, _cob([_b(True, TRAS_EL_CIERRE, [])]))
    assert e["dias_cerrados"] == {F: [P]}
    e = _act(e, _cob([_b(True, "2026-11-29T20:43:00Z", [M1])], [_fd(M1)]))
    assert _minutos(e) == [M1]
    e = _act(e, _cob([_b(True, "2026-11-29T22:43:00Z", [])]))
    assert _minutos(e) == [M1], e["no_medidas"]
    e = _act(e, _cob([_b(True, "2026-11-29T23:43:00Z", [M1])]))
    assert e["no_medidas"] == [] and e["dias_cerrados"] == {F: [P]}, e


def test_dos_busquedas_del_mismo_dia_suman_lo_ofrecido():
    # El NRT puede buscar dos veces la misma plataforma y día en una corrida: lo ofrecido es la unión.
    e = _act(_pendiente_m1(), _cob([_b(True, TRAS_EL_CIERRE, [M2]), _b(True, TRAS_EL_CIERRE, [M1])]))
    assert e["no_medidas"] == [], e


def test_si_una_busqueda_del_dia_no_dice_que_ofrecio_vale_como_antes():
    e = _act(_pendiente_m1(), _cob([_b(True, TRAS_EL_CIERRE, [M2]), _b(True, TRAS_EL_CIERRE)]))
    assert e["no_medidas"] == [], e


# ── pipeline/fetch.py anota lo que ofreció el catálogo ─────────────────────────────────────────────────────────────

_spec_rp = importlib.util.spec_from_file_location("run_pipeline_s212", ROOT / "scripts" / "run_pipeline.py")
rp = importlib.util.module_from_spec(_spec_rp)
_spec_rp.loader.exec_module(rp)
fetch = rp.fetch
PASADO = "2026-10-18"


def _red_prohibida(*a, **k):
    raise AssertionError("una prueba no puede tocar NASA (ni auth con el netrc local, A71)")


def _gran(t):
    d = datetime.strptime(t[:16], "%Y-%m-%dT%H:%M")
    ur = "MOD021KM.A%04d%03d.%02d%02d.061.falso.hdf" % (d.year, d.timetuple().tm_yday, d.hour, d.minute)
    return {"umm": {"TemporalExtent": {"RangeDateTime": {"BeginningDateTime": t, "EndingDateTime": t}},
                    "GranuleUR": ur}}


@pytest.fixture
def _fetch_limpio(monkeypatch, tmp_path):
    monkeypatch.setattr(fetch, "auth", lambda: None)
    monkeypatch.setattr(fetch.earthaccess, "login", _red_prohibida)
    monkeypatch.setattr(fetch.earthaccess, "search_data", _red_prohibida)
    monkeypatch.setattr(fetch.earthaccess, "download", _red_prohibida)
    monkeypatch.setattr(fetch, "_diag", lambda *a, **k: None)
    monkeypatch.setattr(fetch, "_filter_nighttime_granules", lambda g, lat, lon, **k: g)
    monkeypatch.setattr(fetch, "download_granules", lambda gs, d: [Path(d) / ("falso_%d" % i) for i in range(len(gs))])
    monkeypatch.setattr(rp, "TMP_DIR", tmp_path / "tmp")
    monkeypatch.setenv("VRP_BUSQUEDA_VENTANA", "0")
    for v in ("VRP_VENTANA_BUSQUEDA", "VRP_CACHE_BUSQUEDA_DIR", "VRP_CONSERVAR_GRANULOS",
              "GITHUB_STEP_SUMMARY", "GITHUB_ACTIONS"):
        monkeypatch.delenv(v, raising=False)
    fetch.reiniciar_ventana()
    fetch.limpiar_fallas()
    yield
    fetch.reiniciar_ventana()
    fetch.limpiar_fallas()


def _correr(monkeypatch, capsys, tmp_path, buscador):
    monkeypatch.setattr(fetch.earthaccess, "search_data", buscador)
    ruta = tmp_path / "cob.json"
    monkeypatch.setattr(sys, "argv", ["run_pipeline.py", "--volcano", "Lascar", "--date", PASADO,
                                      "--cobertura-json", str(ruta)])
    with pytest.raises(SystemExit):
        rp.main()
    capsys.readouterr()
    return json.loads(ruta.read_text(encoding="utf-8"))


def test_fetch_anota_las_pasadas_que_ofrecio_el_catalogo(_fetch_limpio, monkeypatch, capsys, tmp_path):
    cob = _correr(monkeypatch, capsys, tmp_path,
                  lambda **kw: [_gran(PASADO + "T05:35:00Z"), _gran(PASADO + "T07:10:00Z")])
    modis = [b for b in cob["busquedas"] if b["plataforma"].startswith("MODIS")]
    assert modis and all(b["ok"] for b in modis)
    assert all(b.get("ofrecidas") == [PASADO + " 05:35", PASADO + " 07:10"] for b in modis), modis


def test_fetch_busqueda_vacia_anota_lista_vacia(_fetch_limpio, monkeypatch, capsys, tmp_path):
    cob = _correr(monkeypatch, capsys, tmp_path, lambda **kw: [])
    assert cob["busquedas"] and all(b["ok"] and b.get("ofrecidas") == [] for b in cob["busquedas"]), cob["busquedas"]


def test_fetch_busqueda_caida_no_dice_que_ofrecio(_fetch_limpio, monkeypatch, capsys, tmp_path):
    def caido(**kw):
        from requests.exceptions import ReadTimeout
        raise ReadTimeout("simulado")
    cob = _correr(monkeypatch, capsys, tmp_path, caido)
    assert cob["busquedas"] and all(not b["ok"] and b.get("ofrecidas") is None for b in cob["busquedas"]), \
        cob["busquedas"]


# ── Verificador limpio de S212 (D1 y D4): lo que las primeras pruebas dejaban pasar ───────────────────────────────

def _inc_sin_minuto():
    # La incidencia agregada `sin_geolocalizacion` de pipeline/fetch.py («N de M L1B») no dice qué pasada es.
    return {"volcan": "Lascar", "fecha": F, "plataforma": P, "tipo": "sin_geolocalizacion", "pasada": None,
            "detalle": "1 de 1 L1B"}


def test_d1_una_falla_sin_minuto_no_da_por_vista_la_pendiente():
    # R1: 06:50 no se bajó. R2: el catálogo la ofrece, pero falta su geolocalización y la incidencia no dice cuál:
    # no se sabe si la que falló fue 06:50, así que 06:50 no se da por medida. R3: una corrida limpia cuyo catálogo ya
    # no la lista tampoco la borra.
    e = _pendiente_m1()
    cob = _cob([_b(True, "2026-11-21T02:00:00Z", [M1])])
    cob["incidencias"] = [_inc_sin_minuto()]
    e = _act(e, cob)
    assert M1 in _minutos(e), e["no_medidas"]
    e = _act(e, _cob([_b(True, TRAS_EL_CIERRE, [M2])]))
    assert _minutos(e) == [M1] and e["dias_cerrados"] == {}, e


def test_dos_busquedas_del_mismo_dia_suman_lo_ofrecido_en_cualquier_orden():
    e = _act(_pendiente_m1(), _cob([_b(True, TRAS_EL_CIERRE, [M1]), _b(True, TRAS_EL_CIERRE, [M2])]))
    assert e["no_medidas"] == [], e


def test_una_pendiente_sin_minuto_se_borra_con_la_corrida_limpia_como_siempre():
    # Regla de antes, sin cambio: una pendiente sin minuto no se puede buscar en `ofrecidas` y la borra una corrida
    # que respondió limpia.
    cob = _cob([_b(True, ANTES_DEL_CIERRE, [M1])])
    cob["incidencias"] = [_inc_sin_minuto()]
    e = _act(None, cob)
    assert [p["minuto"] for it in e["no_medidas"] for p in it["pasadas"]] == [None], e["no_medidas"]
    e = _act(e, _cob([_b(True, TRAS_EL_CIERRE, [])]))
    assert e["no_medidas"] == [] and e["dias_cerrados"] == {F: [P]}, e


def test_fetch_ofrecidas_es_lo_del_catalogo_antes_del_filtro_nocturno(_fetch_limpio, monkeypatch, capsys, tmp_path):
    # El filtro nocturno saca la pasada de las 15:10, pero el catálogo la ofreció. El filtro se fuerza en todas las
    # plataformas (pipeline.diurno decide cuáles lo usan; MODIS de día se abrió con D-10).
    import pipeline.diurno as diurno
    monkeypatch.setattr(diurno, "aplica_filtro_nocturno", lambda *a, **k: True)
    monkeypatch.setattr(fetch, "_filter_nighttime_granules",
                        lambda g, lat, lon, **k: [x for x in g if ".1510." not in x["umm"]["GranuleUR"]])
    cob = _correr(monkeypatch, capsys, tmp_path,
                  lambda **kw: [_gran(PASADO + "T05:35:00Z"), _gran(PASADO + "T15:10:00Z")])
    modis = [b for b in cob["busquedas"] if b["plataforma"].startswith("MODIS")]
    assert modis and all(b.get("ofrecidas") == [PASADO + " 05:35", PASADO + " 15:10"] for b in modis), modis


def test_fetch_ofrecidas_incluye_la_pasada_sin_geolocalizacion(_fetch_limpio, monkeypatch, capsys, tmp_path):
    # La búsqueda de geolocalización (MOD03/MYD03/VNP03...) sólo devuelve la de las 05:35: la de las 07:10 se ofreció
    # igual y queda en `ofrecidas` (la incidencia sin geolocalización la deja pendiente por D1).
    def buscador(**kw):
        nombre = str(kw.get("short_name", ""))
        if "03" in nombre and "021" not in nombre:
            return [_gran(PASADO + "T05:35:00Z")]
        return [_gran(PASADO + "T05:35:00Z"), _gran(PASADO + "T07:10:00Z")]
    cob = _correr(monkeypatch, capsys, tmp_path, buscador)
    modis = [b for b in cob["busquedas"] if b["plataforma"].startswith("MODIS")]
    assert modis and all(b.get("ofrecidas") == [PASADO + " 05:35", PASADO + " 07:10"] for b in modis), modis
