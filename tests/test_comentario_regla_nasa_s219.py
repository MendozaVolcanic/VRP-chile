"""El comentario del techo de I04 y D38 citan la regla de NASA para I y M tal como está escrita.

POR QUÉ (acta r15, R15FAC-117 y V15-701, aprobada el 2026-12-11): la nota 1 de la Tabla C.1 de la guía VIIRS L1B (Aug
2021, pág. 41) dice que un DN crudo de 4095 o más enciende «Saturation» y se fija en 4095, que se calibra; por eso el L1B
de NASA guarda ~3,43 y no el techo. El comentario de `TECHO_I04_W` y D38 decían que NASA «no aplica esa regla» y que el
techo era «inferencia»: quien lea el código creería que el archivo de NASA está mal, y no lo está. El techo se usa porque
reproduce a MIROVA, no porque NASA lo pida.

Línea base roja (S219): sobre origin/main (v1.243) las dos pruebas fallan; con el cambio, pasan.
"""
from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _bloque_techo():
    s = (RAIZ / "pipeline" / "mirova_v750_codigo.py").read_text(encoding="utf-8")
    fin = s.index("TECHO_I04_W = 4.65933")
    return s[s.rindex("BIT_SATURACION_VIIRS = 0b100", 0, fin):fin]


def _d38():
    s = (RAIZ / "docs" / "MIROVA_DIVERGENCES.md").read_text(encoding="utf-8")
    i = s.index("## D38")
    j = s.find("\n## ", i + 5)
    return s[i:] if j < 0 else s[i:j]


def test_el_comentario_del_techo_cita_la_nota_1_y_no_dice_que_nasa_no_aplica_la_regla():
    b = _bloque_techo()
    assert "nota 1 de la Tabla C.1" in b and "el DN se fija en 4095" in b
    assert "midió que el L1B de NASA (NPP_PR02 v3.0.0) no aplica esa regla" not in b
    assert "la misma cifra cuantizada" not in b


def test_d38_cita_la_nota_1_y_conserva_el_texto_viejo_marcado():
    d = _d38()
    assert "nota\n1 de la Tabla C.1" in d or "nota 1 de la Tabla C.1" in d
    # el texto viejo sólo queda dentro de la marca A113 «antes decía»
    viejo = "Para I04 el techo es inferencia"
    assert d.count(viejo) == 1 and "antes decía «" + viejo in d


def test_los_documentos_f28_marcan_que_el_clamp_al_reported_range_no_es_de_i_y_m():
    for f in ("F28_SATURATION_INVESTIGATION.md", "F28_HYPOTHESIS_LOG.md"):
        d = (RAIZ / "docs" / f).read_text(encoding="utf-8")
        assert "S219 (2026-12-11, acta r15, R15FAC-117 y V15-701; marca A113)" in d, f
