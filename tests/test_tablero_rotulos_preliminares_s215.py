# -*- coding: utf-8 -*-
"""S215 (auditoría S213, A-305 y F-810): el tablero no dice «los 34» cuando los preliminares son otros; la cifra sale
del conteo real.

POR QUÉ. Con la etapa 1 de los 87 (#1195, S212) los volcanes preliminares pasaron de 32 a 42, pero dos rótulos
quedaron con la cifra escrita a mano: la nota bajo «Ordenar volcanes» («los otros 34, una vez al día»), justo encima
del bloque plegable que ya decía «Otros 42 volcanes», y el texto de ayuda de cada preliminar («la sombra de los 34»).
Un operador que lee 34 y cuenta 42 tarjetas no sabe cuál creer. La regla A113 pide propagar la rebaja a todo el texto;
para que la próxima etapa no repita el problema, la cifra ya no se escribe a mano: sale de VOLCANOES (el filtro del
tablero: `esPreliminar`). Los nombres internos (`data/sombra_34`, `historia_34`, `grid34`, `solo34`) son claves y no
cambian. Sólo presentación: ningún record, valor ni detección cambia.

QUÉ FIJA.
- Ningún texto visible de frontend/*.html ni frontend/*.js dice «los 34», «los 32», «34 volcanes» ni parecidos
  (comentarios y nombres de código no cuentan: tests/_texto_visible_frontend.py).
- En index.html la cifra de preliminares va en `<span class="n-preliminares">`, que `pintarConteoPreliminares` llena con
  la cuenta de VOLCANOES al iniciar; el número escrito dentro (el que se ve si el JS no corre) es el de hoy.
- `N_PRELIMINARES` (node, con el VOLCANOES real de index.html) coincide con volcanoes.yaml: activos sin MIROVA.
- TXT_PRELIMINAR lleva esa misma cifra.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría si la cifra estuviera mal? Sí: sobre origin/main (c27e6bb94) la
primera prueba encontró las dos frases con 34; y una cifra fija en N_PRELIMINARES o en un span choca con la cuenta de
volcanoes.yaml. (2) ¿Y si la extracción muriera? `_fuente` lanza si no encuentra la función, node falla con mensaje,
y se exige que la cuenta sea positiva y que el extractor vea la frase «Ordenar volcanes».
"""
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"
INDEX = FRONT / "index.html"
SRC = INDEX.read_text(encoding="utf-8")
_spec = importlib.util.spec_from_file_location("_texto_visible_frontend", RAIZ / "tests" / "_texto_visible_frontend.py")
tvf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tvf)

# «los 34», «los otros 32», «de los 34», «34 volcanes», «32 preliminares»: una cifra fija de la sombra en el texto.
CIFRA_FIJA = re.compile(r"\b(los|otros|de)\s+(otros\s+)?(32|34)\b|\b(32|34)\s+(volcanes|preliminares)\b", re.I)
SPAN = re.compile(r'<span class="n-preliminares">(\d+)</span>')


def _fuente(src, nombre):
    """Texto completo de `function nombre(...) {...}` (misma de test_tablero_preliminares_s191.py)."""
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


def _linea(prefijo):
    lineas = [l for l in SRC.split("\n") if l.lstrip().startswith(prefijo)]
    assert len(lineas) == 1, (prefijo, len(lineas))
    return lineas[0]


def _node(tmp_path, cuerpo):
    """Corre en node el VOLCANOES real de index.html, esPreliminar, N_PRELIMINARES, TXT_PRELIMINAR y el pintor."""
    vsrc = (FRONT / "volcanes.js").read_text(encoding="utf-8")   # S221: la lista se movió de index.html
    ini = vsrc.index("const VOLCANOES_ALL = [")
    fin = vsrc.index("\n];", ini) + 3
    lv = [l for l in vsrc.split("\n") if l.startswith("const VOLCANOES = VOLCANOES_ALL")]
    assert len(lv) == 1
    partes = [vsrc[ini:fin], lv[0], _fuente(SRC, "esPreliminar"),
              re.search(r"const N_PRELIMINARES = [^;]*;", SRC).group(0), SRC[SRC.index("const TXT_PRELIMINAR"):SRC.index(";", SRC.index("const TXT_PRELIMINAR")) + 1],
              _fuente(SRC, "pintarConteoPreliminares"), cuerpo]
    f = tmp_path / "t.js"
    f.write_text("\n".join(partes), encoding="utf-8")
    r = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _preliminares_yaml():
    """Activos sin MIROVA en volcanoes.yaml: lo que el tablero debería contar como preliminares."""
    vs = yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]
    return sum(1 for v in vs if v.get("active", True) is not False and not v.get("mirova_monitored", False))


def test_ningun_rotulo_visible_con_cifra_fija_de_la_sombra():
    malos = []
    for f in sorted(list(FRONT.glob("*.html")) + list(FRONT.glob("*.js"))):
        for ln, t, tipo in tvf.textos(f):
            for m in CIFRA_FIJA.finditer(t):
                malos.append(f"{f.name}:{ln} [{tipo}] ...{t[max(0, m.start() - 60):m.end() + 40].strip()}...")
    assert not malos, "rótulos visibles con la cifra vieja de la sombra:\n" + "\n".join(malos)


@pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")
def test_la_cifra_sale_del_conteo_real_y_cuadra_con_volcanoes_yaml(tmp_path):
    cuerpo = ("const spans = [{textContent: '0'}, {textContent: '0'}];\n"
              "const raiz = {querySelectorAll: s => s === '.n-preliminares' ? spans : []};\n"
              "pintarConteoPreliminares(raiz, N_PRELIMINARES);\n"
              "console.log(JSON.stringify({n: N_PRELIMINARES, cuenta: VOLCANOES.filter(esPreliminar).length, "
              "txt: TXT_PRELIMINAR, spans: spans.map(s => s.textContent)}));")
    o = _node(tmp_path, cuerpo)
    assert o["n"] > 0 and o["n"] == o["cuenta"], o
    assert o["n"] == _preliminares_yaml(), (o["n"], _preliminares_yaml())
    assert o["spans"] == [str(o["n"])] * 2, o
    assert re.search(r"\b" + str(o["n"]) + r"\b", o["txt"]), o["txt"]


def test_la_nota_de_orden_y_el_modal_usan_el_span_y_su_respaldo_es_el_de_hoy():
    n = _preliminares_yaml()
    nota = re.search(r'<span class="orden-nota">(.*?)</span></div>', SRC)
    assert nota, "no encontré la nota bajo «Ordenar volcanes»"
    assert SPAN.search(nota.group(1)), "la nota bajo «Ordenar volcanes» no lleva la cifra en .n-preliminares"
    respaldos = SPAN.findall(SRC)
    assert len(respaldos) >= 3, respaldos            # nota de orden, «Qué no ve» y «Acerca de»
    assert all(int(x) == n for x in respaldos), (respaldos, n)
    # y la página los pinta al iniciar
    ini = SRC[SRC.index("async function iniciarTablero() {"):][:400]
    assert "pintarConteoPreliminares(document, N_PRELIMINARES)" in ini, ini


def test_control_el_patron_ve_las_frases_viejas_y_no_las_claves():
    for frase in ("los otros 34, una vez al día", "la sombra de los 34 con la misma vía", "los 32 preliminares",
                  "34 volcanes"):
        assert CIFRA_FIJA.search(frase), frase
    for clave in ("data/sombra_34/", "historia_34", "grilla-34", "solo34", "Otros 42 volcanes", "los 11 con MIROVA"):
        assert not CIFRA_FIJA.search(clave), clave
    assert any("Ordenar volcanes" in t for _, t, _ in tvf.textos(INDEX))
