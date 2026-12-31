# -*- coding: utf-8 -*-
"""S254: junto a cada noche con alerta de cráter, qué mostró la imagen de 20 a 30 m (frontend/alta_resolucion.js).

POR QUÉ. Con píxeles de 375 m a 1 km se sabe que hay calor en la cumbre, no dónde. La toma de Sentinel-2 o Landsat más
cercana lo ubica en el cráter cuando pasa despejada (experiments/_s254_ideas/RESULTADOS_UTILIDAD.md, en la rama
s254-ideas). Sólo display: no cambia detección ni ningún valor publicado.

QUÉ FIJA: (1) cuál toma responde por una pasada y qué se dice; un píxel caliente vale aunque la escena esté nublada,
un cero sólo vale con el cráter despejado. (2) Una marca por noche, no una por pasada. (3) La línea de «nunca ha marcado»
sólo con cero tomas con calor. (4) La página lo cablea.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Las mutaciones (ventana, filtro de nubes, una por noche) deben caer en (1) y (2).
(2) `_node` exige returncode 0 y cada caso compara contra valores escritos a mano.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "alta_resolucion.js"

necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el módulo se prueba con node")


def _node(js):
    pre = "const A = require(" + json.dumps(str(MODULO)) + ");\n" + """
const toma = (id, f, n, nub = 0, brillo = 0) => ({ id, fecha_utc: f, n_total: n, nubes_escena_pct: nub, frac_area_brillante: brillo });
"""
    r = subprocess.run(["node", "-e", pre + js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@necesita_node
def test_que_toma_responde_y_que_dice():
    o = _node("""
const P = "2026-12-28 05:30";
const e = (tomas) => { const x = A.estado(tomas, P); return x && [x.estado, x.toma.id, x.horas]; };
console.log(JSON.stringify({
  visto: e([toma("a", "2026-12-28T14:30:00Z", 25)]),
  calor_con_nubes: e([toma("a", "2026-12-28T14:30:00Z", 3, 63, 0.9)]),
  calor_gana_al_cero_mas_cercano: e([toma("cero", "2026-12-28T06:00:00Z", 0), toma("calor", "2026-12-29T14:30:00Z", 4)]),
  no_visto: e([toma("a", "2026-12-28T14:30:00Z", 0)]),
  cero_con_nubes: e([toma("a", "2026-12-28T14:30:00Z", 0, 30)]),
  cero_con_crater_tapado: e([toma("a", "2026-12-28T14:30:00Z", 0, 0, 0.5)]),
  despejada_antes_que_tapada: e([toma("tapada", "2026-12-28T06:00:00Z", 0, 80), toma("clara", "2026-12-27T14:30:00Z", 0)]),
  fuera_de_36_h: e([toma("a", "2026-12-29T17:31:00Z", 9)]),
  en_el_borde: e([toma("a", "2026-12-29T17:30:00Z", 9)]),
  sin_tomas: e([]),
}));
""")
    assert o["visto"] == ["visto", "a", 9]
    assert o["calor_con_nubes"] == ["visto", "a", 9]
    assert o["calor_gana_al_cero_mas_cercano"] == ["visto", "calor", 33]
    assert o["no_visto"] == ["no_visto", "a", 9]
    assert o["cero_con_nubes"] == ["nublado", "a", 9]
    assert o["cero_con_crater_tapado"] == ["nublado", "a", 9]
    assert o["despejada_antes_que_tapada"] == ["no_visto", "clara", -15]
    assert o["fuera_de_36_h"] is None
    assert o["en_el_borde"] == ["visto", "a", 36]
    assert o["sin_tomas"] is None


@necesita_node
def test_una_marca_por_noche_y_solo_en_la_cumbre():
    o = _node("""
const f = (d, cumbre) => ({ datetime_utc: d, cumbre });
const filas = [f("2026-12-28 06:00", false), f("2026-12-28 05:30", true), f("2026-12-28 05:30", true), f("2026-12-28 04:40", true), f("2026-12-27 05:00", true)];
const m = A.filasAMarcar(filas, r => r.cumbre);
console.log(JSON.stringify(filas.map((r, i) => m.has(r) ? i : null).filter(i => i !== null)));
""")
    assert o == [1, 4]   # dos sensores a la misma hora: una sola marca


@necesita_node
def test_linea_de_nunca_y_volcanes_con_marca():
    o = _node("""
const cero = [toma("a", "2025-01-03T14:00:00Z", 0), toma("b", "2026-12-30T14:00:00Z", 0)];
console.log(JSON.stringify({ nunca: A.lineaNunca("Tupungatito", cero), con_calor: A.lineaNunca("Tupungatito", cero.concat(toma("c", "2026-01-01T14:00:00Z", 1))),
  marca: ["NevadosDeChillan", "Lascar", "Villarrica", "Tupungatito", "PlanchonPeteroa", "Copahue"].map(v => [A.conMarca(v), A.area(v)]) }));
""")
    assert "2 tomas desde 2025-01" in o["nunca"] and "no significa" in o["nunca"].lower()
    assert o["con_calor"] is None
    assert o["marca"] == [[True, "chillan_crater"], [True, "lascar_crater"], [True, "villarrica_crater"],
                          [False, "tupungatito_crater"], [False, None], [False, None]]


def test_las_areas_existen_en_la_configuracion():
    yaml = pytest.importorskip("yaml")
    areas = {a["id"]: a["volcan"] for a in yaml.safe_load((RAIZ / "config/laboratorio_nhi.yaml").read_text(encoding="utf-8"))["areas"]}
    src = MODULO.read_text(encoding="utf-8")
    for volcan, area in (("NevadosDeChillan", "chillan_crater"), ("Lascar", "lascar_crater"), ("Villarrica", "villarrica_crater"),
                         ("Tupungatito", "tupungatito_crater"), ("Isluga", "isluga_crater"), ("Chaiten", "chaiten_domo"),
                         ("PuyehueCordonCaulle", "caulle_crater")):
        assert areas[area] == volcan and area in src


def test_la_pagina_lo_cablea():
    html = (FRONT / "index.html").read_text(encoding="utf-8")
    assert '<script src="alta_resolucion.js"></script>' in html
    assert "AltaRes.pedir(v.name, BASE_PATH" in html
    assert "AltaRes.filasAMarcar(ordenadas" in html
    assert "AltaRes.nodo(" in html and "AltaRes.lineaNunca(v.name" in html
