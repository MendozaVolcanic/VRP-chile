# -*- coding: utf-8 -*-
"""S221: geotermia, vegetación y Cordón Caulle en la partición por áreas del laboratorio
(experiments/_s194_areas/particion.py, config/areas_laboratorio.yaml).

POR QUÉ: la partición reparte entre áreas los alertados que la vía ya guarda, sin tocar la detección ni el VRP
publicado (D32). S221 agrega dos áreas para distinguir el calor del cráter del de un campo geotermal conocido y del de
un probable incendio (bosque), y suma Cordón Caulle con la decisión D-D (aprobada por Nicolás el 2026-12-12): cráter
2011 a 2,2 km y campos El Azufral (0,85 km) y Las Sopas (0,5 km). Lo que tiene que valer siempre: cada píxel cae en
una sola área, en el orden de precedencia del config, y la suma de las áreas sigue dando el VRP del record.
"""
import copy
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("particion_s221", RAIZ / "experiments" / "_s194_areas" / "particion.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

CONF = yaml.safe_load((RAIZ / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8"))
VY = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
ONCE = {"Lascar", "Isluga", "Lastarria", "Tupungatito", "PlanchonPeteroa", "NevadosDeChillan", "Copahue", "Llaima",
        "Villarrica", "PuyehueCordonCaulle", "Chaiten"}
PCC = "PuyehueCordonCaulle"


def _areas(volcan, conf=CONF):
    return P.Areas(volcan, RAIZ, conf, VY[volcan])


def _km(a, lat, lon):
    x, y = a.a_km(lat, lon)
    return math.hypot(x, y)


def _pix(a, lat, lon, bt=290.0):
    return {"lat": lat, "lon": lon, "dist_km": round(_km(a, lat, lon), 3), "bt_k": bt}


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


def _campo(conf, volcan, nombre):
    return next(c for c in conf["volcanes"][volcan]["geotermia"] if c["nombre"] == nombre)


def _punto_libre(a, r_min, r_max, quiere_bosque):
    """Un punto entre r_min y r_max km del cráter fuera de agua y de geotermia, dentro (o fuera) del bosque."""
    for r in np.arange(r_min, r_max, 0.25):
        for ang in range(0, 360, 7):
            la, lo = _punto(a, r * math.sin(math.radians(ang)), r * math.cos(math.radians(ang)))
            if a.lago_de(la, lo) is not None or a.campo_de(la, lo) is not None:
                continue
            if (a.bosque_de(la, lo) is not None) == quiere_bosque:
                return la, lo
    raise AssertionError("sin punto")


# ------------------------------------------------------------------ config
def test_config_cubre_los_once_tier_a_con_cordon_caulle():
    assert set(CONF["volcanes"]) == ONCE
    assert CONF["precedencia"] == ["crater", "geotermia", "agua", "vegetacion", "flanco", "resto"]
    assert tuple(CONF["precedencia"]) == P.AREAS
    for v, c in CONF["volcanes"].items():
        assert (RAIZ / c["agua"]).exists(), v
        assert (RAIZ / c["vegetacion"]).exists(), v
        assert c["radio_flanco_km"] > c.get("radio_crater_km", VY[v]["inner_radius_km"]), v


def test_cordon_caulle_decision_dd():
    c = CONF["volcanes"][PCC]
    assert c["radio_crater_km"] == 2.2
    az, so = _campo(CONF, PCC, "El Azufral"), _campo(CONF, PCC, "Las Sopas")
    assert (az["lat"], az["lon"], az["radio_km"]) == (-40.5456, -72.1710, 0.85)
    assert (so["lat"], so["lon"], so["radio_km"]) == (-40.4954, -72.1608, 0.5)
    a = _areas(PCC)
    # D-D: el círculo del cráter no se traslapa con El Azufral (3,07 km entre centros)
    assert _km(a, az["lat"], az["lon"]) > c["radio_crater_km"] + az["radio_km"]


def test_cada_campo_geotermal_trae_fuente_y_radio():
    for v, c in CONF["volcanes"].items():
        for f in c.get("geotermia", []):
            assert f["nombre"] and f["fuente"] and 0 < f["radio_km"] <= 3, (v, f)
            assert -56 < f["lat"] < -17 and -76 < f["lon"] < -66, (v, f)


def test_vegetacion_cita_worldcover_y_el_norte_no_tiene_bosque():
    for v, c in CONF["volcanes"].items():
        gj = json.loads((RAIZ / c["vegetacion"]).read_text(encoding="utf-8"))
        assert "WorldCover" in gj["properties"]["fuente"] and "2021 v200" in gj["properties"]["fuente"], v
        assert "CC BY 4.0" in gj["properties"]["fuente"], v
    for v in ("Lascar", "Isluga", "Lastarria", "Tupungatito"):
        assert not _areas(v).bosques, v
    for v in ("Llaima", "Villarrica", PCC, "Chaiten"):
        assert _areas(v).bosques, v


# ------------------------------------------------------------------ asignación
def test_cordon_caulle_crater_de_2_2_km_y_no_20():
    a = _areas(PCC)
    assert a.crater_km == 2.2
    lc = _punto(a, 0.0, 2.0)
    assert P.repartir(_record([_pix(a, *lc)]), a)["pix"][0]["area"] == "crater"
    lf = _punto_libre(a, 3.0, 9.0, quiere_bosque=False)
    assert P.repartir(_record([_pix(a, *lf)]), a)["pix"][0]["area"] == "flanco"


@pytest.mark.parametrize("nombre", ["El Azufral", "Las Sopas"])
def test_un_pixel_sobre_un_campo_es_geotermia_y_dice_cual(nombre):
    a = _areas(PCC)
    f = _campo(CONF, PCC, nombre)
    r = P.repartir(_record([_pix(a, f["lat"], f["lon"])]), a)
    assert r["pix"][0]["area"] == "geotermia"
    assert r["pix"][0]["campo"] == nombre
    assert r["areas"]["geotermia"]["n"] == 1


def test_fuera_del_radio_del_campo_no_es_geotermia():
    a = _areas(PCC)
    f = _campo(CONF, PCC, "Las Sopas")
    la, lo = f["lat"] + 0.6 / P.KM_LAT, f["lon"]          # 0,6 km al norte de Las Sopas (radio 0,5)
    r = P.repartir(_record([_pix(a, la, lo)]), a)
    assert r["pix"][0]["area"] != "geotermia" and r["pix"][0]["campo"] is None


def _conf_con_campo(volcan, lat, lon, radio_km):
    conf = copy.deepcopy(CONF)
    conf["volcanes"][volcan]["geotermia"] = [{"nombre": "prueba", "lat": lat, "lon": lon, "radio_km": radio_km,
                                              "fuente": "prueba"}]
    return conf


def test_el_crater_le_gana_a_la_geotermia():
    a0 = _areas("Villarrica")
    la, lo = _punto(a0, 0.0, 1.0)
    a = _areas("Villarrica", _conf_con_campo("Villarrica", la, lo, 0.8))
    assert P.repartir(_record([_pix(a, la, lo)]), a)["pix"][0]["area"] == "crater"


def test_la_geotermia_le_gana_al_agua():
    a0 = _areas("Villarrica")
    g = max((L for L in a0.lagos if math.hypot(*L.punto_interior(paso=0.2)) > a0.crater_km + 2),
            key=lambda L: L.area_km2())
    x, y = g.punto_interior(paso=0.2)
    la, lo = a0.lat0 + y / P.KM_LAT, a0.lon0 + x / a0.kx
    a = _areas("Villarrica", _conf_con_campo("Villarrica", la, lo, 0.5))
    assert a.lago_de(la, lo) is not None
    assert P.repartir(_record([_pix(a, la, lo)]), a)["pix"][0]["area"] == "geotermia"


def test_la_geotermia_le_gana_a_la_vegetacion():
    a0 = _areas("Villarrica")
    la, lo = _punto_libre(a0, a0.crater_km + 1, 20.0, quiere_bosque=True)
    a = _areas("Villarrica", _conf_con_campo("Villarrica", la, lo, 0.5))
    assert P.repartir(_record([_pix(a, la, lo)]), a)["pix"][0]["area"] == "geotermia"


def test_bosque_en_el_flanco_y_en_el_resto_es_vegetacion():
    a = _areas("Villarrica")
    lf = _punto_libre(a, a.crater_km + 0.5, a.flanco_km - 0.5, quiere_bosque=True)
    lr = _punto_libre(a, a.flanco_km + 1, 24.0, quiere_bosque=True)
    r = P.repartir(_record([_pix(a, *lf), _pix(a, *lr)]), a)
    assert [q["area"] for q in r["pix"]] == ["vegetacion", "vegetacion"]


def test_el_agua_le_gana_a_la_vegetacion():
    """Un lago dentro de un polígono de bosque (los huecos < 1 km2 se rellenaron) sigue siendo agua."""
    a = _areas("Villarrica")
    for L in a.lagos:
        x, y = L.punto_interior(paso=0.05)
        la, lo = a.lat0 + y / P.KM_LAT, a.lon0 + x / a.kx
        if math.hypot(x, y) > a.crater_km + 1 and a.bosque_de(la, lo) is not None and a.campo_de(la, lo) is None:
            assert P.repartir(_record([_pix(a, la, lo)]), a)["pix"][0]["area"] == "agua"
            return
    pytest.skip("ningún lago dentro de un polígono de bosque")


def test_en_el_norte_el_flanco_sigue_siendo_flanco():
    a = _areas("Lascar")
    lf = _punto_libre(a, a.crater_km + 0.5, a.flanco_km - 0.5, quiere_bosque=False)
    assert P.repartir(_record([_pix(a, *lf)]), a)["pix"][0]["area"] == "flanco"


@pytest.mark.parametrize("fam", ["VIIRS750", "MODIS", "VIIRS375"])
def test_la_suma_de_las_seis_areas_da_el_vrp_del_record(fam):
    a = _areas(PCC)
    az = _campo(CONF, PCC, "El Azufral")
    pix = [_pix(a, *_punto(a, 0.0, 1.0), bt=330.0), _pix(a, az["lat"], az["lon"], bt=300.0),
           _pix(a, *_punto_libre(a, a.flanco_km + 1, 24.0, quiere_bosque=True), bt=310.0),
           _pix(a, *_punto_libre(a, 3.0, 9.0, quiere_bosque=False), bt=295.0)]
    rec = _record(pix, fam=fam)
    r = P.repartir(rec, a)
    assert [q["area"] for q in r["pix"]] == ["crater", "geotermia", "vegetacion", "flanco"]
    assert r["cierre_ok"]
    assert abs(sum(r["areas"][k]["vrp_mw"] for k in P.AREAS) - rec["vrp_mw"]) <= r["tol"]


def test_borde_de_un_campo_a_media_celda():
    a = _areas(PCC)
    f = _campo(CONF, PCC, "El Azufral")
    la = f["lat"] + (f["radio_km"] - 0.05) / P.KM_LAT
    r = P.repartir(_record([_pix(a, la, f["lon"])]), a)
    assert r["pix"][0]["area"] == "geotermia" and r["pix"][0]["borde"]
    r = P.repartir(_record([_pix(a, f["lat"], f["lon"])]), a)
    assert not r["pix"][0]["borde"]


def test_borde_del_flanco_a_media_celda():
    """Mutación viva en S221: nadie vigilaba el borde flanco/resto (crítica §9.2 del diseño)."""
    a = _areas("Lascar")
    for ang in range(0, 360, 5):
        r_km = a.flanco_km - 0.1
        la, lo = _punto(a, r_km * math.sin(math.radians(ang)), r_km * math.cos(math.radians(ang)))
        if a.lago_de(la, lo) is None and a.campo_de(la, lo) is None and not a._cerca_agua(la, lo, 0.5):
            break
    q = {"lat": la, "lon": lo, "dist_km": a.flanco_km - 0.1, "bt_k": 290.0}
    r = P.repartir(_record([q]), a)
    assert r["pix"][0]["area"] == "flanco" and r["pix"][0]["borde"]
    q = dict(q, dist_km=a.flanco_km + 0.1)
    r = P.repartir(_record([q]), a)
    assert r["pix"][0]["area"] == "resto" and r["pix"][0]["borde"]


def _haversine_km(a, b, c, d):
    r = math.radians
    h = math.sin(r(c - a) / 2) ** 2 + math.cos(r(a)) * math.cos(r(c)) * math.sin(r(d - b) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


@pytest.mark.parametrize("volcan", ["Isluga", "Chaiten"])
def test_la_longitud_se_escala_con_el_coseno_de_la_latitud(volcan):
    """Verificador S221: quitar cos(lat) de kx no rompía ninguna prueba. A 5 km al este y al norte del cráter, la
    distancia local tiene que ser la geodésica (al 1 %), en el volcán más al norte y en el más al sur."""
    a = _areas(volcan)
    for dlat, dlon in ((0.0, 5.0 / (111.32 * math.cos(math.radians(a.lat0)))), (5.0 / 110.574, 0.0)):
        la, lo = a.lat0 + dlat, a.lon0 + dlon
        assert abs(_km(a, la, lo) - _haversine_km(a.lat0, a.lon0, la, lo)) < 0.05


def _cerca_y_lejos_del_borde(a, poligonos, h):
    """Un punto dentro de un polígono a menos de h/2 de su borde, y otro a más de 3 h, ambos fuera de cráter y campos."""
    cerca = lejos = None
    for L in sorted(poligonos, key=lambda g: -g.area_km2()):
        seg = P._segmentos(L.anillos)
        b = L.bbox
        for x in np.arange(b[0], b[2], 0.1):
            for y in np.arange(b[1], b[3], 0.1):
                if math.hypot(x, y) <= a.crater_km + 1 or not L.contiene(x, y):
                    continue
                la, lo = a.lat0 + y / P.KM_LAT, a.lon0 + x / a.kx
                if a.campo_de(la, lo) is not None or (poligonos is a.bosques and a.lago_de(la, lo) is not None):
                    continue
                dmin = P._dist_min(seg, x, y)
                if cerca is None and dmin < h / 2:
                    cerca = (la, lo)
                if lejos is None and dmin > 3 * h and P._dist_min(a._seg, x, y) > 3 * h:
                    lejos = (la, lo)
                if cerca and lejos:
                    return cerca, lejos
    raise AssertionError("sin puntos")


@pytest.mark.parametrize("cual", ["bosques", "lagos"])
def test_borde_de_vegetacion_y_de_agua_a_media_celda(cual):
    """Verificador S221: nada probaba el borde de vegetación ni el del agua en la cadena de seis áreas."""
    a = _areas("Villarrica")
    h = P.FAMILIAS["VIIRS375"]["paso_m"] / 2000.0
    area = {"bosques": "vegetacion", "lagos": "agua"}[cual]
    cerca, lejos = _cerca_y_lejos_del_borde(a, getattr(a, cual), h)
    for (la, lo), borde in ((cerca, True), (lejos, False)):
        q = _pix(a, la, lo)
        if abs(q["dist_km"] - a.flanco_km) < h + 0.05:
            continue
        r = P.repartir(_record([q]), a)
        assert r["pix"][0]["area"] == area and r["pix"][0]["borde"] is borde, (area, borde, la, lo)


def test_lastarria_y_chillan_crateres_del_laboratorio_aprobados():
    """Radios aprobados por Nicolás el 2026-12-13: Lastarria cráter 1,6 km y campo fumarólico 1 de 0,9 km (primero 0,5 km;
    agrandarlo aprobado por Nicolás el 2026-12-13, 0,9 km por medición: es el quiebre de los alertados fuera del cráter y
    del campo a <2 km de su centro, 76 con 0,5 km, 26 con 0,7, 9 con 0,9, 8 con 1,0 y 5 con 1,2; ver config/areas_laboratorio.yaml); Chillán
    cráter 4,0 km con Termas de Chillán y Aguas Calientes enteros fuera de él. Sólo del laboratorio: inner_radius_km de
    volcanoes.yaml (y con él distance_class y todo lo publicado) no cambia."""
    assert CONF["volcanes"]["Lastarria"]["radio_crater_km"] == 1.6
    assert CONF["volcanes"]["NevadosDeChillan"]["radio_crater_km"] == 4.0
    assert (VY["Lastarria"]["inner_radius_km"], VY["NevadosDeChillan"]["inner_radius_km"],
            VY["PuyehueCordonCaulle"]["inner_radius_km"]) == (3, 5, 20)
    c1 = _campo(CONF, "Lastarria", "Campo fumarólico 1 (flanco NW)")
    assert c1["radio_km"] == 0.9
    ch = _areas("NevadosDeChillan")
    for n in ("Termas de Chillán (grupo OM)", "Aguas Calientes (grupo AC)"):
        f = _campo(CONF, "NevadosDeChillan", n)
        assert _km(ch, f["lat"], f["lon"]) > 4.0 + f["radio_km"], n


def test_donde_el_campo_1_toca_el_crater_de_lastarria_manda_el_crater():
    """1,6 + 0,9 km contra 2,07 km entre centros: se superponen unos 0,43 km. En esa franja gana el cráter (precedencia);
    el centro del campo queda fuera del cráter y sigue siendo geotermia."""
    a = _areas("Lastarria")
    f = _campo(CONF, "Lastarria", "Campo fumarólico 1 (flanco NW)")
    x, y = a.a_km(f["lat"], f["lon"])
    d = math.hypot(x, y)
    assert d < a.crater_km + f["radio_km"]                       # se superponen
    assert abs((a.crater_km + f["radio_km"] - d) - 0.43) < 0.02    # unos 0,43 km
    assert d > a.crater_km                                       # el centro del campo, fuera del cráter
    t = (a.crater_km - 0.01) / d                                 # punto sobre la recta, dentro del cráter y del campo
    la, lo = a.lat0 + y * t / P.KM_LAT, a.lon0 + x * t / a.kx
    assert a.campo_de(la, lo) is not None
    assert P.repartir(_record([_pix(a, la, lo)]), a)["pix"][0]["area"] == "crater"
    q = _pix(a, f["lat"], f["lon"])
    assert P.repartir(_record([q]), a)["pix"][0]["area"] == "geotermia"


def test_los_trece_campos_aprobados():
    n = {v: len(c.get("geotermia", [])) for v, c in CONF["volcanes"].items()}
    assert n == {"Lascar": 0, "Isluga": 0, "Lastarria": 1, "Tupungatito": 0, "PlanchonPeteroa": 1, "NevadosDeChillan": 2,
                 "Copahue": 4, "Llaima": 1, "Villarrica": 0, "PuyehueCordonCaulle": 4, "Chaiten": 0}
