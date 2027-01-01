# -*- coding: utf-8 -*-
"""S255 (aprobado por Nicolás el 2026-12-31): el Laboratorio muestra, aparte y con rótulo, lo que la réplica de MIROVA no marca.

POR QUÉ. Son puntos apenas más tibios que su entorno: pueden ser calor fumarólico débil o variación del fondo. La vista principal
replica a MIROVA y no los publica; perderlos sería perder una señal posible. Por eso van aquí, y sólo aquí."""
import gzip
import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
EXP = RAIZ / "frontend" / "experimental"
COMPLETO = RAIZ / "experiments/_s255_ver_mas/alertas_que_la_replica_no_marca_2026_ene_ago.json.gz"


def _publico():
    return json.loads((EXP / "ver_mas.json").read_text(encoding="utf-8"))


def _node(cuerpo):
    if not shutil.which("node"):
        pytest.skip("sin node")
    js = f"const V = require({json.dumps((EXP / 'ver_mas.js').as_posix())}); (async () => {{ {cuerpo} }})().then((x) => console.log(JSON.stringify(x)));"
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def test_estan_las_77_del_crater_y_las_20_de_mas_lejos():
    p = _publico()["puntos"]
    assert Counter(x["crater"] for x in p) == {True: 77, False: 20}
    assert Counter(x["lejano_hoy"] for x in p if x["crater"]) == {False: 71, True: 6}
    assert len({(x["volcan"], x["sensor"], x["utc"]) for x in p}) == 97
    assert all(x["mw"] > 0 and "2026-01-01" <= x["utc"][:10] <= "2026-08-31" for x in p)


def test_lo_que_se_sirve_es_lo_guardado_completo():
    if not COMPLETO.exists():
        pytest.skip("copia parcial sin experiments/")
    g = json.loads(gzip.decompress(COMPLETO.read_bytes()))
    fila = lambda v, r: (v, r["sensor"], r["datetime_utc"][:16], r["vrp_mw"], r["distance_class"] == "summit", r["final_hotspot_dist_km"])
    assert g["n"] == 97 and g["serie_de_origen"] == "pre-s255-etapa2"
    assert sorted(fila(a["volcan"], a["registro"]) for a in g["alertas"]) == \
        sorted((x["volcan"], x["sensor"], x["utc"], x["mw"], x["crater"], x["km"]) for x in _publico()["puntos"])


def test_la_capa_va_rotulada_y_fuera_de_las_vistas_que_se_actualizan():
    h = (EXP / "index.html").read_text(encoding="utf-8")
    titulo = "<h2>Lo que la réplica de MIROVA no marca</h2>"
    assert h.index("Nada de esto entra a las alertas") < h.index('href="noche.html"') < h.index(titulo) < h.index("<h2>Herramienta</h2>")
    capa = h[h.index(titulo):h.index("<h2>Herramienta</h2>")]
    assert "Hasta dónde creerle:" in capa and "no se actualiza" in capa and 'id="ver-mas"' in capa
    assert f"en {sum(x['crater'] and x['lejano_hoy'] for x in _publico()['puntos'])} de esas pasadas marca ahora otro calor" in capa
    assert h.index('src="ver_mas.js"') > h.index('id="ver-mas"')


def test_ninguna_otra_pagina_lee_la_capa():
    """La vista principal no puede sumar estos puntos: sólo la portada del Laboratorio pide el archivo."""
    lectores = {f.relative_to(RAIZ / "frontend").as_posix() for e in ("html", "js") for f in (RAIZ / "frontend").rglob("*." + e)
                if "ver_mas" in f.read_text(encoding="utf-8")}
    assert lectores == {"experimental/index.html", "experimental/ver_mas.js"}


def test_los_once_van_de_norte_a_sur_y_con_el_nombre_del_tablero():
    js = (RAIZ / "frontend/volcanes.js").read_text(encoding="utf-8")
    mirova = re.findall(r'\{ name: "(\w+)",\s*display: "([^"]+)"[^{}]*hasMirova: true', js)
    assert len(mirova) == 11 and _node("return V.VOLCANES;") == [list(x) for x in mirova]


def test_dibujo_y_tabla_llevan_todos_los_puntos_y_los_volcanes_sin_ninguno():
    r = _node(f"const d = {json.dumps(_publico(), ensure_ascii=False)}; return [V.dibujo(d.puntos), V.tabla(d.puntos)];")
    assert r[0].count('class="pt crater"') == 77 and r[0].count('class="pt lejos"') == 20
    assert r[1].count("<tr>") == 98   # 97 y el encabezado
    assert all(n in r[0] for n in ("Láscar", "Copahue", "Nevados de Chillán"))
    assert "NaN" not in r[0] + r[1] and "undefined" not in r[0] + r[1]


def test_la_nota_de_planchon_sale_del_dato():
    cerca = [x["volcan"] for x in _publico()["puntos"] if not x["crater"] and x["km"] < 2]
    assert cerca == ["PlanchonPeteroa"] * 2 and "dos puntos de Planchón-Peteroa" in (EXP / "ver_mas.js").read_text(encoding="utf-8")


def test_textos_de_un_punto():
    r = _node("""const a = {volcan: "Lascar", sensor: "VIIRS_NOAA20_750", utc: "2026-08-16 02:36", mw: 1.1, km: 0.42, crater: true, lejano_hoy: true};
      return [V.texto(a), V.texto({...a, sensor: "MODIS_AQUA", utc: "2026-06-16 05:36", mw: 0.05, crater: false, lejano_hoy: false})];""")
    assert r[0] == "Láscar, 15 de agosto, 22:36 · 1,10 MW · a 0,4 km del cráter · VIIRS 750 m"   # hora de Chile, día anterior
    assert r[1] == "Láscar, 16 de junio, 01:36 · 0,05 MW · a 0,4 km del cráter · MODIS"


@pytest.mark.parametrize("respuesta", ["{ok: false, status: 404}", "{ok: true, json: async () => ({})}", "{ok: true, json: async () => ({puntos: []})}"])
def test_si_el_archivo_falla_lo_dice(respuesta):
    assert _node(f"""globalThis.fetch = async () => ({respuesta}); const e = {{}};
      globalThis.document = {{getElementById: () => e}}; await V.pintar(); return e.textContent;""") == \
        "No se pudo leer esta lista. Eso no dice nada sobre los volcanes."
