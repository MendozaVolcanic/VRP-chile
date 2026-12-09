# -*- coding: utf-8 -*-
"""S216 (verificador de #1244): CLAUDE.md tiene que describir el camino sin cúmulo de mirovaEqVrp como es.

POR QUÉ: CLAUDE.md (Constraints técnicos) decía que el gráfico del tablero usa `r.vrp_mw` sólo sin `primary_cluster`
y «nunca `vrp_mir_mw`». Las tres copias de `mirovaEqVrp` (frontend/index.html, diario.html, mosaico.html) hacen, sin
cúmulo, `r.vrp_mw ?? r.vrp_mir_mw ?? 0`: si falta `vrp_mw`, el gráfico sí lee `vrp_mir_mw`. CLAUDE.md se carga en cada
turno y es lo primero que se le cree; el verificador de #1244 tuvo que leer el código para refutarlo. Con los datos de
hoy el respaldo no se usa (0 de 304.828 records sin cúmulo tienen `vrp_mw` nulo o ausente), pero la regla escrita
tiene que decir lo que hace el código, no lo que hacen los datos.

La prueba fija las dos caras: el código de las tres copias tiene el respaldo, y CLAUDE.md lo dice y no lo niega. Si
alguien quita el respaldo del frontend, esta prueba falla y obliga a corregir CLAUDE.md en el mismo PR (A113).
"""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CLAUDE = RAIZ / "CLAUDE.md"
HISTORIA = RAIZ / "docs" / "CLAUDE_HISTORIA.md"
COPIAS = ["frontend/index.html", "frontend/diario.html", "frontend/mosaico.html"]
RESPALDO = "r.vrp_mw ?? r.vrp_mir_mw ?? 0"


def _rama_sin_cumulo(html):
    """Cuerpo del `if (!r.primary_cluster) { ... }` dentro de `function mirovaEqVrp(`."""
    i = html.index("function mirovaEqVrp(")
    j = html.index("if (!r.primary_cluster) {", i)
    return html[j:html.index("}", j)]


def _vineta_frontend(texto):
    """La viñeta «- Frontend: ...» de la sección Constraints técnicos de CLAUDE.md, con sus líneas de continuación."""
    sec = texto[texto.index("## Constraints técnicos"):]
    sec = sec[:sec.index("\n## ", 1)]
    m = re.search(r"^- Frontend:.*?(?=^- |\Z)", sec, flags=re.M | re.S)
    assert m, "no se encontró la viñeta «- Frontend:» en Constraints técnicos"
    return " ".join(l.strip() for l in m.group(0).splitlines())


def test_las_tres_copias_tienen_el_respaldo_a_vrp_mir_mw():
    for rel in COPIAS:
        rama = _rama_sin_cumulo((RAIZ / rel).read_text(encoding="utf-8"))
        assert RESPALDO in rama, f"{rel}: la rama sin cúmulo de mirovaEqVrp ya no hace `{RESPALDO}`"


def test_claudemd_dice_el_respaldo_y_no_lo_niega():
    v = _vineta_frontend(CLAUDE.read_text(encoding="utf-8"))
    assert f"`{RESPALDO}`" in v, f"CLAUDE.md no dice que sin cúmulo el gráfico hace `{RESPALDO}`: {v}"
    assert not re.search(r"nunca\s+`?vrp_mir_mw", v), f"CLAUDE.md vuelve a negar el respaldo: {v}"


def test_el_texto_viejo_queda_en_la_historia_con_su_marca():
    """A113: la rebaja conserva el texto anterior en docs/CLAUDE_HISTORIA.md, y la entrada S190 que decía «sigue
    cierto» lleva la marca al inicio."""
    h = HISTORIA.read_text(encoding="utf-8")
    assert "## S216, 2026-12-09:" in h
    s216 = h[h.index("## S216, 2026-12-09:"):]
    assert "`r.vrp_mw` sólo sin `primary_cluster`; nunca `vrp_mir_mw`." in s216, "falta el texto anterior de CLAUDE.md"
    s190 = [l for l in h.splitlines() if "Lo de «no `vrp_mir_mw`» sigue cierto" in l]
    assert len(s190) == 1 and s190[0].startswith("- Frontend: ⚠️ S216"), "la entrada S190 no lleva la marca S216"
