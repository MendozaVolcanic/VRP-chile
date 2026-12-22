# -*- coding: utf-8 -*-
"""S231 (auditoría de Codex, ronda 17, A-02 y V16-A2-701, confirmados por el verificador limpio A2 de la ronda).

EL FENÓMENO. El NRT de los 11 lo despacha cron-job.org en `main` a las hh:10 UTC. `listWorkflowRuns` entrega las
corridas de TODAS las ramas. Dos decisiones del monitor no miraban la rama:
- `decidirDisparador` (¿el disparador externo sigue vivo?): un despacho a mano del NRT en una rama de trabajo, hecho
  en el minuto 10 a 14, contaba como prueba de que el disparador vive y cerraba el issue «el disparador externo no
  despacha» con el disparador muerto. Tampoco exigía actor: sin `actor` ni `triggering_actor`, `esBot` decía «no es bot».
- `decidir` (3 fallas seguidas): tres corridas verdes de otra rama cerraban el issue del apagón como «Recuperado».
El filtro de rama ya existía en `esCorridaDiaria` (verificador de #1272); estas dos funciones quedaron sin él.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Contra origin/main sin el arreglo, las pruebas `*_otra_rama_*` y
`*_sin_actor_*` caen (dan «ok» o «recuperado»). (2) Con la cadencia real en main siguen dando «ok» y «recuperado»
(controles de este archivo y las pruebas de S150, S190 y S214).
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
JS = RAIZ / "scripts" / "nrt_monitor_decision.js"
MONITOR = RAIZ / ".github" / "workflows" / "nrt-monitor.yml"
AHORA = "2026-12-21T13:30:00Z"

if shutil.which("node") is None:
    pytest.skip("sin node", allow_module_level=True)


def _node(funcion, runs, ahora, *extra):
    args = ", ".join([json.dumps(runs), "Date.parse(%s)" % json.dumps(ahora)] + [json.dumps(x) for x in extra])
    codigo = "const m = require(%s); console.log(JSON.stringify(m.%s(%s)));" % (json.dumps(str(JS)), funcion, args)
    return json.loads(subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout)


def despacho(creada, rama="main", login="MendozaVolcanic", tipo="User", con_actor=True):
    r = {"created_at": creada, "event": "workflow_dispatch", "status": "completed", "conclusion": "success",
         "head_branch": rama, "html_url": "https://x/" + creada}
    if con_actor:
        r["triggering_actor"] = {"login": login, "type": tipo}
        r["actor"] = {"login": login, "type": tipo}
    return r


def corrida(creada, conclusion, rama="main"):
    return {"created_at": creada, "conclusion": conclusion, "event": "workflow_dispatch", "head_branch": rama,
            "html_url": "https://x/" + creada}


# ── decidirDisparador ───────────────────────────────────────────────────────────────────────────────────────────

def test_control_despacho_en_main_en_el_minuto_10_es_ok():
    assert _node("decidirDisparador", [despacho("2026-12-21T12:10:17Z")], AHORA)["accion"] == "ok"


def test_control_sin_despachos_alerta():
    assert _node("decidirDisparador", [], AHORA)["accion"] == "alerta"


@pytest.mark.parametrize("rama", ["loop/activo", "s231-r17-c06-a02", None])
def test_despacho_de_otra_rama_no_prueba_que_el_disparador_viva(rama):
    assert _node("decidirDisparador", [despacho("2026-12-21T12:10:17Z", rama=rama)], AHORA)["accion"] == "alerta"


def test_despacho_sin_actor_no_prueba_que_el_disparador_viva():
    assert _node("decidirDisparador", [despacho("2026-12-21T12:10:17Z", con_actor=False)], AHORA)["accion"] == "alerta"


def test_despacho_con_actor_vacio_no_cuenta():
    r = despacho("2026-12-21T12:10:17Z")
    r["triggering_actor"] = None
    r["actor"] = {}
    assert _node("decidirDisparador", [r], AHORA)["accion"] == "alerta"


# ── decidir (3 fallas seguidas) ─────────────────────────────────────────────────────────────────────────────────

def test_control_tres_verdes_en_main_recuperan():
    runs = [corrida("2026-12-21T%02d:10:00Z" % h, "success") for h in (11, 12, 13)]
    assert _node("decidir", runs, AHORA, 12)["accion"] == "recuperado"


def test_tres_verdes_de_otra_rama_no_cierran_el_apagon():
    """Tres fallas en main y, más nuevas, tres verdes de una rama de trabajo: sigue la alerta de main."""
    runs = [corrida("2026-12-21T%02d:10:00Z" % h, "failure") for h in (8, 9, 10)]
    runs += [corrida("2026-12-21T%02d:20:00Z" % h, "success", rama="loop/activo") for h in (11, 12, 13)]
    assert _node("decidir", runs, AHORA, 12)["accion"] == "alerta"


def test_corridas_sin_rama_no_deciden():
    runs = [corrida("2026-12-21T%02d:10:00Z" % h, "success", rama=None) for h in (11, 12, 13)]
    assert _node("decidir", runs, AHORA, 12)["accion"] == "sin_dato"


# ── el workflow pide sólo main a la API (además del filtro de la función) ─────────────────────────────────────────

def test_el_monitor_pide_a_la_api_solo_corridas_de_main():
    pasos = [p for j in yaml.safe_load(MONITOR.read_text(encoding="utf-8"))["jobs"].values() for p in j["steps"]]
    llamadas = [p["with"]["script"] for p in pasos
                if "with" in p and "script" in p["with"] and "workflow_id: 'nrt.yml'" in p["with"]["script"]]
    assert len(llamadas) >= 2
    for s in llamadas:
        assert "branch: 'main'" in s
