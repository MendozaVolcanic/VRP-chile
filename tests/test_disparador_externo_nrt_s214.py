# -*- coding: utf-8 -*-
"""S214 (auditoría integral S213, C-508, CONFIRMADO por el verificador limpio: experiments/_s213_audit/vc/VEREDICTO.md
en loop/activo, veredicto 508, y experiments/_s213_audit/c/INFORME.md).

EL FENÓMENO. El NRT de los 11 Tier A lo despacha un disparador externo (cron-job.org, `workflow_dispatch` de nrt.yml
cada hora a las hh:10 UTC, de 01:10 a 12:10): 12 por día, todos los días desde el 2026-11-01 (439 despachos de un
usuario contados en D:/vrp-trabajo/temporales/s214-vigilancia/c508/cadencia_despachos_salida.txt). Sin él, el NRT
vuelve al cron de GitHub, que en la ventana de la auditoría dio 2,5 corridas al día (21 % de lo esperado): las pasadas
nocturnas se procesan horas tarde, y el NRT sigue VERDE. Ningún vigilante lo veía: nrt-monitor sólo alerta con 3 fallas
seguidas, medir_cadencia_cron.py sólo cuenta `schedule`, el healthcheck mira datos de 48 h.

EL ARREGLO. `decidirDisparador` (scripts/nrt_monitor_decision.js) toma las 3 horas de despacho más recientes ya
vencidas (hh:10 más 20 min de tolerancia) y alerta si en ese tramo no hubo NINGÚN `workflow_dispatch` del NRT de un
usuario (los de un bot, como nrt-retry.yml, no cuentan: no prueban que el disparador externo viva). nrt-monitor.yml
(cada 6 h) abre o refresca el issue, y lo cierra cuando vuelve un despacho.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main `decidirDisparador` no existe y
el paso no está: las pruebas caen; las mutaciones están en D:/vrp-trabajo/temporales/s214-vigilancia/c508/.
(2) ¿Y si no hubiera nada que encontrar? Con la cadencia real (12 por día, a las hh:10:27) evaluada cada 10 min durante
tres días no alerta nunca (nulo, A110); en 36 días reales el mayor hueco dentro de la ventana fue 2 h, y la regla pide
3 horas seguidas sin despacho.

⚠️ S220 (auditoría S219, F2-204): «cada hora a las hh:10 UTC, de 01:10 a 12:10» quedó OBSOLETO desde el 2026-12-09
18:10 UTC: cron-job.org despacha las 24 h y `decidirDisparador` cuenta las 24 h (tests/test_vigilancia_cadencia_s220.py).
Los días de prueba de este archivo pasaron a 24 despachos; las pruebas que dependían de que las 13 a 00 UTC no
existieran se reescribieron con su motivo al lado. El texto de arriba se conserva (A113).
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
MONITOR = RAIZ / ".github" / "workflows" / "nrt-monitor.yml"
FMT = "%Y-%m-%dT%H:%M:%SZ"

if shutil.which("node") is None:
    pytest.skip("sin node", allow_module_level=True)


def decidir(runs, ahora):
    codigo = ("const {decidirDisparador} = require(%s); "
              "console.log(JSON.stringify(decidirDisparador(%s, Date.parse(%s))));") % (
        json.dumps(str(JS)), json.dumps(runs), json.dumps(ahora))
    out = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def corrida(creada, evento="workflow_dispatch", login="MendozaVolcanic", tipo="User"):
    # S231 (ronda 17, A-02): los despachos de cron-job.org son de main; desde entonces sólo main cuenta.
    return {"created_at": creada, "event": evento, "status": "completed", "conclusion": "success", "head_branch": "main",
            "triggering_actor": {"login": login, "type": tipo}, "actor": {"login": login, "type": tipo},
            "html_url": "https://x/" + creada}


def dia_normal(fecha):
    """Los despachos de un día como los reales: hh:10:27 UTC. S220: las 24 h (antes, de 01 a 12)."""
    return [corrida(f"{fecha}T{h:02d}:10:27Z") for h in range(24)]


def test_caso_real_cero_despachos_externos_alerta():
    """El disparador dejó de despachar el 5-dic: el 6-dic a las 12:40 sólo hay corridas del cron de GitHub y un
    despacho de nrt-retry (bot). Tiene que alertar."""
    runs = dia_normal("2026-12-04") + [
        corrida("2026-12-06T03:41:00Z", evento="schedule", login="MendozaVolcanic"),
        corrida("2026-12-06T09:02:00Z", evento="schedule", login="MendozaVolcanic"),
        corrida("2026-12-06T11:00:00Z", login="github-actions[bot]", tipo="Bot"),
    ]
    d = decidir(runs, "2026-12-06T12:40:00Z")
    assert d["accion"] == "alerta", d
    assert d["ultimo"] == "2026-12-04T23:10:27Z", d          # el issue dice desde cuándo calla (S220: 24 h)


def test_nulo_cadencia_real_tres_dias_no_alerta_nunca():
    """Cada 10 min durante tres días, viendo sólo los despachos ya creados a esa hora (una sola llamada a node)."""
    runs = dia_normal("2026-12-03") + dia_normal("2026-12-04") + dia_normal("2026-12-05") + dia_normal("2026-12-06")
    t, instantes = datetime(2026, 12, 4, 0, 0, tzinfo=timezone.utc), []
    while t < datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc):
        instantes.append(t.strftime(FMT))
        t += timedelta(minutes=10)
    # S220: con 24 despachos al día los datos no caben en la línea de comandos de Windows (32 k): van por stdin.
    codigo = ("const {decidirDisparador} = require(%s); const D = JSON.parse(require('fs').readFileSync(0, 'utf8')); "
              "console.log(JSON.stringify(D.instantes.map((a) => [a, decidirDisparador("
              "D.runs.filter((r) => r.created_at <= a), Date.parse(a))])));") % (json.dumps(str(JS)),)
    res = json.loads(subprocess.run(["node", "-e", codigo], input=json.dumps({"runs": runs, "instantes": instantes}),
                                    capture_output=True, text=True, check=True).stdout)
    assert len(res) == 432
    malas = [(a, d["motivo"]) for a, d in res if d["accion"] != "ok"]
    assert malas == [], malas[:5]


def test_un_hueco_de_dos_horas_no_alerta_y_tres_horas_si():
    """El peor hueco real (2 h, 2026-11-01) no alerta; tres despachos seguidos perdidos sí."""
    base = [r for r in dia_normal("2026-12-06") if r["created_at"][11:13] not in ("06", "07")]
    assert decidir(base, "2026-12-06T08:40:00Z")["accion"] == "ok"
    sin3 = [r for r in dia_normal("2026-12-06") if r["created_at"][11:13] not in ("06", "07", "08")]
    assert decidir([r for r in sin3 if r["created_at"] <= "2026-12-06T08:40:00Z"],
                   "2026-12-06T08:40:00Z")["accion"] == "alerta"
    # borde de la tolerancia: la ranura de las 08:10 vence a las 08:30
    assert decidir([r for r in sin3 if r["created_at"] <= "2026-12-06T08:29:00Z"],
                   "2026-12-06T08:29:00Z")["accion"] == "ok"


def test_de_tarde_mira_las_ultimas_tres_horas_y_no_las_de_la_manana():
    """S220: antes, de tarde (UTC) las 3 ranuras más recientes eran 10:10, 11:10 y 12:10, y un disparador muerto a las
    13:00 seguía «ok» hasta las 03:30 del día siguiente. Ahora son las tres horas anteriores."""
    hoy = [r for r in dia_normal("2026-12-06") if r["created_at"] <= "2026-12-06T18:30:00Z"]
    assert decidir(hoy, "2026-12-06T18:30:00Z")["accion"] == "ok"
    sin_tarde = [r for r in hoy if r["created_at"] < "2026-12-06T13:00:00Z"]
    assert decidir(sin_tarde, "2026-12-06T18:30:00Z")["accion"] == "alerta"


def test_un_despacho_de_bot_no_prueba_que_el_disparador_viva():
    runs = [corrida(f"2026-12-06T{h:02d}:10:27Z", login="github-actions[bot]", tipo="Bot") for h in range(1, 13)]
    assert decidir(runs, "2026-12-06T12:40:00Z")["accion"] == "alerta"


# ── el paso real de nrt-monitor.yml, con un `github` falso ───────────────────────────────────────────────────────

def _paso():
    d = yaml.safe_load(MONITOR.read_text(encoding="utf-8"))
    assert "on" in d and True not in d, "'on' entre comillas (A43)"
    pasos = [s for s in d["jobs"]["check"]["steps"] if "decidirDisparador" in str((s.get("with") or {}).get("script"))]
    assert len(pasos) == 1, "nrt-monitor no tiene el paso que vigila el disparador externo"
    return pasos[0]


_ARNES = r"""
const fs = require('fs');
const entrada = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const llamadas = [];
Date.now = () => Date.parse(entrada.ahora);
const github = { rest: {
  actions: { listWorkflowRuns: async (q) => { llamadas.push(['listWorkflowRuns', q]);
    if (entrada.error) throw new Error('api caida'); return { data: { workflow_runs: entrada.runs } }; } },
  issues: {
    listForRepo: async (q) => { llamadas.push(['listForRepo', q]); return { data: entrada.issues }; },
    create: async (q) => { llamadas.push(['create', q]); return { data: { number: 999 } }; },
    update: async (q) => { llamadas.push(['update', q]); return { data: {} }; },
    createComment: async (q) => { llamadas.push(['createComment', q]); return { data: {} }; },
  } } };
const core = { setFailed: (m) => llamadas.push(['setFailed', m]) };
const context = { repo: { owner: 'o', repo: 'r' } };
process.env.GITHUB_WORKSPACE = entrada.raiz;
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
new AsyncFunction('github', 'context', 'core', 'require', entrada.script)(github, context, core, require)
  .then(() => console.log(JSON.stringify(llamadas)))
  .catch((e) => { console.log(JSON.stringify(llamadas.concat([['excepcion', String(e)]]))); });
"""


def _correr_paso(tmp_path, runs, ahora, issues=(), error=False):
    ent = tmp_path / "entrada.json"
    ent.write_text(json.dumps({"runs": runs, "ahora": ahora, "issues": list(issues), "error": error,
                               "raiz": str(RAIZ), "script": _paso()["with"]["script"]}), encoding="utf-8")
    arnes = tmp_path / "arnes.js"
    arnes.write_text(_ARNES, encoding="utf-8")
    out = subprocess.run(["node", str(arnes), str(ent)], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])     # antes, lo que el paso imprime con console.log


TITULO = "NRT: el disparador externo no despacha"


def test_paso_real_sin_despachos_abre_issue(tmp_path):
    ll = _correr_paso(tmp_path, dia_normal("2026-12-04"), "2026-12-06T12:40:00Z")
    pedido = next(q for n, q in ll if n == "listWorkflowRuns")
    assert pedido["workflow_id"] == "nrt.yml" and pedido.get("event") == "workflow_dispatch", pedido
    creados = [q for n, q in ll if n == "create"]
    assert len(creados) == 1 and creados[0]["title"].startswith(TITULO), ll
    assert "nrt-alert" in creados[0]["labels"] and "2026-12-04T23:10:27Z" in creados[0]["body"], creados   # S220: 24 h


def test_paso_real_con_issue_abierto_refresca_sin_notificar(tmp_path):
    abierto = [{"number": 7, "title": TITULO}]
    ll = _correr_paso(tmp_path, dia_normal("2026-12-04"), "2026-12-06T12:40:00Z", issues=abierto)
    assert [n for n, _ in ll if n in ("create", "createComment")] == [], ll
    assert any(n == "update" and q["issue_number"] == 7 and "body" in q for n, q in ll), ll


def test_paso_real_nulo_sano_no_abre_nada(tmp_path):
    ll = _correr_paso(tmp_path, dia_normal("2026-12-06"), "2026-12-06T12:40:00Z")
    assert [n for n, _ in ll if n in ("create", "update", "createComment", "setFailed", "excepcion")] == [], ll


def test_paso_real_recuperado_cierra_el_issue(tmp_path):
    abierto = [{"number": 7, "title": TITULO}]
    ll = _correr_paso(tmp_path, dia_normal("2026-12-06"), "2026-12-06T12:40:00Z", issues=abierto)
    assert any(n == "update" and q.get("state") == "closed" and q["issue_number"] == 7 for n, q in ll), ll


def test_paso_real_sin_dato_no_es_verde(tmp_path):
    ll = _correr_paso(tmp_path, [], "2026-12-06T12:40:00Z", error=True)
    assert [n for n, _ in ll if n in ("create", "update", "createComment")] == [], ll
    assert any(n == "setFailed" for n, _ in ll), ll


def test_el_paso_corre_aunque_otro_falle():
    assert str(_paso().get("if", "")).startswith("always()")


# ── verificador limpio de #1209 ─────────────────────────────────────────────────────────────────────────────────
# Un despacho a mano de Nicolás sale con el mismo usuario que el disparador: no se distingue por el actor sino por el
# minuto. Los 432 despachos automáticos desde el 1-nov cayeron en el minuto 10 (segundos 10 a 39); los manuales, en los
# minutos 06, 19, 22, 27, 30, 39, 40, 52, 55 y 58 (D:/vrp-trabajo/temporales/s214-vigilancia/c508/minuto_real_salida.txt).

def test_un_despacho_manual_fuera_de_la_ventana_no_tapa_la_alerta():
    """Disparador muerto desde el 5-dic y un despacho a mano a las 15:00: antes daba ok ~10,5 h y cerraba el issue."""
    runs = dia_normal("2026-12-04") + [corrida("2026-12-06T15:00:12Z")]
    for ahora in ("2026-12-06T15:30:00Z", "2026-12-06T20:30:00Z", "2026-12-07T00:30:00Z"):
        assert decidir(runs, ahora)["accion"] == "alerta", ahora


def test_un_despacho_manual_dentro_de_la_ventana_tampoco():
    runs = dia_normal("2026-12-04") + [corrida("2026-12-06T04:22:40Z"), corrida("2026-12-06T05:15:00Z")]
    assert decidir(runs, "2026-12-06T05:40:00Z")["accion"] == "alerta"


def test_tolerancia_del_minuto_de_despacho():
    """Del minuto 10 al 14 cuenta (cron-job.org con hasta 4 min de atraso); desde el 15, no."""
    base = dia_normal("2026-12-04")
    assert decidir(base + [corrida("2026-12-06T05:14:59Z")], "2026-12-06T05:40:00Z")["accion"] == "ok"
    assert decidir(base + [corrida("2026-12-06T05:09:59Z")], "2026-12-06T05:40:00Z")["accion"] == "alerta"


def test_paso_real_un_manual_no_cierra_el_issue_como_recuperado(tmp_path):
    abierto = [{"number": 7, "title": TITULO}]
    ll = _correr_paso(tmp_path, dia_normal("2026-12-04") + [corrida("2026-12-06T15:00:12Z")], "2026-12-06T18:30:00Z",
                      issues=abierto)
    assert not any(n == "update" and q.get("state") == "closed" for n, q in ll), ll


def test_paso_real_busca_issues_abiertos_y_pide_bastantes_despachos(tmp_path):
    """Mutante M16 (`state: 'all'`): refrescaría un issue cerrado y nunca abriría uno nuevo. M15: con per_page chico,
    los despachos de hoy podrían no venir."""
    ll = _correr_paso(tmp_path, dia_normal("2026-12-04"), "2026-12-06T12:40:00Z")
    q = next(q for n, q in ll if n == "listForRepo")
    assert q["state"] == "open" and q["labels"] == "nrt-alert", q
    assert next(q for n, q in ll if n == "listWorkflowRuns")["per_page"] >= 36   # tres días de despachos


def test_nrt_monitor_puede_escribir_issues_y_leer_actions():
    """Mutante M23 (`issues: read`): el paso fallaría con 403 justo al alertar."""
    d = yaml.safe_load(MONITOR.read_text(encoding="utf-8"))
    permisos = dict(d.get("permissions") or {})
    permisos.update(d["jobs"]["check"].get("permissions") or {})
    assert permisos.get("issues") == "write" and permisos.get("actions") in ("read", "write"), permisos


def test_ni_el_cron_de_github_ni_el_minuto_10_fuera_de_hora_cuentan():
    """Mutantes M5 y M11 del rearmado: una corrida `schedule` que GitHub atrasa hasta el minuto 10 no prueba que el
    disparador viva. S220: la segunda mitad (un despacho a mano a las 15:12, fuera de las horas de despacho) ya no
    aplica, porque las 24 horas son horas de despacho; el minuto sigue separando lo manual (prueba de tolerancia)."""
    base = dia_normal("2026-12-04")
    assert decidir(base + [corrida("2026-12-06T05:10:30Z", evento="schedule")], "2026-12-06T05:40:00Z")["accion"] == "alerta"
    assert decidir(base + [corrida("2026-12-06T15:22:00Z")], "2026-12-06T15:40:00Z")["accion"] == "alerta"
