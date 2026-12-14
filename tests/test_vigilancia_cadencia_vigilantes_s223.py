# -*- coding: utf-8 -*-
"""S223 (auditoría de la cadena de vigilancia del NRT y del sitio publicado): la vigilancia de cadencia mira también a
los vigilantes que nadie miraba y al despliegue del sitio.

EL FENÓMENO. Un vigilante que no corre no da error: calla. El 2026-12-13 el sitio quedó unos 40 minutos sirviendo
archivos vacíos tras despliegues verdes; de ahí nació `vigilancia-pages.yml`, pero a ella no la mira nadie, y sólo
corre después de un despliegue EXITOSO: si `pages-deploy.yml` falla una y otra vez (permiso de Pages, artefacto roto,
acción vencida), el sitio se congela con los datos de la última vez, la revisión se omite y ningún issue se abre. El
geólogo de turno ve el tablero de hace horas creyendo que está al día. Lo mismo con los vigilantes de cron propio que
dependen del cron de GitHub (entrega cerca del 22 % de los disparos, auditoría S219): `reproc-watchdog.yml`,
`vigilar-osf-mirova.yml`, `audit-weekly.yml` y las dos vigilancias de la guardia K. Si dejan de correr, sus issues
no se abren nunca y el silencio se lee como «todo bien».

EL ARREGLO. Se suman a `VIGILADOS_CADENCIA` (regla de AUSENCIA `decidirCadencia`, la de S220, que corre al terminar
cada corrida del NRT). Para el despliegue del sitio no basta con que el workflow corra: tiene que terminar VERDE
(`conclusiones: ['success']`); una corrida roja del despliegue es justo la falla que se busca. Cada ventana sale de
las corridas REALES de los últimos 30 días (nulo A110): con ella, la regla no habría alertado nunca en ese tramo, y un
corte simulado de las corridas sí alerta.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Contra origin/main estos workflows no están en la lista y `decidirCadencia`
cuenta un despliegue rojo como corrida: estas pruebas caen. (2) Nulo: con la cadencia sana de cada vigilado ninguna
alerta (prueba de abajo y simulación sobre 30 días reales descrita en el PR).
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
JS = RAIZ / "scripts" / "nrt_monitor_decision.js"
GUIA = RAIZ / "docs" / "audit_s142" / "CRON_EXTERNO_PASO_A_PASO.md"

if shutil.which("node") is None:
    pytest.skip("sin node", allow_module_level=True)


def _js(expr):
    codigo = "const M = require(%s); console.log(JSON.stringify(%s));" % (json.dumps(str(JS)), expr)
    return json.loads(subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout)


def corrida(creada, evento="workflow_run", rama="main", status="completed", conclusion="success"):
    return {"created_at": creada, "event": evento, "head_branch": rama, "status": status, "conclusion": conclusion,
            "html_url": "https://x/" + creada}


def cadencia(runs, ahora, v):
    return _js("M.decidirCadencia(%s, Date.parse(%s), %s.maxHoras, %s.eventos, undefined, %s.conclusiones)"
               % (json.dumps(runs), json.dumps(ahora), json.dumps(v), json.dumps(v), json.dumps(v)))


def vigilados():
    return {x["wf"]: x for x in _js("M.VIGILADOS_CADENCIA")}


# ── (1) el despliegue del sitio cuenta sólo si terminó verde ─────────────────────────────────────────────────────

def test_despliegue_rojo_seguido_alerta_aunque_corra():
    v = vigilados()["pages-deploy.yml"]
    assert v["conclusiones"] == ["success"], v
    ahora = "2026-12-13T20:00:00Z"
    verde_viejo = corrida("2026-12-13T08:00:00Z")
    rojas = [corrida(f"2026-12-13T{h:02d}:12:00Z", conclusion="failure") for h in range(9, 20)]
    d = cadencia([verde_viejo] + rojas, ahora, v)
    assert d["accion"] == "alerta" and "2026-12-13T08:00:00Z" in d["motivo"], d
    reciente = corrida("2026-12-13T19:12:00Z")
    assert cadencia([verde_viejo] + rojas + [reciente], ahora, v)["accion"] == "ok"


def test_el_despliegue_cuenta_todos_sus_disparos():
    """pages-deploy corre por workflow_run del NRT, su cron de 2 h, push a frontend/ y despacho de sync-mirova-csv."""
    v = vigilados()["pages-deploy.yml"]
    for ev in ("workflow_run", "schedule", "push", "workflow_dispatch"):
        assert ev in v["eventos"], (ev, v)


def test_sin_conclusiones_rige_la_regla_de_s220():
    """Para los demás vigilados una roja sigue contando como corrida (la falla tiene su propio aviso)."""
    v = {"maxHoras": 26, "eventos": None, "conclusiones": None}
    ahora = "2026-12-11T12:00:00Z"
    assert cadencia([corrida("2026-12-11T04:40:00Z", "schedule", conclusion="failure")], ahora, v)["accion"] == "ok"
    assert cadencia([corrida("2026-12-11T04:40:00Z", "schedule", conclusion="cancelled")], ahora, v)["accion"] == "alerta"


def test_el_titulo_del_despliegue_dice_verde():
    v = vigilados()["pages-deploy.yml"]
    assert _js("M.tituloCadencia(%s)" % json.dumps(v)) == f"Cadencia: pages-deploy.yml sin corrida verde en {v['maxHoras']} h"
    # los títulos de S220 no cambian (hay issues e instrucciones que los citan)
    assert _js("M.tituloCadencia({wf: 'nrt-healthcheck.yml', maxHoras: 26})") == \
        "Cadencia: nrt-healthcheck.yml sin corrida en 26 h"


# ── (2) los vigilantes que nadie miraba ──────────────────────────────────────────────────────────────────────────

NUEVOS = ("pages-deploy.yml", "vigilancia-pages.yml", "reproc-watchdog.yml", "vigilar-osf-mirova.yml",
          "audit-weekly.yml", "vigilancia-guardia-modis.yml", "vigilancia-guardia-viirs.yml")


def test_los_vigilantes_sin_vigilante_entran_a_la_lista():
    v = vigilados()
    for wf in NUEVOS:
        assert wf in v, wf
        assert (RAIZ / ".github" / "workflows" / wf).exists(), wf
        assert v[wf]["que"], wf


def test_eventos_de_cada_nuevo_son_los_de_su_disparo():
    v = vigilados()
    assert set(v["vigilancia-pages.yml"]["eventos"]) == {"workflow_run", "workflow_dispatch"}
    for wf in ("vigilancia-guardia-modis.yml", "vigilancia-guardia-viirs.yml"):
        assert set(v[wf]["eventos"]) == {"workflow_run", "schedule", "workflow_dispatch"}, wf
    for wf in ("reproc-watchdog.yml", "vigilar-osf-mirova.yml", "audit-weekly.yml"):
        assert v[wf].get("eventos") in (None, ["schedule", "workflow_dispatch"]), wf


def test_la_guia_nombra_los_issues_nuevos():
    texto = GUIA.read_text(encoding="utf-8")
    for wf, v in vigilados().items():
        assert _js("M.tituloCadencia(%s)" % json.dumps(v)) in texto, wf
    assert "\u2014" not in texto and "\u2013" not in texto


# ── (3) la revisión del sitio corre también tras los despliegues que despacha el bot ────────────────────────────────
#
# Medido en la API de GitHub el 2026-12-14 (corridas de pages-deploy.yml y vigilancia-pages.yml desde el 2026-12-13
# 21:40 UTC): cada hora el NRT termina, arranca un despliegue por workflow_run y, minuto y medio después,
# sync-mirova-csv.yml despacha otro con el token del workflow (triggering_actor github-actions[bot]); el grupo `pages`
# cancela el primero. El que queda en el sitio es el del bot, y un despliegue disparado por el token del workflow no
# genera evento workflow_run: de 4 despliegues verdes del bot (23:25, 00:25, 01:17 y 02:16 UTC) ninguno tuvo revisión;
# la revisión sólo corrió tras el push de las 22:09 y el cron de las 22:20, y tras los cancelados se omitió. Arreglo:
# el despliegue del bot despacha él mismo la revisión con su número de corrida (workflow_dispatch sí crea corridas con
# el token del workflow: es como sync-mirova-csv despacha el despliegue).

import yaml  # noqa: E402

PAGES = RAIZ / ".github" / "workflows" / "pages-deploy.yml"


def _yml(p):
    d = yaml.safe_load(p.read_text(encoding="utf-8"))
    d["on"] = d.get("on", d.get(True))
    return d


def _job_revision():
    jobs = _yml(PAGES)["jobs"]
    hits = [(n, j) for n, j in jobs.items()
            if any("gh workflow run vigilancia-pages.yml" in (s.get("run") or "") for s in j.get("steps", []))]
    assert len(hits) == 1, "pages-deploy.yml no despacha la revisión del sitio"
    return hits[0]


def test_el_despliegue_del_bot_despacha_su_revision():
    nombre, job = _job_revision()
    assert job["needs"] == "deploy", job
    cond = str(job.get("if", ""))
    assert "github.triggering_actor == 'github-actions[bot]'" in cond, cond
    paso = next(s for s in job["steps"] if "gh workflow run vigilancia-pages.yml" in (s.get("run") or ""))
    assert "corrida=${{ github.run_id }}" in paso["run"].replace("\"", ""), paso["run"]
    assert "--ref main" in paso["run"], paso["run"]


def test_el_despacho_tiene_solo_el_permiso_que_necesita_y_no_pinta_rojo_el_despliegue():
    nombre, job = _job_revision()
    assert job["permissions"] == {"actions": "write"}, job.get("permissions")
    assert job.get("continue-on-error") is True or all(s.get("continue-on-error") is True for s in job["steps"])
    # el resto del despliegue no gana permisos
    d = _yml(PAGES)
    assert d["permissions"] == {"contents": "read", "pages": "write", "id-token": "write"}, d["permissions"]
    for n, j in d["jobs"].items():
        if n != nombre:
            assert "permissions" not in j, n


def test_la_revision_acepta_el_numero_de_corrida_por_despacho():
    d = _yml(RAIZ / ".github" / "workflows" / "vigilancia-pages.yml")
    assert "corrida" in (d["on"]["workflow_dispatch"] or {}).get("inputs", {}), d["on"]


# ── (4) control positivo del paso real (arnés de S220, GitHub simulado, sin tocar producción) ───────────────────────

def test_paso_real_despliegue_rojo_abre_el_issue_verde(tmp_path):
    from test_vigilancia_cadencia_s220 import AHORA, SANOS, VIGILANCIA, _correr
    rojas = [corrida(f"2026-12-11T{h:02d}:25:00Z", "workflow_dispatch", conclusion="failure") for h in range(6, 13)]
    runs = dict(SANOS, **{"pages-deploy.yml": [corrida("2026-12-11T05:25:00Z")] + rojas})
    ll = _correr(tmp_path, VIGILANCIA, "vigilarCadencia", runs, AHORA)
    creados = [q for n, q in ll if n == "create"]
    assert [c["title"] for c in creados] == ["Cadencia: pages-deploy.yml sin corrida verde en 4 h"], ll
    assert "nrt-alert" in creados[0]["labels"] and "2026-12-11T05:25:00Z" in creados[0]["body"], creados
