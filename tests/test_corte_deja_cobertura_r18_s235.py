# -*- coding: utf-8 -*-
"""S235 (auditoría externa con Codex, ronda 18, A-05 y A-06; V18-A1-703 del verificador limpio).

POR QUÉ. Cuando NASA rechaza una descarga (401) y ese servidor no había entregado nada antes, la corrida se corta. Las
pasadas ya bajadas de ese día no alcanzan a procesarse y la rechazada tampoco, pero la cobertura se escribía sólo al
terminar bien: no quedaba escrito que no se miraron y el tablero mostraba el día sin anomalía. El corte sigue saliendo
en rojo; lo que cambia es que deja dicho qué no se midió.

QUÉ EXIGE. (1) fetch: la pasada rechazada, las siguientes de su plataforma y las ya bajadas de las otras quedan como
fallas con su minuto. (2) run_pipeline: escribe el cobertura.json y vuelve a lanzar el error; del día cortado sólo van
las búsquedas de las plataformas con fallas (las demás no se procesaron y no pueden dar el día por medido). (3) Publicado,
ese JSON marca lo no medido y no cierra el día. (4) La sombra de los 34 publica esas deudas aunque el volcán no haya
commiteado, sin dar nada por medido."""
import importlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import pipeline.fetch as fetch  # noqa: E402
from tests.test_nrt_omitir_repetidos_s211 import Granulo, VOLCAN  # noqa: E402

_spec = importlib.util.spec_from_file_location("run_pipeline_r18", RAIZ / "scripts" / "run_pipeline.py")
rp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rp)
sys.path.insert(0, str(RAIZ / "scripts"))
import cobertura_publicada as cp  # noqa: E402
import cobertura_sombra_34 as cs  # noqa: E402
sys.path.pop(0)

DIA = datetime(2026, 12, 11)
PREF = {"MODIS_TERRA_L1B": "MOD021KM", "MODIS_TERRA_GEO": "MOD03", "MODIS_AQUA_L1B": "MYD021KM",
        "MODIS_AQUA_GEO": "MYD03"}


@pytest.fixture()
def nasa(monkeypatch):
    """Terra entrega una pasada (05:00); Aqua ofrece dos (06:00 y 07:35) y su servidor rechaza todo con 401."""
    import time
    monkeypatch.setattr(time, "sleep", lambda s: None)
    monkeypatch.setattr(fetch, "auth", lambda: None)
    monkeypatch.setattr(fetch, "cese_cumplido", lambda *a, **k: None)
    fetch.limpiar_fallas()
    fetch.configurar_archivos_vistos(None)
    estado = {"rechaza": True}

    def buscar(clave, lat, lon, radio, date, *a, **k):
        if clave not in PREF:
            return []
        if "AQUA" in clave and date.day != 11:           # así el 401 del 11 llega sin una descarga buena previa de su servidor
            return []
        horas = ("0500",) if "TERRA" in clave else ("0600", "0735")
        host = "ladsweb.modaps.eosdis.nasa.gov" if "TERRA" in clave else "nrt3.modaps.eosdis.nasa.gov"
        return [Granulo(f"{PREF[clave]}.A{date:%Y%j}.{h}.061.2026352000000.NRT.hdf",
                        f"{date:%Y-%m-%d}T{h[:2]}:{h[2:]}:00", host) for h in horas]

    def bajar(granulos, local_path):
        if estado["rechaza"] and "MYD" in granulos[0].data_links()[0]:
            raise _error()
        rutas = []
        for g in granulos:
            p = Path(local_path) / g.data_links()[0].split("/")[-1]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"x")
            rutas.append(p)
        return rutas

    def _error():
        e = fetch.EarthdataCredentialError("EARTHDATA_CREDENTIAL_INVALID [download]: HTTP 401")
        e.codigo, e.donde = 401, "download"
        return e

    monkeypatch.setattr(fetch, "search_granules", buscar)
    monkeypatch.setattr(fetch, "download_granules", bajar)
    yield estado
    fetch.limpiar_fallas()


def _fallas():
    return sorted((f["plataforma"], f.get("pasada"), f["etapa"], f["volcan"]) for f in fetch.fallas_de_cobertura())


def test_el_corte_anota_lo_rechazado_y_lo_bajado_sin_procesar(nasa, tmp_path):
    with pytest.raises(fetch.EarthdataCredentialError):
        fetch.fetch_for_volcano(VOLCAN, DIA, tmp_path, nighttime_only=False)
    v = VOLCAN["name"]
    assert _fallas() == [("MODIS_AQUA", "2026-12-11 06:00", "descarga", v), ("MODIS_AQUA", "2026-12-11 07:35", "descarga", v),
                         ("MODIS_TERRA", "2026-12-11 05:00", "descarga", v)]


def test_control_sin_rechazo_no_hay_fallas(nasa, tmp_path):
    nasa["rechaza"] = False
    r = fetch.fetch_for_volcano(VOLCAN, DIA, tmp_path, nighttime_only=False)
    assert len(r["MODIS_AQUA"]) == 4 and _fallas() == []


def test_un_401_del_catalogo_queda_como_busqueda_fallida(nasa, tmp_path, monkeypatch):
    def rechazo(*a, **k):
        raise fetch.EarthdataCredentialError("EARTHDATA_CREDENTIAL_INVALID [search]: HTTP 401")
    monkeypatch.setattr(fetch, "search_granules", rechazo)
    with pytest.raises(fetch.EarthdataCredentialError):
        fetch.fetch_for_volcano(VOLCAN, DIA, tmp_path, nighttime_only=False)
    assert _fallas() == [("MODIS_AQUA", None, "busqueda", VOLCAN["name"]), ("MODIS_TERRA", None, "busqueda", VOLCAN["name"])]
    assert [b["ok"] for b in fetch.busquedas_de_cobertura()] == [False]


def _correr_pipeline(monkeypatch, tmp_path, process_date, ini, fin):
    ruta = tmp_path / "cob.json"
    monkeypatch.setattr(rp, "process_date", process_date)
    monkeypatch.setattr(rp.store, "get_records", lambda *a, **k: [])
    monkeypatch.setattr(sys, "argv", ["run_pipeline.py", "--profile", "mirova_equivalent", "--volcano", "Lascar",
                                      "--dia-nuevo-primero", "--start", ini, "--end", fin, "--cobertura-json", str(ruta)])
    with pytest.raises((fetch.EarthdataCredentialError, MemoryError)):
        rp.main()
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def test_run_pipeline_escribe_la_cobertura_y_sigue_en_rojo(nasa, tmp_path, monkeypatch):
    def process_date(volcano, date, **k):
        fetch.fetch_for_volcano(volcano, date, tmp_path / f"{date:%d}", nighttime_only=False)

    cob = _correr_pipeline(monkeypatch, tmp_path, process_date, "2026-12-11", "2026-12-12")
    assert cob is not None, "el corte tiene que dejar su cobertura.json"
    assert {(f["fecha"], f["plataforma"]) for f in cob["fallas"] if f["etapa"] == "descarga"} == \
        {("2026-12-11", "MODIS_AQUA"), ("2026-12-11", "MODIS_TERRA")}
    assert {f["fecha"] for f in cob["fallas"]} == {"2026-12-11"}, "el 12 se midió entero"
    e = cp.actualizar(None, cob, "Lascar", datetime.fromisoformat("2026-12-24T00:00:00+00:00"), records=[])
    assert [(x["fecha"], x["plataforma"], [p["minuto"][-5:] for p in x["pasadas"]]) for x in e["no_medidas"] if "MODIS" in x["plataforma"]] == \
        [("2026-12-11", "MODIS_TERRA", ["05:00"]), ("2026-12-11", "MODIS_AQUA", ["06:00", "07:35"])]
    assert "2026-12-11" not in e["dias_cerrados"] and "MODIS_TERRA" in e["dias_cerrados"]["2026-12-12"]


def test_un_corte_sin_fallas_no_da_el_dia_por_medido(nasa, tmp_path, monkeypatch):
    """Un corte al procesar (memoria, error de código) no deja fallas: las búsquedas de ese día no pueden cerrarlo ni
    borrar lo que estaba pendiente."""
    nasa["rechaza"] = False

    def process_date(volcano, date, **k):
        fetch.fetch_for_volcano(volcano, date, tmp_path / f"{date:%d}", nighttime_only=False)
        if date.day == 11:
            raise MemoryError("corte sintético")

    cob = _correr_pipeline(monkeypatch, tmp_path, process_date, "2026-12-11", "2026-12-12")
    assert {b["fecha"] for b in cob["busquedas"]} == {"2026-12-12"}
    pend = {"no_medidas": [{"fecha": "2026-12-11", "plataforma": "MODIS_AQUA", "motivo": "pasadas_no_medidas",
                            "pasadas": [{"minuto": "2026-12-11 06:00", "etapa": "descarga"}], "desde_utc": "2026-12-11T09:00:00Z"}]}
    e = cp.actualizar(pend, cob, "Lascar", datetime.fromisoformat("2026-12-24T00:00:00+00:00"), records=[])
    assert e["no_medidas"] == pend["no_medidas"] and "2026-12-11" not in e["dias_cerrados"]


def test_la_sombra_publica_las_deudas_de_un_volcan_caido_sin_cerrar_dias(tmp_path):
    raiz, art = tmp_path / "repo", tmp_path / "art" / "sombra34-Fui-intento-1"
    for d in (raiz / "data" / "sombra_34", raiz / "data" / "cobertura", art):
        d.mkdir(parents=True)
    (raiz / "data" / "sombra_34" / "Fui.json").write_text('{"records": []}', encoding="utf-8")
    pub = raiz / "data" / "cobertura" / "Fui.json"
    pub.write_text(json.dumps({"volcan": "Fui", "esquema": 1, "dias_cerrados": {}, "no_medidas": [
        {"fecha": "2026-12-11", "plataforma": "MODIS_AQUA", "motivo": "pasadas_no_medidas", "desde_utc": "2026-12-11T09:00:00Z",
         "pasadas": [{"minuto": "2026-12-11 04:20", "etapa": "descarga"}]}]}), encoding="utf-8")
    b = {"volcan": "Fui", "ok": True, "utc": "2026-12-20T12:00:00Z"}
    (art / "cobertura.json").write_text(json.dumps({"generado_utc": "2026-12-20T12:00:00Z", "incidencias": [], "busquedas": [
        {**b, "fecha": "2026-12-10", "plataforma": "MODIS_AQUA", "ofrecidas": ["2026-12-10 05:10"]},
        {**b, "fecha": "2026-12-11", "plataforma": "MODIS_AQUA", "ofrecidas": ["2026-12-11 04:20", "2026-12-11 06:00"]}],
        "fallas": [{"volcan": "Fui", "fecha": "2026-12-11", "plataforma": "MODIS_AQUA", "etapa": "descarga",
                    "pasada": "2026-12-11 06:00"}]}), encoding="utf-8")
    jobs = tmp_path / "jobs.jsonl"
    jobs.write_text(json.dumps({"name": "process (Fui)", "steps": [{"name": "Run VRP pipeline", "conclusion": "failure"},
                                                                  {"name": "Commit sombra data", "conclusion": "skipped"}]}))
    lista = tmp_path / "l.txt"
    assert cs.main(["--jobs", str(jobs), "--artefactos", str(art.parent), "--raiz", str(raiz), "--lista", str(lista),
                    "--ahora", "2026-12-20T13:00:00Z"]) == 0
    e = json.loads(pub.read_text(encoding="utf-8"))
    assert [p["minuto"][-5:] for p in e["no_medidas"][0]["pasadas"]] == ["04:20", "06:00"], "lo pendiente de antes sigue"
    assert e["no_medidas"][0]["desde_utc"] == "2026-12-11T09:00:00Z" and e["dias_cerrados"] == {}, \
        "sus records no llegaron a main: nada se da por medido"
    assert lista.read_text(encoding="utf-8").split() == ["Fui"]


def test_un_corte_no_borra_una_pasada_pendiente_que_nadie_proceso(nasa, tmp_path, monkeypatch):
    """Verificador limpio del PR: con otro error (no un 401) después de una descarga fallida, la plataforma tiene fallas y
    su búsqueda ofrecía también la pasada pendiente. Ofrecerla no es haberla medido."""
    nasa["rechaza"] = False

    def process_date(volcano, date, **k):
        fetch.fetch_for_volcano(volcano, date, tmp_path / "x", nighttime_only=False)
        fetch._registrar_falla("MODIS_AQUA_L1B", "2026-12-11", "corte de red", etapa="descarga", plataforma="MODIS_AQUA",
                               pasada="2026-12-11 07:35")
        fetch._FALLAS[-1]["volcan"] = volcano["name"]
        raise MemoryError("corte sintético")

    cob = _correr_pipeline(monkeypatch, tmp_path, process_date, "2026-12-11", "2026-12-11")
    pend = {"no_medidas": [{"fecha": "2026-12-11", "plataforma": "MODIS_AQUA", "motivo": "pasadas_no_medidas",
                            "pasadas": [{"minuto": "2026-12-11 06:00", "etapa": "descarga"}], "desde_utc": "2026-12-11T09:00:00Z"}]}
    e = cp.actualizar(pend, cob, "Lascar", datetime.fromisoformat("2026-12-24T00:00:00+00:00"), records=[])
    assert [p["minuto"][-5:] for p in e["no_medidas"][0]["pasadas"]] == ["06:00", "07:35"], e["no_medidas"]


def test_las_plataformas_que_no_se_alcanzaron_a_buscar_quedan_dichas(nasa, tmp_path, monkeypatch):
    """Un 401 en Terra corta antes de buscar Aqua: Aqua queda como búsqueda no hecha. Una plataforma retirada, no."""
    original = fetch.download_granules

    def bajar(granulos, local_path):
        if "MOD021KM" in granulos[0].data_links()[0]:
            e = fetch.EarthdataCredentialError("EARTHDATA_CREDENTIAL_INVALID [download]: HTTP 401")
            e.codigo, e.donde = 401, "download"
            raise e
        return original(granulos, local_path)

    monkeypatch.setattr(fetch, "download_granules", bajar)
    volcan = {**VOLCAN, "sensors": ["MODIS", "VIIRS"]}
    monkeypatch.setattr(fetch, "cese_cumplido", lambda p, d: datetime(2026, 11, 2) if "SNPP" in p else None)
    with pytest.raises(fetch.EarthdataCredentialError):
        fetch.fetch_for_volcano(volcan, DIA, tmp_path, nighttime_only=False)
    por = {f["plataforma"]: (f["etapa"], f["volcan"]) for f in fetch.fallas_de_cobertura()}
    assert por.pop("MODIS_TERRA") == ("descarga", "Lascar")
    assert por == {p: ("busqueda", "Lascar") for p in ("MODIS_AQUA", "VIIRS_NOAA20", "VIIRS_NOAA21", "VIIRS_NOAA20_750", "VIIRS_NOAA21_750")}
    assert [(b["plataforma"], b["ok"]) for b in fetch.busquedas_de_cobertura()] == [("MODIS_TERRA", True)], \
        "la búsqueda de Terra sí respondió: las que no se hicieron no la ensucian"


def test_una_pasada_que_ya_habia_fallado_no_se_anota_dos_veces(nasa, tmp_path, monkeypatch):
    original = fetch.download_granules

    def bajar(granulos, local_path):
        if "0600" in granulos[0].data_links()[0]:
            raise RuntimeError("corte de red")            # falla propia; la de las 07:35 es la que corta con 401
        return original(granulos, local_path)

    monkeypatch.setattr(fetch, "download_granules", bajar)
    with pytest.raises(fetch.EarthdataCredentialError):
        fetch.fetch_for_volcano(VOLCAN, DIA, tmp_path, nighttime_only=False)
    aqua = [(f["pasada"][-5:], f["motivo"][:12]) for f in fetch.fallas_de_cobertura() if f["plataforma"] == "MODIS_AQUA"]
    assert aqua == [("06:00", "RuntimeError"), ("07:35", "corrida cort")]
