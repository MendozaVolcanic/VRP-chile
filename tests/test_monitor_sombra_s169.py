# -*- coding: utf-8 -*-
"""S169 (P3-09 de experiments/_s169/audit_patrones/f3/INFORME_F3.md, en loop/activo): alguien vigila la sombra.

POR QUÉ. Hasta S169 ningún monitor miraba `.github/workflows/sombra-codigo-mirova.yml`: ni nrt-monitor (sólo
nrt.yml), ni reproc-watchdog (sólo `reproc-*`), ni la medición de cadencia del cron. Un job rojo dejaba una X en
Actions y un cron que no llega no deja nada; sobre esas noches se decide si la vía «código MIROVA» pasa a
producción. Se extiende el mecanismo que ya abre issues para el NRT (nrt-monitor.yml, con la decisión pura en
scripts/nrt_monitor_decision.js): desde el 2026-11-03 15:00 UTC, si no hay una corrida programada verde de la sombra
en las últimas 26 h, se abre (o se refresca) un issue; con una verde se cierra.

Las dos preguntas del instrumento: si la decisión no mirara la edad, test_verde_vieja_alerta fallaría; si alertara
siempre, test_verde_reciente_no_alerta fallaría; si node no corriera, el subprocess cae en rojo, no en verde.

S241 (aprobado por Nicolás el 2026-12-26): esa sombra se retiró y nrt-monitor.yml ya no la mira (lo vigila
tests/test_retiro_sombra_11_s241.py). Estas pruebas siguen: decidirSombra es la regla de ausencia de la sombra de los
preliminares (decidirAusencia y decidirSombra34 la llaman).
"""
import json
import subprocess
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
JS = RAIZ / "scripts" / "nrt_monitor_decision.js"
MONITOR = RAIZ / ".github" / "workflows" / "nrt-monitor.yml"
sys.path.insert(0, str(RAIZ))


def decidir(runs, ahora):
    codigo = ("const {decidirSombra} = require(%s); "
              "console.log(JSON.stringify(decidirSombra(%s, Date.parse(%s))));") % (
        json.dumps(str(JS)), json.dumps(runs), json.dumps(ahora))
    out = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def corrida(creada, conclusion, evento="schedule", estado="completed"):
    return {"created_at": creada, "conclusion": conclusion, "event": evento, "status": estado, "head_branch": "main",
            "html_url": "https://x/" + creada}  # S217 (H1 de #1272): la corrida diaria es de main


def test_antes_de_la_primera_corrida_con_datos_no_decide():
    assert decidir([], "2026-11-03T12:30:00Z")["accion"] == "inactivo"


def test_verde_reciente_no_alerta():
    d = decidir([corrida("2026-11-05T15:00:00Z", "success")], "2026-11-05T18:30:00Z")
    assert d["accion"] == "ok", d


def test_verde_vieja_alerta():
    """La de hoy (15:00) falló: la última verde es de ayer a las 15:00, 27,5 h antes del chequeo de las 18:30."""
    runs = [corrida("2026-11-05T15:00:00Z", "failure"), corrida("2026-11-04T15:00:00Z", "success")]
    d = decidir(runs, "2026-11-05T18:30:00Z")
    assert d["accion"] == "alerta", d


def test_el_cron_que_no_llega_alerta():
    """Ninguna corrida: el workflow quedó desactivado o GitHub no entregó el evento."""
    d = decidir([corrida("2026-11-03T15:00:00Z", "success")], "2026-11-05T00:30:00Z")
    assert d["accion"] == "alerta", d
    assert decidir([], "2026-11-05T00:30:00Z")["accion"] == "alerta"


def test_una_corrida_en_curso_o_manual_no_cuenta_como_verde():
    """Un despacho a mano (medir, un solo volcán) no prueba que la corrida diaria completa salió."""
    runs = [corrida("2026-11-05T16:00:00Z", "success", evento="workflow_dispatch"),
            corrida("2026-11-05T15:00:00Z", None, estado="in_progress"),
            corrida("2026-11-04T12:00:00Z", "success")]
    # S169 ronda 2: con la de hoy en curso la respuesta es «pendiente» (VV169-04), nunca «ok»
    assert decidir(runs, "2026-11-05T18:30:00Z")["accion"] != "ok"


def test_la_verde_mas_nueva_manda_aunque_la_api_desordene():
    runs = [corrida("2026-11-03T15:00:00Z", "failure"), corrida("2026-11-05T15:00:00Z", "success"),
            corrida("2026-11-04T15:00:00Z", "failure")]
    d = decidir(runs, "2026-11-05T18:30:00Z")
    assert d["accion"] == "ok" and d["ultima_verde"]["created_at"] == "2026-11-05T15:00:00Z", d


def test_vv04_la_corrida_de_hoy_en_curso_es_pendiente():
    """GitHub retrasa el cron del minuto 0: a las 18:30 la de hoy puede seguir corriendo. No se alerta ni se cierra."""
    verde_ayer = corrida("2026-11-04T15:00:00Z", "success")
    for estado in ("in_progress", "queued"):
        d = decidir([corrida("2026-11-05T15:40:00Z", None, estado=estado), verde_ayer], "2026-11-05T18:30:00Z")
        assert d["accion"] == "pendiente", (estado, d)


def test_vv04_una_corrida_en_curso_vieja_no_tapa_la_alerta():
    """Más de 6 h en curso ya no es retraso: es una corrida colgada y la noche no está medida."""
    runs = [corrida("2026-11-05T11:00:00Z", None, estado="in_progress"), corrida("2026-11-04T09:00:00Z", "success")]
    assert decidir(runs, "2026-11-05T18:30:00Z")["accion"] == "alerta"
    # y una despachada a mano en curso tampoco cuenta como la diaria
    runs = [corrida("2026-11-05T17:00:00Z", None, evento="workflow_dispatch", estado="in_progress"),
            corrida("2026-11-04T15:00:00Z", "success")]
    assert decidir(runs, "2026-11-05T18:30:00Z")["accion"] == "alerta"


def test_vr2_05_frontera_de_6_h_exactas_ya_alerta():
    """Ronda 3: «menos de 6 h» es estricto. Una corrida en curso desde hace 6,0 h exactas ya no es retraso."""
    verde_vieja = corrida("2026-11-04T09:00:00Z", "success")
    en_curso = corrida("2026-11-05T12:30:00Z", None, estado="in_progress")
    assert decidir([en_curso, verde_vieja], "2026-11-05T18:30:00Z")["accion"] == "alerta"
    assert decidir([en_curso, verde_vieja], "2026-11-05T18:29:59Z")["accion"] == "pendiente"


def test_r_nrt_monitor_tiene_permiso_de_issues_y_de_actions():
    """Sin issues: write el paso cae con 403 el 2026-11-03; sin actions: read no puede listar las corridas."""
    d = yaml.safe_load(MONITOR.read_text(encoding="utf-8"))
    job = d["jobs"]["check"]
    permisos = dict(d.get("permissions") or {})
    permisos.update(job.get("permissions") or {})
    assert permisos.get("issues") == "write", permisos
    assert permisos.get("actions") in ("read", "write"), permisos
