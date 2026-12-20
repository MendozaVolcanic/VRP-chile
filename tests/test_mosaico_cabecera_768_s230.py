# -*- coding: utf-8 -*-
"""S230: la cabecera del mosaico no se corre de lado entre 720 y unos 860 px.

POR QUÉ: los dos selectores de la cabecera (volcanes y orden) miden unos 290 px cada uno y `.nav-links` no se partía en
dos líneas, así que a 768 px la cabecera medía 842 px en un espacio de 753 y el selector del orden quedaba cortado
(medido en el navegador). Bajo 720 px ya había una regla para celular. QUÉ FIJA: `.nav-links` se parte en líneas y
`.header-right` no pasa del ancho de la cabecera.
"""
import re
from pathlib import Path

MOS = (Path(__file__).resolve().parents[1] / "frontend" / "mosaico.html").read_text(encoding="utf-8")


def _regla(selector):
    m = re.search(r"\n" + re.escape(selector) + r"\s*\{([^}]*)\}", MOS)
    assert m, selector
    return m.group(1)


def test_los_enlaces_de_la_cabecera_se_parten_en_lineas():
    assert re.search(r"flex-wrap:\s*wrap", _regla(".nav-links"))


def test_la_parte_derecha_no_pasa_del_ancho():
    r = _regla(".header-right")
    assert re.search(r"max-width:\s*100%", r) and re.search(r"min-width:\s*0", r)
