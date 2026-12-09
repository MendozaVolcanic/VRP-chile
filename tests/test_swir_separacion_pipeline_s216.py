# -*- coding: utf-8 -*-
"""S216 SWIR-1: `pipeline/` no importa el paquete `swir/`.

POR QUÉ. La capa SWIR (Massimetti 2020 y, experimental, Layana 2020) vive aparte del VRP nocturno de producción: si
`pipeline/` llegara a importar `swir`, un cambio en la capa diurna podría mover la detección térmica MODIS/VIIRS que
se publica y vigila, que es justo lo que el diseño (D:/vrp-trabajo/temporales/s216-swir/DISENO.md §0) prohíbe. La
dependencia al revés (que `swir` lea `volcanoes.yaml`) está permitida.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría si alguien importara swir? El control sintético pasa por el mismo
detector cada forma de importarlo (`import swir`, `from swir.x import y`, `import swir.lector_s2 as l`, dentro de una
función, con `importlib.import_module("swir...")`) y exige verlas todas, y que no vea nombres parecidos
(`swirl`, `pipeline.swir_viejo`). (2) ¿Y si no leyera nada? Se exige que recorra más de 20 archivos de `pipeline/`.
"""
import ast
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
_DINAMICO = re.compile(r"""import_module\(\s*['"]swir(\.|['"])""")


def _importa_swir(codigo: str) -> bool:
    for nodo in ast.walk(ast.parse(codigo)):
        if isinstance(nodo, ast.Import):
            if any(a.name == "swir" or a.name.startswith("swir.") for a in nodo.names):
                return True
        elif isinstance(nodo, ast.ImportFrom):
            if nodo.level == 0 and nodo.module and (nodo.module == "swir" or nodo.module.startswith("swir.")):
                return True
    return bool(_DINAMICO.search(codigo))


def test_control_el_detector_ve_cada_forma_de_importar():
    positivos = ["import swir", "from swir.lector_s2 import leer", "import swir.lector_s2 as l",
                 "def f():\n    from swir import escena\n", "import os, swir.volcanes",
                 "import importlib\nm = importlib.import_module('swir.lector_landsat')"]
    negativos = ["import swirl", "from pipeline.swir_viejo import x", "x = 'import swir'", "# import swir",
                 "from .swir import algo"]
    assert all(_importa_swir(c) for c in positivos)
    assert not any(_importa_swir(c) for c in negativos)


def test_pipeline_no_importa_swir():
    archivos = sorted((RAIZ / "pipeline").rglob("*.py"))
    assert len(archivos) > 20, len(archivos)
    culpables = [p.relative_to(RAIZ).as_posix() for p in archivos
                 if _importa_swir(p.read_text(encoding="utf-8", errors="replace"))]
    assert culpables == []
