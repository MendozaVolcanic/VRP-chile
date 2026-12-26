# -*- coding: utf-8 -*-
"""S241 (aprobado por Nicolás el 2026-12-26): el índice de documentos tiene pocos canónicos y CLAUDE.md lleva al último traspaso.

POR QUÉ. docs/INDEX.md llamaba «fuente de verdad» a más de cien documentos, muchos ya superados: quien llega no sabe cuál
rige. Y el comando de CLAUDE.md buscaba el traspaso en tasks/ de main, donde el último es el S165; desde S151 los bloques
viven en la rama loop/activo. Se corre el comando tal como está escrito, no una copia."""
import re
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CANONICOS = ["../README.es.md", "GUIA_CARPETAS.md", "MISSION.md", "MIROVA_DIVERGENCES.md", "SINTOMAS.md",
             "FICHA_SDA_VRP_CHILE.md", "../CLAUDE.md"]


def _indice():
    return (RAIZ / "docs/INDEX.md").read_text(encoding="utf-8")


def test_los_canonicos_son_siete_y_existen():
    t = _indice()
    tabla = t[t.index("## Canónicos"):t.index("## Evidencia")]
    enlaces = re.findall(r"^\| \[`[^`]+`\]\(([^)]+)\)", tabla, re.M)
    assert enlaces == CANONICOS
    assert all((RAIZ / "docs" / e).is_file() for e in enlaces)
    assert len(re.findall(r"^\| ", tabla, re.M)) == len(CANONICOS) + 1, "fila sin enlace en la tabla de canónicos"


def test_ninguna_auditoria_queda_como_canonica():
    t = _indice()
    assert "AUDIT_S" not in t[:t.index("## Evidencia")] and "AUDIT_S218" in t[t.index("## Evidencia"):]


def _comando_traspaso():
    lineas = [ln for ln in (RAIZ / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
              if "BLOQUE_ARRANQUE" in ln and ln.rstrip().split("#")[0].rstrip().endswith("tail -1")]
    assert len(lineas) == 1, lineas
    return lineas[0]


def test_el_comando_de_claude_md_entrega_el_ultimo_traspaso_de_la_rama(tmp_path):
    def git(*a):
        return subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", *a], cwd=tmp_path, check=True,
                              capture_output=True, text=True, encoding="utf-8").stdout.strip()

    def commit(*nombres):
        (tmp_path / "tasks").mkdir(exist_ok=True)
        for n in nombres:
            (tmp_path / "tasks" / n).write_text("x", encoding="utf-8")
        git("add", "tasks")
        git("commit", "-qm", "x")

    git("init", "-q")
    commit("BLOQUE_ARRANQUE_S165.md")
    main = git("rev-parse", "HEAD")
    commit("BLOQUE_ARRANQUE_S99.md", "BLOQUE_ARRANQUE_S240.md", "BLOQUE_ARRANQUE_S1000.md", "BLOQUE_ARRANQUE_S1001_borrador.md")
    git("update-ref", "refs/remotes/origin/loop/activo", "HEAD")
    git("reset", "-q", "--hard", main)
    assert not (tmp_path / "tasks/BLOQUE_ARRANQUE_S240.md").exists(), "control: la carpeta de trabajo es la de main"
    # El alias de git corre el comando en el sh de git, igual en Windows y en Linux.
    assert git("-c", "alias.correr=!" + _comando_traspaso().split("   #")[0], "correr") == "tasks/BLOQUE_ARRANQUE_S1000.md"
