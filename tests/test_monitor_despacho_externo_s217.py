# -*- coding: utf-8 -*-
"""S217: la vigilancia de ausencia de las sombras cuenta la corrida diaria que despacha cron-job.org.

POR QUÉ. Desde el 2026-12-09 las sombras (sombra-34.yml a las 11:00 UTC y sombra-codigo-mirova.yml a las 11:40 UTC) las
dispara cron-job.org por `workflow_dispatch`, porque el cron de GitHub las entregaba hasta 15 h tarde (la programada
de las 13:07 del 9-dic llegó el 10-dic a las 04:01). La regla de ausencia (decidirSombra en
scripts/nrt_monitor_decision.js) sólo contaba `schedule`, así que el 2026-12-10 los issues #1266 y #1267 («sin corrida
verde en 26 h») siguieron abiertos con verdes despachadas a las 11:01 y 11:40. Una alarma falsa permanente enseña a
ignorarla, y el día que la sombra de verdad deje de correr nadie lo verá.

La razón por la que no contaba el despacho sigue en pie: uno a mano con un volcán, `medir` o fechas no prueba que la
corrida diaria completa salió. Por eso cada sombra pone, con `run-name`, otro título a la corrida parcial, y la regla
cuenta un despacho sólo si su título (`display_title`) es igual al nombre del workflow (`name`): la corrida completa,
la despache cron-job.org o una persona sin parámetros. Si alguien cambia el nombre sin el `run-name`, los despachos
dejan de contar y la alarma se ve (nunca un verde falso).

Las dos preguntas del instrumento: si la regla contara sólo `schedule`, test_despacho_completo_verde_da_ok falla
(línea base roja del 2026-12-10); si contara cualquier despacho, test_despacho_parcial_no_cuenta falla.
"""
import json
import re
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
JS = RAIZ / "scripts" / "nrt_monitor_decision.js"
WFS = RAIZ / ".github" / "workflows"
MONITOR = WFS / "nrt-monitor.yml"
NOMBRE_34 = "Sombra de los 34 (vias codigo MIROVA, volcanes fuera del NRT)"
NOMBRE_11 = "Sombra codigo MIROVA (vias V750, V375 y MODIS, 11 Tier A)"


def _node(expr):
    codigo = "const M = require(%s); console.log(JSON.stringify(%s));" % (json.dumps(str(JS)), expr)
    out = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def sombra(runs, ahora):
    return _node("M.decidirSombra(%s, Date.parse(%s))" % (json.dumps(runs), json.dumps(ahora)))


def ausencia(runs, ahora, alta=None):
    return _node("M.decidirAusencia(%s, Date.parse(%s), M.SOMBRA_34_DESDE, %s)"
                 % (json.dumps(runs), json.dumps(ahora), json.dumps(alta)))


def corrida(creada, conclusion, evento="workflow_dispatch", estado="completed", nombre=NOMBRE_34, titulo=None):
    return {"created_at": creada, "conclusion": conclusion, "event": evento, "status": estado, "name": nombre,
            "display_title": nombre if titulo is None else titulo, "html_url": "https://x/" + creada}


PARCIAL = "Sombra de los 34 PARCIAL (despacho con volcan, medir o fechas: no cuenta como la corrida diaria)"


# ------------------------------------------------------------------------------------------- la regla (función pura)
def test_despacho_completo_verde_da_ok():
    """El caso del 2026-12-10: verde despachada a las 11:01, la programada de las 04:01 en rojo, chequeo a las 13:05."""
    runs = [corrida("2026-12-10T11:01:18Z", "success"),
            corrida("2026-12-10T04:01:57Z", "failure", evento="schedule"),
            corrida("2026-12-08T23:59:15Z", "success", evento="schedule")]
    for decidir in (sombra, ausencia):
        d = decidir(runs, "2026-12-10T13:05:00Z")
        assert d["accion"] == "ok", d
        assert d["ultima_verde"]["created_at"] == "2026-12-10T11:01:18Z", d


def test_despacho_parcial_no_cuenta():
    """Un volcán, medir o fechas: su título no es el nombre del workflow y no prueba la corrida diaria."""
    runs = [corrida("2026-12-10T11:01:18Z", "success", titulo=PARCIAL),
            corrida("2026-12-08T23:59:15Z", "success", evento="schedule")]
    for decidir in (sombra, ausencia):
        assert decidir(runs, "2026-12-10T13:05:00Z")["accion"] == "alerta"


def test_despacho_sin_titulo_o_sin_nombre_no_cuenta():
    """Sin los dos campos no se sabe si fue completo: no cuenta (la alarma se ve, nunca un verde falso)."""
    for falta in ("name", "display_title"):
        r = corrida("2026-12-10T11:01:18Z", "success")
        del r[falta]
        assert sombra([r], "2026-12-10T13:05:00Z")["accion"] == "alerta", falta
    r = corrida("2026-12-10T11:01:18Z", "success", nombre="", titulo="")
    assert sombra([r], "2026-12-10T13:05:00Z")["accion"] == "alerta"
    # sin ninguno de los dos (como las corridas de las pruebas S169 y S172): tampoco
    r = corrida("2026-12-10T11:01:18Z", "success")
    del r["name"], r["display_title"]
    assert sombra([r], "2026-12-10T13:05:00Z")["accion"] == "alerta"


def test_solo_despachos_rojos_no_cierran():
    runs = [corrida("2026-12-10T11:01:18Z", "failure"), corrida("2026-12-10T09:00:00Z", "timed_out"),
            corrida("2026-12-10T08:00:00Z", "cancelled")]
    for decidir in (sombra, ausencia):
        assert decidir(runs, "2026-12-10T13:05:00Z")["accion"] == "alerta"


def test_sin_corridas_no_cierra():
    for decidir in (sombra, ausencia):
        assert decidir([], "2026-12-10T13:05:00Z")["accion"] == "alerta"


@pytest.mark.parametrize("evento", ["push", "pull_request", "workflow_run", "repository_dispatch", "", None])
def test_otros_eventos_no_cuentan(evento):
    """Las sombras sólo se disparan por schedule y workflow_dispatch; cualquier otro evento no es la corrida diaria."""
    r = corrida("2026-12-10T11:01:18Z", "success", evento=evento)
    assert sombra([r], "2026-12-10T13:05:00Z")["accion"] == "alerta"


def test_la_programada_sigue_contando_aunque_no_traiga_titulo():
    """Las pruebas viejas (S169, S172) arman corridas `schedule` sin name ni display_title: siguen valiendo."""
    r = {"created_at": "2026-12-10T11:01:18Z", "conclusion": "success", "event": "schedule", "status": "completed"}
    assert sombra([r], "2026-12-10T13:05:00Z")["accion"] == "ok"


def test_despacho_completo_viejo_alerta():
    """La edad manda igual que con la programada: 26 h exactas todavía es ok, un segundo más alerta."""
    runs = [corrida("2026-12-09T11:01:18Z", "success")]
    assert sombra(runs, "2026-12-10T13:01:18Z")["accion"] == "ok"
    assert sombra(runs, "2026-12-10T13:01:19Z")["accion"] == "alerta"


def test_despacho_completo_en_curso_es_pendiente_y_el_parcial_no():
    verde_vieja = corrida("2026-12-08T23:59:15Z", "success", evento="schedule")
    en_curso = corrida("2026-12-10T11:01:18Z", None, estado="in_progress")
    assert sombra([en_curso, verde_vieja], "2026-12-10T13:05:00Z")["accion"] == "pendiente"
    parcial = corrida("2026-12-10T11:01:18Z", None, estado="in_progress", titulo=PARCIAL)
    assert sombra([parcial, verde_vieja], "2026-12-10T13:05:00Z")["accion"] == "alerta"
    push = corrida("2026-12-10T11:01:18Z", None, estado="in_progress", evento="push")
    assert sombra([push, verde_vieja], "2026-12-10T13:05:00Z")["accion"] == "alerta"


def test_el_motivo_no_dice_programada():
    """El issue y el cierre citan el motivo: ya no puede decir «programada» si la verde fue despachada."""
    d = sombra([corrida("2026-12-10T11:01:18Z", "success")], "2026-12-10T13:05:00Z")
    assert "corrida programada" not in d["motivo"] and "workflow_dispatch" in d["motivo"], d["motivo"]
    d = sombra([corrida("2026-12-08T11:01:18Z", "success")], "2026-12-10T13:05:00Z")
    assert "corrida programada" not in d["motivo"], d["motivo"]
    assert "corrida programada" not in sombra([], "2026-12-10T13:05:00Z")["motivo"]


# ------------------------------------------------------------------------- el contrato con los workflows (run-name)
@pytest.mark.parametrize("archivo,nombre", [("sombra-34.yml", NOMBRE_34), ("sombra-codigo-mirova.yml", NOMBRE_11)])
def test_run_name_marca_el_despacho_parcial(archivo, nombre):
    """La rama completa del `run-name` es, letra por letra, el `name` del workflow (si no, el despacho de cron-job.org
    deja de contar); la parcial es distinta; y el `run-name` mira cada input del despacho (uno nuevo sin marcar podría
    hacer pasar una corrida parcial por completa)."""
    d = yaml.safe_load((WFS / archivo).read_text(encoding="utf-8"))
    assert "on" in d and True not in d, "'on' entre comillas (A43)"
    assert d["name"] == nombre
    rn = d.get("run-name")
    assert isinstance(rn, str) and rn.startswith("${{") and rn.rstrip().endswith("}}"), rn
    literales = re.findall(r"'([^']*)'", rn)
    assert literales[-1] == d["name"], (literales[-1], d["name"])
    parciales = [x for x in literales if x.startswith(d["name"].split(" (")[0]) and x != d["name"]]
    assert len(parciales) == 1 and "PARCIAL" in parciales[0], literales
    assert "github.event_name == 'workflow_dispatch'" in rn
    entradas = set((d["on"]["workflow_dispatch"] or {}).get("inputs") or {})
    assert entradas == {"volcano", "medir", "start", "end"}, entradas
    for e in entradas:
        assert re.search(r"github\.event\.inputs\.%s\b" % e, rn), e
    # medir es booleano: se compara como texto para que true y 'true' den lo mismo
    assert "format('{0}', github.event.inputs.medir) == 'true'" in rn


def test_la_vigilancia_de_los_34_no_tiene_inputs():
    """vigilancia-sombra-34.yml no tiene parámetros: todo despacho suyo es completo y su título es su nombre."""
    d = yaml.safe_load((WFS / "vigilancia-sombra-34.yml").read_text(encoding="utf-8"))
    assert not (d["on"]["workflow_dispatch"] or {}).get("inputs")
    assert "run-name" not in d


# ------------------------------------------------------------------------------------------- los textos del monitor
def test_los_issues_de_las_sombras_nombran_al_disparador_externo():
    pasos = yaml.safe_load(MONITOR.read_text(encoding="utf-8"))["jobs"]["check"]["steps"]
    scripts = [str((p.get("with") or {}).get("script", "")) for p in pasos]
    for clave in ("decidirSombra(", "decidirAusencia("):
        s = next(x for x in scripts if clave in x)
        assert "cron-job.org" in s, clave
        assert "no entrego el evento `schedule`?" not in s and "no entrego el evento `schedule`, o" not in s, clave
