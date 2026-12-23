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
    for nombre in ("laboratorio_nhi.py", "nhi.py", "frescura_nhi.py"):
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
    assert c["variantes_activas"] == [], "ninguna variante se activa sin su código y su PR propio (Tarea 15)"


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
