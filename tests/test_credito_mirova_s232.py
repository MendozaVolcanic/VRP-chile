"""Cada vista del tablero acredita a MIROVA arriba, con el mismo bloque, y no se presenta como su clon."""
import re

import pytest

from scripts.credito_mirova import RAIZ, VISTAS, VOLCANES, bloque


@pytest.mark.parametrize("vista", VISTAS)
def test_la_vista_lleva_el_credito_bajo_el_encabezado(vista):
    html = (RAIZ / f"{vista}.html").read_text(encoding="utf-8")
    assert html.count(bloque()) == 1 and "</header>" + bloque() in html
    assert "clon MIROVA ·" not in html and "Réplica independiente de MIROVA" not in html


def test_los_enlaces_usan_los_mismos_numeros_que_la_ficha_del_volcan():
    t = (RAIZ / "index.html").read_text(encoding="utf-8")
    ids = re.search(r"const MIROVA_VOLCANO_ID = \{(.*?)\};", t, re.S).group(1)
    assert sorted(int(n) for n in re.findall(r": (\d{6})", ids)) == sorted(n for _, n in VOLCANES)
