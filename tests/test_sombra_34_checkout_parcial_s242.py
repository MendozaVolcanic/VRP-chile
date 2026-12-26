# -*- coding: utf-8 -*-
"""S242: la sombra diaria de los preliminares baja sólo las carpetas que usa, y ninguna que use puede faltar.

POR QUÉ. Los 42 trabajos diarios copiaban el repositorio entero antes de mirar la primera pasada del satélite, igual que hacía el
NRT hasta S241. El riesgo es el mismo: lo que no se baja «no existe», sin error a la vista. Aquí hay uno propio: la revisión
final separa el calor de un volcán del de su vecino con una lista que vive en experiments/_s172_sombra34/.

Las herramientas para leer el flujo son las de tests/test_nrt_checkout_parcial_s241.py, apuntadas a sombra-34.yml.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_nrt_checkout_parcial_s241 as N  # noqa: E402
from test_dos_escritores_s236 import RECS, ROOT, WF, Juguete, _git, con_bash  # noqa: E402

# La carpeta sólo se escribe con --miniaturas, que este flujo no pasa (lo exige una prueba de abajo).
NO_SE_LEEN = {("pipeline/miniaturas.py", "data/miniaturas")}


def _pasos():
    return yaml.safe_load((WF / "sombra-34.yml").read_text(encoding="utf-8"))["jobs"]["process"]["steps"]


@pytest.fixture(autouse=True)
def _apuntar(monkeypatch):
    monkeypatch.setattr(N, "_pasos", _pasos)


def test_las_carpetas_pedidas_existen_y_van_en_modo_cono():
    assert "sparse-checkout-cone-mode" not in N._con()
    pedidas = set(N._lista({}))
    assert pedidas and pedidas <= N._carpetas(), pedidas - N._carpetas()


def test_no_baja_lo_que_no_usa():
    for c in ("experiments/x/y.json", "docs/x.md", "frontend/x.js", "data/historia_34/x.json", "data/mirova_equivalent/x.json",
              "data/laboratorio_nhi/x/y.png", "tests/x.py"):
        assert not N._viene(c, N._lista({})), c


def test_toda_ruta_que_nombra_un_paso_viene_en_el_checkout():
    vistas = {r for _n, _e, texto in N._que_corren() for r in N._rutas_en_texto(texto)}
    faltan = {r for r in vistas if not N._viene(r, N._lista({}))}
    assert not faltan, f"sombra-34.yml nombra rutas que su checkout no trae: {faltan}"
    assert {"scripts/run_pipeline.py", "scripts/revisar_sombra.py", "data/sombra_34/Lascar.json"} <= vistas, sorted(vistas)


def test_todo_lo_que_nombra_el_codigo_que_corre_viene_en_el_checkout():
    lista, faltan, usadas, archivos = N._lista({}), set(), set(), set()
    for guion, _entradas in N._guiones():
        for f, rutas in N._codigo(guion).items():
            archivos.add(f)
            for r in rutas | {f}:
                if not N._viene(r, lista):
                    (usadas if (f, r) in NO_SE_LEEN else faltan).add((f, r))
    assert not faltan, f"código que corre en sombra-34.yml lee rutas que el checkout no trae: {faltan}"
    assert usadas == NO_SE_LEEN, "excepciones que ya no hacen falta"
    assert "--miniaturas" not in "\n".join(str(p.get("run")) for p in _pasos())
    assert {"pipeline/store.py", "scripts/vecinos_sombra_34.py", "scripts/validar_tras_rebase.py"} <= archivos
    assert "experiments/_s172_sombra34/vecinos.yaml" in N._codigo("scripts/revisar_sombra.py")["scripts/vecinos_sombra_34.py"], "control"


def test_la_carpeta_de_datos_del_perfil_viene_en_el_checkout():
    """Sin ella, store.py toma el volcán por nuevo y escribe un archivo con sólo la ventana de hoy."""
    perfiles = {p for _n, _e, t in N._que_corren() for p in N.re.findall(r"--profile (\w+)", t)}
    assert perfiles == {"sombra_34"}
    cfg = yaml.safe_load((ROOT / "pipeline/profiles/sombra_34.yaml").read_text(encoding="utf-8"))
    assert N._viene(f"data/{cfg['output']['data_subdir']}/Osorno.json", N._lista({}))


@con_bash
def test_en_un_clon_parcial_la_pasada_llega_y_lo_demas_queda_igual(tmp_path):
    """El paso REAL de commit en un clon como el de actions/checkout, con un barrido y un merge ajeno en medio."""
    base = [r for n, r in enumerate(RECS) if n not in (58, 59)]
    j = Juguete(tmp_path, "sombra", base)
    _git(j.remoto, "config", "uploadpack.allowFilter", "true")
    _git(j.remoto, "config", "uploadpack.allowAnySHA1InWant", "true")
    for ruta in ("experiments/a/grande.txt", "docs/x.md", "data/historia_34/B.json", "volcanoes.yaml"):
        (j.otro / ruta).parent.mkdir(parents=True, exist_ok=True)
        (j.otro / ruta).write_text(ruta + "\n", newline="\n")
    j.subir(j.otro, "estudios")
    j.yo = j._clon("parcial", "--depth", "1", "--filter=blob:none", "--no-checkout")
    _git(j.yo, "sparse-checkout", "set", *N._lista({}))
    _git(j.yo, "checkout", "-q", "main")
    assert (j.yo / "volcanoes.yaml").exists() and not (j.yo / "docs").exists()

    (j.otro / "docs/x.md").write_text("cambia\n", newline="\n")
    (j.otro / "experiments/b.txt").write_text("nuevo\n", newline="\n")
    _git(j.otro, "rm", "-q", "experiments/a/grande.txt")
    j.escribir(j.otro, base + [RECS[58]], "2026-12-24T01:00:00Z")
    j.subir(j.otro, "merge y barrido")
    ajeno = _git(j.remoto, "rev-parse", "main").strip()

    j.escribir(j.yo, base + [RECS[59]], "2026-12-24T02:00:00Z")
    r = j.correr()
    assert r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS, "quedan las pasadas de los dos"
    assert _git(j.remoto, "diff", "--name-status", ajeno, "main").split() == ["M", j.ruta], "el commit sólo trae lo suyo"
