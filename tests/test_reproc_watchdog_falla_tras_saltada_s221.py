# -*- coding: utf-8 -*-
"""Guard S221 (hallazgo g1 del verificador de #1313): una falla seguida de un despacho saltado por diseño se sigue
reportando.

POR QUÉ. El watchdog juzga cada reproceso por su ÚLTIMA corrida (`i === 0`): si la última terminó bien, la falla de
antes ya se arregló y la issue se cierra sola. Desde #1313 (S220, falsa alarma #1307) una corrida `skipped` cuyos jobs
se saltaron TODOS (la compuerta del despacho en «no», por ejemplo `barrido_aprobado` en reproc-s196-lab-piso.yml) ya no
es falla. Pero tampoco prueba nada: no corrió ningún job. Con la regla de la última corrida, un reproceso que FALLÓ y
después recibió un despacho con la compuerta cerrada quedaba en silencio, y la issue abierta por la falla se cerraba
sola con «la última corrida no falló». Ahora una corrida saltada por diseño no decide: decide la más reciente que sí
corrió (o que está viva). El resto no cambia: una corrida viva sigue decidiendo (un relanzamiento en curso no repite la
falla vieja), una juzgada sigue decidiendo, y una saltada cuyos jobs no se pudieron leer es SIN DATO y decide.

QUÉ VIGILA.
1. `corridasAMirar` (función pura, entre los marcadores de SELECCION PURA): con [saltada por diseño, failure] mira las
   dos; con [saltada, success], [success, failure] o [viva, failure] la falla vieja no se mira (controles).
2. El script ENTERO con la API simulada: la falla tras el despacho saltado abre la issue; con una issue abierta no se
   cierra; el control [saltada, success] sí la cierra.
3. Una saltada con jobs ilegibles es SIN DATO (no se salta hacia atrás: no consta que no corrió nada).
4. g2 del mismo verificador: el SIN DATO de una saltada no dice «corrida en curso».

LAS DOS PREGUNTAS DEL INSTRUMENTO. ¿Puede dar rojo? Sí: contra main 777700133 `corridasAMirar` no existe y el script
simulado no abre issue y cierra la abierta. ¿Puede dar verde sin arreglo real? Los controles del punto 1 y 2 exigen que
la falla vieja NO se mire cuando la corrida que decide terminó bien o está viva.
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
AHORA = "2026-12-12T23:20:00Z"
TITULO = "Reproc: corrida fallida o colgada"


def _run(i, status="completed", conclusion="success", creada="2026-12-11T17:22:09Z"):
    return {"id": i, "run_attempt": 1, "status": status, "conclusion": conclusion, "created_at": creada,
            "run_started_at": creada, "html_url": f"https://github.com/o/r/actions/runs/{i}"}


def _jobs(conclusion="skipped"):
    return [{"name": n, "status": "completed", "conclusion": conclusion, "started_at": "2026-12-11T17:22:12Z",
             "completed_at": "2026-12-11T17:22:12Z", "steps": []} for n in ("plan", "reproc", "recolectar")]


SALTADA = _run(2, conclusion="skipped")                              # el despacho con la compuerta en «no»
FALLIDA = _run(1, conclusion="failure", creada="2026-12-10T09:00:00Z")
EXITOSA = _run(1, conclusion="success", creada="2026-12-10T09:00:00Z")
VIVA = _run(3, status="in_progress", conclusion=None, creada="2026-12-12T22:00:00Z")


@pytest.fixture(scope="module")
def script():
    with io.open(WATCHDOG, encoding="utf-8") as fh:
        return yaml.safe_load(fh.read())["jobs"]["vigilar"]["steps"][0]["with"]["script"]


def _node():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en este entorno")
    return node


def _seleccion(script, runs, jobs_de):
    bloque = script[script.index(INICIO):script.index(FIN) + len(FIN)]
    harness = (f"const runs = {json.dumps(runs)}; const J = {json.dumps({str(k): v for k, v in jobs_de.items()})};\n"
               "console.log(JSON.stringify(corridasAMirar(runs, r => (String(r.id) in J ? J[String(r.id)] : []))"
               ".map(r => r.id)));")
    out = subprocess.run([_node(), "-e", bloque + "\n" + harness], capture_output=True, text=True,
                         encoding="utf-8", cwd=ROOT)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_la_saltada_por_diseno_no_decide(script):
    assert _seleccion(script, [SALTADA, FALLIDA], {2: _jobs()}) == [2, 1]


def test_controles_la_falla_vieja_no_se_mira_si_decide_otra(script):
    assert _seleccion(script, [SALTADA, EXITOSA, _run(0, conclusion="failure")], {2: _jobs()}) == [2, 1]
    assert _seleccion(script, [_run(5), FALLIDA], {}) == [5]
    assert _seleccion(script, [VIVA, FALLIDA], {3: []}) == [3]
    # una saltada con un job que corrió decide (es fallida); una con jobs ilegibles también (SIN DATO)
    assert _seleccion(script, [SALTADA, FALLIDA], {2: _jobs("failure")}) == [2]
    assert _seleccion(script, [SALTADA, FALLIDA], {2: None}) == [2]
    # varias saltadas seguidas: se baja hasta la que corrió; las vivas se miran siempre
    assert _seleccion(script, [VIVA, _run(4, conclusion="skipped"), SALTADA, FALLIDA],
                      {3: [], 4: _jobs(), 2: _jobs()}) == [3]
    assert _seleccion(script, [_run(4, conclusion="skipped"), SALTADA, FALLIDA],
                      {4: _jobs(), 2: _jobs()}) == [4, 2, 1]


SIM = r"""
const esc = %(esc)s;
Date.now = () => Date.parse(esc.ahora);
const log = {creados: [], comentarios: [], cerrados: [], fallo: null};
const listJobs = async () => {};
const listComments = async () => {};
const WF = {id: 7, name: 'Reproc lab piso', path: '.github/workflows/reproc-s196-lab-piso.yml'};
const github = {
  paginate: async (fn, p) => {
    if (fn === listJobs) {
      const j = esc.jobs[String(p.run_id)];
      if (j === null) throw Object.assign(new Error('Server Error'), {status: 502});
      return j || [];
    }
    if (fn === listComments) return [];
    throw new Error('paginate inesperado');
  },
  rest: {
    repos: {getContent: async ({path}) => {
      if (path === '.github/reproc-watchdog-juzgadas.json') throw Object.assign(new Error('nf'), {status: 404});
      return {data: [{type: 'file', path: WF.path}]};
    }},
    actions: {
      listRepoWorkflows: async () => ({data: {workflows: [WF]}}),
      // como la API: devuelve a lo mas `per_page` corridas (la prueba fija cuantas pide el watchdog)
      listWorkflowRuns: async p => ({data: {workflow_runs: esc.runs.slice(0, p.per_page || 30)}}),
      listJobsForWorkflowRun: listJobs,
    },
    issues: {
      listForRepo: async () => ({data: esc.issues}),
      listComments,
      createComment: async p => { log.comentarios.push(p.body); },
      create: async p => { log.creados.push(p.body); },
      update: async p => { log.cerrados.push(p.issue_number); },
    },
  },
};
const core = {info: () => {}, warning: () => {}, setFailed: m => { log.fallo = m; }};
const context = {repo: {owner: 'o', repo: 'r'}};
(async () => {
%(script)s
})().then(() => console.log(JSON.stringify(log)), e => { console.error(e); process.exit(1); });
"""


def _simular(script, runs, jobs, issues=()):
    esc = {"ahora": AHORA, "runs": runs, "jobs": {str(k): v for k, v in jobs.items()}, "issues": list(issues)}
    out = subprocess.run([_node(), "-e", SIM % {"esc": json.dumps(esc), "script": script}], capture_output=True,
                         text=True, encoding="utf-8", cwd=ROOT)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_simulado_la_falla_tras_un_despacho_saltado_abre_issue(script):
    log = _simular(script, [SALTADA, FALLIDA], {2: _jobs()})
    assert len(log["creados"]) == 1 and "termino en `failure`" in log["creados"][0], log
    assert "runs/1" in log["creados"][0] and "runs/2" not in log["creados"][0], log["creados"][0]


def test_simulado_la_issue_abierta_no_se_cierra_por_un_despacho_saltado(script):
    issue = {"number": 1307, "title": TITULO, "body": "aviso viejo"}
    log = _simular(script, [SALTADA, FALLIDA], {2: _jobs()}, issues=[issue])
    assert log["cerrados"] == [], "un despacho saltado cerró la issue de una falla que nadie arregló"
    # control: si la corrida que corrió antes del despacho saltado terminó bien, sí se cierra
    log = _simular(script, [SALTADA, EXITOSA], {2: _jobs()}, issues=[issue])
    assert log["cerrados"] == [1307] and log["creados"] == [], log


def test_simulado_saltada_con_jobs_ilegibles_es_sin_dato(script):
    log = _simular(script, [SALTADA, FALLIDA], {2: None})
    assert log["creados"] == [] and log["fallo"] and "SIN DATO" in log["fallo"], log
    assert "en curso" not in log["fallo"], "g2: una corrida saltada no está en curso"


def _saltadas(n):
    return [_run(100 + i, conclusion="skipped", creada=f"2026-12-12T{10 + i:02d}:00:00Z") for i in range(n)][::-1]


def test_simulado_varias_saltadas_seguidas_la_falla_sigue_en_la_pagina(script):
    """Verificador de #1320, hallazgo 2: con 6 despachos saltados seguidos, la falla queda en la 7.a corrida. Con la
    página de 5 de antes quedaba fuera; la prueba fija que el watchdog pida al menos 7."""
    runs = _saltadas(6) + [FALLIDA]
    log = _simular(script, runs, {r["id"]: _jobs() for r in runs[:6]})
    assert len(log["creados"]) == 1 and "runs/1" in log["creados"][0], log


def test_simulado_pagina_llena_de_saltadas_es_sin_dato_y_no_cierra(script):
    """Verificador de #1320, hallazgo 1: si TODA la página son saltadas por diseño, la que corrió antes quedó fuera:
    no se sabe si falló. SIN DATO (job en rojo), y la issue abierta no se cierra."""
    runs = _saltadas(10) + [FALLIDA]
    issue = {"number": 1307, "title": TITULO, "body": "aviso viejo"}
    log = _simular(script, runs, {r["id"]: _jobs() for r in runs[:10]}, issues=[issue])
    assert log["cerrados"] == [] and log["fallo"] and "fuera de la pagina" in log["fallo"], log
    # control: con menos corridas que la página no hay nada más atrás; todas saltadas no es falla ni SIN DATO
    runs = _saltadas(3)
    log = _simular(script, runs, {r["id"]: _jobs() for r in runs}, issues=[issue])
    assert log["fallo"] is None and log["cerrados"] == [1307], log
