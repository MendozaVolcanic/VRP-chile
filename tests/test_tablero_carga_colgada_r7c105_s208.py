# -*- coding: utf-8 -*-
"""
# S212: con la etapa 1 de los 87 el tablero tiene 53 tarjetas (11 Tier A y 42 preliminares) y la grilla 44 volcanes
# fuera de los 11; antes 43 (11 y 32) y 34.
Auditoría externa con Codex, ronda 7 (S208): un archivo que no responde no deja el tablero vacío ni en verde.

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
    fijo); si las cabeceras no llegan en 60 s monta las 43 tarjetas, la de Llaima dice que no se pudo leer («sin
    respuesta en 60 s») y el encabezado sigue sin decir «Sistema Operativo». Con y sin AbortSignal.timeout en el
    navegador (el arreglo usa AbortController más setTimeout, que se suelta al llegar la respuesta).
(2) mosaico.html: monta las 11 tarjetas y la cabecera dice que faltó un archivo.
(3) diario.html: monta las 11 tarjetas y la de Llaima dice «no cargó».
(4) Control: sin fallas, 43 tarjetas, «Sistema Operativo» y punto verde (mon-fresh) al terminar; mosaico y diario con 11.
(5) Bajada lenta pero viva (ajuste de la coordinadora S208): cabeceras al instante y cuerpo de Llaima que tarda 120 s de
    reloj simulado. POR QUÉ: un JSON de historia completa pesa 16 a 18 MB (181 MB los 11 Tier A, bajados en paralelo) y a
    ~10 Mbit/s pasa de 60 s sin que nada esté colgado. El plazo cubre sólo la espera de las cabeceras: las tres páginas
    montan Llaima con datos y sin aviso de falla. Con un plazo total (AbortSignal.timeout, la primera versión de esta
    rama, 63d3bddf5) este caso cae.
(6) Cola del navegador (H1 del verificador del PR #1171): con período largo (?dias=365) index.html y mosaico.html bajan
    la historia completa en paralelo; si todas las lecturas reciben cabeceras recién a los 90 s, montan con datos (plazo
    de 300 s para la historia completa). Un archivo colgado en esa carga se corta a los 300 s; uno liviano, a los 60 s
    (`tFin`, reloj virtual al terminar la carga). Con 7933f7755 (60 s para todo) el caso de la cola cae.
(7) H2 del mismo verificador: si init() lanza antes de pintar el encabezado (se fuerza reemplazando buildCards o
    renderMosaico por una función que lanza), index.html dice «No se pudo cargar el tablero» con el punto rojo y
    mosaico.html deja de decir «Cargando…». Con 7933f7755 quedaban en «Cargando datos» y «Cargando…».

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
LENTO = [{"patron": LLAIMA_PROPIO, "modo": "cuerpo_lento"}]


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
        "index_lento": _index(LENTO, colgado=True),
        "mosaico_lento": dict(pagina="mosaico.html", grid="mosaico", mirar=["Llaima"], fallas=LENTO, colgado=True),
        "diario_lento": dict(pagina="diario.html", grid="grid", mirar=["Llaima"], fallas=LENTO, colgado=True),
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
    assert c["tarjetas"] == 53 and c["porGrilla"] == [11, 42], (c["tarjetas"], c["porGrilla"])
    assert c["conFalla"] == 1
    assert "sin datos: no se pudo leer su archivo (sin respuesta en 60 s" in c["porVolcan"]["Llaima"], c["porVolcan"]["Llaima"]
    assert "no se pudo" not in c["porVolcan"]["Villarrica"]
    assert c["semaforo"] != "Sistema Operativo" and not _punto_verde(c["punto"]), (c["semaforo"], c["punto"])


def test_index_control_sin_fallas_termina_en_sistema_operativo(r):
    c = r["index_control"]
    assert c["termino"] and c["rechazo"] is None and not c["errores"], c
    assert c["tarjetas"] == 53 and c["conFalla"] == 0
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


@pytest.mark.parametrize("caso,tarjetas", [("index_lento", 53), ("mosaico_lento", 11), ("diario_lento", 11)])
def test_bajada_lenta_pero_viva_no_se_corta(r, caso, tarjetas):
    """Cabeceras al instante y cuerpo de 120 s: la tarjeta de Llaima monta con sus datos, sin aviso de falla."""
    c = r[caso]
    assert c["termino"] and c["rechazo"] is None, c
    assert c["tarjetas"] == tarjetas and c["conFalla"] == 0, (c["tarjetas"], c["conFalla"], c["porVolcan"]["Llaima"])
    llaima = c["porVolcan"]["Llaima"]
    assert "no se pudo" not in llaima and "no cargó" not in llaima and "sin datos en este tablero" not in llaima, llaima
    if caso == "index_lento":
        assert c["semaforo"] == "Sistema Operativo", c["semaforo"]


# ── Ajuste tras el verificador del PR #1171 (S208): H1 (cola del navegador) y H2 (init que lanza) ───────────────────
# H1 (gravedad 3): el reloj parte al llamar a fetch y cuenta la espera en la cola del navegador. Con HTTP/1.1 (6
# conexiones por host) la historia completa (16 a 18 MB por archivo, en paralelo) deja lecturas en cola y 60 s las
# cortaba aunque iban a llegar. Las cargas de historia completa esperan las cabeceras hasta 300 s. H2 (gravedad 2): si
# init() lanza antes de pintar el encabezado, quedaba «Cargando datos» para siempre.

COLA = [{"patron": r"(mirova_equivalent|data/mirova|sombra_34)/[^/?]+\.json", "modo": "cabeceras_tarde"}]
HISTORIA = "?dias=365"   # fuera de la ventana liviana de 100 días: index y mosaico bajan la historia completa


@pytest.fixture(scope="module")
def h():
    return _correr({
        "index_cola": _index(COLA, colgado=True, search=HISTORIA),
        "mosaico_cola": dict(pagina="mosaico.html", grid="mosaico", mirar=["Llaima"], fallas=COLA, colgado=True,
                             search=HISTORIA),
        "index_historia_cuelga": _index(CUELGA, colgado=True, search=HISTORIA),
        "index_roto": _index(romper="buildCards"),
        "mosaico_roto": dict(pagina="mosaico.html", grid="mosaico", mirar=["Llaima"], romper="renderMosaico"),
    })


def test_liviano_colgado_se_corta_a_los_60_s(r):
    assert r["index_nativo"]["tFin"] == 60000, r["index_nativo"]["tFin"]
    assert r["mosaico"]["tFin"] == 60000, r["mosaico"]["tFin"]


@pytest.mark.parametrize("caso,tarjetas,t_fin", [("index_cola", 53, 90000)])
def test_historia_completa_en_cola_90_s_monta_con_datos(h, caso, tarjetas, t_fin):
    """Todas las lecturas de la carga de historia completa reciben cabeceras a los 90 s: montan con datos, sin falla.
    S229: mosaico.html ya no baja el JSON completo al cargar; ver la prueba siguiente."""
    c = h[caso]
    assert c["termino"] and c["rechazo"] is None, c
    assert c["tFin"] == t_fin, c["tFin"]
    assert c["tarjetas"] == tarjetas and c["conFalla"] == 0, (c["tarjetas"], c["conFalla"], c["porVolcan"]["Llaima"])
    assert "no se pudo" not in c["porVolcan"]["Llaima"] and "sin datos en este tablero" not in c["porVolcan"]["Llaima"]


def test_mosaico_con_periodo_largo_ya_no_baja_la_historia_completa(h):
    """S229. Con ?dias=365 el mosaico lee los mismos archivos livianos de siempre, con su plazo de 60 s: la historia de la
    tarjeta llega aparte (data/serie, cargarSerie) y no puede retener la carga. Si esperara los 90 s de la cola, tFin sería
    180000 como antes."""
    c = h["mosaico_cola"]
    assert c["termino"] and c["rechazo"] is None and c["tFin"] == 60000, (c["termino"], c["tFin"])
    assert c["tarjetas"] == 11


def test_historia_completa_colgada_se_corta_a_los_300_s(h):
    c = h["index_historia_cuelga"]
    assert c["termino"] and c["tFin"] == 300000, (c["termino"], c["tFin"])
    assert c["tarjetas"] == 53 and c["conFalla"] == 1
    assert "sin datos: no se pudo leer su archivo (sin respuesta en 300 s" in c["porVolcan"]["Llaima"], c["porVolcan"]["Llaima"]
    assert c["semaforo"] != "Sistema Operativo"


def test_index_init_que_lanza_dice_que_la_carga_fallo(h):
    c = h["index_roto"]
    assert c["rechazo"] and "roto a propósito" in c["rechazo"], c["rechazo"]
    assert c["semaforo"] == "No se pudo cargar el tablero", c["semaforo"]
    assert c["punto"] == "status-dot mon-stale", c["punto"]


def test_mosaico_init_que_lanza_dice_que_la_carga_fallo(h):
    c = h["mosaico_roto"]
    assert c["rechazo"] and "roto a propósito" in c["rechazo"], c["rechazo"]
    assert "Cargando" not in c["cabecera"] and "No se pudo cargar el mosaico" in c["cabecera"], c["cabecera"]
