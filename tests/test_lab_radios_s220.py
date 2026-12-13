# -*- coding: utf-8 -*-
"""S220: radio del edificio volcánico por volcán, fijado desde la pestaña Laboratorio del tablero (pendiente D-H).

POR QUÉ. El laboratorio por áreas (config/areas_laboratorio.yaml, #1092) separa cada volcán en cráter, agua, flanco y
resto; el borde del flanco es el borde del edificio, hoy 10 km provisional en los 10 volcanes. La decisión D-H
(2026-11-23) es que el geólogo lo fije por volcán sobre un mapa. El visor de S196 (#1105) existía, pero guardaba en un
Artifact privado que nunca se llenó y su YAML arrastraba el campo de texto libre «criterio» como comentario, que no
puede llegar al repo (es público). Ahora el visor vive en la pestaña Laboratorio (frontend/experimental/radios.html),
muestra los radios vigentes desde frontend/experimental/radios/vigentes.json y exporta un YAML con sólo números y una
fecha, que scripts/radios_laboratorio.py aplica al config (cambia sólo esos números) y al JSON en un solo paso.

QUÉ FIJA.
  1. vigentes.json es lo que dice el config hoy (si alguien edita el config a mano sin el script, esto falla).
  2. `aplicar` cambia sólo los radios pedidos, conserva todos los comentarios y rechaza lo que no sea un radio válido
     (volcán fuera de la partición, radio que no pasa del radio interno de MIROVA o mayor que 30 km, texto, claves
     extra como «criterio»).
  3. El YAML que arma la página (frontend/experimental/radios/yaml_radios.js) sólo trae números y la fecha, aunque lo
     guardado en el navegador tenga texto libre, y `aplicar` lo acepta tal cual (ida y vuelta).
  4. La página está enlazada desde el Laboratorio y no desde las vistas operacionales (guard 2 del plan S190), sin
     campo de texto libre.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
CONFIG = RAIZ / "config" / "areas_laboratorio.yaml"
CARPETA = RAIZ / "frontend" / "experimental" / "radios"
PAGINA = RAIZ / "frontend" / "experimental" / "radios.html"
GENERADOR = CARPETA / "yaml_radios.js"


def _modulo():
    spec = importlib.util.spec_from_file_location("radios_laboratorio_s220", RAIZ / "scripts" / "radios_laboratorio.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def R():
    return _modulo()


@pytest.fixture(scope="module")
def conf_texto():
    return CONFIG.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def inner():
    vols = yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]
    return {v["name"]: v.get("inner_radius_km") for v in vols}


def _de_la_pestana(conf: dict) -> list:
    """Volcanes cuyo radio se fija en la pestaña: todos los del config. S221: los que traen radio_crater_km (Cordón
    Caulle, Lastarria, Chillán) entran con el cráter del laboratorio, no con el radio interno de MIROVA."""
    return list(conf["volcanes"])


# ---------- 1. JSON publicado igual al config ----------

def test_vigentes_json_es_el_config_de_hoy(R, conf_texto):
    esperado = R.vigentes(conf_texto, (RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))
    publicado = json.loads((CARPETA / "vigentes.json").read_text(encoding="utf-8"))
    assert publicado == esperado, ("frontend/experimental/radios/vigentes.json no es el config: corre "
                                   "python scripts/radios_laboratorio.py exportar")
    conf = yaml.safe_load(conf_texto)
    assert [v["nombre"] for v in publicado["volcanes"]] == _de_la_pestana(conf)
    for v in publicado["volcanes"]:
        assert v["radio_flanco_km"] == float(conf["volcanes"][v["nombre"]]["radio_flanco_km"])
        assert v["inner_radius_km"] is not None


def test_calor_trae_los_mismos_volcanes_que_la_particion(conf_texto):
    calor = json.loads((CARPETA / "calor.json").read_text(encoding="utf-8"))
    fondos = json.loads((CARPETA / "fondos.json").read_text(encoding="utf-8"))
    vols = _de_la_pestana(yaml.safe_load(conf_texto))
    assert sorted(v["nombre"] for v in calor["volcanes"]) == sorted(vols)
    assert sorted(fondos) == sorted(vols)
    for v in vols:
        assert (CARPETA / "fondos" / f"{v}_relieve.jpg").stat().st_size > 10_000


def test_la_pestana_usa_el_crater_del_laboratorio(R, conf_texto):
    """S221: el borde interior del flanco es el cráter del laboratorio (radio_crater_km si el volcán lo trae; si no, el
    radio interno de MIROVA). vigentes.json trae los dos y aplicar valida contra el del laboratorio."""
    vt = (RAIZ / "volcanoes.yaml").read_text(encoding="utf-8")
    vig = {v["nombre"]: v for v in R.vigentes(conf_texto, vt)["volcanes"]}
    assert (vig["Lastarria"]["radio_crater_km"], vig["Lastarria"]["inner_radius_km"]) == (1.6, 3)
    assert (vig["NevadosDeChillan"]["radio_crater_km"], vig["NevadosDeChillan"]["inner_radius_km"]) == (4.0, 5)
    assert (vig["PuyehueCordonCaulle"]["radio_crater_km"], vig["PuyehueCordonCaulle"]["inner_radius_km"]) == (2.2, 20)
    assert vig["Lascar"]["radio_crater_km"] == vig["Lascar"]["inner_radius_km"] == 5
    nuevo = R.aplicar(conf_texto, 'exportado: "2026-12-13"\nradios_flanco_km:\n  Lastarria: 2.5\n  PuyehueCordonCaulle: 8.0\n', vt)
    d = yaml.safe_load(nuevo)["volcanes"]
    assert d["Lastarria"]["radio_flanco_km"] == 2.5 and d["PuyehueCordonCaulle"]["radio_flanco_km"] == 8.0
    with pytest.raises(ValueError, match="Lastarria"):
        R.aplicar(conf_texto, 'exportado: "2026-12-13"\nradios_flanco_km:\n  Lastarria: 1.5\n', vt)


# ---------- 2. aplicar ----------

RADIOS_OK = 'exportado: "2026-12-11"\nradios_flanco_km:\n  Lascar: 12.5\n  Villarrica: 8.0\n'


def test_aplicar_cambia_solo_los_radios_pedidos(R, conf_texto):
    nuevo = R.aplicar(conf_texto, RADIOS_OK, (RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))
    antes, despues = yaml.safe_load(conf_texto), yaml.safe_load(nuevo)
    assert despues["volcanes"]["Lascar"]["radio_flanco_km"] == 12.5
    assert despues["volcanes"]["Villarrica"]["radio_flanco_km"] == 8.0
    assert despues["volcanes"]["Lascar"]["radio_flanco_fijado_el"] == "2026-12-11"
    for v in antes["volcanes"]:
        if v in ("Lascar", "Villarrica"):
            continue
        assert despues["volcanes"][v] == antes["volcanes"][v], v
    for k in antes:
        if k != "volcanes":
            assert despues[k] == antes[k], k
    # Los comentarios del config (la documentación de las áreas) quedan todos, en orden.
    com = lambda t: [ln for ln in t.splitlines() if ln.lstrip().startswith("#")]
    assert com(nuevo) == com(conf_texto)
    # Reaplicar lo mismo no cambia nada (no duplica la fecha).
    assert R.aplicar(nuevo, RADIOS_OK, (RAIZ / "volcanoes.yaml").read_text(encoding="utf-8")) == nuevo


@pytest.mark.parametrize("malo", [
    'exportado: "2026-12-11"\nradios_flanco_km:\n  Osorno: 12.0\n',           # no está en la partición
    'exportado: "2026-12-11"\nradios_flanco_km:\n  Lascar: 5.0\n',            # no pasa del radio interno (5 km)
    'exportado: "2026-12-11"\nradios_flanco_km:\n  Lascar: 30.5\n',           # más de 30 km
    'exportado: "2026-12-11"\nradios_flanco_km:\n  Lascar: "doce"\n',         # texto
    'exportado: "2026-12-11"\nradios_flanco_km:\n  Lascar: true\n',           # booleano
    'exportado: "2026-12-11"\nradios_flanco_km: {}\n',                        # vacío
    'exportado: "ayer"\nradios_flanco_km:\n  Lascar: 12.0\n',                 # fecha inválida
    'radios_flanco_km:\n  Lascar: 12.0\n',                                     # sin fecha
    'exportado: "2026-12-11"\ncriterio: "texto libre"\nradios_flanco_km:\n  Lascar: 12.0\n',   # clave extra
    'exportado: "2026-12-11"\nradios_flanco_km:\n  Lascar: {km: 12.0, criterio: "x"}\n',     # valor no numérico
])
def test_aplicar_rechaza_lo_que_no_es_un_radio_valido(R, conf_texto, malo):
    with pytest.raises(ValueError):
        R.aplicar(conf_texto, malo, (RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))


def test_aplicar_no_copia_comentarios_del_yaml_pegado(R, conf_texto):
    pegado = "# una nota libre que no debe llegar\n" + RADIOS_OK.replace("12.5", "12.5  # otra nota libre")
    nuevo = R.aplicar(conf_texto, pegado, (RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))
    assert "nota libre" not in nuevo


def test_cli_aplicar_actualiza_config_y_json_en_un_paso(R, tmp_path):
    raiz = tmp_path / "repo"
    (raiz / "config").mkdir(parents=True)
    shutil.copy(CONFIG, raiz / "config" / "areas_laboratorio.yaml")
    shutil.copy(RAIZ / "volcanoes.yaml", raiz / "volcanoes.yaml")
    (raiz / "frontend" / "experimental" / "radios").mkdir(parents=True)
    pegado = tmp_path / "radios.yaml"
    pegado.write_text(RADIOS_OK, encoding="utf-8")
    assert R.main(["aplicar", str(pegado), "--raiz", str(raiz)]) == 0
    conf = yaml.safe_load((raiz / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8"))
    pub = json.loads((raiz / "frontend" / "experimental" / "radios" / "vigentes.json").read_text(encoding="utf-8"))
    assert conf["volcanes"]["Lascar"]["radio_flanco_km"] == 12.5
    lascar = [v for v in pub["volcanes"] if v["nombre"] == "Lascar"][0]
    assert lascar["radio_flanco_km"] == 12.5 and lascar["fijado_el"] == "2026-12-11"
    # Uno malo no escribe nada.
    pegado.write_text('exportado: "2026-12-12"\nradios_flanco_km:\n  Lascar: 2.0\n', encoding="utf-8")
    antes = (raiz / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8")
    assert R.main(["aplicar", str(pegado), "--raiz", str(raiz)]) != 0
    assert (raiz / "config" / "areas_laboratorio.yaml").read_text(encoding="utf-8") == antes


@pytest.mark.parametrize("fin", [b"\n", b"\r\n"])
def test_cli_aplicar_respeta_el_fin_de_linea_del_config(R, tmp_path, fin):
    # En Windows el checkout trae CRLF y en el CI LF: aplicar no debe reescribir el archivo entero (el diff del PR sería
    # todo el config en vez de las líneas de los radios).
    raiz = tmp_path / "repo"
    (raiz / "config").mkdir(parents=True)
    texto = CONFIG.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", fin)
    (raiz / "config" / "areas_laboratorio.yaml").write_bytes(texto)
    shutil.copy(RAIZ / "volcanoes.yaml", raiz / "volcanoes.yaml")
    pegado = tmp_path / "radios.yaml"
    pegado.write_text(RADIOS_OK, encoding="utf-8")
    assert R.main(["aplicar", str(pegado), "--raiz", str(raiz)]) == 0
    nuevo = (raiz / "config" / "areas_laboratorio.yaml").read_bytes()
    assert nuevo.count(b"\n") == texto.count(b"\n") + 2            # dos líneas de fecha nuevas
    assert nuevo.count(fin) == nuevo.count(b"\n")                  # un solo tipo de fin de línea, el del archivo
    cambiadas = set(nuevo.split(fin)) - set(texto.split(fin))
    assert cambiadas == {b"    radio_flanco_km: 12.5", b"    radio_flanco_km: 8.0",
                         b'    radio_flanco_fijado_el: "2026-12-11"'}


# ---------- 3. generador de la página (ida y vuelta) ----------

necesita_node = pytest.mark.skipif(shutil.which("node") is None, reason="el generador se prueba con node")


def _generar(guardados, hoy="2026-12-11"):
    vig = json.loads((CARPETA / "vigentes.json").read_text(encoding="utf-8"))
    js = ("const Y = require(process.argv[1]);\n"
          "const d = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
          "process.stdout.write(Y.generar(d.guardados, d.vigentes, d.hoy));\n")
    r = subprocess.run(["node", "-e", js, str(GENERADOR)], input=json.dumps(
        {"guardados": guardados, "vigentes": vig, "hoy": hoy}), capture_output=True, text=True, encoding="utf-8",
        timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


@necesita_node
def test_yaml_de_la_pagina_solo_numeros_y_fecha_y_se_aplica(R, conf_texto):
    guardados = {
        "Lascar": {"radio_flanco_km": 12.5, "cuando": "2026-12-11T15:00:00Z", "criterio": "TEXTO LIBRE DE PRUEBA"},
        "Copahue": {"radio_flanco_km": 7, "cuando": "2026-12-11T15:01:00Z", "nota": "OTRA NOTA"},
        "Osorno": {"radio_flanco_km": 9.0},          # fuera de la partición: no sale
    }
    texto = _generar(guardados)
    assert "TEXTO LIBRE" not in texto and "OTRA NOTA" not in texto and "Osorno" not in texto
    datos = yaml.safe_load(texto)
    assert datos == {"exportado": "2026-12-11", "radios_flanco_km": {"Lascar": 12.5, "Copahue": 7.0}}
    # Fuera de los comentarios fijos del generador, cada línea es una clave conocida o «Volcán: número».
    import re
    for ln in texto.splitlines():
        if ln.startswith("#") or not ln.strip():
            continue
        assert re.fullmatch(r'exportado: "\d{4}-\d{2}-\d{2}"|radios_flanco_km:|  [A-Za-z]+: \d+(\.\d+)?', ln), ln
    nuevo = R.aplicar(conf_texto, texto, (RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))
    assert yaml.safe_load(nuevo)["volcanes"]["Copahue"]["radio_flanco_km"] == 7.0


@necesita_node
def test_sin_radios_guardados_el_yaml_no_se_puede_aplicar(R, conf_texto):
    texto = _generar({})
    with pytest.raises(ValueError):
        R.aplicar(conf_texto, texto, (RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))


# ---------- 3b. verificador limpio de #1305 (g1, g2, g3) ----------

def _node_modulo(funcion, *args):
    js = ("const Y = require(process.argv[1]);\n"
          "const a = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
          "let out; try { out = {ok: Y[a.f].apply(null, a.args)}; } catch (e) { out = {error: String(e.message)}; }\n"
          "process.stdout.write(JSON.stringify(out));\n")
    r = subprocess.run(["node", "-e", js, str(GENERADOR)], input=json.dumps({"f": funcion, "args": list(args)}),
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _vigentes():
    return json.loads((CARPETA / "vigentes.json").read_text(encoding="utf-8"))


def test_g1_calor_y_volcanoes_yaml_dan_el_mismo_radio_interno(inner):
    # La foto de calor trae su propio inner_km (de cuando se armó el visor S196); aplicar valida contra volcanoes.yaml.
    calor = json.loads((CARPETA / "calor.json").read_text(encoding="utf-8"))
    for v in calor["volcanes"]:
        assert v["inner_km"] == inner[v["nombre"]], v["nombre"]
    for v in _vigentes()["volcanes"]:
        assert v["inner_radius_km"] == inner[v["nombre"]], v["nombre"]


@necesita_node
def test_g1_la_pagina_toma_el_radio_interno_de_vigentes_no_de_la_foto_de_calor():
    # Una sola fuente para el radio interno: el de volcanoes.yaml (vía vigentes.json), el mismo con que valida aplicar.
    # Si la foto de calor quedara con otro valor, la página no puede dejar guardar un radio que aplicar rechazaría.
    calor = {"volcanes": [{"nombre": "Lascar", "inner_km": 99.0, "casillas": []},
                          {"nombre": "Osorno", "inner_km": 3.0, "casillas": []}]}
    out = _node_modulo("unir", calor, _vigentes())["ok"]
    assert [v["nombre"] for v in out] == ["Lascar"]
    assert out[0]["inner_km"] == 5 and out[0]["radio_actual_km"] == 10.0
    assert calor["volcanes"][0]["inner_km"] == 99.0          # no muta la entrada (se usa una copia)


@necesita_node
def test_g1_la_pagina_toma_el_crater_del_laboratorio():
    # S221: con radio_crater_km propio (Lastarria 1,6 km), la página dibuja y valida con ése, no con los 3 km de MIROVA.
    calor = {"volcanes": [{"nombre": "Lastarria", "inner_km": 3.0, "casillas": []}]}
    out = _node_modulo("unir", calor, _vigentes())["ok"]
    assert out[0]["inner_km"] == 1.6


@necesita_node
def test_g2_limpiar_usa_el_crater_del_laboratorio():
    # Verificador S221: nada fijaba la línea de limpiar() que usa radio_crater_km. Lastarria 2,5 km pasa del cráter del
    # laboratorio (1,6 km) aunque no pase del radio interno de MIROVA (3 km): se conserva.
    out = _node_modulo("limpiar", {"Lastarria": {"radio_flanco_km": 2.5}}, _vigentes())["ok"]
    assert list(out) == ["Lastarria"] and out["Lastarria"]["radio_flanco_km"] == 2.5


@necesita_node
def test_g2_el_generador_descarta_lo_no_numerico_y_redondea_a_medio_km():
    guardados = {
        "Lascar": {"radio_flanco_km": None},                 # antes salía 0.0
        "Isluga": {"radio_flanco_km": ""},                   # antes salía 0.0
        "Lastarria": {"radio_flanco_km": "12"},              # texto, aunque parezca número
        "Tupungatito": {"radio_flanco_km": True},
        "PlanchonPeteroa": {"radio_flanco_km": 12.3},        # 12.5
        "NevadosDeChillan": {"radio_flanco_km": 3.9},        # 4.0: no pasa del cráter del laboratorio (4 km), no sale
        "Copahue": {"radio_flanco_km": 1e-7},                # 0: no sale
        "Llaima": {"radio_flanco_km": 31},                   # más de 30 km: no sale
        "Villarrica": {"radio_flanco_km": 12.2},             # 12.0
        "Chaiten": {"radio_flanco_km": 7.75},                # 8.0
    }
    texto = _generar(guardados)
    assert yaml.safe_load(texto)["radios_flanco_km"] == {"PlanchonPeteroa": 12.5, "Villarrica": 12.0, "Chaiten": 8.0}
    assert "0.0" not in texto


@necesita_node
def test_g2_lo_guardado_en_el_navegador_se_limpia_al_leerlo():
    crudo = {"Lascar": {"radio_flanco_km": 12.3, "cuando": "2026-12-11T15:00:00Z", "criterio": "TEXTO"},
             "Isluga": {"radio_flanco_km": None}, "Lastarria": {"radio_flanco_km": ""}, "Osorno": {"radio_flanco_km": 9},
             "Copahue": "basura", "Llaima": {"radio_flanco_km": 2.0}}
    out = _node_modulo("limpiar", crudo, _vigentes())["ok"]
    assert out == {"Lascar": {"radio_flanco_km": 12.5, "cuando": "2026-12-11T15:00:00Z"}}


@necesita_node
@pytest.mark.parametrize("hoy", ["ayer", "2026-1-01", "2026-12-11x", "", None, "2026-13-40"])
def test_g3_el_generador_rechaza_una_fecha_invalida(hoy):
    out = _node_modulo("generar", {"Lascar": {"radio_flanco_km": 12.0}}, _vigentes(), hoy)
    assert "error" in out, out


# ---------- 4. la página ----------

def test_pagina_en_el_laboratorio_y_no_en_las_vistas_operacionales():
    html = PAGINA.read_text(encoding="utf-8")
    assert "radios/vigentes.json" in html and "radios/calor.json" in html and "radios/yaml_radios.js" in html
    assert "<textarea" not in html.lower() and "criterio" not in html.lower()
    assert "radios_laboratorio.py aplicar" in html            # cómo se aplica, escrito en la página
    assert 'href="radios.html"' in (RAIZ / "frontend" / "experimental" / "index.html").read_text(encoding="utf-8")
    for vista in ("index.html", "diario.html", "mosaico.html"):
        t = (RAIZ / "frontend" / vista).read_text(encoding="utf-8")
        assert "radios.html" not in t and "radios/vigentes" not in t, vista
