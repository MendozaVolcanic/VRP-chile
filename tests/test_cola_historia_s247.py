# -*- coding: utf-8 -*-
"""S247: la cola que despacha en GitHub el reproceso de la historia, paso por paso (scripts/cola_historia.py).

POR QUÉ. Corre sola durante días. Dos reprocesos a la vez compiten con el NRT por el permiso de NASA, y una cola que avanza
aunque todo falle gasta la semana sin producir nada. QUÉ FIJA: uno a la vez, el orden, un solo relanzamiento, cuándo se
detiene, que la lista cubra los 53 volcanes y que el planificador acepte cada paso sin pasar los 256 trozos de GitHub.
"""
import importlib.util
import json
import re
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]


def _mod(nombre, ruta):
    s = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


C = _mod("cola_s247", "scripts/cola_historia.py")
PASOS = [("p1", "A", "v", 7), ("p2", "B", "v", None), ("p3", "C", "v", None)]


def _run(i, titulo="x", concl="success", intento=1, status="completed"):
    return {"databaseId": i, "displayTitle": titulo, "status": status, "conclusion": concl, "attempt": intento}


def _d(runs, jobs=()):
    return C.decidir(runs, lambda i: list(jobs), PASOS)


def test_espera_si_hay_cualquier_reproceso_vivo():
    for st in ("queued", "in_progress", "waiting", "pending"):
        assert _d([_run(9, "a mano", "", status=st), _run(7)])[0] == "esperar"


def test_avanza_en_orden_y_termina():
    assert _d([_run(1, "ajena")]) == ("despachar", PASOS[0])
    assert _d([_run(7)]) == ("despachar", PASOS[1])
    assert _d([_run(8, "Historia p2"), _run(7)]) == ("despachar", PASOS[2])
    assert _d([_run(9, "Historia p3"), _run(8, "Historia p2"), _run(7)])[0] == "terminada"


def test_los_rojos_se_relanzan_una_vez_y_despues_sigue():
    assert _d([_run(7, concl="failure")]) == ("relanzar", 7)
    assert _d([_run(7, concl="failure", intento=2)], ["success"] * 9 + ["failure"]) == ("despachar", PASOS[1])


@pytest.mark.parametrize("jobs", [[], ["failure"], ["success", "failure"], ["success", "skipped", "failure"]])
def test_se_detiene_si_fallo_la_mitad_o_mas_tras_relanzar(jobs):
    assert _d([_run(7, concl="failure", intento=2)], jobs)[0] == "detener"


def test_una_cancelada_detiene_la_cola():
    assert _d([_run(7, concl="cancelled")])[0] == "detener"


def test_manda_la_corrida_mas_nueva_del_paso():
    assert _d([_run(10, "Historia p2"), _run(8, "Historia p2", "cancelled"), _run(7)]) == ("despachar", PASOS[2])


@pytest.mark.parametrize("runs,llamada", [
    ([_run(52168601576)], ["workflow", "run"]), ([_run(52168601576, concl="failure")], ["run", "rerun"]),
    ([_run(1, status="queued")], None), ([], None)])
def test_main_llama_a_github_solo_cuando_toca(monkeypatch, runs, llamada):
    hechas = []

    def gh(*a):
        hechas.append(a)
        return json.dumps(runs)
    monkeypatch.setattr(C, "gh", gh)
    assert C.main([]) == (0 if runs else 1)
    assert [list(a[:2]) for a in hechas[1:]] == ([llamada] if llamada else [])
    hechas.clear()
    C.main(["--en-seco"])
    assert len(hechas) == 1
    if llamada == ["workflow", "run"]:
        C.main([])
        assert "paso=2024_b" in hechas[-1] and "main" in hechas[-1]


def test_cada_anio_cubre_los_53_sin_repetir():
    grillas = set(yaml.safe_load((RAIZ / "pipeline" / "grillas_mirova.yaml").read_text(encoding="utf-8"))["volcanes"])
    vs = [v for g in C.GRUPOS.values() for v in g.split(",")]
    assert len(vs) == len(set(vs)) == 53 and set(vs) <= grillas
    assert len({p[0] for p in C.PASOS}) == len(C.PASOS)
    for a in C.ANIOS:
        assert [p[0] for p in C.PASOS if p[0].startswith(str(a))] == [f"{a}_{g}" for g in C.GRUPOS]


@pytest.mark.parametrize("paso", C.PASOS, ids=lambda p: p[0])
def test_el_planificador_acepta_cada_paso(paso):
    plan = _mod("plan_s247", "experiments/_s180_reemplazo_via/plan_trozos_historia.py")
    jobs, saltados = plan.planificar(C.PERFIL, paso[1], paso[2])
    assert not saltados and 0 < len(jobs) <= 256 and {j["vol"] for j in jobs} == set(paso[1].split(","))


def test_los_flujos_calzan_con_el_guion():
    w = yaml.safe_load((RAIZ / ".github" / "workflows" / "cola-historia.yml").read_text(encoding="utf-8"))
    assert w["on"]["workflow_run"]["workflows"] == ["NRT VRP Pipeline (both profiles)"] and w["permissions"]["actions"] == "write"
    r = (RAIZ / ".github" / "workflows" / C.FLUJO).read_text(encoding="utf-8")
    assert re.search(r"^run-name: .*format\('Historia \{0\}', inputs\.paso\)", r, re.M) and C.titulo("x") == "Historia x"
    assert "paso" in yaml.safe_load(r)["on"]["workflow_dispatch"]["inputs"]
