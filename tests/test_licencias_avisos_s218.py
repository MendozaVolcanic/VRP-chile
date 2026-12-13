"""Avisos legales que el repositorio está obligado a conservar (seguimiento H11 del verificador de #1276, S218).

POR QUÉ: #1276 puso el código bajo AGPL-3.0-or-later y los datos propios bajo CC BY 4.0, y agregó los avisos que las
fuentes de terceros exigen: la atribución de Esri en cada mapa con World_Imagery, la frase de Copernicus y el crédito
del USGS en la capa SWIR, y el aviso MIT del código de MIROVA (Diego Coppola, OSF zm62w) que la MIT pide incluir en
toda copia. El verificador de #1276 mostró que 4 de 6 mutaciones que borraban un aviso pasaban en verde: una regresión
que borre un aviso legal no la veía el CI. Estas pruebas la ven.

Línea base roja (S218): cada prueba se corrió contra una copia del repositorio con el aviso borrado o cambiado y falló
por aserción (ver la mutación en el docstring de cada una).
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# sha256 del texto oficial de la AGPL v3 (https://www.gnu.org/licenses/agpl-3.0.txt), comprobado por el verificador
# de #1276 contra gnu.org el 2026-12-10.
SHA256_LICENSE_AGPL3 = "0d96a4ff68ad6d4b6f1f30f713b18d5184912ba8dd389f86aa7710db079abcb0"

ATRIBUCION_ESRI = (
    'Powered by <a href="https://www.esri.com" target="_blank" rel="noopener">Esri</a> | '
    "Sources: Esri, Vantor, Earthstar Geographics, and the GIS User Community"
)

# Texto de LICENSE.txt del código de MIROVA en OSF (https://doi.org/10.17605/OSF.IO/ZM62W), copiado del archivo que
# bajó el verificador de #1276 (D:\vrp-trabajo\temporales\s217\verif_1276\web\osf_license.txt).
MIT_MIROVA = """MIT License

Copyright (c) 2026 Diego Coppola

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""


def _normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()


def _leer(ruta: str) -> str:
    return (RAIZ / ruta).read_text(encoding="utf-8")


def test_license_es_el_texto_oficial_de_la_agpl3():
    """Mutación: cambiar una letra de LICENSE. El hash ya no calza."""
    assert hashlib.sha256((RAIZ / "LICENSE").read_bytes()).hexdigest() == SHA256_LICENSE_AGPL3


def test_cada_mapa_esri_lleva_su_atribucion():
    """Mutación: borrar la atribución de un mapa de index.html, o agregar una capa World_Imagery sin atribución.

    La regla de Esri es una atribución por mapa que muestra la capa: se cuenta que haya tantas atribuciones completas
    como capas World_Imagery en cada página.
    """
    paginas = sorted(p for p in (RAIZ / "frontend").rglob("*.html") if "World_Imagery" in p.read_text(encoding="utf-8"))
    assert paginas, "ninguna página usa World_Imagery: la prueba no estaría midiendo nada"
    for p in paginas:
        t = p.read_text(encoding="utf-8")
        capas = len(re.findall(r"World_Imagery", t))
        atribuciones = t.count(ATRIBUCION_ESRI)
        assert atribuciones == capas, f"{p.relative_to(RAIZ)}: {capas} capas World_Imagery y {atribuciones} atribuciones"


def test_capa_swir_cita_copernicus_y_usgs():
    """Mutación: borrar la frase de Copernicus o el crédito del USGS de swir.html."""
    s = _leer("frontend/swir.html")
    # S219: el año va en <span id="anio-copernicus"> para que swir.js lo tome de las escenas MSI.
    assert re.search(r'Contains modified Copernicus Sentinel data (<span id="anio-copernicus">)?\d{4}', s), \
        "falta la frase de Copernicus"
    assert "cortesía del U.S. Geological Survey" in s or "courtesy of the U.S. Geological Survey" in s.lower()


def test_notice_conserva_el_aviso_mit_de_mirova():
    """Mutación: borrar una línea del aviso MIT en NOTICE."""
    assert _normalizar(MIT_MIROVA) in _normalizar(_leer("NOTICE"))


def test_el_port_de_mirova_conserva_su_copyright():
    """Mutación: borrar la línea de copyright de pipeline/mirova_v750_codigo.py."""
    assert "Copyright (c) 2026 Diego Coppola" in _leer("pipeline/mirova_v750_codigo.py")


def test_vegetacion_del_laboratorio_cita_worldcover():
    """S221 (verificador de #1323): los polígonos de bosque derivan de ESA WorldCover (CC BY 4.0): la página que los
    dibuja y NOTICE citan el conjunto, la licencia y que el dato está modificado."""
    pagina = _leer("frontend/experimental/sectores.html")
    for texto in ("ESA WorldCover", "10.5281/zenodo.7254221", "CC BY 4.0", "modificada"):
        assert texto in pagina, texto
    notice = _leer("NOTICE")
    for texto in ("ESA WorldCover", "10.5281/zenodo.7254221", "creativecommons.org/licenses/by/4.0"):
        assert texto in notice, texto
