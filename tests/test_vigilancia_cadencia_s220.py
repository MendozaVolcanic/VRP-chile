# -*- coding: utf-8 -*-
"""S220 (auditoría S219, hallazgos F2-203, F2-204 y F2-205, confirmados por el verificador; aprobado por Nicolás el
2026-12-11: los tres workflows pasan a disparo externo en cron-job.org y se vigilan las 24 h).

EL FENÓMENO. El cron de GitHub entrega cerca del 22 % de los disparos programados del repositorio. Tres workflows con
hora dependían sólo de él y nadie avisaba si no corrían: `nrt-monitor.yml` (el que vigila al NRT, las sombras y el
disparador externo), `nrt-healthcheck.yml` (el único aviso por datos viejos, satélite callado y token por vencer) y
`swir-diario.yml` (la capa SWIR de día; el 2026-12-11 su cron de las 04:40 UTC no llegó en todo el día). Además, el
vigilante del disparador externo del NRT sólo contaba las horas 01 a 12 UTC, aunque cron-job.org despacha las 24 h
desde el 2026-12-09 18:10 UTC: si el disparador moría a las 13:00, la alerta llegaba unas 14,5 h después.

EL ARREGLO.
(1) `decidirDisparador` cuenta las 24 horas.
(2) `decidirCadencia` es una regla de AUSENCIA: alerta si el workflow no tiene una corrida terminada (verde o roja: la
    roja ya tiene su propio aviso) en la rama main en sus últimas `maxHoras`. Cuenta `schedule` Y `workflow_dispatch`
    (lección S217: contar sólo `schedule` da falsa alarma cuando el disparo llega desde cron-job.org).
(3) La corre `vigilancia-cadencia.yml`, que NO tiene cron: la dispara `workflow_run` al terminar cada corrida de
    `nrt.yml` (unas 24 al día por cron-job.org, más las del cron de GitHub). Si cron-job.org muere, el NRT sigue
    corriendo con el cron de GitHub y la vigilancia con él. A ella la vigila `nrt-monitor.yml` con la misma regla
    (un renombre de `nrt.yml` corta el `workflow_run` en silencio).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Contra origin/main `decidirCadencia`, `vigilarCadencia` y
`vigilancia-cadencia.yml` no existen y el disparador ignora las 13 a 00 UTC: estas pruebas caen. (2) Con la cadencia sana (despachos a su hora) evaluada
cada 10 min durante tres días, ni el disparador ni la cadencia alertan nunca (nulo, A110). La salida roja y las
mutaciones quedaron en la carpeta de trabajo de la sesión S220, fuera del repositorio.
"""
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
JS = RAIZ / "scripts" / "nrt_monitor_decision.js"
WFS = RAIZ / ".github" / "workflows"
VIGILANCIA = WFS / "vigilancia-cadencia.yml"
MONITOR = WFS / "nrt-monitor.yml"
GUIA = RAIZ / "docs" / "audit_s142" / "CRON_EXTERNO_PASO_A_PASO.md"
FMT = "%Y-%m-%dT%H:%M:%SZ"
TRES = ("nrt-monitor.yml", "nrt-healthcheck.yml", "swir-diario.yml")
# S220, arreglo menor 4: el barrido semanal NRT a Standard también se vigila (sin trabajo externo obligatorio; sus
# pruebas propias en tests/test_vigilancia_cadencia_barrido_s220.py).
VIGILADOS = TRES + ("barrido-nrt-standard.yml",)
# S223 (auditoría de vigilantes): también el despliegue del sitio y los vigilantes que nadie miraba (pruebas propias en
# tests/test_vigilancia_cadencia_vigilantes_s223.py).
VIGILADOS = VIGILADOS + ("pages-deploy.yml", "vigilancia-pages.yml", "reproc-watchdog.yml", "vigilar-osf-mirova.yml",
                         "audit-weekly.yml", "aviso-protegidas.yml")   # S241
# S231: la serie diaria del laboratorio NHI (pruebas propias en tests/test_vigilancia_laboratorio_nhi_s231.py).
VIGILADOS = VIGILADOS + ("laboratorio-nhi.yml",)
VIGILADOS = VIGILADOS + ("cobertura-sombra-34.yml",)      # S235: el insumo de la alarma de pasadas perdidas
VIGILADOS = VIGILADOS + ("barrido-huecos.yml",)           # S235, ronda 18 de Codex (A-04)
VIGILADOS = VIGILADOS + ("controles-datos.yml",)          # S236
# S243: pruebas propias en tests/test_sync_comparacion_sectores_vigilados_s243.py.
VIGILADOS = VIGILADOS + ("sync-mirova-csv.yml", "comparacion-via-k.yml", "sectores-laboratorio.yml")

if shutil.which("node") is None:
    pytest.skip("sin node", allow_module_level=True)


def _node(codigo, datos=None):
    """Los datos grandes van por stdin (`D` en el código): en Windows la línea de comandos tiene tope de 32 k."""
    if datos is not None:
        codigo = "const D = JSON.parse(require('fs').readFileSync(0, 'utf8')); " + codigo
    return json.loads(subprocess.run(["node", "-e", codigo], input=None if datos is None else json.dumps(datos),
                                     capture_output=True, text=True, check=True).stdout)


def _js(expr):
    return _node("const M = require(%s); console.log(JSON.stringify(%s));" % (json.dumps(str(JS)), expr))


def corrida(creada, evento="workflow_dispatch", rama="main", status="completed", conclusion="success"):
    return {"created_at": creada, "event": evento, "head_branch": rama, "status": status, "conclusion": conclusion,
            "triggering_actor": {"login": "MendozaVolcanic", "type": "User"},
            "actor": {"login": "MendozaVolcanic", "type": "User"}, "html_url": "https://x/" + creada}


# ── (1) el disparador externo del NRT cuenta las 24 horas ───────────────────────────────────────────────────────

def dia_24h(fecha):
    """Los 24 despachos de un día como los reales desde el 2026-12-09 18:10 UTC: hh:10:28 (API de GitHub)."""
    return [corrida(f"{fecha}T{h:02d}:10:28Z") for h in range(24)]


def disparador(runs, ahora):
    return _js("M.decidirDisparador(%s, Date.parse(%s))" % (json.dumps(runs), json.dumps(ahora)))


def test_disparador_muerto_a_las_13_alerta_antes_de_las_16():
    """F2-204: el disparador muere a las 13:00 UTC. Con el modelo de 01 a 12, las tres últimas ranuras vencidas eran
    10:10, 11:10 y 12:10 y la decisión era `ok` hasta las 03:30 del día siguiente."""
    runs = dia_24h("2026-12-10") + [r for r in dia_24h("2026-12-11") if r["created_at"] < "2026-12-11T13:00:00Z"]
    assert disparador(runs, "2026-12-11T15:40:00Z")["accion"] == "alerta"
    assert disparador(runs, "2026-12-11T20:30:00Z")["accion"] == "alerta"


def test_disparador_nulo_24h_tres_dias_no_alerta_nunca():
    runs = dia_24h("2026-12-08") + dia_24h("2026-12-09") + dia_24h("2026-12-10") + dia_24h("2026-12-11")
    t, instantes = datetime(2026, 12, 9, 0, 0, tzinfo=timezone.utc), []
    while t < datetime(2026, 12, 12, 0, 0, tzinfo=timezone.utc):
        instantes.append(t.strftime(FMT))
        t += timedelta(minutes=10)
    res = _node(("const M = require(%s); console.log(JSON.stringify(D.instantes.map((a) => [a, "
                 "M.decidirDisparador(D.runs.filter((r) => r.created_at <= a), Date.parse(a)).accion])));") % (
        json.dumps(str(JS)),), {"runs": runs, "instantes": instantes})
    assert len(res) == 432
    assert [a for a, acc in res if acc != "ok"] == []


def test_disparador_hueco_de_dos_horas_de_tarde_no_alerta_y_tres_si():
    base = [r for r in dia_24h("2026-12-11") if r["created_at"][11:13] not in ("16", "17")]
    assert disparador([r for r in base if r["created_at"] <= "2026-12-11T18:40:00Z"],
                      "2026-12-11T18:40:00Z")["accion"] == "ok"
    sin3 = [r for r in dia_24h("2026-12-11") if r["created_at"][11:13] not in ("16", "17", "18")]
    assert disparador([r for r in sin3 if r["created_at"] <= "2026-12-11T18:40:00Z"],
                      "2026-12-11T18:40:00Z")["accion"] == "alerta"


def test_el_issue_del_disparador_no_repite_el_horario_viejo():
    texto = MONITOR.read_text(encoding="utf-8")
    assert "de 01:10 a 12:10" not in texto


# ── (2) regla de ausencia de los tres workflows ──────────────────────────────────────────────────────────────────

def cadencia(runs, ahora, max_horas, eventos=None):
    ev = "undefined" if eventos is None else json.dumps(eventos)
    return _js("M.decidirCadencia(%s, Date.parse(%s), %s, %s)" % (json.dumps(runs), json.dumps(ahora), max_horas, ev))


def test_cuenta_el_despacho_externo_y_no_solo_schedule():
    """Lección S217: con sólo `workflow_dispatch` (cron-job.org) dentro de la ventana, no hay alerta."""
    assert cadencia([corrida("2026-12-11T04:40:12Z")], "2026-12-11T20:00:00Z", 26)["accion"] == "ok"
    assert cadencia([corrida("2026-12-11T04:40:12Z", evento="schedule")], "2026-12-11T20:00:00Z", 26)["accion"] == "ok"


def test_sin_corrida_en_la_ventana_alerta_y_dice_la_ultima():
    d = cadencia([corrida("2026-12-10T06:48:00Z")], "2026-12-11T12:04:00Z", 26)
    assert d["accion"] == "alerta" and "2026-12-10T06:48:00Z" in d["motivo"], d
    assert cadencia([], "2026-12-11T12:04:00Z", 26)["accion"] == "alerta"


def test_borde_de_la_ventana():
    runs = [corrida("2026-12-11T00:30:00Z")]
    assert cadencia(runs, "2026-12-11T08:30:00Z", 8)["accion"] == "ok"
    assert cadencia(runs, "2026-12-11T08:31:00Z", 8)["accion"] == "alerta"


def test_roja_cuenta_como_corrida_pero_cancelada_y_startup_failure_no():
    """La roja tiene su propio aviso (correo de Actions, issue de SWIR); acá se vigila que el disparo llegue."""
    ahora = "2026-12-11T12:00:00Z"
    assert cadencia([corrida("2026-12-11T04:40:00Z", conclusion="failure")], ahora, 26)["accion"] == "ok"
    assert cadencia([corrida("2026-12-11T04:40:00Z", conclusion="cancelled")], ahora, 26)["accion"] == "alerta"
    assert cadencia([corrida("2026-12-11T04:40:00Z", conclusion="startup_failure")], ahora, 26)["accion"] == "alerta"


def test_otra_rama_u_otro_evento_no_cuentan():
    ahora = "2026-12-11T12:00:00Z"
    assert cadencia([corrida("2026-12-11T04:40:00Z", rama="loop/activo")], ahora, 26)["accion"] == "alerta"
    assert cadencia([corrida("2026-12-11T04:40:00Z", evento="push")], ahora, 26)["accion"] == "alerta"
    assert cadencia([corrida("2026-12-11T04:40:00Z", evento="workflow_run")], ahora, 26)["accion"] == "alerta"
    assert cadencia([corrida("2026-12-11T04:40:00Z", evento="workflow_run")], ahora, 26,
                    eventos=["workflow_run", "workflow_dispatch"])["accion"] == "ok"


def test_corrida_en_curso_reciente_es_pendiente_y_colgada_no():
    viejo = [corrida("2026-12-10T04:40:00Z")]
    en_curso = corrida("2026-12-11T11:30:00Z", status="in_progress", conclusion=None)
    assert cadencia(viejo + [en_curso], "2026-12-11T12:00:00Z", 26)["accion"] == "pendiente"
    assert cadencia(viejo + [en_curso], "2026-12-11T14:00:00Z", 26)["accion"] == "alerta"


def test_los_tres_workflows_estan_vigilados_con_su_ventana():
    v = {x["wf"]: x for x in _js("M.VIGILADOS_CADENCIA")}
    assert set(v) == set(VIGILADOS), v
    assert v["barrido-nrt-standard.yml"]["maxHoras"] == 192           # semanal, más 24 h
    assert v["nrt-monitor.yml"]["maxHoras"] == 8                     # cada 6 h, más 2 h
    assert v["nrt-healthcheck.yml"]["maxHoras"] == 26                # diario, más 2 h
    assert v["swir-diario.yml"]["maxHoras"] == 26
    m = _js("M.VIGILADOS_DEL_MONITOR")
    assert [x["wf"] for x in m] == ["vigilancia-cadencia.yml"], m
    assert "workflow_run" in m[0]["eventos"], m
    # Verificador de #1302 (mutación M11 sobreviviente): una corrida del NRT por hora más 2 h. Con 30 h, un renombre de
    # nrt.yml dejaría a la vigilancia callada más de un día sin aviso.
    assert m[0]["maxHoras"] == 3, m


def test_nulo_cadencia_sana_tres_dias_no_alerta_nunca():
    """Cada workflow despachado a su hora (monitor 00:30, 06:30, 12:30, 18:30; healthcheck 12:00; SWIR 04:40, que
    puede durar hasta 90 min), evaluado cada 10 min durante tres días: nunca alerta."""
    dias = ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]
    runs = {
        "nrt-monitor.yml": [corrida(f"{d}T{h:02d}:30:20Z") for d in dias for h in (0, 6, 12, 18)],
        "nrt-healthcheck.yml": [corrida(f"{d}T12:00:20Z") for d in dias],
        "swir-diario.yml": [corrida(f"{d}T04:40:20Z") for d in dias],
        "barrido-nrt-standard.yml": [corrida("2026-12-02T21:17:30Z", "schedule"),
                                     corrida("2026-12-09T21:17:30Z", "schedule")],
        # S223: el despliegue del sitio y su revisión cada hora; los vigilantes con su cadencia real más lenta.
        "pages-deploy.yml": [corrida(f"{d}T{h:02d}:25:00Z") for d in dias for h in range(24)],
        "vigilancia-pages.yml": [corrida(f"{d}T{h:02d}:45:00Z", "workflow_run") for d in dias for h in range(24)],
        "reproc-watchdog.yml": [corrida(f"{d}T20:20:00Z", "schedule") for d in dias],
        "aviso-protegidas.yml": [corrida(f"{d}T12:10:00Z", "workflow_run") for d in dias],      # S241
        "vigilar-osf-mirova.yml": [corrida("2026-12-03T12:34:00Z", "schedule"), corrida("2026-12-10T00:53:00Z", "schedule")],
        "audit-weekly.yml": [corrida("2026-11-30T22:05:00Z", "schedule"), corrida("2026-12-07T22:35:00Z", "schedule")],
        # S231: tras la sombra de los preliminares (S241), por workflow_run.
        "laboratorio-nhi.yml": [corrida(f"{d}T12:10:00Z", "workflow_run") for d in dias],
        "cobertura-sombra-34.yml": [corrida(f"{d}T12:02:00Z", "workflow_run") for d in dias],   # S235
        "barrido-huecos.yml": [corrida("2026-12-07T02:04:44Z", "schedule")],                    # S235
        "controles-datos.yml": [corrida("2026-12-07T22:45:00Z", "workflow_run")],               # S236
        "sync-mirova-csv.yml": [corrida(f"{d}T{h:02d}:20:00Z", "workflow_run") for d in dias for h in range(24)],  # S243
        "comparacion-via-k.yml": [corrida(f"{d}T12:10:00Z", "workflow_run") for d in dias],
        "sectores-laboratorio.yml": [corrida(f"{d}T12:10:00Z", "workflow_run") for d in dias],
    }
    t, instantes = datetime(2026, 12, 9, 0, 0, tzinfo=timezone.utc), []
    while t < datetime(2026, 12, 12, 0, 0, tzinfo=timezone.utc):
        instantes.append(t.strftime(FMT))
        t += timedelta(minutes=10)
    malas = _node(("const M = require(%s); const malas = []; for (const v of M.VIGILADOS_CADENCIA) "
                   "for (const a of D.instantes) { const d = M.decidirCadencia(D.runs[v.wf].filter((r) => "
                   "r.created_at <= a), Date.parse(a), v.maxHoras, v.eventos, undefined, v.conclusiones); if (d.accion !== 'ok') "
                   "malas.push([v.wf, a, d.accion]); } console.log(JSON.stringify(malas));") % (json.dumps(str(JS)),),
                  {"runs": runs, "instantes": instantes})
    assert malas == [], malas[:5]


# ── (3) el workflow que la corre, y la vigilancia de él en nrt-monitor ─────────────────────────────────────────────

def _yml(p):
    d = yaml.safe_load(p.read_text(encoding="utf-8"))
    assert "on" in d and True not in d, f"'on' entre comillas en {p.name} (A43)"
    return d


def test_los_tres_aceptan_workflow_dispatch_sin_inputs_obligatorios():
    for wf in TRES:
        d = _yml(WFS / wf)
        assert "workflow_dispatch" in d["on"], wf
        inputs = (d["on"]["workflow_dispatch"] or {}).get("inputs") or {}
        assert not any(i.get("required") for i in inputs.values()), (wf, inputs)


def test_vigilancia_cadencia_la_dispara_el_nrt_y_no_el_cron():
    d = _yml(VIGILANCIA)
    nombre_nrt = _yml(WFS / "nrt.yml")["name"]
    wr = d["on"]["workflow_run"]
    assert wr["workflows"] == [nombre_nrt] and wr["types"] == ["completed"] and wr["branches"] == ["main"], wr
    assert "workflow_dispatch" in d["on"]
    assert "schedule" not in d["on"], "sin cron: el cron de GitHub es justo lo que está degradado"
    job = next(iter(d["jobs"].values()))
    permisos = dict(d.get("permissions") or {})
    permisos.update(job.get("permissions") or {})
    # Exactos, no mínimos (verificador de #1302, mutación M8 sobreviviente): la vigilancia sólo lee corridas y escribe
    # issues; un `contents: write` le daría permiso de empujar a main sin necesitarlo.
    assert permisos == {"contents": "read", "issues": "write", "actions": "read"}, permisos


def _paso(path, simbolo):
    d = _yml(path)
    pasos = [s for j in d["jobs"].values() for s in j["steps"]
             if simbolo in str((s.get("with") or {}).get("script"))]
    assert len(pasos) == 1, f"{path.name} no tiene un paso que use {simbolo}"
    return pasos[0]


_ARNES = r"""
const fs = require('fs');
const entrada = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const llamadas = [];
Date.now = () => Date.parse(entrada.ahora);
const github = { rest: {
  actions: { listWorkflowRuns: async (q) => { llamadas.push(['listWorkflowRuns', q]);
    if (entrada.error) throw new Error('api caida'); return { data: { workflow_runs: entrada.runs[q.workflow_id] || [] } }; } },
  issues: {
    listForRepo: async (q) => { llamadas.push(['listForRepo', q]); return { data: entrada.issues }; },
    create: async (q) => { llamadas.push(['create', q]); return { data: { number: 999 } }; },
    update: async (q) => { llamadas.push(['update', q]); return { data: {} }; },
    createComment: async (q) => { llamadas.push(['createComment', q]); return { data: {} }; },
  } } };
const core = { setFailed: (m) => llamadas.push(['setFailed', m]) };
const context = { repo: { owner: 'o', repo: 'r' } };
process.env.GITHUB_WORKSPACE = entrada.raiz;
console.log = () => {};
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
new AsyncFunction('github', 'context', 'core', 'require', entrada.script)(github, context, core, require)
  .then(() => process.stdout.write(JSON.stringify(llamadas)))
  .catch((e) => { process.stdout.write(JSON.stringify(llamadas.concat([['excepcion', String(e)]]))); });
"""


def _correr(tmp_path, path, simbolo, runs, ahora, issues=(), error=False):
    ent = tmp_path / "entrada.json"
    ent.write_text(json.dumps({"runs": runs, "ahora": ahora, "issues": list(issues), "error": error,
                               "raiz": str(RAIZ), "script": _paso(path, simbolo)["with"]["script"]}),
                   encoding="utf-8")
    arnes = tmp_path / "arnes.js"
    arnes.write_text(_ARNES, encoding="utf-8")
    out = subprocess.run(["node", str(arnes), str(ent)], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(out.stdout)


SANOS = {
    "nrt-monitor.yml": [corrida("2026-12-11T06:30:20Z")],
    "nrt-healthcheck.yml": [corrida("2026-12-11T12:00:20Z")],
    "swir-diario.yml": [corrida("2026-12-11T04:40:20Z")],
    "barrido-nrt-standard.yml": [corrida("2026-12-09T21:17:30Z", "schedule")],
    "pages-deploy.yml": [corrida("2026-12-11T12:25:00Z")],
    "vigilancia-pages.yml": [corrida("2026-12-11T12:27:00Z", "workflow_run")],
    "reproc-watchdog.yml": [corrida("2026-12-11T03:32:00Z", "schedule")],
    "vigilar-osf-mirova.yml": [corrida("2026-12-10T00:53:07Z", "schedule")],
    "audit-weekly.yml": [corrida("2026-12-07T22:35:24Z", "schedule")],
    "aviso-protegidas.yml": [corrida("2026-12-11T12:10:00Z", "workflow_run")],
    "laboratorio-nhi.yml": [corrida("2026-12-11T12:10:00Z", "workflow_run")],
    "cobertura-sombra-34.yml": [corrida("2026-12-11T12:02:00Z", "workflow_run")],
    "barrido-huecos.yml": [corrida("2026-12-07T02:04:44Z", "schedule")],
    "controles-datos.yml": [corrida("2026-12-07T22:45:00Z", "workflow_run")],               # S236
    "sync-mirova-csv.yml": [corrida("2026-12-11T12:20:00Z", "workflow_run")],               # S243
    "comparacion-via-k.yml": [corrida("2026-12-11T12:10:00Z", "workflow_run")],
    "sectores-laboratorio.yml": [corrida("2026-12-11T12:10:00Z", "workflow_run")],
}
AHORA = "2026-12-11T13:10:00Z"


def test_paso_real_swir_ausente_abre_un_issue_solo_para_swir(tmp_path):
    """Línea base roja del 2026-12-11: SWIR sin corrida desde el despacho a mano del 10-dic 06:48."""
    runs = dict(SANOS, **{"swir-diario.yml": [corrida("2026-12-10T06:48:00Z")]})
    ll = _correr(tmp_path, VIGILANCIA, "vigilarCadencia", runs, AHORA)
    pedidos = sorted(q["workflow_id"] for n, q in ll if n == "listWorkflowRuns")
    assert pedidos == sorted(VIGILADOS), pedidos
    creados = [q for n, q in ll if n == "create"]
    assert len(creados) == 1 and "swir-diario.yml" in creados[0]["title"], creados
    assert "nrt-alert" in creados[0]["labels"] and "2026-12-10T06:48:00Z" in creados[0]["body"], creados


def test_paso_real_sano_no_abre_nada(tmp_path):
    ll = _correr(tmp_path, VIGILANCIA, "vigilarCadencia", SANOS, AHORA)
    assert [n for n, _ in ll if n in ("create", "update", "createComment", "setFailed", "excepcion")] == [], ll


def test_paso_real_refresca_sin_notificar_y_cierra_al_recuperar(tmp_path):
    runs = dict(SANOS, **{"nrt-healthcheck.yml": [corrida("2026-12-09T23:00:00Z")]})
    titulo = _js("M.tituloCadencia({wf: 'nrt-healthcheck.yml', maxHoras: 26})")
    ll = _correr(tmp_path, VIGILANCIA, "vigilarCadencia", runs, AHORA, issues=[{"number": 7, "title": titulo}])
    assert [n for n, _ in ll if n in ("create", "createComment")] == [], ll
    assert any(n == "update" and q["issue_number"] == 7 and "body" in q for n, q in ll), ll
    ll = _correr(tmp_path, VIGILANCIA, "vigilarCadencia", SANOS, AHORA, issues=[{"number": 7, "title": titulo}])
    assert any(n == "update" and q.get("state") == "closed" and q["issue_number"] == 7 for n, q in ll), ll


def test_paso_real_sin_dato_no_es_verde(tmp_path):
    ll = _correr(tmp_path, VIGILANCIA, "vigilarCadencia", {}, AHORA, error=True)
    assert [n for n, _ in ll if n in ("create", "update", "createComment")] == [], ll
    assert any(n == "setFailed" for n, _ in ll), ll


def test_paso_real_busca_solo_issues_abiertos_con_su_etiqueta(tmp_path):
    runs = dict(SANOS, **{"swir-diario.yml": []})
    ll = _correr(tmp_path, VIGILANCIA, "vigilarCadencia", runs, AHORA)
    q = next(q for n, q in ll if n == "listForRepo")
    assert q["state"] == "open" and q["labels"] == "nrt-alert", q


def test_nrt_monitor_vigila_a_la_vigilancia(tmp_path):
    paso = _paso(MONITOR, "VIGILADOS_DEL_MONITOR")
    assert str(paso.get("if", "")).startswith("always()")
    ll = _correr(tmp_path, MONITOR, "VIGILADOS_DEL_MONITOR", {"vigilancia-cadencia.yml": []}, AHORA)
    assert [q["workflow_id"] for n, q in ll if n == "listWorkflowRuns"] == ["vigilancia-cadencia.yml"], ll
    creados = [q for n, q in ll if n == "create"]
    assert len(creados) == 1 and "vigilancia-cadencia.yml" in creados[0]["title"], ll
    sano = {"vigilancia-cadencia.yml": [corrida("2026-12-11T12:12:00Z", evento="workflow_run")]}
    ll = _correr(tmp_path, MONITOR, "VIGILADOS_DEL_MONITOR", sano, AHORA)
    assert [n for n, _ in ll if n == "create"] == [], ll


# ── (4) el paso a paso para crear los trabajos de cron-job.org ─────────────────────────────────────────────────────

def test_la_guia_trae_los_tres_trabajos_y_el_aviso_del_header():
    texto = GUIA.read_text(encoding="utf-8")
    for wf in TRES:
        assert f"https://api.github.com/repos/MendozaVolcanic/VRP-chile/actions/workflows/{wf}/dispatches" in texto, wf
    assert "2028-03-10" in texto and "X-GitHub-Api-Version" in texto
    assert "\u2014" not in texto and "\u2013" not in texto      # sin guiones largos ni medios


def test_la_guia_dice_el_orden_y_los_issues_que_se_abren_si_no():
    """Verificador de #1302: crear los trabajos de cron-job.org ANTES de que la vigilancia empiece a contar, y si no,
    qué issue se abre (título exacto) y cómo se cierra solo."""
    texto = GUIA.read_text(encoding="utf-8")
    for v in _js("M.VIGILADOS_CADENCIA.concat(M.VIGILADOS_DEL_MONITOR)"):
        assert _js("M.tituloCadencia(%s)" % json.dumps(v)) in texto, v["wf"]
    assert "Antes de mergear" in texto and "se cierra solo" in texto


def test_el_pr_no_deja_rutas_locales_en_el_repositorio():
    """Repo público (lección S218): la evidencia se describe en texto, no con rutas del disco de la sesión. La ruta
    se arma por partes para que esta misma prueba no se encuentre a sí misma."""
    import re
    ruta = re.compile("vrp-trabajo" + r"[/\\]+temporales[/\\]+s2(19|20)")
    for p in (JS, VIGILANCIA, GUIA, Path(__file__)):
        assert not ruta.search(p.read_text(encoding="utf-8")), p.name
