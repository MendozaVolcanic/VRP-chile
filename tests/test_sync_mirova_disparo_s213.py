# -*- coding: utf-8 -*-
"""Guard S213 (VA-02 y C-510 de la auditoría integral S213): la referencia de MIROVA se refresca tras cada NRT,
y el sync no puede quedarse colgado con el grupo `push-main` tomado.

POR QUÉ. El tablero compara cada pasada nuestra con la copia de la referencia de MIROVA que trae
`.github/workflows/sync-mirova-csv.yml`. Su cron promete «cada hora», pero GitHub se salta los disparos
programados: entre 2026-11-04 y 2026-12-06 hubo 98 corridas por `schedule` en 32,3 días (3,0 al día contra 24),
con huecos de mediana 7,8 h y máximo 26,5 h (`gh run list --workflow sync-mirova-csv.yml --limit 100`, medido el
2026-12-06; el verificador VA de S213 midió 7 corridas en 47 h). Con la copia atrasada, el tablero dice «sin
publicación de MIROVA» en pasadas que MIROVA ya publicó (3 de 5 tarjetas el 2026-12-06, Chillán 2,04 MW).
El NRT sí corre a tiempo porque lo despacha un servicio externo, así que el sync se cuelga de él con
`workflow_run`. Como el sitio lo publica `pages-deploy.yml`, que arranca al terminar el mismo NRT (antes de que el
sync empuje), el sync despacha el deploy cuando empujó algo; si no, la copia nueva espera al deploy siguiente.

Además (C-510) el sync comparte `group: push-main` con el NRT y no tenía `timeout-minutes` ni `--max-time` en sus
`curl`: un `curl` colgado retenía el grupo hasta el tope de 6 h de GitHub y el push del NRT quedaba en cola.

Contrato que vigila:
1. `on.workflow_run` sobre el nombre EXACTO de `nrt.yml` (derivado, no copiado), `types: [completed]`, rama main;
   el `schedule` y el `workflow_dispatch` siguen.
2. El job tiene `timeout-minutes` acotado.
3. Todo `curl` del workflow y de `scripts/sync_mirova_csv.sh` (que es el que baja los CSV) lleva `--max-time`;
   el barrido tiene que encontrar los dos `curl` de los CSV, para no dar verde por no ver nada.
4. Tras un push, el sync despacha `pages-deploy.yml` (con `actions: write`), sólo si empujó.
"""
import io
import os
import re

import pytest
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WF = os.path.join(ROOT, ".github", "workflows", "sync-mirova-csv.yml")
NRT = os.path.join(ROOT, ".github", "workflows", "nrt.yml")
SH = os.path.join(ROOT, "scripts", "sync_mirova_csv.sh")


def _leer(ruta):
    with io.open(ruta, encoding="utf-8") as fh:
        return fh.read()


@pytest.fixture(scope="module")
def wf():
    return yaml.safe_load(_leer(WF))


def _disparos(wf):
    on = wf.get("on")
    assert isinstance(on, dict), "la clave `on` no parsea como mapa (¿Norway problem, A43?)"
    return on


def test_disparo_workflow_run_tras_el_nrt(wf):
    nombre_nrt = yaml.safe_load(_leer(NRT))["name"]
    wr = _disparos(wf).get("workflow_run")
    assert wr, "falta el disparo workflow_run: sin él el sync depende del cron que GitHub se salta (VA-02)"
    assert nombre_nrt in (wr.get("workflows") or []), (
        f"workflow_run debe nombrar exactamente al NRT ({nombre_nrt!r}); un nombre distinto no dispara nunca")
    assert "completed" in (wr.get("types") or []), "el sync corre al terminar el NRT, con cualquier resultado"
    assert "main" in (wr.get("branches") or []), "sólo las corridas del NRT sobre main"


def test_conserva_schedule_y_dispatch(wf):
    on = _disparos(wf)
    assert on.get("schedule"), "el cron se conserva como red de seguridad fuera de la ventana del NRT"
    assert "workflow_dispatch" in on, "el disparo manual se conserva"


def test_job_con_timeout_acotado(wf):
    t = wf["jobs"]["sync"].get("timeout-minutes")
    # Medido S213: 20 corridas verdes, el job dura de 73 a 128 s (mediana 84 s). El peor caso legítimo (cuatro
    # reintentos del push con sus esperas y sus re-descargas) ronda 6 min; A15 pide >= 1,3 veces eso.
    assert isinstance(t, int), "falta timeout-minutes en el job: un curl colgado retiene push-main hasta 6 h (C-510)"
    assert 8 <= t <= 30, f"timeout-minutes={t}: menos de 8 corta el peor caso legítimo, más de 30 bloquea al NRT"


def _logicas(texto):
    """Líneas lógicas de shell: sin comentarios de línea completa y con las continuaciones `\\` unidas."""
    limpias = [l for l in texto.splitlines() if not l.lstrip().startswith("#")]
    return re.sub(r"\\\s*\n", " ", "\n".join(limpias)).splitlines()


def _curls(texto):
    """Cada invocación de curl, desde `curl` hasta el siguiente separador de comando."""
    out = []
    for linea in _logicas(texto):
        for m in re.finditer(r"(?<![\w.-])curl\s", linea):
            out.append(re.split(r";|\|\||&&|\|", linea[m.start():], maxsplit=1)[0])
    return out


def _todos_los_curl(wf):
    corridas = [p.get("run") or "" for p in wf["jobs"]["sync"]["steps"]]
    return [("sync-mirova-csv.yml", c) for r in corridas for c in _curls(r)] + \
           [("scripts/sync_mirova_csv.sh", c) for c in _curls(_leer(SH))]


def test_el_barrido_de_curl_no_esta_ciego(wf):
    todos = _todos_los_curl(wf)
    assert len(todos) >= 2, f"el barrido encontró {len(todos)} curl; los CSV son dos"
    cs = " ".join(c for _, c in todos)
    assert "registro_vrp_consolidado.csv" in cs, "el barrido no encontró el curl del consolidado"
    assert "$URL" in cs or "registro_vrp_ocr.csv" in cs, "el barrido no encontró el curl del OCR"


def test_cada_curl_tiene_max_time(wf):
    sin = [(donde, c.strip()[:90]) for donde, c in _todos_los_curl(wf)
           if not re.search(r"(--max-time[ =]|-m\s)\d+", c)]
    assert not sin, f"curl sin --max-time (un servidor que no responde cuelga el job con push-main tomado): {sin}"


def test_despacha_el_deploy_si_empujo(wf):
    assert (wf.get("permissions") or {}).get("actions") == "write", "despachar un workflow pide actions: write"
    pasos = wf["jobs"]["sync"]["steps"]
    push = next(p for p in pasos if "git push" in (p.get("run") or ""))
    assert re.search(r"git push\s*&&\s*\{[^}]*pushed=true[^}]*GITHUB_OUTPUT", push["run"]), (
        "el paso de push debe dejar pushed=true en $GITHUB_OUTPUT sólo cuando empujó")
    deploy = [p for p in pasos if re.search(r"gh workflow run\s+pages-deploy\.yml", p.get("run") or "")]
    assert len(deploy) == 1, "falta el paso que despacha pages-deploy.yml tras el push"
    cond = str(deploy[0].get("if") or "")
    assert "steps.push.outputs.pushed" in cond and "'true'" in cond, f"el deploy sólo si empujó: if={cond!r}"
    assert pasos.index(deploy[0]) > pasos.index(push), "el deploy va después del push"
