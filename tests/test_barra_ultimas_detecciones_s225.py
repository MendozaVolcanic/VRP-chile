# -*- coding: utf-8 -*-
"""S225 (2026-12-14, aprobado por Nicolás el 2026-12-14): barra «Últimas detecciones», tarjetas simples y la sección
«Vista diaria» renombrada «Revisión por fecha». Sólo presentación: ningún record, valor ni detección cambia.

POR QUÉ. La barra «Estado actual» contaba volcanes por nivel, con casillas «Sin anomalía» y «Sin datos» que se leían
como «volcán tranquilo» cuando sólo decían que no había detección NOCTURNA en 48 h (un volcán nublado o con calor sólo
de día caía ahí). Ahora la barra es un resumen de las últimas detecciones: una casilla por volcán con detección, de
mayor a menor VRP, con su nombre, su valor con el color del nivel, el sensor y la hora de Chile. Las tarjetas de index y
del mosaico quedan simples (sin la línea ☀ de día, el máximo de día, las nubes ni la próxima pasada) y su minigráfico
lleva las fechas de inicio y fin y el tope del eje en MW.

QUÉ FIJA, ejecutando en node las funciones reales de frontend/index.html y frontend/mosaico.html cuando hay lógica, y
leyendo el código cuando es texto de la página:
- ultimasDeteccionesBarra: ordena de mayor a menor, deja fuera a los sin detección o con 0 MW, marca los preliminares.
- buildAlertSummary: el rótulo nuevo, la frase sin detecciones, la detección de la tarjeta (latestDetection) y nada de
  «Sin anomalía», «Sin datos» ni «paridad no medida».
- escalaMiniGrafico: mismo cuerpo en index y mosaico y topes redondos que dejan aire sobre el máximo.
- tarjetas: lo que salió no vuelve, y el eje con fechas y tope está.
- las tres copias de monitoringFreshness dicen «última pasada hace», sin «monitoreado ·».
- «Revisión por fecha» en el enlace de index, el del mosaico y el título de diario.html; el archivo sigue siendo diario.html.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría si el código estuviera mal? Cada orden y cada tope tienen un caso cuyo
resultado cambia si la comparación se invierte o se quita el aire del 5 %; un volcán con 0 MW y uno sin detección son el
control de la exclusión. (2) ¿Y si la extracción muriera? `_fuente` lanza si no encuentra la función, y node falla con
mensaje si el código no corre.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
IDX = (FRONT / "index.html").read_text(encoding="utf-8")
MOS = (FRONT / "mosaico.html").read_text(encoding="utf-8")
DIA = (FRONT / "diario.html").read_text(encoding="utf-8")

requiere_node = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")


def _fuente(src, nombre):
    """Texto completo de `function nombre(...) {...}` (la de test_tablero_preliminares_s191.py)."""
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    if not m:
        raise AssertionError("no encontré " + nombre)
    i = src.index(") {", m.end()) + 2
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def _node(tmp_path, src, nombres, cuerpo):
    js = "\n".join(_fuente(src, n) for n in nombres) + "\n" + cuerpo
    f = tmp_path / "t.js"
    f.write_text(js, encoding="utf-8")
    r = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_control_la_extraccion_lanza_si_no_encuentra():
    with pytest.raises(AssertionError):
        _fuente(IDX, "funcionQueNoExiste")


@requiere_node
def test_barra_ordena_de_mayor_a_menor_y_deja_fuera_a_los_sin_deteccion(tmp_path):
    volcanes = [{"name": "Lascar"}, {"name": "Llaima"}, {"name": "Antuco", "fuente": "sombra_34"},
                {"name": "NevadosChillan"}, {"name": "Villarrica"}, {"name": "Hudson", "fuente": "sombra_34"}]
    dets = {"Lascar": {"vrp": 0.17}, "Llaima": None, "Antuco": {"vrp": 3.2}, "NevadosChillan": {"vrp": 19.2},
            "Villarrica": {"vrp": 0}, "Hudson": {"vrp": 0.04}}
    cuerpo = ("const D = " + json.dumps(dets) + ", V = " + json.dumps(volcanes) + ";\n"
              "process.stdout.write(JSON.stringify(ultimasDeteccionesBarra(V, v => D[v.name]).map(x => [x.v.name, x.det.vrp, x.preliminar])));")
    out = _node(tmp_path, IDX, ["esPreliminar", "ultimasDeteccionesBarra"], cuerpo)
    assert out == [["NevadosChillan", 19.2, False], ["Antuco", 3.2, True], ["Lascar", 0.17, False], ["Hudson", 0.04, True]]


@requiere_node
def test_barra_vacia_sin_ninguna_deteccion(tmp_path):
    cuerpo = "process.stdout.write(JSON.stringify(ultimasDeteccionesBarra([{name: 'A'}, {name: 'B'}], v => null)));"
    assert _node(tmp_path, IDX, ["esPreliminar", "ultimasDeteccionesBarra"], cuerpo) == []


def test_barra_dice_lo_que_resume_y_no_cuenta_volcanes_sin_nada():
    barra = _fuente(IDX, "buildAlertSummary")
    assert '"Últimas detecciones (noche, 48 h):"' in barra
    assert '"Sin detecciones nocturnas en las últimas 48 h"' in barra
    assert re.search(r"\bultimasDeteccionesBarra\(VOLCANOES,\s*v => latestDetection\(", barra), "no usa la detección de la tarjeta"
    assert "ab-prelim" in barra and "fmtLocalCL(det.datetime_utc)" in barra and "v.display" in barra
    assert 'ponerProvisorio(l, "marca-provisorio", det.rec)' in barra, "la barra no marca el dato provisorio (S219)"
    for viejo in ('"Sin anomalía"', '"Sin datos"', "paridad no medida", "Preliminares con anomalía", "Estado actual"):
        assert viejo not in barra, viejo
    assert "function contarEstadoTablero" not in IDX and "function nivelEstado" not in IDX


@requiere_node
@pytest.mark.parametrize("src", [IDX, MOS], ids=["index", "mosaico"])
def test_tope_del_eje_redondo_con_aire(tmp_path, src):
    cuerpo = ("process.stdout.write(JSON.stringify([0, -1, 0.16, 0.95, 0.97, 1, 4.9, 19.2, 47, 116.74].map(escalaMiniGrafico)));")
    out = _node(tmp_path, src, ["escalaMiniGrafico"], cuerpo)
    assert out == [1, 1, 0.2, 1, 2, 2, 10, 50, 50, 200]


def test_tope_del_eje_mismo_cuerpo_en_index_y_mosaico():
    assert _fuente(IDX, "escalaMiniGrafico") == _fuente(MOS, "escalaMiniGrafico")
    assert _fuente(IDX, "diaCortoCL") == _fuente(MOS, "diaCortoCL")


@requiere_node
def test_fecha_del_eje_en_hora_de_chile(tmp_path):
    # 2026-11-14 02:00 UTC es todavía el 13-nov en Chile (UTC-3 en verano): el control de la zona horaria.
    cuerpo = ("process.stdout.write(JSON.stringify(['2026-11-14T12:00:00Z', '2026-11-14T02:00:00Z', '2026-12-14T23:59:00Z']"
              ".map(s => diaCortoCL(Date.parse(s)))));")
    assert _node(tmp_path, IDX, ["diaCortoCL"], cuerpo) == ["14\u2011nov", "13\u2011nov", "14\u2011dic"]   # guion que no corta línea


def test_tarjeta_de_index_simple_y_con_eje():
    tarjeta = _fuente(IDX, "buildCards")
    for fuera in ("vc-diurna", "NubesTablero.pintar", "textoProximaPasada(", "lineaMaxDiaTarjeta(", "vc-mon-dia",
                  "proximaPasadaEsperada(", "se actualiza 1 vez al día"):
        assert fuera not in tarjeta, fuera
    assert "ejeMiniGrafico(" in tarjeta and "vc-spark-tope" in tarjeta and "eje.desde" in tarjeta and "eje.hasta" in tarjeta
    assert "max: maxMW" in _fuente(IDX, "dibujarMiniGrafico"), "el tope rotulado no es el del gráfico"


def test_tarjeta_del_mosaico_simple_y_con_eje():
    tarjeta = _fuente(MOS, "renderMosaico")
    for fuera in ("mc-diurna", "NubesTablero", "mc-mon-dia", "textoMaxDiaMosaico(", "Últ. detección", "mc-footer"):
        assert fuera not in tarjeta, fuera
    assert "mc-actual" in tarjeta and "ejeSparkline(" in tarjeta and "mc-eje-tope" in tarjeta
    graf = _fuente(MOS, "renderSparkline")
    assert "max: maxMW" in graf and "iconoSol" not in graf, "el gráfico de la tarjeta lleva soles o un tope distinto"


@pytest.mark.parametrize("src", [IDX, MOS, DIA], ids=["index", "mosaico", "diario"])
def test_frescura_sin_monitoreado(src):
    f = _fuente(src, "monitoringFreshness")
    assert 'txt: "última pasada hace " + ago' in f
    assert "monitoreado ·" not in f


def test_encabezados_sin_el_desglose_y_entrada_del_mosaico_llana():
    # El subtítulo de index y la cabecera del mosaico ya no dicen «11 con MIROVA y 42 preliminares»; la entrada del
    # mosaico describe la tarjeta simple sin jerga.
    sub = re.search(r'<div class="header-sub">([^<]*)</div>', IDX)
    assert sub and sub.group(1) == "Monitoreo Volcánico · MODIS + VIIRS · NASA Earthdata", sub and sub.group(1)
    intro = re.search(r'<div class="intro">([\s\S]*?)</div>', MOS).group(1)
    intro_vista = re.sub(r"<!--[\s\S]*?-->", "", intro)
    for jerga in ("Mirova-v1", "summit-only", "inner_radius_km", "MIROVA-equivalente"):
        assert jerga not in intro_vista, jerga
    assert "última detección nocturna de las últimas 48 h" in intro_vista and "cada pasada nocturna" in intro_vista
    assert 'id="periodo-rotulo"' in intro_vista, "initPeriodo escribe el período en ese span"


def test_revision_por_fecha_en_enlaces_y_titulo():
    assert re.search(r'<a href="diario\.html" id="link-diario"[^>]*>📊 Revisión por fecha</a>', IDX)
    assert re.search(r'<a href="diario\.html" class="nav-link" id="link-diario">📊 Revisión por fecha</a>', MOS)
    assert "<title>VRP Chile: Revisión por fecha · 11 Tier A</title>" in DIA
    for nombre, src in (("index", IDX), ("mosaico", MOS), ("diario", DIA)):
        assert "Vista Diaria" not in src and ">📊 Diario<" not in src, nombre
