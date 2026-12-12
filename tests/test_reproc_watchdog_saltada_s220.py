# -*- coding: utf-8 -*-
"""Guard S220: el reproc-watchdog no cuenta como falla una corrida cuyos jobs se saltaron todos por diseño.

POR QUÉ. Los reprocesos caros llevan una compuerta en el despacho (por ejemplo `barrido_aprobado` en
`reproc-s196-lab-piso.yml`: cada job tiene `if: github.event.inputs.barrido_aprobado == 'si'`). Un despacho con la
compuerta en «no» no corre nada y GitHub cierra la corrida con `conclusion: skipped`. El watchdog sólo eximía
`success` y `cancelled`, así que la llamó «fallida» y abrió el issue #1307 por la corrida 48835455087 (2026-12-11
17:22 UTC, rama s220-lab-swir-corrida). Ese ruido tapa la alerta verdadera.

EVIDENCIA DE LA API (corrida 48835455087, `GET /actions/runs/{id}/jobs`): los tres jobs (plan, reproc, recolectar)
con `status: completed`, `conclusion: skipped`, 0 pasos y sin runner. Una corrida «saltada por diseño» es eso: TODOS
sus jobs con `conclusion: skipped`. Un job saltado porque falló su `needs` deja la corrida en `failure` (falló el
otro job), así que no se confunde. Si la corrida dice `skipped` pero algún job no lo está, o no se pudieron leer los
jobs, se sigue avisando (fallida o SIN DATO): la exención no es un escondite.

LAS DOS PREGUNTAS DEL INSTRUMENTO. ¿Puede dar rojo? Sí: contra main `evaluarCorrida` devuelve «fallida» para la
corrida real y `necesitaJobs` no existe. Control: una corrida `failure` o `timed_out` sigue siendo «fallida», y una
`skipped` con un job que corrió también.
"""
import io
import json
import os
import shutil
import subprocess

import pytest
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WATCHDOG = os.path.join(ROOT, ".github", "workflows", "reproc-watchdog.yml")
INICIO = "// --- SELECCION PURA"
FIN = "// --- FIN SELECCION PURA ---"

# La corrida 48835455087 tal como la devuelve la API (campos que usa el watchdog).
RUN_REAL = {"id": 48835455087, "run_attempt": 1, "status": "completed", "conclusion": "skipped",
            "created_at": "2026-12-11T17:22:09Z", "run_started_at": "2026-12-11T17:22:09Z",
            "html_url": "https://github.com/MendozaVolcanic/VRP-chile/actions/runs/48835455087"}
JOBS_REALES = [{"name": n, "status": "completed", "conclusion": "skipped", "started_at": "2026-12-11T17:22:12Z",
                "completed_at": "2026-12-11T17:22:12Z", "steps": []} for n in ("plan", "reproc", "recolectar")]
AHORA = "2026-12-11T18:20:00Z"


@pytest.fixture(scope="module")
def bloque_puro():
    with io.open(WATCHDOG, encoding="utf-8") as fh:
        script = yaml.safe_load(fh.read())["jobs"]["vigilar"]["steps"][0]["with"]["script"]
    assert INICIO in script and FIN in script
    return script[script.index(INICIO):script.index(FIN) + len(FIN)]


def _evaluar(bloque, run, jobs):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en este entorno")
    harness = (f"const r = {json.dumps(run)}; const jobs = {json.dumps(jobs)};\n"
               f"console.log(JSON.stringify({{v: evaluarCorrida(r, jobs, Date.parse('{AHORA}'), 7, 14),"
               f" pide: typeof necesitaJobs === 'function' ? necesitaJobs(r) : 'NO_EXISTE'}}));")
    out = subprocess.run([node, "-e", bloque + "\n" + harness], capture_output=True, text=True, encoding="utf-8",
                         cwd=ROOT)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_corrida_real_48835455087_saltada_por_la_compuerta_no_es_falla(bloque_puro):
    got = _evaluar(bloque_puro, RUN_REAL, JOBS_REALES)
    assert got["v"] is None, f"el watchdog volvió a llamar falla a una corrida saltada por diseño: {got['v']}"


def test_el_watchdog_lee_los_jobs_de_una_corrida_saltada(bloque_puro):
    assert _evaluar(bloque_puro, RUN_REAL, JOBS_REALES)["pide"] is True
    assert _evaluar(bloque_puro, {**RUN_REAL, "conclusion": "failure"}, [])["pide"] is False
    assert _evaluar(bloque_puro, {**RUN_REAL, "status": "in_progress", "conclusion": None}, [])["pide"] is True


def test_saltada_con_un_job_que_corrio_sigue_siendo_fallida(bloque_puro):
    jobs = [dict(JOBS_REALES[0], conclusion="failure", steps=[{"name": "x"}])] + JOBS_REALES[1:]
    assert _evaluar(bloque_puro, RUN_REAL, jobs)["v"] == {"tipo": "fallida"}


def test_saltada_sin_jobs_legibles_es_sin_dato(bloque_puro):
    assert _evaluar(bloque_puro, RUN_REAL, None)["v"] == {"tipo": "sin_dato"}
    assert _evaluar(bloque_puro, RUN_REAL, [])["v"] == {"tipo": "fallida"}


@pytest.mark.parametrize("conclusion", ["failure", "timed_out", "startup_failure"])
def test_control_las_fallas_de_verdad_siguen_avisandose(bloque_puro, conclusion):
    assert _evaluar(bloque_puro, {**RUN_REAL, "conclusion": conclusion}, JOBS_REALES)["v"] == {"tipo": "fallida"}
