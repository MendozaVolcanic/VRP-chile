# -*- coding: utf-8 -*-
"""S216 (R12FZ-V201, decisión 2 del acta de la ronda 12 de Codex): reproc-chunked.yml rehúsa toda carpeta publicada.

POR QUÉ: el job `merge` de reproc-chunked.yml une con `--overwrite` y empuja a `main` sin pasar por el inventario de
alertas perdidas (scripts/inventario_alertas_reemplazo.py). Si la guarda del plan deja pasar un perfil que escribe en
una carpeta que lee el tablero (data/sombra_34, los 42 preliminares; data/historia_34; data/mirova_equivalent), un
despacho manual puede reemplazar records publicados y borrar alertas que el operador ya vio sin que nadie lo note.
Antes sólo se rehusaba `mirova_equivalent`. Los reemplazos de esas carpetas van por aplicar-reemplazo.yml, que corre
el inventario antes del push.

La lista de carpetas no se copia acá: es `CARPETAS_DEFECTO` del inventario, la misma que vigila el candado. Se corre
el script REAL de la guarda (extraído del yml, sin copiarlo) en un árbol temporal con un perfil de prueba.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
WF = RAIZ / ".github" / "workflows" / "reproc-chunked.yml"
PASO = "Guardas + producto cruzado volcan x trozo"

sys.path.insert(0, str(RAIZ / "scripts"))
from inventario_alertas_reemplazo import CARPETAS_DEFECTO  # noqa: E402


def _script_guarda():
    wf = yaml.safe_load(WF.read_text(encoding="utf-8"))
    pasos = [s for s in wf["jobs"]["plan"]["steps"] if s.get("name") == PASO]
    assert len(pasos) == 1, f"no encuentro el paso {PASO!r} en el job plan"
    m = re.search(r"<<'PY'[^\n]*\n(.*?)\n\s*PY\s*$", pasos[0]["run"], re.S)
    assert m, "no encuentro el heredoc de python de la guarda"
    return m.group(1)


def _correr(tmp_path, profile, subdir):
    arbol = tmp_path / "arbol"
    (arbol / "scripts").mkdir(parents=True)
    (arbol / "pipeline" / "profiles").mkdir(parents=True)
    for f in ("split_date_window.py", "inventario_alertas_reemplazo.py"):
        shutil.copy(RAIZ / "scripts" / f, arbol / "scripts" / f)
    if subdir is not None:
        (arbol / "pipeline" / "profiles" / f"{profile}.yaml").write_text(
            yaml.safe_dump({"output": {"data_subdir": subdir}}), encoding="utf-8")
    guarda = tmp_path / "guarda.py"
    guarda.write_text(_script_guarda(), encoding="utf-8")
    env = dict(os.environ, PROFILE=profile, VOLCANOES="Lascar", START="2026-01-01", END="2026-01-10", MAX_DAYS="37")
    return subprocess.run([sys.executable, str(guarda)], cwd=arbol, env=env, capture_output=True, text=True)


def test_la_lista_es_la_del_inventario():
    """La guarda usa la lista del candado, no una propia que se separe de ella."""
    assert "CARPETAS_DEFECTO" in _script_guarda()
    assert {"data/mirova_equivalent", "data/historia_34", "data/sombra_34"} <= set(CARPETAS_DEFECTO)


@pytest.mark.parametrize("carpeta", CARPETAS_DEFECTO)
def test_rehusa_cada_carpeta_publicada(tmp_path, carpeta):
    subdir = carpeta.split("/", 1)[1]
    r = _correr(tmp_path, "perfil_prueba", subdir)
    assert r.returncode != 0, f"la guarda dejó pasar {carpeta}: {r.stdout}"
    assert "REHUSADO" in r.stderr
    assert "jobs=" not in r.stdout


@pytest.mark.parametrize("subdir", ["./sombra_34", "sombra_34/", "historia_34/.", "sombra_34/sub", "x/../mirova_equivalent"])
def test_rehusa_la_carpeta_publicada_escrita_de_otra_forma(tmp_path, subdir):
    r = _correr(tmp_path, "perfil_prueba", subdir)
    assert r.returncode != 0, f"la guarda dejó pasar {subdir!r}: {r.stdout}"
    assert "REHUSADO" in r.stderr


def test_rehusa_el_perfil_sombra_34_real(tmp_path):
    """El caso del verificador (rep_v201.txt): el perfil de la sombra de los 34 tal como está en el repo."""
    cfg = yaml.safe_load((RAIZ / "pipeline" / "profiles" / "sombra_34.yaml").read_text(encoding="utf-8"))
    r = _correr(tmp_path, "sombra_34", cfg["output"]["data_subdir"])
    assert r.returncode != 0
    assert "REHUSADO" in r.stderr


def test_rehusa_el_perfil_mirova_equivalent_por_nombre(tmp_path):
    r = _correr(tmp_path, "mirova_equivalent", "otra_cosa")
    assert r.returncode != 0
    assert "REHUSADO" in r.stderr


def test_rehusa_perfil_sin_data_subdir(tmp_path):
    r = _correr(tmp_path, "perfil_prueba", "")
    assert r.returncode != 0
    assert "REHUSADO" in r.stderr


@pytest.mark.parametrize("subdir", ["_ab_aislado", "sombra_34_ab", "mirova_equivalent_lbg_global"])
def test_deja_pasar_carpeta_aislada(tmp_path, subdir):
    """Un A/B con carpeta propia sigue corriendo, aunque su nombre empiece como una publicada."""
    r = _correr(tmp_path, "perfil_prueba", subdir)
    assert r.returncode == 0, r.stderr
    assert 'jobs=[{"vol": "Lascar"' in r.stdout
