"""Crédito a MIROVA bajo el encabezado de cada vista del tablero.

POR QUÉ. El método es de MIROVA (Coppola et al., Universidad de Turín) y eso tiene que verse sin bajar al pie ni abrir
«Acerca de». El bloque es HTML fijo, para que se vea aunque falle un script, y es el mismo en todas las vistas: este
archivo es la única fuente. Va en la misma línea que </header> para no correr los números de línea citados en docs/.

Uso: python scripts/credito_mirova.py            (reescribe las vistas)
Prueba: tests/test_credito_mirova_s232.py        (cada vista lleva exactamente este bloque)
"""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "frontend"
VISTAS = ("index", "mosaico", "diario", "comparacion", "archivo", "swir", "metodo")
# Números GVP, los mismos de MIROVA_VOLCANO_ID en frontend/index.html.
VOLCANES = (("Isluga", 355030), ("Láscar", 355100), ("Lastarria", 355120), ("Tupungatito", 357010),
            ("Planchón-Peteroa", 357040), ("Nevados de Chillán", 357070), ("Copahue", 357090), ("Llaima", 357110),
            ("Villarrica", 357120), ("Puyehue-Cordón Caulle", 357150), ("Chaitén", 358041))
INI, FIN = "<!-- credito-mirova -->", "<!-- /credito-mirova -->"
_A = 'target="_blank" rel="noopener" style="color:#4fc3f7;"'


def bloque() -> str:
    enlaces = " · ".join(f'<a href="https://www.mirovaweb.it/NRT/volcanoDetails_MIR.php?volcano_id={n}" {_A}>{v}</a>'
                         for v, n in VOLCANES)
    return (f'{INI}<div class="credito-mirova" style="padding:6px 20px;border-bottom:1px solid #1a3a5c;background:#0a1320;'
            'color:#b8c7d6;font-size:0.82rem;line-height:1.5;">Basado en el método '
            f'<a href="https://www.mirovaweb.it/" {_A}>MIROVA</a> (Coppola et al.), Universidad de Turín. '
            'Este tablero no es de MIROVA ni está afiliado a ella. <details style="display:inline-block;">'
            '<summary style="cursor:pointer;">Ver estos volcanes en MIROVA</summary>'
            f'{enlaces}</details></div>{FIN}')


def poner(html: str) -> str:
    html = re.sub(re.escape(INI) + ".*?" + re.escape(FIN), "", html, flags=re.S)
    if html.count("\n</header>") != 1:
        raise ValueError("se esperaba un solo </header> a principio de línea")
    return html.replace("\n</header>", "\n</header>" + bloque(), 1)


def main() -> None:
    for v in VISTAS:
        p = RAIZ / f"{v}.html"
        crudo = p.read_bytes().decode("utf-8")
        p.write_bytes(poner(crudo).encode("utf-8"))


if __name__ == "__main__":
    main()
