# -*- coding: utf-8 -*-
"""S241 (aprobado por Nicolás el 2026-12-26): los preliminares se miden completos una vez al día y el cron de respaldo repite
sólo los volcanes que fallaron.

EL RIESGO. Que el respaldo se crea eximido cuando nadie midió: un volcán sin mirar se ve igual que uno tranquilo. Por eso
casi todas estas pruebas buscan que, ante la duda, la lista de «ya medidos» salga vacía.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import repetir_sombra_34 as R  # noqa: E402

WF = RAIZ / ".github" / "workflows" / "sombra-34.yml"
COB = RAIZ / ".github" / "workflows" / "cobertura-sombra-34.yml"
NOMBRE = yaml.safe_load(WF.read_text(encoding="utf-8"))["name"]
AHORA = datetime(2026, 12, 25, 19, 15, tzinfo=timezone.utc)


def corrida(creada="2026-12-25T11:01:12Z", **kw):
    return dict({"id": 1, "event": "workflow_dispatch", "head_branch": "main", "display_title": NOMBRE,
                 "status": "completed", "conclusion": "failure", "created_at": creada}, **kw)


def trabajo(v, c="success"):
    return {"id": v, "name": f"process ({v})", "conclusion": c}


def api(runs, jobs, avisos=None):
    """`avisos`: volcán -> títulos de las anotaciones de su trabajo."""
    def _r(ruta):
        if "/annotations" in ruta:
            return [{"title": t} for t in (avisos or {}).get(ruta.split("check-runs/")[1].split("/")[0], ["Node.js 20"])]
        return {"jobs": jobs} if "/jobs" in ruta else {"workflow_runs": runs}
    return _r


def test_repite_solo_los_que_fallaron_en_la_diaria():
    jobs = [trabajo("Antuco"), trabajo("MacaCay", "failure"), trabajo("Fui", "cancelled"), trabajo("Osorno", None),
            {"name": "plan", "conclusion": "success"}]
    assert R.listos("schedule", "o/r", NOMBRE, AHORA, api([corrida()], jobs))[0] == ["Antuco"]


def test_repite_tambien_al_que_termino_verde_sin_bajar_todo():
    """S243: el 2026-12-27 NASA no respondió a tres trabajos; quedaron verdes sin la noche y el respaldo los saltaba."""
    jobs = [trabajo("Antuco"), trabajo("Fui")]
    a = api([corrida()], jobs, {"Fui": ["Host de descarga NASA caido", "Cobertura incompleta Fui"]})
    ok, motivo = R.listos("schedule", "o/r", NOMBRE, AHORA, a)
    assert ok == ["Antuco"] and "Fui" in motivo


def test_si_no_se_pueden_leer_las_anotaciones_se_miden_todos():
    base = api([corrida()], [trabajo("Antuco")])

    def rota(ruta):
        if "/annotations" in ruta:
            raise RuntimeError("403")
        return base(ruta)
    assert R.listos("schedule", "o/r", NOMBRE, AHORA, rota)[0] == []


def test_el_titulo_que_busca_es_el_que_escribe_el_pipeline():
    assert f"::warning title={R.INCOMPLETA} {{volcan}}::" in (RAIZ / "scripts" / "run_pipeline.py").read_text(encoding="utf-8")


def test_un_despacho_nunca_salta_a_nadie():
    assert R.listos("workflow_dispatch", "o/r", NOMBRE, AHORA, api([corrida()], [trabajo("Antuco")]))[0] == []


@pytest.mark.parametrize("cambio", [
    {"event": "schedule"},                       # un cron vacío, todo verde, eximiría al del día siguiente
    {"display_title": NOMBRE + " PARCIAL"}, {"head_branch": "loop/activo"}, {"status": "in_progress"},
    {"created_at": "2026-12-24T11:01:12Z"},      # la de ayer
    {"created_at": "2026-12-25T19:16:00Z"}])     # del futuro: reloj o dato malo
def test_sin_diaria_de_hoy_se_miden_todos(cambio):
    ok, motivo = R.listos("schedule", "o/r", NOMBRE, AHORA, api([corrida(**cambio)], [trabajo("Antuco")]))
    assert ok == [] and "mide todos" in motivo


def test_el_cron_que_llega_de_madrugada_ve_la_diaria_del_dia_anterior_y_no_la_de_antes():
    madrugada = datetime(2026, 12, 26, 6, 30, tzinfo=timezone.utc)
    assert R.diaria([corrida()], NOMBRE, madrugada) is not None
    assert R.diaria([corrida("2026-12-24T11:01:12Z")], NOMBRE, madrugada) is None


def test_usa_la_diaria_mas_nueva():
    runs = [corrida("2026-12-25T11:01:12Z", id=1), corrida("2026-12-25T15:00:00Z", id=2)]
    assert R.diaria(runs, NOMBRE, AHORA)["id"] == 2


@pytest.mark.parametrize("falla", [RuntimeError("502"), OSError("sin gh"), subprocess.TimeoutExpired("gh", 60), KeyError("jobs"),
                                   json.JSONDecodeError("x", "", 0)])
def test_si_no_se_puede_leer_el_historial_se_miden_todos(falla):
    def rota(ruta):
        raise falla
    assert R.listos("schedule", "o/r", NOMBRE, AHORA, rota)[0] == []
    assert R.listos("schedule", "o/r", None, AHORA, api([corrida(display_title=None)], [trabajo("A")]))[0] == []


# ── el flujo ──
def test_el_flujo_conecta_la_lista_con_el_filtro_y_no_depende_de_ella():
    d = yaml.safe_load(WF.read_text(encoding="utf-8"))
    p = d["jobs"]["process"]
    assert p["needs"] == "plan" and p["if"].replace(" ", "") == "${{!cancelled()}}", "si `plan` cae, se mide igual"
    assert d["jobs"]["plan"]["permissions"] == {"actions": "read", "checks": "read", "contents": "read"}
    filtro = next(s for s in p["steps"] if s.get("id") == "plan")
    assert filtro["env"]["YA_MEDIDO"] == "${{ contains(fromJson(needs.plan.outputs.listos || '[]'), matrix.volcano) }}"
    assert len(d["on"]["schedule"]) == 1, "el respaldo sigue existiendo"
    assert isinstance(p["strategy"]["matrix"]["volcano"], list) and len(p["strategy"]["matrix"]["volcano"]) == 42


@pytest.mark.parametrize("ya,pedido,corre", [("true", "", "false"), ("false", "", "true"), ("", "", "true"),
                                             ("false", "Otro", "false"), ("false", "Antuco", "true")])
def test_el_filtro_real_en_bash(tmp_path, ya, pedido, corre):
    d = yaml.safe_load(WF.read_text(encoding="utf-8"))
    run = next(s for s in d["jobs"]["process"]["steps"] if s.get("id") == "plan")["run"]
    run = run.replace("${{ matrix.volcano }}", "Antuco")
    assert "${{" not in run
    r = subprocess.run(["bash", "-c", "export GITHUB_OUTPUT=salida.txt; " + f"YA_MEDIDO='{ya}'; DISPATCH_VOLCANO='{pedido}'\n" + run],
                       cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    assert re.findall(r"correr=(\w+)", (tmp_path / "salida.txt").read_text(encoding="utf-8")) == [corre]


def test_cobertura_sabe_si_la_corrida_midio_algo(tmp_path):
    """Un respaldo que no repitió nada no deja artefactos: la cobertura usa la diaria en vez de caer en rojo."""
    def linea(v, c):
        return json.dumps({"name": f"process ({v})", "steps": [{"name": R.PASO_MEDIR, "conclusion": c}]})
    assert R.medidos([linea("A", "skipped"), linea("B", None), json.dumps({"name": "plan", "steps": []}), ""]) == 0
    assert R.medidos([linea("A", "skipped"), linea("B", "failure"), linea("C", "success")]) == 2
    f = tmp_path / "jobs.jsonl"
    f.write_text(linea("A", "skipped"), encoding="utf-8")
    r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "repetir_sombra_34.py"), "--medidos", str(f)],
                       capture_output=True, text=True)
    assert r.stdout.strip() == "0"
    nombres = [s.get("name") for s in yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["process"]["steps"]]
    assert R.PASO_MEDIR in nombres, "si el paso cambia de nombre, la cobertura diría que nadie midió"
    texto = COB.read_text(encoding="utf-8")
    assert "repetir_sombra_34.py --medidos jobs.jsonl" in texto
    assert texto.index("--medidos") < texto.index("gh run download")
