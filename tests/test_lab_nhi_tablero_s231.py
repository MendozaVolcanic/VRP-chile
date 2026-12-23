"""S231: laboratorio NHI automatizado para los 11 volcanes con MIROVA, vigilado y con lugar para una variante.

Dos preguntas del instrumento (GUIA_MAESTRA_AUDITORIAS.md §3):
1. Si el flujo escribiera fuera de data/laboratorio_nhi, usara el token del NRT o quedara verde sin datos nuevos,
   ¿fallaría alguna prueba? Sí: guardia estática del workflow, guardia de disco con un árbol falso y compuerta de
   frescura con series viejas sintéticas.
2. Si una variante cambiara los números de v1.5, ¿se vería? Sí: la misma toma con y sin variante debe dar los mismos
   campos de v1.5, byte a byte en el PNG principal.
"""
import json
import re
from pathlib import Path

import numpy as np
import pytest
import yaml

from swir import nhi

RAIZ = Path(__file__).resolve().parent.parent
WF = RAIZ / ".github" / "workflows" / "laboratorio-nhi.yml"
TIER_A = {"PuyehueCordonCaulle", "Villarrica", "Lascar", "Copahue", "NevadosDeChillan", "Llaima", "Chaiten",
          "PlanchonPeteroa", "Lastarria", "Isluga", "Tupungatito"}


def _escena():
    """Recorte sintético de 30 × 30 píxeles de 20 m con 4 píxeles de intensidad alta en el centro."""
    forma, t, crs = (30, 30), (240000.0, 20.0, 0.0, 5633000.0, 0.0, -20.0), "EPSG:32719"
    lat, lon = nhi.xy_a_latlon(crs, 240300.0, 5632700.0)
    area = {"id": "prueba", "volcan": "Villarrica", "nombre": "prueba", "lat": lat, "lon": lon, "forma": "circulo",
            "radio_m": 100, "recorte_m": 300, "tesela": "19HBS", "desde": "2024-01-01",
            "superficie_caliente": "medida", "fuente_centro": "sintético"}
    rad = {b: np.full(forma, v) for b, v in (("b703", 20.0), ("b800", 30.0), ("b1600", 10.0), ("b2200", 5.0))}
    rad["b800"][14:16, 14:16] = 12.0; rad["b1600"][14:16, 14:16] = 40.0; rad["b2200"][14:16, 14:16] = 30.0
    return area, rad, t, crs


META = {"producto": "P", "cenit_solar_deg": 40.0, "href_l2a_corregido": False, "centro_px": [15.0, 15.0],
        "pixel_m": 20.0, "sensor": "S2"}
PROPS = {"datetime": "2024-02-02T14:43:55Z", "platform": "sentinel-2a", "eo:cloud_cover": 5.0}


class _Item:
    def __init__(self, id_, fecha, plat):
        self.id = id_; self.properties = {"datetime": fecha, "platform": plat, "eo:cloud_cover": 0.0}

# ── Tarea 2: medición del centro y propuesta de área ──
def _medidor():
    import importlib.util
    spec = importlib.util.spec_from_file_location("medir_centros_nhi", RAIZ / "scripts" / "medir_centros_nhi.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def test_centroide_pesado_por_2200():
    m = _medidor()
    sel = np.zeros((3, 3), bool); sel[1, 0] = sel[1, 2] = True
    x = np.array([[0.0, 10.0, 20.0]] * 3); y = np.array([[0.0] * 3, [5.0] * 3, [9.0] * 3])
    w = np.zeros((3, 3)); w[1, 0] = 1.0; w[1, 2] = 3.0
    assert m.centroide_pesado(sel, w, x, y) == pytest.approx((15.0, 5.0))
    assert m.centroide_pesado(np.zeros((3, 3), bool), w, x, y) is None


def test_proponer_area_radio_del_crater_y_centro_medido_o_del_crater():
    m = _medidor()
    crater = {"lat": -37.8541, "lon": -71.1612, "radio_m": 350, "fuente_radio": "prueba"}
    base = {"lat_medido": -37.855, "lon_medido": -71.160}
    medida = m.proponer_area({**base, "n_con_nhi": 25, "dispersion_mediana_m": 30.0, "p95_dist_m": 233.0}, crater)
    assert medida == {"lat": -37.855, "lon": -71.160, "radio_m": 350, "recorte_m": 550,
                      "superficie_caliente": "medida", "calor_fuera_del_radio": False}
    lago = m.proponer_area({**base, "n_con_nhi": 25, "dispersion_mediana_m": 30.0, "p95_dist_m": 40.0},
                           {**crater, "radio_m": 100})
    assert lago["radio_m"] == 100 and lago["recorte_m"] == 300
    afuera = m.proponer_area({**base, "n_con_nhi": 25, "dispersion_mediana_m": 30.0, "p95_dist_m": 500.0}, crater)
    assert afuera["calor_fuera_del_radio"] is True
    for pocas in ({"n_con_nhi": 9, "dispersion_mediana_m": 30.0, "p95_dist_m": 50.0},
                  {"n_con_nhi": 40, "dispersion_mediana_m": 61.0, "p95_dist_m": 50.0},
                  {"n_con_nhi": 0, "dispersion_mediana_m": None, "p95_dist_m": None}):
        p = m.proponer_area({**base, **pocas}, crater)
        assert p == {"lat": -37.8541, "lon": -71.1612, "radio_m": 350, "recorte_m": 550,
                     "superficie_caliente": "no_medida", "calor_fuera_del_radio": False}


def test_bloque_yaml_se_niega_si_el_calor_cae_fuera_del_radio():
    m = _medidor()
    med = {"volcan": "Copahue", "tesela": "19HCD", "n_revisadas": 100, "n_con_nhi": 25, "dispersion_mediana_m": 30.0,
           "p95_dist_m": 500.0, "dist_al_vent_m": 40.0, "lat_medido": -37.855, "lon_medido": -71.16,
           "desde": "2025-01-01", "hasta": "2026-12-20", "toma_mas_clara": "S2B_19HCD_20250301_0_L1C"}
    crat = {"Copahue": {"lat": -37.8541, "lon": -71.1612, "radio_m": 350, "fuente_radio": "prueba",
                        "foco": "crater_activo", "fuente_centro": "cita del centro"}}
    with pytest.raises(ValueError, match="Copahue"):
        m.bloque_yaml([med], crat)
    texto = m.bloque_yaml([{**med, "p95_dist_m": 200.0}], crat)
    assert "  - id: copahue_crater" in texto and "    radio_m: 350" in texto and "Prueba" in texto
    # S231: misma convención que lascar_crater y chillan_crater (#1404): foco y fuente_radio como campos propios.
    import yaml as _y
    area = _y.safe_load("areas:\n" + texto)["areas"][0]
    assert area["foco"] == "crater_activo" and area["fuente_radio"].strip() == "Prueba."
    assert area["superficie_caliente"] == "medida" and "Radio" not in area["fuente_centro"]
    sin = _y.safe_load("areas:\n" + m.bloque_yaml([{**med, "p95_dist_m": None, "n_con_nhi": 2}], crat))["areas"][0]
    assert sin["superficie_caliente"] == "no_medida" and sin["fuente_centro"].startswith("Cita del centro")


# ── Tarea 13a: una banda entera vacía con las otras con datos es una lectura rota, no una toma sin dato ──
# POR QUÉ: con la red inestable, 8 lecturas JP2 de unos 120 recortes quedaron con una banda entera en 0 sin error
# (informe de causas S231, §8d). DN 0 pasa a NaN, el área queda incompleta y la toma se anotaba en ids_vistos: se
# perdía para siempre sin aviso. Ahora se reintenta, y si sigue rota queda como error (se reintenta mañana).
def test_banda_vacia_se_reintenta_y_queda_como_error(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _escena()
    rota = {**rad, "b1600": np.full_like(rad["b1600"], np.nan)}
    llamadas = []

    def leer(item, lugar, cache):
        llamadas.append(item.id)
        return rota, t, crs, dict(META)
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: [_Item("S2A_19HBS_20240202_0_L1C", "2024-02-02T14:43:55Z", "sentinel-2a")])
    monkeypatch.setattr(lab, "leer_toma", leer)
    monkeypatch.setattr(lab.time, "sleep", lambda s: None)
    serie, err, n = lab.correr_area(area, "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    assert len(llamadas) == 3, "la banda vacía no se reintentó"
    assert serie["tomas"] == [] and "S2A_19HBS_20240202_0_L1C" not in serie.get("ids_vistos", [])
    assert err and "b1600" in err[0][1]


def test_todas_las_bandas_vacias_no_es_lectura_rota(tmp_path, monkeypatch):
    """Fuera de la huella de la tesela todas las bandas vienen vacías a la vez: eso es «sin dato», no corrupción."""
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _escena()
    vacia = {b: np.full_like(v, np.nan) for b, v in rad.items()}
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: [_Item("S2A_19HBS_20240202_0_L1C", "2024-02-02T14:43:55Z", "sentinel-2a")])
    monkeypatch.setattr(lab, "leer_toma", lambda i, l, c: (vacia, t, crs, dict(META)))
    serie, err, n = lab.correr_area(area, "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    assert not err and serie["tomas"] == [] and serie["ids_vistos"] == ["S2A_19HBS_20240202_0_L1C"]


def test_bandas_vacias_funcion_pura():
    from swir import laboratorio_nhi as lab
    llena = np.ones((3, 3)); vacia = np.full((3, 3), np.nan)
    assert lab.bandas_vacias({"b703": llena, "b800": vacia, "b1600": llena, "b2200": llena}) == ["b800"]
    assert lab.bandas_vacias({"b703": vacia, "b800": vacia}) == []
    assert lab.bandas_vacias({"b703": llena, "qa": np.zeros((3, 3))}) == []      # la máscara QA de Landsat no cuenta


# ── Tarea 4: línea de comandos ──
def _areas_falsas():
    return [{"id": "a1", "volcan": "Lascar", "tesela": "19KFQ", "desde": "2025-01-01"},
            {"id": "a2", "volcan": "Villarrica", "tesela": "19HBS", "desde": "2022-09-01"}]


def test_main_volcan_y_sin_indice(monkeypatch):
    from swir import laboratorio_nhi as lab
    llamados, indices = [], []
    monkeypatch.setattr(lab, "cargar_areas", lambda *a, **k: _areas_falsas())
    monkeypatch.setattr(lab, "correr_grupo", lambda g, *a, **k: (llamados.append([x["id"] for x in g]) or ({}, 0, False)))
    monkeypatch.setattr(lab, "indice", lambda *a, **k: indices.append(1))
    assert lab.main(["--volcan", "Lascar", "--sin-indice", "--sensores", "s2"]) == 0
    assert llamados == [["a1"]] and indices == []
    assert lab.main(["--volcan", "Nadie", "--sensores", "s2"]) == 2


def test_main_solo_indice_no_procesa(monkeypatch):
    from swir import laboratorio_nhi as lab
    llamados, indices = [], []
    monkeypatch.setattr(lab, "cargar_areas", lambda *a, **k: _areas_falsas())
    monkeypatch.setattr(lab, "correr_grupo", lambda g, *a, **k: (llamados.append(g) or ({}, 0, False)))
    monkeypatch.setattr(lab, "indice", lambda *a, **k: indices.append(1))
    monkeypatch.setattr("swir.comparar_variantes_nhi.main", lambda argv=None: 0)      # no escribir en los datos reales
    assert lab.main(["--solo-indice"]) == 0
    assert llamados == [] and indices == [1]


def test_rehacer_vuelve_a_leer_tomas_ya_vistas(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _escena()
    items = [_Item("S2A_19HBS_20240202_0_L1C", "2024-02-02T14:43:55Z", "sentinel-2a")]
    llamadas = []

    def leer_falso(item, lugar, cache):
        llamadas.append(item.id)
        return rad, t, crs, dict(META)
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: list(items))
    monkeypatch.setattr(lab, "leer_toma", leer_falso)
    lab.correr_grupo([area], "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    lab.correr_grupo([area], "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    assert llamadas == ["S2A_19HBS_20240202_0_L1C"], "sin --rehacer una toma vista no se vuelve a leer"
    lab.correr_grupo([area], "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1, rehacer=True)
    assert llamadas == ["S2A_19HBS_20240202_0_L1C"] * 2


# ── Tarea 5: frescura ──
def _serie_con(tmp_path, aid, fechas_s2=(), fechas_l=()):
    tomas = [{"id": f"s{i}", "fecha_utc": f, "sensor": "S2"} for i, f in enumerate(fechas_s2)]
    tomas += [{"id": f"l{i}", "fecha_utc": f, "sensor": "L9"} for i, f in enumerate(fechas_l)]
    d = tmp_path / "data" / "laboratorio_nhi" / aid
    d.mkdir(parents=True)
    (d / "serie.json").write_text(json.dumps({"tomas": tomas}), encoding="utf-8")


def test_frescura_nulo_y_positivo(tmp_path):
    import datetime as dt
    from swir import frescura_nhi as fr
    ahora = dt.datetime(2026, 12, 21, 12, tzinfo=dt.timezone.utc)
    _serie_con(tmp_path, "fresca", ["2026-12-15T14:40:00Z"], ["2026-12-05T14:30:00Z"])
    _serie_con(tmp_path, "vieja", ["2026-12-01T14:40:00Z"])
    _serie_con(tmp_path, "landsat_vieja", ["2026-12-20T14:40:00Z"], ["2026-11-01T14:30:00Z"])
    _serie_con(tmp_path, "sin_landsat", ["2026-12-20T14:40:00Z"])
    areas = [{"id": x} for x in ("fresca", "vieja", "landsat_vieja", "sin_landsat", "sin_serie")]
    pr = fr.evaluar(areas, tmp_path, ahora, 12, 24)
    assert not any(p.startswith("fresca:") or p.startswith("sin_landsat:") for p in pr), pr
    assert any(p.startswith("vieja: última toma Sentinel-2 del 2026-12-01") for p in pr), pr
    assert any(p.startswith("landsat_vieja: última toma Landsat del 2026-11-01") for p in pr), pr
    assert "sin_serie: no tiene serie.json" in pr
    assert len(pr) == 3


def test_frescura_main_filtra_por_volcan_y_sale_1(tmp_path, monkeypatch):
    import datetime as dt
    from swir import frescura_nhi as fr
    _serie_con(tmp_path, "a1", ["2020-01-01T14:40:00Z"])
    cfg = {"frescura": {"max_dias_s2": 12, "max_dias_landsat": 24},
           "areas": [{"id": "a1", "volcan": "Lascar"}, {"id": "a2", "volcan": "Villarrica"}]}
    monkeypatch.setattr(fr, "leer_config", lambda: cfg)
    monkeypatch.setattr(fr, "RAIZ", tmp_path)
    assert fr.main(["--volcan", "Lascar"]) == 1
    assert fr.main(["--volcan", "Nadie"]) == 2


# ── Tarea 7: guardia de disco e importaciones ──
def _foto(raiz):
    return {p.relative_to(raiz).as_posix(): p.read_bytes() for p in raiz.rglob("*") if p.is_file()}


def test_correr_grupo_solo_escribe_en_data_laboratorio_nhi(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    area, rad, t, crs = _escena()
    (tmp_path / "data" / "mirova_equivalent").mkdir(parents=True)
    (tmp_path / "data" / "mirova_equivalent" / "Villarrica.json").write_text(
        json.dumps({"records": [{"datetime_utc": "2024-02-02 06:12", "vrp_mw": 1.5, "solar_zenith_deg": 120,
                                 "sensor": "VIIRS_750"}]}), encoding="utf-8")
    (tmp_path / "pipeline").mkdir()
    (tmp_path / "pipeline" / "store.py").write_text("# no tocar\n", encoding="utf-8")
    (tmp_path / "latest_consolidado.csv").write_text("Fecha_Satelite_UTC,Volcan,Sensor,VRP_MW\n", encoding="utf-8")
    antes = _foto(tmp_path)
    items = [_Item("S2A_19HBS_20240202_0_L1C", "2024-02-02T14:43:55Z", "sentinel-2a")]
    monkeypatch.setattr(lab, "buscar", lambda a, d, h: list(items))
    monkeypatch.setattr(lab, "leer_toma", lambda item, lugar, cache: (rad, t, crs, dict(META)))
    res, n, _ = lab.correr_grupo([area], "2024-01-01", "2024-03-01", raiz=tmp_path, hilos=1)
    assert n == 1 and res["prueba"][0]["tomas"], "control: la corrida tiene que haber escrito algo"
    despues = _foto(tmp_path)
    cambiados = {k for k in set(antes) | set(despues) if antes.get(k) != despues.get(k)}
    assert cambiados and all(k.startswith("data/laboratorio_nhi/") for k in cambiados), cambiados


def test_el_laboratorio_no_importa_la_deteccion():
    import ast
    for nombre in ("laboratorio_nhi.py", "nhi.py", "frescura_nhi.py", "nhi_variantes.py", "comparar_variantes_nhi.py"):
        arbol = ast.parse((RAIZ / "swir" / nombre).read_text(encoding="utf-8"))
        mods = {n.module for n in ast.walk(arbol) if isinstance(n, ast.ImportFrom) and n.module}
        mods |= {a.name for n in ast.walk(arbol) if isinstance(n, ast.Import) for a in n.names}
        assert not any(m == "pipeline" or m.startswith("pipeline.") or m == "store" for m in mods), (nombre, mods)


# ── Tarea 6: el flujo no toca lo operacional ──
def _wf():
    texto = WF.read_text(encoding="utf-8")
    return texto, yaml.safe_load(texto)


def _runs(job):
    return [str(p.get("run", "")) for p in job.get("steps", [])]


def test_workflow_matriz_por_volcan_indice_al_final_y_aviso():
    texto, wf = _wf()
    assert "on" in wf, "Norway Problem: 'on' tiene que ir entre comillas (A43)"
    j = wf["jobs"]
    assert set(j) == {"lista", "serie", "indice", "noche", "aviso"}   # noche: S234, tests/test_lab_noche_landsat_s234.py
    assert j["serie"]["needs"] == "lista"
    est = j["serie"]["strategy"]
    assert est["fail-fast"] is False and est["max-parallel"] == 2
    assert "fromJson(needs.lista.outputs.volcanes)" in str(est["matrix"]["volcan"])
    serie = "\n".join(_runs(j["serie"]))
    assert "--volcan" in serie and "--sin-indice" in serie and "swir.frescura_nhi" in serie
    assert "--solo-indice" in "\n".join(_runs(j["indice"]))
    assert "serie" in (j["indice"]["needs"] if isinstance(j["indice"]["needs"], list) else [j["indice"]["needs"]])
    assert j["aviso"]["if"].replace("${{", "").replace("}}", "").strip() == "failure()"


def test_workflow_solo_agrega_data_laboratorio_nhi_y_vigila_lo_escrito():
    _, wf = _wf()
    for nombre in ("serie", "indice"):
        runs = _runs(wf["jobs"][nombre])
        adds = [l.strip() for r in runs for l in r.splitlines() if l.strip().startswith("git add")]
        assert adds == ["git add data/laboratorio_nhi"], (nombre, adds)
        guardia = next(i for i, r in enumerate(runs) if "fuera de data/laboratorio_nhi" in r)
        commit = next(i for i, r in enumerate(runs) if "git commit" in r)
        assert guardia < commit, f"{nombre}: la guardia de escritura va antes del commit"
    for r in _runs(wf["jobs"]["serie"]) + _runs(wf["jobs"]["indice"]):
        for prohibido in ("git rm", "git checkout --", "git reset", "data/mirova_equivalent/*", "pipeline/"):
            assert prohibido not in r, prohibido


def test_workflow_sin_token_del_nrt_ni_pipeline():
    texto, wf = _wf()
    assert "EARTHDATA" not in texto, "el token del NRT no se usa en el laboratorio"
    assert set(re.findall(r"secrets\.(\w+)", texto)) <= {"USGS_USERNAME", "USGS_M2M_TOKEN"}
    grupos = [str((wf.get("concurrency") or {}).get("group", ""))]
    grupos += [str((j.get("concurrency") or {}).get("group", "")) for j in wf["jobs"].values()]
    assert "push-main" not in grupos, "contrato G4: reintento propio, no el grupo push-main"
    assert wf["permissions"] == {"contents": "write", "issues": "write"}
    for job in wf["jobs"].values():
        for p in job.get("steps", []):
            sparse = str((p.get("with") or {}).get("sparse-checkout", ""))
            assert not re.search(r"(?m)^\s*pipeline\b", sparse), "el flujo no baja pipeline/"
            if "USGS" in str(p.get("env", "")):
                assert re.search(r"swir\.(laboratorio_nhi|noche_landsat)\b", str(p.get("run", ""))), "la credencial va sólo al paso que lee Landsat"


def test_workflow_guardia_antes_del_commit_aunque_la_serie_termine_en_rojo():
    """El commit corre aunque la serie termine en rojo (lo de Sentinel-2 ya calculado se guarda, verificador S231 V4),
    así que la guardia de escritura tiene que correr en las mismas condiciones y el commit exige que haya pasado: si no,
    una serie roja saltaría la guardia y el commit subiría lo que haya escrito."""
    _, wf = _wf()
    for nombre in ("serie", "indice"):
        pasos = wf["jobs"][nombre]["steps"]
        guardia = next(p for p in pasos if "fuera de data/laboratorio_nhi" in str(p.get("run", "")))
        commit = next(p for p in pasos if "git commit" in str(p.get("run", "")))
        assert guardia.get("id"), nombre
        assert f"steps.{guardia['id']}.outcome == 'success'" in str(commit.get("if", "")), (nombre, commit.get("if"))
        if nombre == "serie":
            assert "always()" in str(guardia.get("if", "")) and "always()" in str(commit.get("if", ""))


# ── Tarea 3: configuración ──
def _config():
    return yaml.safe_load((RAIZ / "config" / "laboratorio_nhi.yaml").read_text(encoding="utf-8"))


def test_los_11_de_la_config_son_los_tier_a_de_volcanoes_yaml():
    d = yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))
    vs = d["volcanoes"] if isinstance(d, dict) else d
    assert {v["name"] for v in vs if v.get("radius_km") == 25} == TIER_A


# POR QUÉ una lista de pendientes con nombre: en Copahue, Llaima y Lastarria (sin píxeles NHI en 2025-2026) no se
# distingue con certeza el borde del cráter activo en la imagen (nieve, hielo o varios cráteres); no se adivina un
# centro ni un radio (plan S231, Tarea 2). Al agregar uno, sale de la lista.
PENDIENTES = {"Copahue", "Llaima", "Lastarria"}


def test_config_cubre_los_11_volcanes_con_mirova():
    vistos = {a["volcan"] for a in _config()["areas"]}
    assert TIER_A - PENDIENTES <= vistos
    assert not (PENDIENTES & vistos), "un pendiente ya tiene área: sacarlo de PENDIENTES"


def test_cada_area_dice_de_donde_sale_su_centro_su_tesela_y_si_vio_calor():
    ids = set()
    for a in _config()["areas"]:
        assert a["id"] not in ids and re.fullmatch(r"[a-z0-9_]+", a["id"]); ids.add(a["id"])
        assert a["fuente_centro"].strip(), a["id"]
        assert re.fullmatch(r"\d{2}[A-Z]{3}", a["tesela"]), a["id"]
        assert a["superficie_caliente"] in ("medida", "no_medida"), a["id"]
        assert a["forma"] in ("circulo", "caja"), a["id"]
        semi = a["radio_m"] if a["forma"] == "circulo" else a["semilado_m"]
        assert a["recorte_m"] >= semi, a["id"]


def test_frescura_y_variantes_declaradas():
    c = _config()
    assert c["frescura"]["max_dias_s2"] > 0 and c["frescura"]["max_dias_landsat"] > 0
    # S234: la única variante es la de laboratorio «junto a calor», verificada aparte; una del autor de la lámina exige su
    # código y su PR propio (plan S231, Tarea 15).
    assert c["variantes_activas"] == ["junto_a_calor"]


# ── Tarea 9 (S234): registro de variantes y la variante «junto a calor» ──
def _v15(rad):
    return nhi.clases_nhi_s2(rad["b703"], rad["b800"], rad["b1600"], rad["b2200"])


def _todo(rad):
    m = np.ones_like(rad["b2200"], dtype=bool)
    return m, np.zeros_like(m), np.zeros_like(m)


def _var(vid, clases, bandas=("b703", "b800", "b1600", "b2200")):
    from swir import nhi_variantes as nv
    return nv.Variante(id=vid, nombre=vid, fuente="prueba", limite="prueba", sensores=("S2",), bandas=bandas, clases=clases)


def _procesar(tmp_path, monkeypatch, activas, rad=None, registro=None, meta=META):
    from swir import laboratorio_nhi as lab
    from swir import nhi_variantes as nv
    area, r0, t, crs = _escena()
    if registro is not None:
        monkeypatch.setattr(nv, "REGISTRO", registro)
    monkeypatch.setattr(lab, "variantes_activas", lambda: list(activas))
    return lab.procesar_radiancias("S2A_19HBS_20240202_0_L1C", PROPS, rad or r0, t, crs, dict(meta), area, tmp_path)


def test_registro_solo_la_variante_de_laboratorio_con_fuente_y_limite():
    from swir import nhi_variantes as nv
    assert list(nv.REGISTRO) == ["junto_a_calor"]
    v = nv.REGISTRO["junto_a_calor"]
    assert v.id == "junto_a_calor" and v.sensores == ("S2",)
    assert "no es la fórmula del autor" in v.nombre and "nube" in v.limite and "si v1.5 no marca nada en el recorte" in v.limite and "18HYB" in v.limite and len(v.fuente) > 40


def test_sin_variantes_la_fila_no_cambia(tmp_path, monkeypatch):
    assert "variantes" not in _procesar(tmp_path, monkeypatch, [])


def test_variante_igual_a_v15_da_lo_mismo_y_no_toca_v15(tmp_path, monkeypatch):
    nombre = "S2A_19HBS_20240202_0_L1C"
    base = _procesar(tmp_path / "a", monkeypatch, [])
    fila = _procesar(tmp_path / "b", monkeypatch, ["igual", "todo"],
                     registro={"igual": _var("igual", _v15), "todo": _var("todo", _todo)})
    assert {k: v for k, v in fila.items() if k != "variantes"} == base
    for n in (f"{nombre}.png", f"{nombre}_img.png"):
        assert (tmp_path / "b" / "recortes" / n).read_bytes() == (tmp_path / "a" / "recortes" / n).read_bytes()
    campos = ("n_media_baja", "n_alta", "n_extrema", "n_total", "suma_b1600", "suma_b2200")
    assert {k: fila["variantes"]["igual"][k] for k in campos} == {k: base[k] for k in campos}
    assert fila["variantes"]["todo"]["n_total"] == base["n_pix_area"] != base["n_total"]
    # El recorte de la variante se guarda sólo si se ve distinto del de v1.5; `png` le dice al visor cuál mostrar.
    assert fila["variantes"]["igual"]["png"] is False and fila["variantes"]["todo"]["png"] is True
    assert not (tmp_path / "b" / "recortes" / f"{nombre}__igual.png").exists()
    assert (tmp_path / "b" / "recortes" / f"{nombre}__todo.png").exists()


def test_png_de_la_variante_mira_las_clases_y_solo_dentro_del_area(tmp_path, monkeypatch):
    """Mismo total con otra clase se ve distinto; una diferencia fuera del círculo no se ve ni se cuenta."""
    def reclasifica(rad):
        m, a, e = _v15(rad)
        return m, e, a

    def fuera(rad):
        m, a, e = _v15(rad); m = m.copy(); m[0, 0] = True
        return m, a, e
    fila = _procesar(tmp_path, monkeypatch, ["reclasifica", "fuera"],
                     registro={"reclasifica": _var("reclasifica", reclasifica), "fuera": _var("fuera", fuera)})
    v = fila["variantes"]
    assert v["reclasifica"]["n_total"] == fila["n_total"] and v["reclasifica"]["png"] is True
    assert v["fuera"]["n_total"] == fila["n_total"] and v["fuera"]["png"] is False

    def ambas(rad):
        m, a, e = reclasifica(rad); m = m.copy(); m[0, 0] = True
        return m, a, e
    _procesar(tmp_path / "c", monkeypatch, ["ambas"], registro={"ambas": _var("ambas", ambas)})
    n = "S2A_19HBS_20240202_0_L1C__"
    assert (tmp_path / "c" / "recortes" / f"{n}ambas.png").read_bytes() == (tmp_path / "recortes" / f"{n}reclasifica.png").read_bytes()


def test_al_rehacer_una_toma_no_queda_un_recorte_viejo_de_la_variante(tmp_path, monkeypatch):
    f = tmp_path / "recortes" / "S2A_19HBS_20240202_0_L1C__igual.png"
    f.parent.mkdir(parents=True); f.write_bytes(b"viejo")
    _procesar(tmp_path, monkeypatch, ["igual"], registro={"igual": _var("igual", _v15)})
    assert not f.exists()


def test_variante_mal_hecha_falla_en_voz_alta():
    from swir import nhi_variantes as nv
    _, rad, _, _ = _escena()
    todo = np.ones((30, 30), bool)
    with pytest.raises(KeyError, match="sin registrar"):
        nv.resumen_variantes(["nadie"], "S2", rad, todo, todo, registro={})
    with pytest.raises(KeyError, match="b490"):
        nv.resumen_variantes(["b"], "S2", rad, todo, todo, registro={"b": _var("b", _v15, ("b490",))})
    solapa = {"s": _var("s", lambda r: (_todo(r)[0], _todo(r)[0], _todo(r)[1]))}
    with pytest.raises(ValueError, match="solapan"):
        nv.resumen_variantes(["s"], "S2", rad, todo, todo, registro=solapa)
    assert nv.resumen_variantes(["s"], "L8", rad, todo, todo, registro=solapa) == {}, "otro sensor: no aplica"


def _rad_variante():
    """5 × 9 píxeles de roca con sol. Fila 2: (2,1) rojo v1.5; (2,2) rojo sólo sin `b800 > 10`; (1,3) violeta sólo sin
    `b703 < 70`, pegado en diagonal a (2,2); (2,7) violeta suelto (nube gruesa), sin v1.5 al lado."""
    rad = {b: np.full((5, 9), v) for b, v in (("b703", 20.0), ("b800", 30.0), ("b1600", 10.0), ("b2200", 5.0))}
    def pon(f, c, b703, b800, b1600, b2200):
        for b, v in zip(("b703", "b800", "b1600", "b2200"), (b703, b800, b1600, b2200)):
            rad[b][f, c] = v
    pon(2, 1, 20, 12, 40, 30); pon(2, 2, 20, 9, 40, 30); pon(1, 3, 100, 300, 80, 60); pon(2, 7, 120, 139, 72, 28)
    return rad


def _clases_jc(rad):
    from swir import nhi_variantes as nv
    return nv.clases_junto_a_calor(rad)


def test_junto_a_calor_agrega_lo_pegado_a_v15_y_no_la_nube_suelta():
    rad = _rad_variante()
    assert [int(x.sum()) for x in _v15(rad)] == [0, 1, 0], "control: v1.5 ve un solo píxel"
    media, alta, extrema = _clases_jc(rad)
    assert not media.any()
    assert sorted(zip(*np.nonzero(alta))) == [(2, 1), (2, 2)]
    assert sorted(zip(*np.nonzero(extrema))) == [(1, 3)], "el violeta entra por la cadena; el (2,7), suelto, no"


def test_junto_a_calor_sin_v15_no_marca_nada():
    rad = _rad_variante()
    rad["b1600"][2, 1] = 10.0; rad["b2200"][2, 1] = 5.0
    assert not any(x.any() for x in _clases_jc(rad))


def test_junto_a_calor_mantiene_los_otros_umbrales_y_contiene_a_v15():
    rad = _rad_variante()
    rad["b1600"][1, 3] = 69.9                                   # el violeta sigue exigiendo 70 en 1,6 um
    assert not _clases_jc(rad)[2].any()
    for b, v in (("b703", 70.0), ("b2200", 2.0)):                # el rojo conserva b703 < 70 y b2200 > 2
        r = _rad_variante(); r[b][2, 2] = v
        assert not _clases_jc(r)[1][2, 2], b
    rng = np.random.default_rng(234)
    r = {b: rng.uniform(0, t, (60, 60)) for b, t in (("b703", 120), ("b800", 60), ("b1600", 100), ("b2200", 60))}
    v15 = np.any(_v15(r), axis=0)
    assert v15.sum() > 100 and not (v15 & ~np.any(_clases_jc(r), axis=0)).any(), "nunca pierde un píxel de v1.5"


def test_junto_a_calor_un_pixel_sin_dato_no_hace_de_puente():
    rad = _rad_variante()
    rad["b703"][2, 2] = np.nan
    media, alta, extrema = _clases_jc(rad)
    assert sorted(zip(*np.nonzero(alta))) == [(2, 1)] and not extrema.any()
    rad = _rad_variante()                                       # sin dato en b703 tampoco es violeta, aunque 1,6 um pase 70
    rad["b703"][1, 3] = np.nan
    assert not _clases_jc(rad)[2].any()


def test_huerfanos_respetan_los_recortes_de_variantes(tmp_path):
    from swir import laboratorio_nhi as lab
    rec = tmp_path / "recortes"; rec.mkdir()
    for n in ("A.png", "A_img.png", "A__v.png", "B.png", "B__v.png"):
        (rec / n).write_bytes(b"x")
    assert lab.borrar_recortes_huerfanos(tmp_path, {"A"}) == 2
    assert sorted(p.name for p in rec.iterdir()) == ["A.png", "A__v.png", "A_img.png"]


def test_la_serie_lleva_el_limite_de_la_variante_y_la_fuente_del_centro(tmp_path, monkeypatch):
    from swir import laboratorio_nhi as lab
    area, _, _, _ = _escena()
    monkeypatch.setattr(lab, "variantes_activas", lambda: ["junto_a_calor"])
    serie = {"tomas": [], "vrp": {}}
    lab.cerrar_serie(area, serie, tmp_path / "x", [], raiz=tmp_path)
    s = lab.leer_serie(tmp_path / "x")
    assert "nube" in s["variantes"]["junto_a_calor"]["limite"] and s["variantes"]["junto_a_calor"]["nombre"]
    assert s["area"]["fuente_centro"] == "sintético"


# ── Tarea 10 (S234): comparación contra v1.5 en las mismas tomas ──
def _t(n15, nv, frac, vid="v"):
    return {"fecha_utc": "2025-01-01T14:00:00Z", "n_total": n15, "frac_area_brillante": frac,
            "variantes": {vid: {"n_total": nv}}}


def test_comparar_limpias_tapadas_y_sin_superficie_caliente():
    from swir import comparar_variantes_nhi as cv
    caliente = {"id": "c", "superficie_caliente": "medida"}
    fria = {"id": "f", "superficie_caliente": "no_medida"}
    series = {"c": (caliente, {"tomas": [_t(10, 12, 0.0), _t(0, 0, 0.1), _t(5, 0, 0.2), _t(0, 7, 0.9), _t(4, 4, 0.9),
                                         {"fecha_utc": "x", "n_total": 3, "frac_area_brillante": 0.0}]}),
              "f": (fria, {"tomas": [_t(0, 0, 0.0), _t(0, 2, 0.0), _t(1, 0, 0.0)]})}
    filas = {f["area"]: f for f in cv.comparar(series, "v")}
    c = filas["c"]
    assert c["tomas_comunes"] == 5 and c["limpias"] == 3
    assert c["pixeles_v15"] == 19 and c["pixeles_variante"] == 23 and c["tomas_con_diferencia"] == 3
    assert c["acuerdo_presencia_limpias"] == round(2 / 3, 3) and c["mediana_dif_n_total_limpias"] == 0
    assert c["tapadas_v15"] == 1 and c["tapadas_con_pixeles_variante"] == 1
    assert c["con_pixeles_variante_sin_superficie_caliente"] is None
    f = filas["f"]
    assert f["con_pixeles_variante_sin_superficie_caliente"] == 1 and f["con_pixeles_v15_sin_superficie_caliente"] == 1


def test_comparar_main_sin_variantes_no_escribe_y_sin_cambios_no_toca_la_hora(tmp_path, monkeypatch):
    from swir import comparar_variantes_nhi as cv
    ruta = tmp_path / "data" / "laboratorio_nhi" / "comparacion_variantes.json"
    monkeypatch.setattr(cv, "RAIZ", tmp_path)
    monkeypatch.setattr(cv, "leer_config", lambda: {"variantes_activas": [], "areas": []})
    assert cv.main([]) == 0 and not ruta.exists()
    (tmp_path / "data" / "laboratorio_nhi" / "c").mkdir(parents=True)
    (tmp_path / "data" / "laboratorio_nhi" / "c" / "serie.json").write_text(json.dumps({"tomas": [_t(1, 2, 0.0)]}), encoding="utf-8")
    monkeypatch.setattr(cv, "leer_config", lambda: {"variantes_activas": ["v"], "areas": [{"id": "c"}, {"id": "sin_serie"}]})
    assert cv.main([]) == 0
    d = json.loads(ruta.read_text(encoding="utf-8")); d["generado_utc"] = "antes"
    ruta.write_text(json.dumps(d), encoding="utf-8")
    assert cv.main([]) == 0
    assert json.loads(ruta.read_text(encoding="utf-8"))["generado_utc"] == "antes", "sin cambios no hay commit diario"


def test_solo_indice_tambien_compara_las_variantes(monkeypatch):
    """El job final del flujo corre --solo-indice, con todas las series ya al día: ahí se rehace la comparación."""
    from swir import comparar_variantes_nhi as cv
    from swir import laboratorio_nhi as lab
    orden = []
    monkeypatch.setattr(lab, "indice", lambda *a, **k: orden.append("indice"))
    monkeypatch.setattr(cv, "main", lambda argv=None: orden.append(("comparar", argv)) or 0)
    assert lab.main(["--solo-indice"]) == 0
    assert orden == ["indice", ("comparar", [])]
    assert any("--solo-indice" in r for r in _runs(_wf()[1]["jobs"]["indice"]))


# ── Tarea 11 (S234): visor ──
FRONT = RAIZ / "frontend"


def _node(prueba):
    import shutil, subprocess
    if not shutil.which("node"):
        pytest.skip("sin node")
    out = subprocess.run(["node", "-e", prueba], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_visor_extra_en_node():
    js = json.dumps(str(FRONT / "experimental" / "nhi_extra.js"))
    r = _node(f"""const X = require({js});
const areas = [{{id: "lascar_crater", volcan: "Lascar", ultima: "2026-12-10T14:30:00Z"}},
               {{id: "villarrica_crater", volcan: "Villarrica", ultima: null}}];
const ahora = Date.parse("2026-12-21T12:00:00Z");
const t = {{id: "T", n_total: 1, n_alta: 1, n_media_baja: 0, n_extrema: 0, png_sin_pintar: true,
           variantes: {{v: {{n_total: 3, n_alta: 2, n_media_baja: 0, n_extrema: 1, png: true}}}}}};
const igual = {{id: "I", n_total: 1, variantes: {{v: {{n_total: 1, png: false}}}}}}, sin = {{id: "L", n_total: 4}};
console.log(JSON.stringify([
  X.areaPedida("?volcan=Lascar", areas), X.areaPedida("?area=villarrica_crater&volcan=Lascar", areas),
  X.areaPedida("?volcan=Nadie", areas), X.areaPedida("", areas),
  X.volcanSinArea("?volcan=Nadie", areas), X.volcanSinArea("?volcan=Lascar", areas), X.volcanSinArea("", areas),
  X.textoFrescura(areas[0], ahora), X.textoFrescura(areas[1], ahora),
  X.textoFrescura({{ultima: "2026-12-20T14:30:00Z"}}, ahora + 36e5 * 5),
  X.conteos(t, null).n_total, X.conteos(t, "v").n_total, X.conteos(sin, "v").n_total,
  X.sufijoRecorte(t, null), X.sufijoRecorte(t, "v"), X.sufijoRecorte(igual, "v"), X.sufijoRecorte(sin, "v")]));""")
    assert r[:4] == ["lascar_crater", "villarrica_crater", None, None]
    assert r[4:7] == ["Nadie", None, None]
    assert r[7] == "última toma hace 10 días" and r[8] == "sin tomas todavía" and r[9] == "última toma hace 1 día"
    assert r[10:13] == [1, 3, 4]
    assert r[13:] == ["", "__v", "", ""], "sin variante, sin diferencia o sin bloque se muestra el recorte de v1.5"


def test_visor_recorte_y_detalle_de_la_variante_en_node():
    js = (FRONT / "experimental" / "nhi.js").read_text(encoding="utf-8")
    trozo = js[js.index("const NUBE_PCT"):js.index("async function pintarMosaico")] \
        + js[js.index("function detalleVariante"):js.index("async function abrir")]
    extra = json.dumps(str(FRONT / "experimental" / "nhi_extra.js"))
    r = _node(f"""const NHIX = require({extra}); const BASE = "B/";
{trozo}
estado.area = "a";
const t = {{id: "X", sensor: "S2", n_total: 1, variantes: {{junto_a_calor: {{n_total: 3, n_alta: 2, n_media_baja: 0, n_extrema: 1, png: true}}}}}};
const c = [estado.variante, urlRecorte(t, false), detalleVariante(t)];
estado.variante = "junto_a_calor";
c.push(urlRecorte(t, false), urlRecorte(t, true), detalleVariante(t), detalleVariante({{sensor: "L8", variantes: {{}}}}), detalleVariante({{sensor: "S2"}}));
console.log(JSON.stringify(c));""")
    assert r[:3] == [None, "B/a/recortes/X.png", ""], "al abrir la página se ve v1.5"
    assert r[3:5] == ["B/a/recortes/X__junto_a_calor.png", "B/a/recortes/X_img.png"]
    assert "Variante de laboratorio: <b>3</b>" in r[5] and "son del NHI Tool v1.5" in r[5]
    assert "no aplica a Landsat" in r[6] and "sin calcular" in r[7]


def test_visor_v15_por_defecto_y_variante_apagada_con_su_limite():
    html = (FRONT / "experimental" / "nhi.html").read_text(encoding="utf-8")
    js = (FRONT / "experimental" / "nhi.js").read_text(encoding="utf-8")
    assert "No es MIROVA ni el VRP" in html and "CNR-IMAA" in html
    assert html.index('src="nhi_extra.js"') < html.index('src="nhi.js"')
    casilla = re.search(r'<input type="checkbox" id="chk-variante"[^>]*>', html).group(0)
    assert "checked" not in casilla and re.search(r"\bvariante: null", js), "apagada por defecto"
    assert 'id="nota-variante"' in html and ".limite" in js, "al encenderla se lee su límite"


def test_historia_landsat_nombra_todos_los_volcanes_con_landsat():
    """El párrafo decía cuatro volcanes cuando la serie ya tenía ocho."""
    html = (FRONT / "experimental" / "nhi.html").read_text(encoding="utf-8")
    p = re.sub(r"\s+", " ", html[html.index("<b>Historia Landsat.</b>"):html.index("</div>", html.index("<b>Historia Landsat.</b>"))])
    rotulo = {"Villarrica": "Villarrica", "Lascar": "Láscar", "NevadosDeChillan": "Chillán", "PuyehueCordonCaulle": "Cordón Caulle",
              "PlanchonPeteroa": "Planchón-Peteroa", "Chaiten": "Chaitén", "Isluga": "Isluga", "Tupungatito": "Tupungatito"}
    for v in sorted({a["volcan"] for a in _config()["areas"]}):
        assert rotulo[v] in p, v


def test_la_pagina_swir_enlaza_al_laboratorio_y_la_vista_operacional_no_lee_sus_datos():
    assert 'href="experimental/nhi.html"' in (FRONT / "swir.html").read_text(encoding="utf-8")
    for f in [FRONT / n for n in ("index.html", "diario.html", "mosaico.html")] + \
             [p for p in FRONT.glob("*.js") if p.name != "swir.js"]:
        assert "laboratorio_nhi" not in f.read_text(encoding="utf-8"), f"{f.name} lee datos del laboratorio NHI"


# ── S234: el archivo público de MIROVA escribe los nombres con tilde o en otro orden ──
def test_osf_encuentra_los_nombres_que_mirova_escribe_distinto(tmp_path):
    """Láscar salía sin VRP de MIROVA y sin aviso: el archivo dice «Láscar» y se buscaba «Lascar»."""
    from swir import laboratorio_nhi as L
    nombres = {"Lascar": "Láscar", "NevadosDeChillan": "Chillán, Nevados de", "PlanchonPeteroa": "Planchón-Peteroa",
               "PuyehueCordonCaulle": "Puyehue-Cordón Caulle", "Villarrica": "Villarrica"}
    ruta = tmp_path / "osf.csv"
    filas = "".join(f'"{n}",0,16/03/2020 05:30,2000000,375\n' for n in nombres.values())
    ruta.write_text("Volc_Name,Dayflag,timeUTC,VRP,Resolution\n" + filas, encoding="utf-8")
    for volcan in nombres:
        assert L.vrp_mirova_osf(str(ruta), volcan, -23.36, -67.73) == [["2020-03-16 05:30", 2.0, "375 m"]], volcan


def test_osf_sin_filas_del_volcan_avisa(tmp_path, capsys):
    from swir import laboratorio_nhi as L
    ruta = tmp_path / "osf.csv"
    ruta.write_text('Volc_Name,Dayflag,timeUTC,VRP,Resolution\n"Etna",0,16/03/2020 05:30,2000000,375\n', encoding="utf-8")
    assert L.vrp_mirova_osf(str(ruta), "Tupungatito", -33.4, -69.8) == []
    assert "::warning::" in capsys.readouterr().out
