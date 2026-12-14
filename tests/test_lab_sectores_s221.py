# -*- coding: utf-8 -*-
"""S221: vista «Calor por sector» de la pestaña Laboratorio (frontend/experimental/sectores.html).

POR QUÉ: la historia por sector es del perfil experimental; no puede aparecer en las vistas operacionales (guard 2 del
plan S190), y los datos que dibuja (frontend/experimental/areas/series.json, de experiments/_s221_series/series.py)
tienen que ser los del config de áreas vigente.
"""
import json
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
PAGINA = RAIZ / "frontend" / "experimental" / "sectores.html"
SERIES = RAIZ / "frontend" / "experimental" / "areas" / "series.json"
CONF = yaml.safe_load((RAIZ / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8"))


def test_enlazada_desde_el_laboratorio_y_no_desde_las_vistas_operacionales():
    assert 'href="sectores.html"' in (RAIZ / "frontend" / "experimental" / "index.html").read_text(encoding="utf-8")
    for vista in ("index.html", "diario.html", "mosaico.html"):
        t = (RAIZ / "frontend" / vista).read_text(encoding="utf-8")
        assert "sectores.html" not in t and "areas/series.json" not in t, vista


def test_la_pagina_lee_series_json_y_trae_vista_de_tabla():
    t = PAGINA.read_text(encoding="utf-8")
    assert "areas/series.json" in t
    assert "<table" in t or "createElement(\"table\")" in t or "createElement('table')" in t
    assert "\u2014" not in t   # sin guion largo


def test_series_trae_los_volcanes_y_sectores_del_config():
    s = json.loads(SERIES.read_text(encoding="utf-8"))
    assert set(s["volcanes"]) == set(CONF["volcanes"])
    for v, d in s["volcanes"].items():
        assert d["sectores"][0] == "crater" and d["sectores"][-2:] == ["flanco", "resto"], v
        # S223: la geotermia va separada, una fila «geotermia:<campo>» por campo del config, en su orden.
        assert {k.split(":")[0] for k in d["sectores"]} <= set(CONF["precedencia"]), v
        campos = [c["nombre"] for c in CONF["volcanes"][v].get("geotermia") or []]
        assert [k for k in d["sectores"] if k.startswith("geotermia")] == ["geotermia:" + c for c in campos], v
        for noche, o in d["noches"].items():
            assert o["e"] in ("calor", "despejada", "nublada", "sin_nube", "sin_dato"), (v, noche)
            assert (o["e"] == "calor") == any(k in o for k in d["sectores"]), (v, noche)
