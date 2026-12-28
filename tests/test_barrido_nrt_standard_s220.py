# -*- coding: utf-8 -*-
"""S220 (barrido semanal aprobado por Nicolás el 2026-12-11): los records NRT que el NRT ya no vuelve a mirar pasan a
Standard.

POR QUÉ, COMO GEÓLOGO. Cada pasada se publica primero con el L1B provisorio (NRT) de NASA; días después NASA publica el
Standard, con la calibración y la geolocalización definitivas. `pipeline/store.py` cambia el record provisorio por el
definitivo sólo cuando una corrida vuelve a procesar esa pasada, y el NRT vuelve sólo a hoy y los 7 días anteriores. Si
el Standard llega tarde (congelamiento de CMR del 2026-11-26, Standard de VIIRS producido hasta 9,5 días después de la
pasada), el record se queda provisorio para siempre: en S219 eran 44 records MODIS de noviembre en los 11 (#1296 los
pasó a mano; 3 valores de Nevados de Chillán cambiaron) y 92 en la sombra. El barrido vuelve una vez por semana SÓLO a
esas pasadas, baja SÓLO su Standard y deja que `store.py` aplique sus reglas de siempre (sin `--overwrite`).

QUÉ EXIGE.
(1) `scripts/barrido_nrt_standard.py`: elige los records con `product_version: nrt`, de 9 días o más (fuera de la
    ventana del NRT y de la sombra diaria, hoy y los 7 anteriores, con un día de margen) y sin `standard_alternativo`
    (el Standard ya se evaluó y `store.py` lo rehusó). Confirma en CMR que el Standard de esa pasada existe, con el
    short_name y la versión del Standard que usa `pipeline/fetch.py` (nunca la NRT). Arma la matriz del workflow por
    carpeta y volcán.
(2) `pipeline/fetch.py`: con la lista de pasadas objetivo configurada, se baja un gránulo sólo si su pasada está en la
    lista Y es Standard. Una pasada que ya es Standard, una de otra fecha o el NRT de la misma pasada no se bajan.
(3) `scripts/run_pipeline.py --solo-nrt-a-standard`: entrega a fetch exactamente las pasadas que elige (1) con los
    records del volcán; no se combina con `--overwrite` ni con `--solo-sin-record`. De punta a punta, con el store real:
    el record NRT viejo pasa a Standard y los demás (Standard, NRT reciente, otras fechas) quedan idénticos.
(4) `.github/workflows/barrido-nrt-standard.yml`: semanal, «on» entre comillas, modo en seco que sólo lista, sólo
    token, `git add` sólo del JSON de la carpeta y volcán, grupo propio con el bucle de reintento (no `push-main`).

LAS DOS PREGUNTAS DEL INSTRUMENTO. ¿Puede dar rojo? Sí: contra main no existen ni el script, ni la bandera, ni el
filtro de fetch, ni el workflow, y el record NRT viejo con Standard disponible no aparece en ninguna lista. Control: sin
lista configurada fetch baja todas las pasadas, y una corrida normal no pasa el record a Standard.
"""
from __future__ import annotations

import json
import re
import sys
import time
from datetime import date, datetime
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pipeline.fetch as fetch  # noqa: E402

WF = ROOT / ".github" / "workflows" / "barrido-nrt-standard.yml"
HOY = date(2026, 12, 11)


def _bn():
    import scripts.barrido_nrt_standard as bn
    return bn


def _rec(sensor, dt, pv, **extra):
    return {"sensor": sensor, "datetime_utc": dt, "product_version": pv, **extra}


# ── (1) selector ─────────────────────────────────────────────────────────────────────────────────

def test_elige_solo_nrt_de_9_dias_o_mas_sin_alternativo():
    bn = _bn()
    recs = [
        _rec("MODIS_AQUA", "2026-11-23 07:40", "nrt"),                     # 18 días: sí
        _rec("MODIS_AQUA", "2026-12-02 07:40", "nrt"),                     # 9 días: sí (borde)
        _rec("MODIS_AQUA", "2026-12-03 07:40", "nrt"),                     # 8 días: lo ve el NRT todavía
        _rec("MODIS_TERRA", "2026-11-23 13:10", "standard"),               # ya Standard
        _rec("VIIRS_NOAA20_750", "2026-11-20 06:06", "nrt",
             standard_alternativo={"product_version": "standard"}),        # Standard ya evaluado y rehusado
        _rec("VIIRS_NOAA21", "2026-11-20 06:30", None),                    # sin etiqueta
        _rec(None, "2026-11-20 06:30", "nrt"),                             # sin sensor
    ]
    assert bn.claves_objetivo(recs, HOY) == {("MODIS_AQUA", "2026-11-23 07:40"), ("MODIS_AQUA", "2026-12-02 07:40")}


def test_umbral_de_dias_es_9():
    assert _bn().DIAS_MIN == 9


def test_short_name_y_version_del_standard_salen_de_fetch():
    bn = _bn()
    esperado = {"MODIS_TERRA": "MODIS_TERRA_L1B", "MODIS_AQUA": "MODIS_AQUA_L1B", "VIIRS_SNPP": "VIIRS_SNPP_L1B",
                "VIIRS_NOAA20": "VIIRS_NOAA20_L1B", "VIIRS_NOAA21": "VIIRS_NOAA21_L1B",
                "VIIRS_SNPP_750": "VIIRS_SNPP_MOD_L1B", "VIIRS_NOAA20_750": "VIIRS_NOAA20_MOD_L1B",
                "VIIRS_NOAA21_750": "VIIRS_NOAA21_MOD_L1B"}
    for sensor, clave in esperado.items():
        p = fetch.PRODUCTS[clave]
        sn, versiones = bn.producto_standard(sensor)
        assert sn == p["short_name"]
        assert versiones == (p["versions"] if "versions" in p else [p["version"]])
        assert not any("NRT" in v for v in versiones)


def test_minuto_del_nombre_igual_que_fetch():
    bn = _bn()
    for nombre in ("MYD021KM.A2026327.0740.061.2026329223847.hdf", "VJ102MOD.A2026328.0606.021.2026328083015.nc",
                   "VJ202IMG_NRT.A2026001.2359.021.2026001020000.nc"):
        assert bn.minuto_de_nombre(nombre) == fetch._minuto_granulo({"umm": {"GranuleUR": nombre}})


def _cmr(*nombres, falla=False):
    pedidos = []

    def consultar(params):
        pedidos.append(params)
        if falla:
            raise OSError("CMR caído")
        return {"items": [{"umm": {"GranuleUR": "LAADS:1", "DataGranule": {"Identifiers": [
            {"IdentifierType": "ProducerGranuleId", "Identifier": n}]}}} for n in nombres]}
    return consultar, pedidos


def test_cmr_confirma_el_standard_de_la_misma_pasada():
    bn = _bn()
    consultar, pedidos = _cmr("MYD021KM.A2026327.0735.061.2026329223841.hdf",
                              "MYD021KM.A2026327.0740.061.2026329223847.hdf")
    assert bn.standard_en_cmr("MODIS_AQUA", "2026-11-23 07:40", consultar) is True
    [p] = pedidos
    assert p["short_name"] == "MYD021KM" and p["version[]"] == ["6.1"]
    assert p["temporal"] == "2026-11-23T07:40:00Z,2026-11-23T07:40:59Z"


def test_cmr_sin_la_pasada_o_solo_nrt_es_falso():
    bn = _bn()
    consultar, _ = _cmr("MYD021KM.A2026327.0740.061.2026327091255.NRT.hdf",   # el NRT no cuenta
                        "MYD021KM.A2026327.0745.061.2026329223900.hdf")       # otro minuto
    assert bn.standard_en_cmr("MODIS_AQUA", "2026-11-23 07:40", consultar) is False


def test_cmr_con_error_es_sin_dato():
    bn = _bn()
    consultar, _ = _cmr(falla=True)
    assert bn.standard_en_cmr("MODIS_AQUA", "2026-11-23 07:40", consultar) is None


def test_matriz_por_carpeta_y_volcan_con_rango_de_fechas():
    bn = _bn()
    elegidos = [
        {"carpeta": "sombra_34", "volcan": "Antuco", "sensor": "MODIS_AQUA", "datetime_utc": "2026-11-25 07:20",
         "standard_cmr": True},
        {"carpeta": "sombra_34", "volcan": "Antuco", "sensor": "VIIRS_NOAA21", "datetime_utc": "2026-11-23 06:30",
         "standard_cmr": None},
        {"carpeta": "sombra_34", "volcan": "Hudson", "sensor": "MODIS_AQUA", "datetime_utc": "2026-11-26 07:20",
         "standard_cmr": False},
        {"carpeta": "mirova_equivalent", "volcan": "Lascar", "sensor": "MODIS_AQUA",
         "datetime_utc": "2026-11-20 06:40", "standard_cmr": True},
    ]
    assert bn.armar_matriz(elegidos) == [
        {"carpeta": "mirova_equivalent", "perfil": "mirova_equivalent", "volcano": "Lascar",
         "inicio": "2026-11-20", "fin": "2026-11-20"},
        {"carpeta": "sombra_34", "perfil": "sombra_34", "volcano": "Antuco", "inicio": "2026-11-23",
         "fin": "2026-11-25"},
    ]


def test_cada_carpeta_es_la_del_perfil():
    bn = _bn()
    for carpeta, perfil in bn.CARPETAS.items():
        txt = (ROOT / "pipeline" / "profiles" / f"{perfil}.yaml").read_text(encoding="utf-8")
        assert re.findall(r"^\s*data_subdir:\s*(\S+)", txt, re.M) == [carpeta]


def test_main_en_seco_lista_y_no_escribe_datos(tmp_path, capsys):
    bn = _bn()
    carpeta = tmp_path / "data" / "sombra_34"
    carpeta.mkdir(parents=True)
    contenido = json.dumps({"volcano": "Antuco", "records": [
        _rec("MODIS_AQUA", "2026-11-25 07:20", "nrt"), _rec("MODIS_AQUA", "2026-12-10 07:20", "nrt")]})
    (carpeta / "Antuco.json").write_text(contenido, encoding="utf-8")
    salida = tmp_path / "sel.json"
    codigo = bn.main(["--raiz", str(tmp_path), "--carpeta", "sombra_34", "--hoy", "2026-12-11",
                      "--salida-json", str(salida)])
    assert codigo == 0
    assert (carpeta / "Antuco.json").read_text(encoding="utf-8") == contenido
    d = json.loads(salida.read_text(encoding="utf-8"))
    assert [(e["volcan"], e["datetime_utc"]) for e in d["elegidos"]] == [("Antuco", "2026-11-25 07:20")]
    assert d["matriz"][0]["volcano"] == "Antuco"
    assert "sombra_34" in capsys.readouterr().out


# ── (2) fetch ────────────────────────────────────────────────────────────────────────────────────

FECHA = datetime(2026, 11, 23)
VOLCAN = {"name": "Lascar", "lat": -23.37, "lon": -67.73, "radius_km": 25, "sensors": ["MODIS"]}


def _g(nombre: str) -> dict:
    m = re.search(r"\.A(\d{4})(\d{3})\.(\d{2})(\d{2})\.", nombre)
    inicio = f"2026-11-23T{m[3]}:{m[4]}:00.000Z"
    return {"umm": {"GranuleUR": nombre, "TemporalExtent": {"RangeDateTime": {"BeginningDateTime": inicio}}}}


STD_0740 = "MYD021KM.A2026327.0740.061.2026329223847.hdf"
NRT_0740 = "MYD021KM.A2026327.0740.061.2026327091255.NRT.hdf"
STD_2115 = "MYD021KM.A2026327.2115.061.2026329224329.hdf"


class Descarga:
    def __init__(self):
        self.pedidos = []

    def __call__(self, granulos, local_path):
        rutas = []
        for g in granulos:
            self.pedidos.append(g["umm"]["GranuleUR"])
            p = Path(local_path) / g["umm"]["GranuleUR"]
            p.write_bytes(b"FALSO")
            rutas.append(str(p))
        return rutas


@pytest.fixture(autouse=True)
def _aislado(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda s: None)
    monkeypatch.setattr(fetch, "auth", lambda: None)
    fetch.limpiar_fallas()
    yield
    fetch.limpiar_fallas()
    if hasattr(fetch, "configurar_pasadas_objetivo"):
        fetch.configurar_pasadas_objetivo(None)


def _escena(monkeypatch, l1b):
    geo = [_g(n.replace("MYD021KM", "MYD03")) for n in l1b]
    por_clave = {"MODIS_AQUA_L1B": [_g(n) for n in l1b], "MODIS_AQUA_GEO": geo}
    monkeypatch.setattr(fetch, "search_granules", lambda clave, *a, **k: list(por_clave.get(clave, [])))
    descarga = Descarga()
    monkeypatch.setattr(fetch.earthaccess, "download", descarga)
    return descarga


def _fetch(tmp_path):
    return fetch.fetch_for_volcano(VOLCAN, FECHA, tmp_path, nighttime_only=False, ahora=datetime(2026, 12, 11))


def test_control_sin_objetivo_se_bajan_todas(monkeypatch, tmp_path):
    descarga = _escena(monkeypatch, [STD_0740, STD_2115])
    _fetch(tmp_path)
    assert sorted(n for n in descarga.pedidos if "MYD021KM" in n) == sorted([STD_0740, STD_2115])


def test_con_objetivo_solo_el_standard_de_la_pasada_objetivo(monkeypatch, tmp_path):
    descarga = _escena(monkeypatch, [STD_0740, NRT_0740, STD_2115])
    fetch.configurar_pasadas_objetivo({("MODIS_AQUA", "2026-11-23 07:40")})
    _fetch(tmp_path)
    assert [n for n in descarga.pedidos if "MYD021KM" in n] == [STD_0740]


def test_objetivo_con_solo_el_nrt_disponible_no_baja_nada(monkeypatch, tmp_path):
    descarga = _escena(monkeypatch, [NRT_0740, STD_2115])
    fetch.configurar_pasadas_objetivo({("MODIS_AQUA", "2026-11-23 07:40")})
    res = _fetch(tmp_path)
    assert descarga.pedidos == [] and "MODIS_AQUA" not in res


def test_objetivo_vacio_no_baja_nada():
    fetch.configurar_pasadas_objetivo(set())
    assert fetch._quedar_pasadas_objetivo("MODIS_AQUA", [_g(STD_0740)]) == []


def test_granulo_sin_minuto_legible_no_se_baja():
    """Al revés que el barrido de huecos: ante la duda NO se procesa, porque podría ser otra pasada."""
    fetch.configurar_pasadas_objetivo({("MODIS_AQUA", "2026-11-23 07:40")})
    assert fetch._quedar_pasadas_objetivo("MODIS_AQUA", [{"umm": {"GranuleUR": "LAADS:1"}}]) == []


def test_la_clave_es_por_plataforma():
    fetch.configurar_pasadas_objetivo({("MODIS_TERRA", "2026-11-23 07:40")})
    assert fetch._quedar_pasadas_objetivo("MODIS_AQUA", [_g(STD_0740)]) == []


# ── (3) run_pipeline ─────────────────────────────────────────────────────────────────────────────

def _main(monkeypatch, argv, records):
    import scripts.run_pipeline as rp
    vistos = []
    monkeypatch.setattr(sys, "argv", ["run_pipeline.py"] + argv)
    monkeypatch.setattr(rp.store, "get_records", lambda nombre, last_n=None: list(records))
    monkeypatch.setattr(rp, "process_date", lambda *a, **k: vistos.append(fetch._PASADAS_OBJETIVO))
    monkeypatch.setattr(rp.fetch, "configurar_ventana", lambda *a, **k: False)
    monkeypatch.setattr(_bn(), "hoy_utc", lambda: HOY)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    with pytest.raises(SystemExit) as e:
        rp.main()
    return e.value.code, vistos


RECS = [_rec("MODIS_AQUA", "2026-11-23 07:40", "nrt"), _rec("MODIS_AQUA", "2026-11-23 21:15", "standard"),
        _rec("MODIS_AQUA", "2026-12-05 07:40", "nrt")]


def test_bandera_entrega_a_fetch_solo_los_nrt_viejos(monkeypatch):
    codigo, vistos = _main(monkeypatch, ["--volcano", "Lascar", "--start", "2026-11-23", "--end", "2026-11-24",
                                         "--solo-nrt-a-standard"], RECS)
    assert codigo == 0
    assert vistos == [{("MODIS_AQUA", "2026-11-23 07:40")}] * 2


def test_control_sin_bandera_fetch_no_filtra(monkeypatch):
    _, vistos = _main(monkeypatch, ["--volcano", "Lascar", "--date", "2026-11-23"], RECS)
    assert vistos == [None]


@pytest.mark.parametrize("otra", ["--overwrite", "--solo-sin-record"])
def test_bandera_no_se_combina(monkeypatch, otra):
    codigo, _ = _main(monkeypatch, ["--volcano", "Lascar", "--date", "2026-11-23", "--solo-nrt-a-standard", otra],
                      RECS)
    assert codigo == 2


def _record_de(l1b: Path) -> dict:
    nombre = l1b.name
    m = re.search(r"\.A(\d{4})(\d{3})\.(\d{2})(\d{2})\.", nombre)
    dt = datetime.strptime(f"{m[1]}{m[2]}", "%Y%j").strftime("%Y-%m-%d") + f" {m[3]}:{m[4]}"
    return {"sensor": "MODIS_AQUA", "datetime_utc": dt, "granule": nombre, "via_codigo_mirova": True,
            "product_version": "nrt" if ".NRT." in nombre else "standard", "vrp_mw": 0.0,
            "n_anomalous_pixels": 0, "processed_utc": "2026-12-11T00:00:00Z"}


def test_punta_a_punta_solo_cambia_el_nrt_viejo(monkeypatch, tmp_path):
    """⚠️ S248: en Aqua «cambia» es recibir la definitiva al lado (standard_alternativo); la publicada sigue siendo la rápida."""
    _punta_a_punta(monkeypatch, tmp_path)


def _punta_a_punta(monkeypatch, tmp_path):
    """Store real en una carpeta temporal. NASA ofrece el Standard de TODAS las pasadas del 23-nov; el barrido cambia
    sólo el record NRT viejo. El Standard de las 21:15 (ya Standard) no se baja ni se reescribe, y el record de otra
    fecha queda idéntico."""
    import scripts.run_pipeline as rp
    monkeypatch.setattr(rp.store, "DATA_DIR", tmp_path / "data")
    (tmp_path / "data").mkdir()
    antes = [
        dict(_rec("MODIS_AQUA", "2026-11-23 07:40", "nrt"), granule=NRT_0740, via_codigo_mirova=True, vrp_mw=0.0,
             n_anomalous_pixels=0, first_processed_utc="2026-11-23T09:30:00Z"),
        dict(_rec("MODIS_AQUA", "2026-11-23 21:15", "standard"), granule="viejo_2115", via_codigo_mirova=True,
             vrp_mw=0.0, n_anomalous_pixels=0),
        dict(_rec("MODIS_AQUA", "2026-11-24 07:20", "nrt"), granule="nrt_otra_fecha", via_codigo_mirova=True,
             vrp_mw=0.0, n_anomalous_pixels=0),
    ]
    (tmp_path / "data" / "Lascar.json").write_text(json.dumps({"volcano": "Lascar", "records": antes}),
                                                   encoding="utf-8")
    descarga = _escena(monkeypatch, [STD_0740, STD_2115])
    monkeypatch.setattr(rp, "TMP_DIR", tmp_path / "tmp")
    monkeypatch.setattr(rp.process_modis, "calculate_vrp", lambda l1b, geo, *a, **k: _record_de(Path(l1b)))
    monkeypatch.setattr(sys, "argv", ["run_pipeline.py", "--volcano", "Lascar", "--date", "2026-11-23",
                                      "--no-night-filter", "--solo-nrt-a-standard"])
    monkeypatch.setattr(rp.fetch, "configurar_ventana", lambda *a, **k: False)
    monkeypatch.setattr(_bn(), "hoy_utc", lambda: HOY)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    with pytest.raises(SystemExit):
        rp.main()
    despues = json.loads((tmp_path / "data" / "Lascar.json").read_text(encoding="utf-8"))["records"]
    assert [n for n in descarga.pedidos if "MYD021KM" in n] == [STD_0740]
    por_clave = {(r["sensor"], r["datetime_utc"]): r for r in despues}
    assert len(despues) == 3
    nuevo = por_clave[("MODIS_AQUA", "2026-11-23 07:40")]
    assert nuevo["product_version"] == "nrt" and nuevo["granule"] == NRT_0740
    assert nuevo["standard_alternativo"]["granule"] == STD_0740
    assert nuevo["first_processed_utc"] == "2026-11-23T09:30:00Z"
    assert por_clave[("MODIS_AQUA", "2026-11-23 21:15")] == antes[1]
    assert por_clave[("MODIS_AQUA", "2026-11-24 07:20")] == antes[2]


# ── (4) workflow ─────────────────────────────────────────────────────────────────────────────────

def _wf():
    txt = WF.read_text(encoding="utf-8")
    return txt, yaml.safe_load(txt)


def test_workflow_semanal_on_entre_comillas_y_en_seco():
    txt, d = _wf()
    assert "on" in d and True not in d, "'on' entre comillas (A43)"
    [cron] = [c["cron"] for c in d["on"]["schedule"]]
    minuto, hora, dia_mes, mes, dia_semana = cron.split()
    assert dia_mes == "*" and mes == "*" and dia_semana.isdigit() and dia_semana != "0", \
        "semanal y no el domingo del barrido de huecos"
    assert minuto not in ("0", "30", "12", "20", "50", "43")
    assert d["on"]["workflow_dispatch"]["inputs"]["en_seco"]["type"] == "boolean"
    rep = d["jobs"]["reprocesar"]
    assert "inputs.en_seco" in rep["if"] and "needs.seleccionar.outputs.hay" in rep["if"]


def test_workflow_selector_con_cmr_y_reproceso_con_la_bandera():
    txt, d = _wf()
    sel = " ".join(s.get("run", "") for s in d["jobs"]["seleccionar"]["steps"])
    assert "barrido_nrt_standard.py" in sel and "--cmr" in sel and "--matriz-github" in sel
    run = next(s for s in d["jobs"]["reprocesar"]["steps"] if "run_pipeline.py" in s.get("run", ""))
    assert "--solo-nrt-a-standard" in run["run"] and '--profile "$PERFIL"' in run["run"]
    assert run["env"]["PERFIL"] == "${{ matrix.perfil }}" and run["env"]["VOLCAN"] == "${{ matrix.volcano }}"
    codigo = "\n".join(l for l in txt.splitlines() if not l.lstrip().startswith("#"))
    assert "--overwrite" not in codigo and "--solo-sin-record" not in codigo
    assert run["env"]["EARTHDATA_TOKEN"] == "${{ secrets.EARTHDATA_TOKEN }}"
    assert '-z "$EARTHDATA_TOKEN"' in run["run"] and \
        run["run"].index('-z "$EARTHDATA_TOKEN"') < run["run"].index("run_pipeline.py")
    assert "EARTHDATA_USERNAME" not in txt and "EARTHDATA_PASSWORD" not in txt


def test_workflow_commitea_solo_el_json_con_grupo_propio_y_reintento():
    txt, d = _wf()
    commit = next(s for s in d["jobs"]["reprocesar"]["steps"] if "git push" in s.get("run", ""))
    assert re.findall(r'git add "([^"]+)"', commit["run"]) == ["data/${{ matrix.carpeta }}/${{ matrix.volcano }}.json"]
    assert "for attempt in 1 2 3 4 5" in commit["run"] and "git rebase -X theirs --onto FETCH_HEAD" in commit["run"]
    assert d["concurrency"]["group"] not in ("push-main", "barrido-huecos")
    assert d["concurrency"]["cancel-in-progress"] is False
    assert d["jobs"]["reprocesar"]["strategy"]["fail-fast"] is False


# ── (5) verificador limpio de #1303 ──────────────────────────────────────────────────────────────
# g1: store.py rehúsa el Standard sin escribir `standard_alternativo` cuando la escena Standard no está medida sobre
# una alerta NRT medida, o cuando bajaría de la vía a K. Ese record seguiría siendo objetivo cada semana para siempre.
# Se acota con un tope de edad (90 días): a lo más ~12 intentos semanales, y los que quedan fuera del tope se avisan.

def test_tope_de_edad_90_dias():
    bn = _bn()
    assert bn.DIAS_MAX == 90
    recs = [_rec("MODIS_AQUA", "2026-09-12 07:40", "nrt"),     # 90 días: entra (borde)
            _rec("MODIS_AQUA", "2026-09-11 07:40", "nrt")]     # 91 días: fuera del tope
    assert bn.claves_objetivo(recs, HOY) == {("MODIS_AQUA", "2026-09-12 07:40")}


def test_los_nrt_fuera_del_tope_se_avisan(tmp_path, capsys):
    bn = _bn()
    carpeta = tmp_path / "data" / "sombra_34"
    carpeta.mkdir(parents=True)
    (carpeta / "Antuco.json").write_text(json.dumps({"volcano": "Antuco", "records": [
        _rec("MODIS_AQUA", "2026-09-01 07:20", "nrt"), _rec("MODIS_AQUA", "2026-11-25 07:20", "nrt"),
        _rec("MODIS_AQUA", "2026-09-01 08:55", "standard")]}), encoding="utf-8")
    salida = tmp_path / "sel.json"
    assert bn.main(["--raiz", str(tmp_path), "--carpeta", "sombra_34", "--hoy", "2026-12-11",
                    "--salida-json", str(salida)]) == 0
    d = json.loads(salida.read_text(encoding="utf-8"))
    assert [e["datetime_utc"] for e in d["elegidos"]] == ["2026-11-25 07:20"]
    assert [(e["volcan"], e["datetime_utc"]) for e in d["fuera_del_tope"]] == [("Antuco", "2026-09-01 07:20")]
    assert "::warning::" in capsys.readouterr().out


def test_workflow_avisa_los_reemplazos_rehusados_en_el_resumen():
    txt, d = _wf()
    pasos = d["jobs"]["reprocesar"]["steps"]
    aviso = next(s for s in pasos if "REHUSADO" in s.get("run", ""))
    assert "GITHUB_STEP_SUMMARY" in aviso["run"] and "pipeline.log" in aviso["run"]
    assert "!cancelled()" in aviso["if"]
    # Las cadenas que cuenta son las que imprime store.py: si cambian, el conteo daría 0 en silencio.
    store_txt = (ROOT / "pipeline" / "store.py").read_text(encoding="utf-8")
    for cadena in ("STORE upgrade NRT->standard:", "STORE upgrade NRT->standard REHUSADO"):
        assert cadena in store_txt
    assert pasos.index(aviso) > next(i for i, s in enumerate(pasos) if "run_pipeline.py" in s.get("run", ""))


def test_paso_de_conteo_ejecutado_sobre_un_log(tmp_path):
    """Corre el paso con bash sobre un log con las líneas que imprime store.py (append_record)."""
    import shutil
    import subprocess
    bash = shutil.which("bash")
    if not bash:
        pytest.skip("sin bash")
    _, d = _wf()
    run = next(s for s in d["jobs"]["reprocesar"]["steps"] if "REHUSADO" in s.get("run", ""))["run"]
    run = run.replace("${{ matrix.carpeta }}", "sombra_34").replace("${{ matrix.volcano }}", "Antuco")
    (tmp_path / "pipeline.log").write_text(
        "  STORE upgrade NRT->standard: 2026-11-23 07:40 MODIS_AQUA\n"
        "  STORE upgrade NRT->standard REHUSADO, escena no medida (x) sobre una alerta medida: 2026-11-25 07:20 MODIS_AQUA\n"
        "  STORE upgrade NRT->standard REHUSADO, bajaría de la vía a K (via_codigo_mirova=None): 2026-11-25 08:55 "
        "MODIS_AQUA\n", encoding="utf-8")
    (tmp_path / "paso.sh").write_text(run, encoding="utf-8")
    r = subprocess.run([bash, "paso.sh"], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8",
                       env={**__import__("os").environ, "GITHUB_STEP_SUMMARY": "resumen.md"})
    assert r.returncode == 0, r.stderr
    resumen = (tmp_path / "resumen.md").read_text(encoding="utf-8")
    assert "sombra_34/Antuco: 1 pasados a Standard, 2 rehusados por store.py" in resumen
    assert "08:55" in resumen and "::warning::2 reemplazos rehusados" in r.stdout


# g3: el filtro con la búsqueda REAL de fetch (ventana de CMR, un día con Standard parcial y complemento NRT), no con
# search_granules simulado. Sólo se baja el Standard de la pasada objetivo; el complemento NRT de la otra pasada
# objetivo (su Standard todavía no existe) no se baja, ni el Standard de una pasada que no es objetivo.

def _fmt_cmr(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def _g_cmr(nombre, ini):
    from datetime import timedelta
    from earthaccess.results import DataGranule
    return DataGranule({"meta": {"concept-id": "G-" + nombre, "provider-id": "LAADS"},
                        "umm": {"GranuleUR": nombre,
                                "TemporalExtent": {"RangeDateTime": {
                                    "BeginningDateTime": _fmt_cmr(ini),
                                    "EndingDateTime": _fmt_cmr(ini + timedelta(minutes=5))}},
                                "RelatedUrls": [{"URL": f"https://ladsweb.modaps.eosdis.nasa.gov/archive/{nombre}",
                                                 "Type": "GET DATA"}]}}, cloud_hosted=False)


def test_filtro_con_busqueda_por_ventana_y_dia_parcial(monkeypatch, tmp_path):
    from datetime import timedelta
    d1, d2 = datetime(2026, 11, 23), datetime(2026, 11, 24)
    std = [_g_cmr("MOD021KM.A2026327.0500.061.2026329000000.hdf", d1.replace(hour=5)),          # objetivo
           _g_cmr("MOD021KM.A2026327.0505.061.2026329000000.hdf", d1.replace(hour=5, minute=5)),  # no objetivo
           _g_cmr("MOD021KM.A2026328.0500.061.2026330000000.hdf", d2.replace(hour=5))]           # no objetivo
    nrt = [_g_cmr("MOD021KM.A2026328.0505.061.2026328060000.NRT.hdf", d2.replace(hour=5, minute=5))]  # objetivo
    geo = [_g_cmr(g["umm"]["GranuleUR"].replace("MOD021KM", "MOD03"), datetime.strptime(
        g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"][:16], "%Y-%m-%dT%H:%M")) for g in std + nrt]
    catalogo = {("MOD021KM", "6.1"): std, ("MOD021KM", "6.1NRT"): nrt,
                ("MOD03", "6.1"): [g for g in geo if ".NRT." not in g["umm"]["GranuleUR"]],
                ("MOD03", "6.1NRT"): [g for g in geo if ".NRT." in g["umm"]["GranuleUR"]]}
    consultas = []

    def search_data(short_name, version, bounding_box, temporal, count):
        consultas.append((short_name, version, temporal))
        lo = datetime.strptime(temporal[0], "%Y-%m-%d")
        hi = datetime.strptime(temporal[1], "%Y-%m-%d") + timedelta(days=1)
        return [g for g in catalogo.get((short_name, version), [])
                if lo <= datetime.strptime(g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"][:16],
                                           "%Y-%m-%dT%H:%M") < hi][:count]

    monkeypatch.setattr(fetch.earthaccess, "search_data", search_data)
    monkeypatch.setattr(fetch, "_complementa_nrt", lambda dia: True)      # los dos días, dentro del plazo de LANCE
    monkeypatch.setattr(fetch, "_VENTANA_ESPERAS_S", [0, 0])
    monkeypatch.delenv("VRP_BUSQUEDA_VENTANA", raising=False)
    descarga = Descarga()
    monkeypatch.setattr(fetch.earthaccess, "download", descarga)
    fetch.reiniciar_ventana()
    try:
        assert fetch.configurar_ventana([d1, d2])
        fetch.configurar_pasadas_objetivo({("MODIS_TERRA", "2026-11-23 05:00"), ("MODIS_TERRA", "2026-11-24 05:05")})
        volcan = dict(VOLCAN, sensors=["MODIS"])
        for d in (d1, d2):
            fetch.fetch_for_volcano(volcan, d, tmp_path / d.strftime("%Y%m%d"), nighttime_only=False,
                                    ahora=datetime(2026, 11, 25))
    finally:
        fetch.reiniciar_ventana()
    assert any(t[0] != t[1] for _, _, t in consultas), "la búsqueda pasó por la ventana"
    assert any(v == "6.1NRT" for _, v, _ in consultas), "el día parcial pidió el complemento NRT"
    assert [n for n in descarga.pedidos if n.startswith("MOD021KM")] == [std[0]["umm"]["GranuleUR"]]


# ── (5) S220, arreglo menor: el selector pregunta a CMR con la misma caja que fetch ─────────────────────────────────
# POR QUÉ. pipeline/fetch.py busca los gránulos de un volcán con la caja `lon ± radius_km/111, lat ± radius_km/111`
# (`_buscar_en_cmr`) y después exige el mismo minuto. El selector preguntaba por el minuto sin caja: daba por «Standard
# en CMR» un archivo que fetch nunca baja porque no toca el volcán. Caso real, data/sombra_34/Mentolat.json: el record
# VIIRS_NOAA21_750 del 2026-11-27 06:00 salió del gránulo NRT VJ202MOD_NRT.A2026331.0600 (escena inválida, sin datos
# en la grilla: el volcán quedó en la costura entre dos gránulos); el Standard de las 06:00 existe pero no toca la caja
# de Mentolat, y la pasada ya tiene su record Standard de las 05:54. Sin caja, el barrido lo elegía cada miércoles y
# fetch bajaba 0 gránulos. Con la caja, ese record queda como «borde»: se avisa, no entra en la matriz.

MENTOLAT_STD_0600 = "VJ202MOD.A2026331.0600.021.2026331122012.nc"


def _cmr_con_caja(dentro=(), fuera=()):
    """CMR falso: `dentro` sale con o sin caja; `fuera` sólo cuando la consulta no trae caja (no toca el volcán)."""
    pedidos = []

    def consultar(params):
        pedidos.append(params)
        nombres = list(dentro) + ([] if params.get("bounding_box") else list(fuera))
        return {"items": [{"umm": {"GranuleUR": "LAADS:1", "DataGranule": {"Identifiers": [
            {"IdentifierType": "ProducerGranuleId", "Identifier": n}]}}} for n in nombres]}
    return consultar, pedidos


def test_caja_del_volcan_igual_que_fetch():
    bn = _bn()
    vol = {v["name"]: v for v in yaml.safe_load((ROOT / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
    for nombre in ("Mentolat", "Lascar"):
        v = vol[nombre]
        d = v.get("radius_km", 30) / 111.0
        assert bn.caja_de_volcan(nombre) == pytest.approx((v["lon"] - d, v["lat"] - d, v["lon"] + d, v["lat"] + d))
    assert bn.caja_de_volcan("NoExiste") is None


def test_cmr_se_pregunta_con_la_caja():
    bn = _bn()
    consultar, pedidos = _cmr_con_caja(dentro=[MENTOLAT_STD_0600])
    caja = (-73.125, -44.745, -73.035, -44.655)
    assert bn.standard_en_cmr("VIIRS_NOAA21_750", "2026-11-27 06:00", consultar, caja=caja) is True
    assert pedidos[0]["bounding_box"] == "-73.125,-44.745,-73.035,-44.655"


def test_standard_que_no_toca_el_volcan_es_borde_y_no_entra_en_la_matriz():
    bn = _bn()
    consultar, pedidos = _cmr_con_caja(fuera=[MENTOLAT_STD_0600])
    caja = bn.caja_de_volcan("Mentolat")
    assert bn.estado_standard("VIIRS_NOAA21_750", "2026-11-27 06:00", caja, consultar) == "borde"
    assert [bool(p.get("bounding_box")) for p in pedidos] == [True, False]
    # control: si el Standard sí toca el volcán, es True con una sola consulta
    consultar2, pedidos2 = _cmr_con_caja(dentro=[MENTOLAT_STD_0600])
    assert bn.estado_standard("VIIRS_NOAA21_750", "2026-11-27 06:00", caja, consultar2) is True
    assert len(pedidos2) == 1
    # sin Standard de ese minuto en ninguna parte: False
    consultar3, _ = _cmr_con_caja()
    assert bn.estado_standard("VIIRS_NOAA21_750", "2026-11-27 06:00", caja, consultar3) is False
    e = {"carpeta": "sombra_34", "volcan": "Mentolat", "sensor": "VIIRS_NOAA21_750",
         "datetime_utc": "2026-11-27 06:00", "standard_cmr": "borde"}
    assert bn.armar_matriz([e]) == []


def test_main_mentolat_borde_se_avisa_y_no_se_barre(tmp_path, capsys, monkeypatch):
    bn = _bn()
    carpeta = tmp_path / "data" / "sombra_34"
    carpeta.mkdir(parents=True)
    (carpeta / "Mentolat.json").write_text(json.dumps({"volcano": "Mentolat", "records": [
        _rec("VIIRS_NOAA21_750", "2026-11-27 05:54", "standard",
             granule="VJ202MOD.A2026331.0554.021.2026331121645.nc"),
        _rec("VIIRS_NOAA21_750", "2026-11-27 06:00", "nrt",
             granule="VJ202MOD_NRT.A2026331.0600.021.2026331074824.nc")]}), encoding="utf-8")
    consultar, _ = _cmr_con_caja(fuera=[MENTOLAT_STD_0600])
    monkeypatch.setattr(bn, "_consultar_cmr", consultar)
    salida = tmp_path / "sel.json"
    assert bn.main(["--raiz", str(tmp_path), "--carpeta", "sombra_34", "--hoy", "2026-12-12", "--cmr",
                    "--salida-json", str(salida)]) == 0
    d = json.loads(salida.read_text(encoding="utf-8"))
    [e] = d["elegidos"]
    assert e["standard_cmr"] == "borde" and e["vecino_standard"] == "2026-11-27 05:54"
    assert d["matriz"] == []
    out = capsys.readouterr().out
    assert "::notice::" in out and "Mentolat" in out and "05:54" in out
