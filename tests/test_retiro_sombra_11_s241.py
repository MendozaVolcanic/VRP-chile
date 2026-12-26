# -*- coding: utf-8 -*-
"""S241 (aprobado por Nicolás el 2026-12-26): retiro de la sombra diaria de los 11 volcanes.

EL FENÓMENO (del sistema). La sombra medía las mismas pasadas que producción con el mismo detector: el método de MIROVA
rige en los tres sensores desde noviembre. Al apagarla hay tres maneras de romper algo en silencio, y eso vigila esto:
  R1 que el despacho de cron-job.org, que sigue llegando a las 11:40 UTC, vuelva a hacer algo o dé error;
  R2 que lo que partía al terminar ella (superficie caliente NHI y calor por sector) deje de rehacerse sin aviso;
  R3 que un despacho PARCIAL de la sombra de los preliminares, de la que ahora cuelgan, los dispare en ráfaga (USGS
     bloquea la cuenta con dos cargas a la vez, S231);
  R4 que algún vigilante siga esperando la corrida de una sombra apagada a propósito.

LAS DOS PREGUNTAS DEL INSTRUMENTO. Cada lectura lleva un control que da lo contrario sobre un flujo vivo.
"""
import re
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
WF = RAIZ / ".github" / "workflows"
CASCARA = "sombra-codigo-mirova.yml"
COLGADOS = ("laboratorio-nhi.yml", "sectores-laboratorio.yml")


def _wf(nombre):
    d = yaml.safe_load((WF / nombre).read_text(encoding="utf-8"))
    assert "on" in d and True not in d, f"{nombre}: 'on' entre comillas (A43)"
    return d


def _sin_comentarios(ruta):
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    return "\n".join(l for l in lineas if not l.lstrip().startswith(("#", "//")))


def test_r1_la_cascara_acepta_el_despacho_y_no_hace_nada():
    d = _wf(CASCARA)
    assert set(d["on"]) == {"workflow_dispatch"}, "sin cron ni workflow_run; se conserva el despacho externo"
    assert not (d["on"]["workflow_dispatch"] or {}).get("inputs")
    assert d["permissions"] == {}
    pasos = [p for j in d["jobs"].values() for p in j["steps"]]
    assert len(pasos) == 1 and "uses" not in pasos[0] and pasos[0]["run"].startswith("echo ")
    codigo = _sin_comentarios(WF / CASCARA)
    for prohibido in ("secrets", "run_pipeline", "git push", "EARTHDATA"):
        assert prohibido not in codigo, prohibido
        assert prohibido in _sin_comentarios(WF / "_archive" / CASCARA), f"control: {prohibido} estaba en el flujo real"


def test_r2_nadie_escucha_a_un_flujo_que_no_existe_o_no_corre_solo():
    """Todo `workflow_run` del repo nombra a un flujo vivo y con disparo automático o externo; ninguno a la cáscara."""
    nombres = {yaml.safe_load(p.read_text(encoding="utf-8")).get("name"): p.name for p in WF.glob("*.yml")}
    escuchan = {}
    for p in sorted(WF.glob("*.yml")):
        on = yaml.safe_load(p.read_text(encoding="utf-8")).get("on") or {}
        wr = on.get("workflow_run") if isinstance(on, dict) else None
        if isinstance(wr, dict):
            escuchan[p.name] = wr["workflows"]
    assert len(escuchan) >= 8, "control: el lector ve los flujos encadenados"
    huerfanos = {q: w for q, ws in escuchan.items() for w in ws if w not in nombres or nombres[w] == CASCARA}
    assert not huerfanos, huerfanos


@pytest.mark.parametrize("nombre", COLGADOS)
def test_r2_los_colgados_parten_tras_la_sombra_de_los_preliminares(nombre):
    d = _wf(nombre)
    assert d["on"]["workflow_run"] == {"workflows": [_wf("sombra-34.yml")["name"]], "types": ["completed"],
                                       "branches": ["main"]}
    assert d["on"]["schedule"], "conserva su cron de respaldo"


def _evalua(expr, evento, titulo, lista="success"):
    """Evalúa la condición `if` de un trabajo con el mismo significado que GitHub, para los términos que usa."""
    e = re.sub(r"^\$\{\{|\}\}$", "", expr.strip()).strip()
    e = e.replace("contains(github.event.workflow_run.display_title, 'PARCIAL')", str("PARCIAL" in titulo))
    e = e.replace("github.event_name", repr(evento)).replace("needs.lista.result", repr(lista))
    e = e.replace("cancelled()", "False").replace("||", " or ").replace("&&", " and ")
    e = re.sub(r"!(?!=)", " not ", e)
    assert not re.search(r"github|needs|contains", e), f"término sin traducir: {e}"
    return bool(eval(e))  # noqa: S307 (texto de un archivo del repo)


def test_r3_un_despacho_parcial_no_dispara_a_los_colgados():
    rn = _wf("sombra-34.yml")["run-name"]
    titulos = [t for t in re.findall(r"'([^']*)'", rn) if t.startswith("Sombra de los 34")]
    parcial, completo = titulos[0], titulos[-1]
    assert "PARCIAL" in parcial and "PARCIAL" not in completo
    for wf, primero in (("laboratorio-nhi.yml", "lista"), ("sectores-laboratorio.yml", "serie")):
        d = _wf(wf)
        cond = d["jobs"][primero]["if"]
        assert _evalua(cond, "workflow_run", completo) is True
        assert _evalua(cond, "workflow_run", parcial) is False
        assert _evalua(cond, "schedule", "") is True and _evalua(cond, "workflow_dispatch", "") is True
        # un grupo aparte: el parcial no puede desplazar a una corrida de verdad que espera
        assert "PARCIAL" in d["concurrency"]["group"] and "'-parcial'" in d["concurrency"]["group"]
    nhi = _wf("laboratorio-nhi.yml")["jobs"]
    assert nhi["serie"]["needs"] == "lista" and "if" not in nhi["serie"], "si `lista` se salta, `serie` también"
    for t in ("indice", "noche"):
        assert "lista" in nhi[t]["needs"], t
        assert _evalua(nhi[t]["if"], "workflow_run", parcial, lista="skipped") is False
        assert _evalua(nhi[t]["if"], "workflow_run", completo, lista="success") is True
        assert _evalua(nhi[t]["if"], "workflow_run", completo, lista="failure") is True, "como antes de S241"


def test_r4_ningun_vigilante_espera_a_la_sombra_retirada():
    for ruta in (WF / "nrt-monitor.yml", WF / "nrt-retry.yml", WF / "vigilancia-cadencia.yml", WF / "reproc-watchdog.yml",
                 RAIZ / "scripts" / "nrt_monitor_decision.js", RAIZ / "scripts" / "medir_cadencia_cron.py"):
        codigo = _sin_comentarios(ruta)
        assert "sombra-codigo-mirova" not in codigo and "Sombra codigo MIROVA" not in codigo, ruta.name
    assert "sombra-34.yml" in _sin_comentarios(WF / "nrt-monitor.yml"), "control: la de los preliminares sí se vigila"
