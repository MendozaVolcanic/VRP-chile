"""Guarda de la bibliografía de la capa SWIR (S216, pedido de Nicolás del 2026-12-09).

POR QUÉ. La capa SWIR tiene dos pisos con autoridades distintas: el piso A replica a MIROVA y su única autoridad es
Massimetti et al. 2020 (paper MIROVA core, docs/MISSION.md); el piso B es experimental y sigue a Layana et al. 2020
(VOLCANOMS), que no es del grupo MIROVA (A9). Si la ficha bibliográfica versionada pierde un DOI, mezcla las
autoridades o deja de decir dónde están los PDF, quien lea el código de `swir/` no puede comprobar de dónde sale cada
umbral. Los PDF no van a git (`documentacion/` está en .gitignore porque el repo es público y algunos tienen licencia
que no permite redistribuir): esta prueba también lo vigila.
"""
from pathlib import Path
import re

RAIZ = Path(__file__).resolve().parents[1]
DOC = RAIZ / "docs" / "SWIR_BIBLIOGRAFIA.md"

DOIS = {
    "10.3390/rs12050820": "Massimetti",
    "10.3390/rs12101589": "Layana",
    "10.3389/feart.2021.722056": "Aguilera",
    "10.3390/rs11232876": "Marchese",
    "10.1016/j.jvolgeores.2023.107840": "Ai",
}


def _texto():
    assert DOC.exists(), f"falta {DOC}"
    return DOC.read_text(encoding="utf-8")


def _seccion(texto, autor):
    """Texto de la sección `### <autor> ...` hasta la siguiente `### `."""
    m = re.search(rf"^### {autor}\b.*?(?=^### |\Z)", texto, flags=re.M | re.S)
    assert m, f"no hay sección '### {autor}' en {DOC.name}"
    return m.group(0)


def test_cada_referencia_con_su_doi_en_su_propia_seccion():
    texto = _texto()
    for doi, autor in DOIS.items():
        assert doi in _seccion(texto, autor), f"el DOI {doi} no está en la sección de {autor}"


def test_autoridades_de_cada_piso_no_se_mezclan():
    # La autoridad se declara en el título de cada sección; el cuerpo puede nombrar el otro piso (p. ej. «sobre los
    # mismos píxeles del piso A») sin que eso lo convierta en autoridad.
    texto = _texto()
    titulo = lambda autor: _seccion(texto, autor).splitlines()[0]
    assert re.search(r"\bpiso A\b", titulo("Massimetti")) and re.search(r"\bMIROVA core\b", titulo("Massimetti"))
    assert re.search(r"\bpiso B\b", titulo("Layana")) and "No es MIROVA" in _seccion(texto, "Layana")
    autoridades_a = [l for l in texto.splitlines() if l.startswith("### ") and re.search(r"\bpiso A\b", l)]
    assert len(autoridades_a) == 1 and "Massimetti" in autoridades_a[0], autoridades_a
    for autor in ("Marchese", "Aguilera", "Ai"):
        assert not re.search(r"\bpiso [AB]\b", titulo(autor)), f"{autor} no es autoridad de ningún piso"


def test_ecuaciones_del_piso_a_con_pagina_del_pdf():
    a = _seccion(_texto(), "Massimetti")
    for ec in ("Ec. 1 a 4", "Ec. 5", "Ec. 6 y 7"):
        assert ec in a, f"falta la cita '{ec}' en la sección de Massimetti"
    assert re.search(r"\bp\. \d+", a), "la sección de Massimetti no cita páginas del PDF"


def test_dice_donde_estan_los_pdf_y_que_no_se_versionan():
    texto = _texto()
    assert "documentacion/remotesensing-12-00820-v4.pdf" in texto
    assert "documentacion/feart-09-722056.pdf" in texto
    assert re.search(r"no se versiona", texto)
    lineas = [l.strip() for l in (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()]
    assert "documentacion/" in lineas, ".gitignore dejó de ignorar documentacion/: los PDF no van a un repo público"


def test_sin_guiones_largos_ni_medios():
    texto = _texto()
    assert "\u2014" not in texto and "\u2013" not in texto
