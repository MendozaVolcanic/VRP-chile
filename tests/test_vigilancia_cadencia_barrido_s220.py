# -*- coding: utf-8 -*-
"""S220 (arreglo menor 4): la vigilancia de cadencia también mira el barrido semanal de records NRT a Standard.

POR QUÉ. `barrido-nrt-standard.yml` corre los miércoles a las 21:17 UTC con el cron de GitHub, que en las dos semanas
medidas por la auditoría S219 entregó cerca del 22 % de los disparos programados del repositorio. Si el disparo del
miércoles no llega, los records provisorios (NRT) de más de 8 días quedan así para siempre y nada lo dice: ni una X
roja ni un issue. En la semana medida, los tres cron semanales del repo sí llegaron (1 de 1 cada uno), con 5,4 a 14,6 h
de atraso (`02b_salida.txt` de la auditoría S219, columnas «serv» y «max»).

QUÉ EXIGE. (1) `barrido-nrt-standard.yml` en `VIGILADOS_CADENCIA` con 192 h (una semana más 24 h: tolera ese atraso
y un reproceso largo, no la pérdida de un miércoles). (2) Un despacho en seco (sólo lista; es el valor por defecto a
mano) no cuenta como corrida: la API no entrega los inputs de una corrida, así que el workflow se nombra con
`run-name` «(en seco)» y `vigilarCadencia` descarta esas corridas. (3) El paso a paso de cron-job.org nombra el issue
que se abriría.

LAS DOS PREGUNTAS DEL INSTRUMENTO. ¿Puede dar rojo? Sí: contra main (con #1302) el barrido no está en la lista, un
miércoles perdido no alerta nunca y una corrida en seco cuenta. Nulo (A110): miércoles servidos con hasta 17,4 h de
atraso (el mayor atraso diario medido por la auditoría) y corridas de hasta 5 h, evaluados cada 10 min durante 4
semanas: nunca alerta.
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
WF = RAIZ / ".github" / "workflows" / "barrido-nrt-standard.yml"
GUIA = RAIZ / "docs" / "audit_s142" / "CRON_EXTERNO_PASO_A_PASO.md"
FMT = "%Y-%m-%dT%H:%M:%SZ"
BARRIDO = "barrido-nrt-standard.yml"


def _node(codigo, datos=None):
    if shutil.which("node") is None:
        pytest.skip("node no disponible")
    # los datos van por stdin: en Windows la línea de comandos tiene tope de largo
    pre = "const D = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n" if datos is not None else ""
    out = subprocess.run(["node", "-e", pre + codigo], input=json.dumps(datos) if datos is not None else "",
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def _req():
    return "const M = require(%s);" % json.dumps(str(JS))


def _vigilado():
    vs = [v for v in _node(_req() + "console.log(JSON.stringify(M.VIGILADOS_CADENCIA));") if v["wf"] == BARRIDO]
    assert len(vs) == 1, "el barrido semanal no está en VIGILADOS_CADENCIA"
    return vs[0]


def corrida(creada, evento="schedule", titulo="Barrido NRT a Standard", status="completed", conclusion="success"):
    return {"created_at": creada, "event": evento, "head_branch": "main", "status": status, "conclusion": conclusion,
            "display_title": titulo, "html_url": "https://github.com/x/y/actions/runs/1"}


def test_barrido_vigilado_una_semana_mas_24_h_sin_contar_el_seco():
    v = _vigilado()
    assert v["maxHoras"] == 7 * 24 + 24
    assert v["excluirTitulo"] == "(en seco)"


def test_run_name_marca_solo_el_despacho_en_seco():
    d = yaml.safe_load(WF.read_text(encoding="utf-8"))
    assert "on" in d and True not in d, "'on' entre comillas (A43)"
    rn = d["run-name"]
    assert "github.event_name == 'workflow_dispatch' && inputs.en_seco" in rn
    assert "'Barrido NRT a Standard (en seco)'" in rn and "|| 'Barrido NRT a Standard'" in rn
    assert d["on"]["workflow_dispatch"]["inputs"]["en_seco"]["default"] is True


def _evaluar(runs, ahora):
    return _node(_req() + "const v = M.VIGILADOS_CADENCIA.find((x) => x.wf === %s);"
                 "const runs = D.runs.filter((r) => !v.excluirTitulo || !r.display_title.includes(v.excluirTitulo));"
                 "console.log(JSON.stringify(M.decidirCadencia(runs, Date.parse(D.ahora), v.maxHoras, v.eventos)));"
                 % json.dumps(BARRIDO), {"runs": runs, "ahora": ahora})


def test_miercoles_perdido_alerta_y_atrasado_no():
    ultima = corrida("2026-12-16T21:17:30Z")
    # el miércoles siguiente (23-dic) no llega: a las 192 h de la última, alerta
    assert _evaluar([ultima], "2026-12-24T21:00:00Z")["accion"] == "ok"
    assert _evaluar([ultima], "2026-12-24T21:30:00Z")["accion"] == "alerta"
    # llega con 17 h de atraso: nunca alerta
    assert _evaluar([ultima, corrida("2026-12-24T14:20:00Z")], "2026-12-24T21:30:00Z")["accion"] == "ok"


def test_un_despacho_en_seco_no_tapa_un_miercoles_perdido(tmp_path):
    """Paso real (vigilarCadencia con una API falsa): la única corrida de la semana es un despacho en seco."""
    datos = {"ahora": "2026-12-24T22:00:00Z", "runs": [
        corrida("2026-12-23T10:00:00Z", evento="workflow_dispatch", titulo="Barrido NRT a Standard (en seco)"),
        corrida("2026-12-16T21:17:30Z")]}
    got = _node(_req() + r"""
const creados = [];
const github = { rest: {
  actions: { listWorkflowRuns: async ({ workflow_id }) => ({ data: { workflow_runs: workflow_id === %s ? D.runs : [] } }) },
  issues: { listForRepo: async () => ({ data: [] }), create: async (q) => { creados.push(q); },
            update: async () => {}, createComment: async () => {} } } };
const v = M.VIGILADOS_CADENCIA.filter((x) => x.wf === %s);
M.vigilarCadencia(github, 'o', 'r', v, Date.parse(D.ahora)).then(() => console.log(JSON.stringify(creados)));
""" % (json.dumps(BARRIDO), json.dumps(BARRIDO)), datos)
    assert len(got) == 1 and BARRIDO in got[0]["title"], got
    # control: el mismo despacho sin «(en seco)» (un despacho en serio, p. ej. de cron-job.org) sí cuenta
    datos["runs"][0]["display_title"] = "Barrido NRT a Standard"
    got2 = _node(_req() + r"""
const creados = [];
const github = { rest: {
  actions: { listWorkflowRuns: async () => ({ data: { workflow_runs: D.runs } }) },
  issues: { listForRepo: async () => ({ data: [] }), create: async (q) => { creados.push(q); },
            update: async () => {}, createComment: async () => {} } } };
const v = M.VIGILADOS_CADENCIA.filter((x) => x.wf === %s);
M.vigilarCadencia(github, 'o', 'r', v, Date.parse(D.ahora)).then(() => console.log(JSON.stringify(creados)));
""" % json.dumps(BARRIDO), datos)
    assert got2 == [], got2


def test_nulo_cuatro_semanas_con_atraso_y_corridas_largas_no_alerta():
    """Miércoles 21:17 con atrasos de 0 a 17,4 h y corridas de hasta 5 h (8 en paralelo, 80 min por trabajo)."""
    atrasos_h = [0.0, 17.4, 3.0, 14.6, 0.5]
    runs = []
    for i, atraso in enumerate(atrasos_h):
        creada = datetime(2026, 12, 2, 21, 17, tzinfo=timezone.utc) + timedelta(weeks=i, hours=atraso)
        runs.append({"creada": creada.strftime(FMT), "fin": (creada + timedelta(hours=5)).strftime(FMT)})
    instantes, t = [], datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc)
    while t < datetime(2027, 1, 7, 0, 0, tzinfo=timezone.utc):
        instantes.append(t.strftime(FMT))
        t += timedelta(minutes=10)
    malas = _node(_req() + r"""
const v = M.VIGILADOS_CADENCIA.find((x) => x.wf === %s);
const malas = [];
for (const a of D.instantes) {
  const runs = D.runs.filter((r) => r.creada <= a).map((r) => ({ created_at: r.creada, event: 'schedule',
    head_branch: 'main', display_title: 'Barrido NRT a Standard', status: r.fin <= a ? 'completed' : 'in_progress',
    conclusion: r.fin <= a ? 'success' : null }));
  const d = M.decidirCadencia(runs, Date.parse(a), v.maxHoras, v.eventos);
  if (d.accion === 'alerta') malas.push([a, d.motivo]);
}
console.log(JSON.stringify(malas));
""" % json.dumps(BARRIDO), {"runs": runs, "instantes": instantes})
    assert malas == [], malas[:3]


def test_la_guia_nombra_el_issue_del_barrido_y_el_trabajo_opcional():
    texto = GUIA.read_text(encoding="utf-8")
    titulo = _node(_req() + "console.log(JSON.stringify(M.tituloCadencia(M.VIGILADOS_CADENCIA.find("
                   "(x) => x.wf === %s))));" % json.dumps(BARRIDO))
    assert titulo in texto
    assert f"https://api.github.com/repos/MendozaVolcanic/VRP-chile/actions/workflows/{BARRIDO}/dispatches" in texto
    assert '"en_seco":false' in texto.replace(" ", "")
