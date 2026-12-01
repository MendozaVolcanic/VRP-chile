# -*- coding: utf-8 -*-
"""Auditoría externa con Codex, ronda 7 (S208): un archivo que no responde no deja el tablero vacío ni en verde.

POR QUÉ. R7C-105 (gravedad 2): el tablero carga los volcanes con `await Promise.all(...)` y `leerJSON` hacía `fetch`
sin plazo. Si un solo archivo quedaba colgado (la red no responde ni falla), el Promise.all no se resolvía nunca:
index.html y mosaico.html no montaban ninguna tarjeta y diario.html (que carga en orden) montaba sólo las de antes del
volcán colgado. R7C-V203 (gravedad 2, del verificador): mientras tanto el encabezado de index.html mostraba el texto fijo
del HTML, «Sistema Operativo» con el punto verde pulsante, y el turno veía «todo bien» sobre una página vacía.
Evidencia: D:\\codex-vrp\\_salida\\ronda7\\cierre\\medir_paginas.txt (caso `cuelga_uno`) y
D:\\codex-vrp\\_salida\\ronda7\\cierre_verificacion\\VEREDICTO.md (R7C-105, R7C-V203).

QUÉ FIJA, con el arnés de tests/test_tablero_falla_de_carga_r4fef.py (node ejecuta el JavaScript real de las páginas)
y un fetch que no responde nunca para los archivos de Llaima, salvo que la señal de aborto lo corte:
(1) index.html: mientras carga, el encabezado no dice «Sistema Operativo» ni tiene el punto verde (lo que trae el HTML
    fijo); al vencer el plazo de 60 s monta las 43 tarjetas, la de Llaima dice que no se pudo leer («sin respuesta en
    60 s») y el encabezado sigue sin decir «Sistema Operativo». Con AbortSignal.timeout y con el respaldo de
    AbortController más setTimeout (navegador sin AbortSignal.timeout).
(2) mosaico.html: monta las 11 tarjetas y la cabecera dice que faltó un archivo.
(3) diario.html: monta las 11 tarjetas y la de Llaima dice «no cargó».
(4) Control: sin fallas, 43 tarjetas, «Sistema Operativo» y punto verde (mon-fresh) al terminar; mosaico y diario con 11.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código de antes? Sí: con frontend/ de origin/main 1d4cb57a4,
index.html y mosaico.html quedan con 0 tarjetas, diario.html con 6 y el encabezado dice «Sistema Operativo» antes y
después (salida cruda en D:\\vrp-trabajo\\temporales\\s208\\tablero\\RESUMEN.md). (2) ¿Y si la carga muriera? `_correr`
exige returncode 0 y cada caso exige que la carga termine y su número de tarjetas: una página que no monta da 0 y cae.
El reloj sólo adelanta temporizadores de exactamente 60 s, así que un plazo distinto también cae.
"""
import pytest

from test_tablero_falla_de_carga_r4fef import _correr, _index  # noqa: E402

LLAIMA_PROPIO = r"mirova_equivalent/Llaima(_recent)?\.json"
CUELGA = [{"patron": LLAIMA_PROPIO, "modo": "cuelga"}]


@pytest.fixture(scope="module")
def r():
    return _correr({
        "index_nativo": _index(CUELGA, colgado=True),
        "index_respaldo": _index(CUELGA, colgado=True, abort="respaldo"),
        "index_control": _index(colgado=True),
        "mosaico": dict(pagina="mosaico.html", grid="mosaico", mirar=["Llaima", "Villarrica"], fallas=CUELGA, colgado=True),
        "mosaico_control": dict(pagina="mosaico.html", grid="mosaico", mirar=["Llaima"], colgado=True),
        "diario": dict(pagina="diario.html", grid="grid", mirar=["Llaima", "Villarrica"], fallas=CUELGA, colgado=True),
        "diario_respaldo": dict(pagina="diario.html", grid="grid", mirar=["Llaima"], fallas=CUELGA, colgado=True,
                                abort="respaldo"),
        "diario_control": dict(pagina="diario.html", grid="grid", mirar=["Llaima"], colgado=True),
    })


def _punto_verde(clase):
    """El punto verde pulsante es la clase base sola (CSS de .status-dot) o mon-fresh."""
    return clase.split() in (["status-dot"], ["status-dot", "mon-fresh"])


@pytest.mark.parametrize("caso", ["index_nativo", "index_respaldo"])
def test_index_encabezado_neutro_mientras_carga(r, caso):
    """Con Llaima colgado la carga sigue pendiente: lo que se ve es el encabezado fijo del HTML (R7C-V203)."""
    d = r[caso]["durante"]
    assert not d["termino"], d
    assert d["semaforo"] != "Sistema Operativo", d
    assert not _punto_verde(d["punto"]), d


@pytest.mark.parametrize("caso", ["index_nativo", "index_respaldo"])
def test_index_un_archivo_colgado_vence_y_afecta_solo_a_su_volcan(r, caso):
    c = r[caso]
    assert c["termino"], "la carga no terminó: el archivo colgado retiene el Promise.all"
    assert c["rechazo"] is None and not c["errores"] and not c["sueltos"], (c["rechazo"], c["errores"], c["sueltos"])
    assert c["tarjetas"] == 43 and c["porGrilla"] == [11, 32], (c["tarjetas"], c["porGrilla"])
    assert c["conFalla"] == 1
    assert "sin datos: no se pudo leer su archivo (sin respuesta en 60 s" in c["porVolcan"]["Llaima"], c["porVolcan"]["Llaima"]
    assert "no se pudo" not in c["porVolcan"]["Villarrica"]
    assert c["semaforo"] != "Sistema Operativo" and not _punto_verde(c["punto"]), (c["semaforo"], c["punto"])


def test_index_control_sin_fallas_termina_en_sistema_operativo(r):
    c = r["index_control"]
    assert c["termino"] and c["rechazo"] is None and not c["errores"], c
    assert c["tarjetas"] == 43 and c["conFalla"] == 0
    assert c["semaforo"] == "Sistema Operativo" and c["punto"] == "status-dot mon-fresh", (c["semaforo"], c["punto"])


def test_mosaico_un_archivo_colgado_vence(r):
    m = r["mosaico"]
    assert m["termino"] and m["rechazo"] is None, m
    assert m["tarjetas"] == 11, m["tarjetas"]
    assert "Cargando" not in m["cabecera"] and "archivos sin leer: 1 volcán" in m["cabecera"], m["cabecera"]
    assert "sin datos: no se pudo leer su archivo (sin respuesta en 60 s" in m["porVolcan"]["Llaima"], m["porVolcan"]["Llaima"]
    assert "no se pudo" not in m["porVolcan"]["Villarrica"]
    c = r["mosaico_control"]
    assert c["termino"] and c["tarjetas"] == 11 and c["conFalla"] == 0 and "sin leer" not in c["cabecera"], c


@pytest.mark.parametrize("caso", ["diario", "diario_respaldo"])
def test_diario_un_archivo_colgado_vence(r, caso):
    d = r[caso]
    assert d["termino"] and d["rechazo"] is None, d
    assert d["tarjetas"] == 11, d["tarjetas"]
    assert "no cargó" in d["porVolcan"]["Llaima"], d["porVolcan"]["Llaima"]
    if "Villarrica" in d["porVolcan"]:
        assert "no cargó" not in d["porVolcan"]["Villarrica"]
    c = r["diario_control"]
    assert c["termino"] and c["tarjetas"] == 11 and c["conFalla"] == 0, c
