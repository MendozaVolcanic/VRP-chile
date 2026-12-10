"""La capa SWIR está declarada en la ficha de transparencia (CPLT 372) desde el PR que la hace publicar (S216).

POR QUÉ. La capa detecta y publica (piso A) y mide algo experimental (piso B): según la guía de transparencia del
proyecto, un sistema desplegado y público entra en la ficha. La ficha general la resume y `docs/SWIR_FICHA.md` trae el
detalle; si alguno pierde la distinción entre réplica de MIROVA y experimental, quien lea la ficha puede tomar el piso
B como MIROVA.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def test_ficha_general_resume_la_capa_en_el_subitem_3():
    ficha = (ROOT / "docs" / "FICHA_SDA_VRP_CHILE.md").read_text(encoding="utf-8")
    sub3 = re.search(r"^## Subítem 3.*?(?=^---)", ficha, flags=re.M | re.S).group(0)
    m = re.search(r"^- \*\*Capa SWIR diurna.*$", sub3, flags=re.M)
    assert m, "falta la entrada de la capa SWIR en el Subítem 3"
    linea = m.group(0)
    for ancla in ("10.3390/rs12050820", "10.3390/rs12101589", "no es MIROVA", "docs/SWIR_FICHA.md",
                  "no lee `data/swir/`", "piso A", "piso B"):
        assert ancla in linea, ancla


def test_detalle_de_los_dos_pisos():
    t = (ROOT / "docs" / "SWIR_FICHA.md").read_text(encoding="utf-8")
    a = t[t.index("## Piso A"):t.index("## Piso B")]
    b = t[t.index("## Piso B"):]
    assert "Massimetti" in a and "Ec. 1" in a and "D-A1" in a
    assert "Layana" in b and "Ec. 10" in b and "no es mirova" in b.lower() and "Planck" in b
    assert "\u2014" not in t and "\u2013" not in t
    assert not re.search(r"[A-Z]:[\\/]", t), "rutas locales en un documento publicado"
