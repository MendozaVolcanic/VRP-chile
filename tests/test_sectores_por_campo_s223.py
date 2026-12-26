# -*- coding: utf-8 -*-
"""S223: la vista «Calor nocturno por sector» del Laboratorio separa cada campo geotermal y se rehace sola cada día
(experiments/_s221_series/series.py, frontend/experimental/sectores.html, .github/workflows/sectores-laboratorio.yml).

POR QUÉ: hasta S222 todos los campos geotermales de un volcán iban en una sola fila «geotermia» (en Cordón Caulle,
El Azufral, Las Sopas, Los Venados y Trahuilco juntos); para seguir un campo hay que verlo como su propia serie. Lo que
tiene que seguir valiendo: cada píxel alertado cae en un solo sector, con la precedencia del config (cráter primero;
entre campos que se tocan, el primero de la lista), y la suma de los sectores de una pasada sigue dando el VRP
publicado de esa pasada (D32). Y la serie se rehace cada día aunque la nubosidad de ERA5 no llegue.
"""
import importlib.util
import math
from pathlib import Path

import numpy as np
import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("series_s223", RAIZ / "experiments" / "_s221_series" / "series.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
P = S.P

CONF = yaml.safe_load((RAIZ / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8"))
VY = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
PCC = "PuyehueCordonCaulle"
WF = RAIZ / ".github" / "workflows" / "sectores-laboratorio.yml"


def _areas(volcan, conf=CONF):
    return P.Areas(volcan, RAIZ, conf, VY[volcan])


def _pix(a, lat, lon, bt=290.0):
    x, y = a.a_km(lat, lon)
    return {"lat": lat, "lon": lon, "dist_km": round(math.hypot(x, y), 3), "bt_k": bt}


def _punto(a, x_km, y_km):
    return a.lat0 + y_km / P.KM_LAT, a.lon0 + x_km / a.kx


def _record(pixeles, fam="VIIRS375", t_bk=270.0):
    sensor = {"VIIRS750": "VIIRS_NOAA20_750", "MODIS": "MODIS_AQUA", "VIIRS375": "VIIRS_NOAA20"}[fam]
    lam = P.FAMILIAS[fam]["lam_mir"]
    coef = P.FAMILIAS[fam]["coef"]
    l_hot = sum(P.radiancia_pixel(q["bt_k"], fam) for q in pixeles)
    l_bk = len(pixeles) * float(P.temperatura_a_radiancia(np.array([t_bk]), lam)[0])
    return {"sensor": sensor, "vrp_mw": round(coef * (l_hot - l_bk), 3), "n_anomalous_pixels": len(pixeles),
            "anomaly_pixels": pixeles, "diag_codigo_mirova": {"L_hot": l_hot, "L_bk": l_bk, "dayflag": 0}}


def _campo(volcan, nombre):
    return next(c for c in CONF["volcanes"][volcan]["geotermia"] if c["nombre"] == nombre)


# ------------------------------------------------------------------ sectores


def test_cordon_caulle_una_fila_por_campo_en_el_orden_del_config():
    a = _areas(PCC)
    secs = S.sectores(a)
    campos = [S.clave_campo(c["nombre"]) for c in CONF["volcanes"][PCC]["geotermia"]]
    assert secs == ["crater"] + campos + ["agua", "vegetacion", "flanco", "resto"]
    assert "geotermia" not in secs
    assert S.nombre_sector(a, S.clave_campo("Las Sopas")) == "Las Sopas"


def test_volcan_sin_campos_no_tiene_filas_de_geotermia():
    a = _areas("Villarrica")
    assert not any(s.startswith("geotermia") for s in S.sectores(a))


@pytest.mark.parametrize("fam", ["VIIRS750", "MODIS", "VIIRS375"])
def test_la_suma_por_pasada_no_cambia_al_separar_los_campos(fam):
    """Cráter, dos píxeles en El Azufral, uno en Las Sopas y uno en el flanco: la suma de los sectores (con los campos
    separados) da el VRP publicado del record, y la de los campos da lo que antes era la fila «geotermia»."""
    a = _areas(PCC)
    az, so = _campo(PCC, "El Azufral"), _campo(PCC, "Las Sopas")
    pix = [_pix(a, *_punto(a, 0.0, 1.0), bt=330.0), _pix(a, az["lat"], az["lon"], bt=300.0),
           _pix(a, az["lat"] + 0.002, az["lon"], bt=296.0), _pix(a, so["lat"], so["lon"], bt=305.0),
           _pix(a, *_punto(a, 6.0, 0.0), bt=292.0)]
    rec = _record(pix, fam=fam)
    p = P.repartir(rec, a)
    s = S.por_sector(p)
    assert {k: v["n"] for k, v in s.items()}.get(S.clave_campo("El Azufral")) == 2
    assert s[S.clave_campo("Las Sopas")]["n"] == 1
    assert sum(v["n"] for v in s.values()) == len(pix)            # cada píxel en un solo sector
    assert abs(sum(v["vrp_mw"] for v in s.values()) - rec["vrp_mw"]) <= p["tol"]
    campos = sum(v["vrp_mw"] for k, v in s.items() if k.startswith("geotermia:"))
    assert campos == pytest.approx(p["areas"]["geotermia"]["vrp_mw"], abs=1e-9)


def test_entre_campos_que_se_tocan_gana_el_primero_de_la_lista():
    conf = yaml.safe_load((RAIZ / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8"))
    a0 = _areas("Villarrica")
    la, lo = _punto(a0, 6.0, 6.0)
    conf["volcanes"]["Villarrica"]["geotermia"] = [
        {"nombre": "Primero", "lat": la, "lon": lo, "radio_km": 0.6, "fuente": "prueba"},
        {"nombre": "Segundo", "lat": la, "lon": lo + 0.5 / a0.kx, "radio_km": 0.6, "fuente": "prueba"}]
    a = _areas("Villarrica", conf)
    medio = _punto(a, 6.25, 6.0)                                   # dentro de los dos círculos
    rec = _record([_pix(a, *medio, bt=300.0)])
    s = S.por_sector(P.repartir(rec, a))
    assert list(s) == [S.clave_campo("Primero")] and s[S.clave_campo("Primero")]["n"] == 1


def test_colores_de_los_campos_distintos_entre_si_y_de_las_otras_filas():
    for v, c in CONF["volcanes"].items():
        campos = c.get("geotermia") or []
        assert len(campos) <= len(S.COLOR_CAMPO), f"{v}: más campos que colores; agregar un color validado"
        a = _areas(v)
        cols = [S.color_sector(a, s) for s in S.sectores(a)]
        assert len(set(cols)) == len(cols), v


def test_series_json_trae_nombres_y_colores_por_volcan():
    import json
    s = json.loads((RAIZ / "frontend" / "experimental" / "areas" / "series.json").read_text(encoding="utf-8"))
    for v, d in s["volcanes"].items():
        assert set(d["nombres"]) == set(d["sectores"]) == set(d["colores"]), v
        campos = [c["nombre"] for c in CONF["volcanes"][v].get("geotermia") or []]
        assert [d["nombres"][k] for k in d["sectores"] if k.startswith("geotermia:")] == campos, v


# ------------------------------------------------------------------ ERA5 sin red


def test_era5_sin_red_usa_el_cache(monkeypatch, tmp_path):
    """El caché de nubosidad llega con unos 5 días de atraso y la API puede fallar: la serie se rehace igual."""
    def falla(*a, **k):
        raise OSError("sin red")
    monkeypatch.setattr(S.urllib.request, "urlopen", falla)
    monkeypatch.setattr(S, "AQUI", tmp_path)
    (tmp_path / "era5").mkdir()
    (tmp_path / "era5" / "X.json").write_text(
        '{"t0":"2025-02-14T00:00","celda_lat":1,"celda_lon":2,"cloud_cover_pct":[10,null,90]}', encoding="utf-8")
    t0, cc, celda = S.era5("X", 0, 0, "2026-12-14", bajar=True)
    assert cc == [10, None, 90] and celda == (1, 2)
    assert S.nube_de(t0, cc, "2025-02-14 01:00") is None
    t0, cc, celda = S.era5("SinCache", 0, 0, "2026-12-14", bajar=True)
    assert cc == [] and S.nube_de(t0, cc, "2025-02-14 01:00") is None


# ------------------------------------------------------------------ workflow diario


def test_workflow_diario_cuelga_de_la_sombra_y_publica_series_json():
    txt = WF.read_text(encoding="utf-8")
    wf = yaml.safe_load(txt)
    assert "on" in wf, "A43: \"on\" entre comillas"
    sombra = yaml.safe_load((RAIZ / ".github" / "workflows" / "sombra-34.yml").read_text(encoding="utf-8"))
    # POR QUÉ: workflow_run nombra al workflow por su `name`; si alguien lo renombra, la serie deja de rehacerse sin aviso.
    assert wf["on"]["workflow_run"]["workflows"] == [sombra["name"]]
    assert "schedule" in wf["on"] and "workflow_dispatch" in wf["on"]
    assert wf["permissions"] == {"contents": "write"}
    assert wf["concurrency"]["group"].startswith("sectores-laboratorio")
    assert "--bajar-era5" in txt and "frontend/experimental/areas/series.json" in txt
    paso = next(s for j in wf["jobs"].values() for s in j["steps"] if "sparse-checkout" in (s.get("with") or {}))
    rutas = set(paso["with"]["sparse-checkout"].split())
    assert {"experiments/_s221_series", "experiments/_s194_areas", "config", "frontend/agua", "frontend/experimental",
            "pipeline", "data/mirova_equivalent", "tests"} <= rutas
