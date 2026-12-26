# -*- coding: utf-8 -*-
"""S231: el laboratorio NHI corre cada día y nadie miraba si dejaba de correr. Entra a VIGILADOS_CADENCIA (regla de
AUSENCIA de S220): si en 36 h no hay ninguna corrida terminada en main, la vigilancia abre un issue.

Dos preguntas del instrumento: (1) contra origin/main el flujo no está en la lista y estas pruebas caen; (2) nulo: con
la cadencia sana (una corrida diaria, hueco máximo medido en el plan S231, Tarea 8) no hay alerta.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
JS = RAIZ / "scripts" / "nrt_monitor_decision.js"

if shutil.which("node") is None:
    pytest.skip("sin node", allow_module_level=True)


def _js(expr):
    codigo = "const M = require(%s); console.log(JSON.stringify(%s));" % (json.dumps(str(JS)), expr)
    return json.loads(subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout)


def corrida(creada, evento="workflow_run", conclusion="success"):
    return {"created_at": creada, "event": evento, "head_branch": "main", "status": "completed",
            "conclusion": conclusion, "html_url": "https://x/" + creada}


def _v():
    return {x["wf"]: x for x in _js("M.VIGILADOS_CADENCIA")}["laboratorio-nhi.yml"]


def _decidir(runs, ahora, v):
    return _js("M.decidirCadencia(%s, Date.parse(%s), %s.maxHoras, %s.eventos, undefined, %s.conclusiones)"
               % (json.dumps(runs), json.dumps(ahora), json.dumps(v), json.dumps(v), json.dumps(v)))


def test_laboratorio_nhi_vigilado_con_sus_tres_disparos():
    v = _v()
    # 36 h: la sombra que la dispara tuvo un hueco máximo de 32,0 h (S241, la de los preliminares) entre corridas terminadas en main
    # (65 corridas desde el 2026-10-30, medido en S231), más 4 h de margen (plan S231, Tarea 8).
    assert v["maxHoras"] == 36
    assert set(v["eventos"]) == {"workflow_run", "schedule", "workflow_dispatch"}
    assert "conclusiones" not in v, "una corrida roja cuenta: la falla ya tiene su issue propio"


def test_laboratorio_nhi_nulo_y_positivo():
    v = _v()
    assert _decidir([corrida("2026-12-20T12:10:00Z")], "2026-12-21T19:00:00Z", v)["accion"] == "ok"
    assert _decidir([corrida("2026-12-20T12:10:00Z", conclusion="failure")], "2026-12-21T19:00:00Z", v)["accion"] == "ok"
    assert _decidir([corrida("2026-12-20T12:10:00Z")], "2026-12-22T01:00:00Z", v)["accion"] == "alerta"
    assert _decidir([corrida("2026-12-20T12:10:00Z", evento="push")], "2026-12-20T13:00:00Z", v)["accion"] == "alerta"
