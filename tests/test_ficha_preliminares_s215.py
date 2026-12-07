"""F-810 (auditoría S213), parte de la ficha: el cuerpo de la ficha SDA cuenta los preliminares como el NRT los corre.

POR QUÉ. La ficha es un documento público (Resolución CPLT N°372). Desde la etapa 1 de los 87 (#1195, ficha v1.159)
la sombra diaria corre 42 volcanes preliminares, pero el cuerpo de la ficha seguía diciendo «los 32 volcanes
preliminares» y «los 34 volcanes sin MIROVA» en frases que describen el sistema de hoy. El tablero ya cuenta la cifra
de su lista (#1227); aquí la fuente de verdad es la matriz de `.github/workflows/sombra-34.yml`.

Sólo se mira el cuerpo (desde el Subítem 1 hasta «## Historial de versiones»): la cabecera de versión y las filas del
historial describen el estado de su fecha y no se reescriben. Las frases que hablan de un momento pasado quedan en
EXCEPCIONES, con su razón.
"""
import re
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
FICHA = RAIZ / "docs" / "FICHA_SDA_VRP_CHILE.md"
SOMBRA = RAIZ / ".github" / "workflows" / "sombra-34.yml"

PATRON = re.compile(r"\blos (\d+) volcanes (preliminares|sin MIROVA|de la vista preliminar)\b", re.IGNORECASE)

# Frases con número verdadero en su contexto (no describen el presente).
EXCEPCIONES = {
    # Nota S191 sobre la copia auditada de entonces, antes de la etapa 1 de los 87: eran 34.
    "En los 34 volcanes sin MIROVA, en la copia auditada",
}


def _n_sombra():
    wf = yaml.safe_load(SOMBRA.read_text(encoding="utf-8"))
    for job in wf["jobs"].values():
        vol = job.get("strategy", {}).get("matrix", {}).get("volcano")
        if vol:
            return len(vol)
    raise AssertionError("sombra-34.yml sin matriz de volcanes")


def _cuerpo():
    lineas = FICHA.read_text(encoding="utf-8").split("\n")
    ini = next(i for i, l in enumerate(lineas) if l.startswith("## Subítem 1"))
    fin = next(i for i, l in enumerate(lineas) if l.startswith("## Historial de versiones"))
    return "\n".join(lineas[ini:fin])


def _menciones(texto):
    out = []
    for m in PATRON.finditer(texto):
        frase = texto[max(0, m.start() - 3):m.end() + 30]
        if any(e in texto[max(0, m.start() - 40):m.end() + 60] for e in EXCEPCIONES):
            continue
        out.append((int(m.group(1)), frase))
    return out


def test_cuerpo_de_la_ficha_cuenta_los_preliminares_de_la_sombra():
    n = _n_sombra()
    assert n == 42, f"la matriz de la sombra tiene {n}; revisa también el texto de la ficha"
    malas = [(k, f) for k, f in _menciones(_cuerpo()) if k != n]
    assert not malas, f"frases del cuerpo con un número distinto de los {n} preliminares: {malas}"


def test_el_patron_detecta_un_numero_viejo():
    # Control: el instrumento debe poder dar rojo.
    assert [k for k, _ in _menciones("VIIRS y los 32 volcanes preliminares siguen sólo de noche")] == [32]
    assert _menciones("En los 34 volcanes sin MIROVA, en la copia auditada, 10 registros") == []
    assert _menciones("en los 34 volcanes sin MIROVA no hay cráter")[0][0] == 34


def test_hay_menciones_en_el_cuerpo():
    # Si alguien reescribe las frases, la prueba no debe quedar verde por no encontrar nada.
    assert len(_menciones(_cuerpo())) >= 5
