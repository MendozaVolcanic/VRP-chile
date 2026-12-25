# -*- coding: utf-8 -*-
"""S228 (aprobado por Nicolás el 2026-12-15): el mosaico ofrece los criterios de orden de index.html.

QUÉ FIJA: (1) ordenarVolcanes es la misma función en las dos páginas y la preferencia guardada es la misma clave; (2) entre
el selector de orden y el de volcanes están los seis criterios de index; (3) ?volcanes=preliminares deja sólo los que no
tienen MIROVA; (4) la cabecera dice el orden elegido. Sólo display.
"""
import importlib.util
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("mosaico_s221", RAIZ / "tests" / "test_mosaico_53_s221.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)
pytestmark = M.pytestmark


def _opciones(src, ident):
    sel = re.search(r'<select id="' + ident + r'".*?</select>', src, re.S).group(0)
    return re.findall(r'<option value="([^"]+)">([^<]+)<', sel)


def test_misma_funcion_y_misma_preferencia():
    assert M._fuente(M.MOS, "ordenarVolcanes") == M._fuente(M.IDX, "ordenarVolcanes")
    for s in (M.MOS, M.IDX):
        assert 'localStorage.getItem("vrp_orden_tarjetas")' in s and 'localStorage.setItem("vrp_orden_tarjetas"' in s


def test_los_seis_criterios():
    idx = _opciones(M.IDX, "orden-tarjetas")
    assert _opciones(M.MOS, "orden-sel") == [o for o in idx if o[0] not in ("solo11", "solo34")]
    assert [v for v, _ in _opciones(M.MOS, "volcanes-sel")] == ["todos", "11", "preliminares"]
    assert "ordenarVolcanes(volcanesVisibles(), ordenTarjetas, vrpAhora)" in M._fuente(M.MOS, "renderMosaico")


def test_solo_preliminares_y_cabecera():
    o = M._node(M._previo_mosaico("?volcanes=preliminares") + M._fuente(M.MOS, "ordenarVolcanes") + M._fuente(M.MOS, "textoCabeceraMosaico") + """
const vis = volcanesVisibles(), vrp = { Osorno: 3, Hudson: 9 };
process.stdout.write(JSON.stringify({ n: vis.length, mirova: vis.filter(v => v.hasMirova).length,
  vrp: ordenarVolcanes(vis, "vrp", v => vrp[v.name] || 0).slice(0, 2).map(v => v.name), sn: ordenarVolcanes(vis, "sn")[0].name,
  t: textoCabeceraMosaico(false, "vrp", vis.length) }));""")
    assert o == {"n": 42, "mirova": 0, "vrp": ["Hudson", "Osorno"], "sn": "MonteBurney",
                 "t": "Mosaico"}   # S239: la cuenta y el orden los dicen los selectores
