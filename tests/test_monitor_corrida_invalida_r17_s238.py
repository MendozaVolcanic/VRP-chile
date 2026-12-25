# -*- coding: utf-8 -*-
"""S238 (auditoría de Codex, ronda 17: V16-A2-702; decisión 9 del acta, aprobado por Nicolás el 2026-12-25).

EL FENÓMENO. Si `nrt.yml` queda inválido, GitHub no arranca ningún trabajo y la corrida termina en `startup_failure`: no
se mide ninguna pasada. El monitor alertaba bien, pero el texto del issue contaba aparte sólo `failure` y `timed_out`
y decía «las últimas 0 corridas fallaron», con la lista vacía: quien lo lee cree que la alarma está rota.

La prueba corre el script real de nrt-monitor.yml en node con un GitHub de mentira y lee el issue que escribiría.
LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Contra origin/main sin el arreglo, los casos con startup_failure caen. (2) Los
controles con `failure` y `timed_out` y el de tres verdes pasan antes y después.
"""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]

if shutil.which("node") is None:
    pytest.skip("sin node", allow_module_level=True)

_ARNES = r"""
const [guion, runs, abiertos] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const hechos = [];
const github = { rest: { actions: { listWorkflowRuns: async () => ({ data: { workflow_runs: runs } }) }, issues: {
  listForRepo: async () => ({ data: abiertos }),
  create: async (x) => { hechos.push(['create', x.body]); return { data: { number: 1 } }; },
  update: async (x) => { hechos.push(['update', x.body || x.state]); },
  createComment: async (x) => { hechos.push(['comment', x.body]); } } } };
console.log = () => {};
const F = Object.getPrototypeOf(async function () {}).constructor;
new F('github', 'context', 'require', guion)(github, { repo: { owner: 'o', repo: 'r' } }, require)
  .then(() => process.stdout.write(JSON.stringify(hechos)));
"""


def _correr(conclusiones, abierto=False):
    wf = yaml.safe_load((RAIZ / ".github" / "workflows" / "nrt-monitor.yml").read_text(encoding="utf-8"))
    paso = next(p for p in wf["jobs"]["check"]["steps"] if p.get("name", "").startswith("Inspeccionar últimas 3"))
    ahora = datetime.now(timezone.utc)
    runs = [{"created_at": (ahora - timedelta(hours=i + 1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "conclusion": c,
             "event": "workflow_dispatch", "head_branch": "main", "html_url": f"https://x/{i}"}
            for i, c in enumerate(conclusiones)]
    abiertos = [{"number": 7, "title": "NRT cron: 3+ corridas consecutivas fallaron"}] if abierto else []
    import os
    r = subprocess.run(["node", "-e", _ARNES], input=json.dumps([paso["with"]["script"], runs, abiertos]),
                       capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "GITHUB_WORKSPACE": RAIZ.as_posix()})
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_tres_que_no_parten_dicen_tres_y_por_que():
    (accion, cuerpo), = _correr(["startup_failure"] * 3)
    assert accion == "create"
    assert "Las últimas 3 corridas" in cuerpo and "últimas 0" not in cuerpo
    assert cuerpo.count(": startup_failure") == 3
    assert "3 de ellas no partieron" in cuerpo and "nrt.yml" in cuerpo.split("no partieron")[1]


def test_issue_ya_abierto_tambien_las_lista():
    (accion, cuerpo), = _correr(["startup_failure"] * 3, abierto=True)
    assert accion == "update" and cuerpo.count(": startup_failure") == 3 and "no partieron" in cuerpo


def test_mezcla_cuenta_todas():
    (_, cuerpo), = _correr(["startup_failure", "failure", "timed_out"])
    assert "Las últimas 3 corridas" in cuerpo and "1 de ellas no partió" in cuerpo


def test_dos_que_no_parten_van_en_plural():
    (_, cuerpo), = _correr(["startup_failure", "failure", "startup_failure"])
    assert "2 de ellas no partieron" in cuerpo


def test_control_fallas_comunes_no_hablan_de_flujo_invalido():
    (accion, cuerpo), = _correr(["failure", "timed_out", "failure"])
    assert accion == "create" and "Las últimas 3 corridas" in cuerpo
    assert "partieron" not in cuerpo and "partió" not in cuerpo


def test_control_tres_verdes_cierran_y_no_abren():
    assert _correr(["success"] * 3) == []
    assert [a for a, _ in _correr(["success"] * 3, abierto=True)] == ["comment", "update"]
