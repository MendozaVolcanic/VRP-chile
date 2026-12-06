# -*- coding: utf-8 -*-
"""
# S212: con la etapa 1 de los 87 el tablero tiene 53 tarjetas (11 Tier A y 42 preliminares) y la grilla 44 volcanes
# fuera de los 11; antes 43 (11 y 32) y 34.
S207 (auditoría de Codex, ronda 7, R7FT-110, CONFIRMADO gravedad 3 por el verificador Claude del frente T,
D:\\codex-vrp\\_salida\\ronda7\\ft_r7_verificacion\\VEREDICTO.md): regresión de #1156 (S205).

QUÉ PASABA. Si la sombra diaria de los 32 preliminares dejaba de producir, el tablero seguía diciendo que todo estaba
bien: las 32 tarjetas compactas decían «Sin anomalía» (había alguna pasada, aunque de hace 6 días), el aviso rojo «sin
pasadas hace 6 d» existía en la tarjeta pero la hoja de estilo lo ocultaba en las compactas, el bloque de los 32 seguía
cerrado (sólo se abría con anomalía) y el encabezado seguía en «Sistema Operativo» (sólo mira los 11).

POR QUÉ IMPORTA. «Sin anomalía» quiere decir «con pasadas medidas, nada publicado en 48 h» (S192, F5-101). Sin ninguna
pasada en 48 h el sistema no sabe si hay anomalía: decir «Sin anomalía» es afirmar algo que no se midió. Un volcán
preliminar con la sombra detenida no está tranquilo, está sin vigilar, y el turno tiene que verlo sin abrir nada.

QUÉ FIJA:
(1) `rotuloNivel` y `nivelEstado` (index.html) y `rotuloNivel` (mosaico.html): «Sin anomalía» sólo con una pasada
    medida en las últimas 48 h; sin ella, el rótulo del nivel cero («Sin datos»).
(2) grilla_preliminares.js: el bloque se abre también si alguno de los 32 tiene los datos atrasados, y su título lo
    dice; la elección manual del usuario sigue mandando.
(3) La hoja oculta la línea de frescura de las compactas sólo cuando está al día (`mon-fresh`).
(4) La página entera (arnés de tests/test_tablero_falla_de_carga_r4fef.py) con la sombra cortada hace 6 días: la
    tarjeta de Antuco dice «Sin datos» y «sin pasadas hace 6 d», el bloque se abre y el encabezado deja «Sistema
    Operativo». Control con la sombra al día: «Sin anomalía», bloque cerrado, «Sistema Operativo».

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? El control de (4) es el estado de main antes del
arreglo en todo salvo la edad de la sombra; las mutaciones se anotan en la descripción del PR. (2) ¿Y si la carga
muriera? `_node` y `_correr` exigen returncode 0, y (4) exige 43 tarjetas sin errores de script.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from test_tablero_falla_de_carga_r4fef import _correr, _index  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
MODULO = FRONT / "grilla_preliminares.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="el tablero se prueba con node")

AHORA = "2026-11-30T12:00:00Z"


def _node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _fuente(src, nombre):
    m = re.search(r"(?<![A-Za-z0-9_])function\s+" + re.escape(nombre) + r"\s*\(", src)
    assert m, "no encontré la función " + nombre
    i = src.index(") {", m.end()) + 2
    prof = 0
    for j in range(i, len(src)):
        prof += {"{": 1, "}": -1}.get(src[j], 0)
        if prof == 0:
            return src[m.start():j + 1]
    raise AssertionError("llave sin cerrar en " + nombre)


def _rotulos(pagina, extra=()):
    src = (FRONT / pagina).read_text(encoding="utf-8")
    funcs = "\n".join(_fuente(src, n) for n in ("parseUtcMs", "rotuloNivel") + tuple(extra))
    js = ("Date.now = () => Date.parse(%s);\n" % json.dumps(AHORA) + funcs + "\n"
          "const ND = {key: 'nd', label: 'Sin datos'}, BAJO = {key: 'low', label: 'Bajo'};\n"
          "process.stdout.write(JSON.stringify({"
          "h6: rotuloNivel(ND, '2026-11-30 06:00'), h47: rotuloNivel(ND, '2026-11-28 13:00'),"
          "h49: rotuloNivel(ND, '2026-11-28 11:00'), d6: rotuloNivel(ND, '2026-11-24 12:00'),"
          "nada: rotuloNivel(ND, null), bajo_viejo: rotuloNivel(BAJO, '2026-11-24 12:00')}));")
    return _node(js)


@pytest.mark.parametrize("pagina", ["index.html", "mosaico.html"])
def test_sin_anomalia_exige_pasada_en_48h(pagina):
    r = _rotulos(pagina)
    assert r["h6"] == "Sin anomalía" and r["h47"] == "Sin anomalía", r
    assert r["h49"] == "Sin datos" and r["d6"] == "Sin datos", r   # pasadas viejas: no se midió
    assert r["nada"] == "Sin datos", r
    assert r["bajo_viejo"] == "Bajo", r   # un nivel con valor no cambia


def test_barra_estado_actual_mismo_criterio():
    src = (FRONT / "index.html").read_text(encoding="utf-8")
    nombres = ("parseUtcMs", "rotuloNivel", "nivelEstado")
    js = ("Date.now = () => Date.parse(%s);\n" % json.dumps(AHORA) +
          "\n".join(_fuente(src, n) for n in nombres) + "\n"
          "const getLevel = () => ({key: 'nd'}), latestVRP = () => 0;\n"
          "let ULT = null; const lastEventTime = () => ULT;\n"
          "const out = []; for (const u of ['2026-11-30 06:00', '2026-11-24 12:00', null]) { ULT = u; out.push(nivelEstado([], false, 5)); }\n"
          "process.stdout.write(JSON.stringify(out));")
    assert _node(js) == ["na", "nd", "nd"]


def test_bloque_se_abre_con_datos_atrasados():
    js = "const G = require(" + json.dumps(str(MODULO)) + ");\n" + """
process.stdout.write(JSON.stringify({
  atraso: G.debeAbrir(0, "ns", null, 32), sin: G.debeAbrir(0, "ns", null, 0), viejo: G.debeAbrir(0, "ns", null),
  cerrado_a_mano: G.debeAbrir(0, "ns", false, 32),
  titulo: G.detalleTitulo("Preliminar", 0, 32), titulo0: G.detalleTitulo("Preliminar", 0, 0),
}));"""
    r = _node(js)
    assert r["atraso"] is True and r["sin"] is False and r["viejo"] is False, r
    assert r["cerrado_a_mano"] is False, r   # la elección del usuario manda hasta recargar
    assert "32 sin pasadas recientes" in r["titulo"], r
    assert "sin pasadas recientes" not in r["titulo0"], r


def test_hoja_muestra_la_frescura_atrasada_en_compactas():
    css = (FRONT / "vista_volcan.css").read_text(encoding="utf-8")
    # Las líneas que se ocultan en las compactas no incluyen la frescura sin condición...
    for regla in re.findall(r"([^{}]*\.vc-compacta[^{}]*)\{\s*display:\s*none", css):
        for sel in regla.split(","):
            s = sel.strip()
            if ".vc-monitor" in s:
                assert ".mon-fresh" in s, "la hoja oculta la frescura atrasada: " + s
    # ...y sí la oculta cuando está al día.
    assert re.search(r"\.vc-compacta\s+\.vc-monitor\.mon-fresh[^{]*\{\s*display:\s*none", css)


@pytest.fixture(scope="module")
def pagina():
    return _correr({
        "al_dia": _index(),
        "detenida": _index(edadSombraH=6 * 24),
    })


def test_control_sombra_al_dia(pagina):
    c = pagina["al_dia"]
    assert c["rechazo"] is None and not c["errores"], (c["rechazo"], c["errores"])
    assert c["tarjetas"] == 53 and c["porGrilla"] == [11, 42]
    assert "Sin anomalía" in c["porVolcan"]["Antuco"], c["porVolcan"]["Antuco"]
    assert c["abierto34"] is False
    assert c["semaforo"] == "Sistema Operativo"


def test_sombra_detenida_se_ve_sin_abrir_nada(pagina):
    c = pagina["detenida"]
    assert c["rechazo"] is None and not c["errores"], (c["rechazo"], c["errores"])
    assert c["tarjetas"] == 53 and c["porGrilla"] == [11, 42]
    antuco = c["porVolcan"]["Antuco"]
    assert "Sin anomalía" not in antuco and "Sin datos" in antuco, antuco
    assert "sin pasadas hace 6 d" in antuco, antuco
    assert c["abierto34"] is True
    assert c["semaforo"] != "Sistema Operativo", c["semaforo"]
    assert "42" in c["semaforo"], c["semaforo"]   # S212: 42 preliminares con la etapa 1 de los 87
    # Los 11 siguen al día: su tarjeta no cambia.
    assert "Sin anomalía" in c["porVolcan"]["Llaima"], c["porVolcan"]["Llaima"]
