"""S236. Una toma NHI que falla corrida tras corrida deja rastro en su serie y avisa antes de perderse.

POR QUÉ: `errores_ultima_corrida` se sobrescribe en cada corrida y el flujo diario sólo mira 15 días atrás. Una toma
que falla hasta salir de la ventana desaparecía sin huella (12 tomas de 2026 en Láscar y Chillán, auditoría S235).
"""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
UTC = dt.timezone.utc
ID = "S2A_19HBS_20240202_0_L1C"


class _Item:
    def __init__(self, i):
        self.id = i


def _area():
    return {"id": "prueba", "nombre": "P", "volcan": "Prueba", "tesela": "19HBS", "lat": -39.4, "lon": -71.9,
            "radio_m": 100, "recorte_m": 200, "desde": "2024-01-01"}


def _fila(i, plataforma="sentinel-2a"):
    return {"id": i, "fecha_utc": "2024-02-02T14:43:55Z", "plataforma": plataforma, "tesela": "19HBS",
            "area_completa": True, "sensor": "S2"}


def _correr(tmp_path, monkeypatch, ids, resultado):
    from swir import laboratorio_nhi as lab
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: [_Item(i) for i in ids])

    def leer(item, areas, cache, carpetas, cliente=None):
        r = resultado(item.id)
        if isinstance(r, Exception):
            raise r
        return {a["id"]: r for a in areas}
    monkeypatch.setattr(lab, "procesar_toma_con_reintentos", leer)
    lab.correr_grupo([_area()], "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    return json.loads((tmp_path / "data/laboratorio_nhi/prueba/serie.json").read_text(encoding="utf-8"))


def _roto(i):
    return RuntimeError("HTTP 404")


def test_la_toma_que_falla_queda_anotada_y_conserva_la_primera_fecha(tmp_path, monkeypatch):
    s = _correr(tmp_path, monkeypatch, [ID], _roto)
    f = s["tomas_fallidas"][ID]
    assert f["veces"] == 1 and "404" in f["error"] and f["primera_utc"] == f["ultima_utc"]
    ruta = tmp_path / "data/laboratorio_nhi/prueba/serie.json"
    s["tomas_fallidas"][ID].update(primera_utc="2024-02-03T12:00:00Z", ultima_utc="2024-02-03T12:00:00Z")
    ruta.write_text(json.dumps(s), encoding="utf-8")
    f = _correr(tmp_path, monkeypatch, [ID], _roto)["tomas_fallidas"][ID]
    assert f["veces"] == 2 and f["primera_utc"] == "2024-02-03T12:00:00Z" and f["ultima_utc"] > "2024-02-03T12:00:00Z"


def test_el_rastro_sigue_cuando_la_toma_sale_de_la_ventana(tmp_path, monkeypatch):
    _correr(tmp_path, monkeypatch, [ID], _roto)
    s = _correr(tmp_path, monkeypatch, [], _roto)
    assert s["errores_ultima_corrida"] == [] and s["tomas_fallidas"][ID]["veces"] == 1


def test_se_borra_al_leerla_bien(tmp_path, monkeypatch):
    _correr(tmp_path, monkeypatch, [ID], _roto)
    s = _correr(tmp_path, monkeypatch, [ID], _fila)
    assert [t["id"] for t in s["tomas"]] == [ID] and s["tomas_fallidas"] == {}


def test_se_borra_si_otra_version_del_mismo_paso_quedo_en_la_serie(tmp_path, monkeypatch):
    _correr(tmp_path, monkeypatch, [ID], _roto)
    s = _correr(tmp_path, monkeypatch, [ID.replace("_0_", "_1_")], _fila)
    assert s["tomas_fallidas"] == {}


def test_no_se_borra_por_otra_plataforma_del_mismo_dia(tmp_path, monkeypatch):
    _correr(tmp_path, monkeypatch, [ID], _roto)
    s = _correr(tmp_path, monkeypatch, [ID.replace("S2A", "S2B")], lambda i: _fila(i, "sentinel-2b"))
    assert list(s["tomas_fallidas"]) == [ID]


def test_no_se_borra_si_la_otra_version_no_cubre_el_area(tmp_path, monkeypatch):
    _correr(tmp_path, monkeypatch, [ID], _roto)
    s = _correr(tmp_path, monkeypatch, [ID.replace("_0_", "_1_")], lambda i: {**_fila(i), "area_completa": False})
    assert list(s["tomas_fallidas"]) == [ID]


def test_se_borra_si_se_leyo_bien_pero_no_cubre_el_area(tmp_path, monkeypatch):
    _correr(tmp_path, monkeypatch, [ID], _roto)
    s = _correr(tmp_path, monkeypatch, [ID], lambda i: {**_fila(i), "area_completa": False})
    assert s["tomas"] == [] and s["tomas_fallidas"] == {}


def test_paso_de_landsat_rt_reemplazado_por_t1():
    from swir import laboratorio_nhi as lab
    assert lab.paso_de_id("LC09_L1TP_232087_20240122_20240122_02_RT") == ("2024-01-22", "landsat-9")
    assert lab.paso_de_id("LC08_L1TP_232087_20240122_20240122_02_T1") == ("2024-01-22", "landsat-8")
    assert lab.paso_de_id(ID) == ("2024-02-02", "sentinel-2a")


def test_una_busqueda_caida_no_es_una_toma(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    monkeypatch.setattr(lab, "buscar_landsat", lambda *a: (_ for _ in ()).throw(RuntimeError("503")))
    lab.correr_grupo([_area()], "2024-01-01", "2024-03-01", raiz=tmp_path, sensores=("landsat",), cliente=object())
    s = json.loads((tmp_path / "data/laboratorio_nhi/prueba/serie.json").read_text(encoding="utf-8"))
    assert s["tomas_fallidas"] == {} and s["errores_ultima_corrida"][0][0] == "busqueda-landsat"


# ── Aviso (swir/frescura_nhi.py) ──
AHORA = dt.datetime(2026, 12, 24, 16, tzinfo=UTC)


def _con_fallida(tmp_path, primera, ultima):
    d = tmp_path / "data/laboratorio_nhi/a1"
    d.mkdir(parents=True, exist_ok=True)
    (d / "serie.json").write_text(json.dumps({"tomas": [{"fecha_utc": "2026-12-23T14:40:00Z"}], "tomas_fallidas": {
        ID: {"primera_utc": primera, "ultima_utc": ultima, "veces": 6, "error": "HTTP 404"}}}), encoding="utf-8")


@pytest.mark.parametrize("primera,ultima,avisa,perdida", [
    ("2026-12-23T12:00:00Z", "2026-12-24T12:00:00Z", False, False),     # falla pasajera
    ("2026-12-19T12:00:00Z", "2026-12-24T12:00:00Z", True, False),      # 5 días, todavía recuperable
    ("2026-12-01T12:00:00Z", "2026-12-15T12:00:00Z", False, True),      # salió de la ventana: rastro, sin rojo eterno
])
def test_aviso_de_toma_que_sigue_fallando(tmp_path, primera, ultima, avisa, perdida):
    from swir import frescura_nhi as fr
    _con_fallida(tmp_path, primera, ultima)
    siguen, perdidas = fr.fallidas([{"id": "a1"}], tmp_path, AHORA, 5)
    assert (len(siguen), len(perdidas)) == (int(avisa), int(perdida))
    assert all(ID in x and "a1" in x for x in siguen + perdidas)


def test_main_queda_rojo_por_una_toma_que_sigue_fallando(tmp_path, monkeypatch, capsys):
    from swir import frescura_nhi as fr
    ahora = dt.datetime.now(UTC)
    f = lambda d: (ahora - dt.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cfg = {"frescura": {"max_dias_s2": 99999, "max_dias_toma_fallando": 5}, "areas": [{"id": "a1", "volcan": "X"}]}
    monkeypatch.setattr(fr, "leer_config", lambda: cfg)
    monkeypatch.setattr(fr, "RAIZ", tmp_path)
    _con_fallida(tmp_path, f(6), f(0))
    assert fr.main([]) == 1 and "::error::" in capsys.readouterr().out
    _con_fallida(tmp_path, f(30), f(16))
    assert fr.main([]) == 0 and "::warning::" in capsys.readouterr().out


def test_la_configuracion_trae_el_plazo_dentro_de_la_ventana_diaria():
    from swir import frescura_nhi as fr
    assert 1 <= fr.leer_config()["frescura"]["max_dias_toma_fallando"] < 15 - fr.DIAS_SIN_REINTENTO


def test_el_flujo_corre_estas_pruebas_antes_de_procesar():
    y = (RAIZ / ".github/workflows/laboratorio-nhi.yml").read_text(encoding="utf-8")
    assert "tests/test_lab_nhi_tomas_fallidas_s236.py" in y
