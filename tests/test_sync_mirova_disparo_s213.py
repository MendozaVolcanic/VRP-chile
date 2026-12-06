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


# S213, verificador limpio de #1201 (V1201-01): la prueba no vigilaba la concurrencia ni lo que el despacho necesita;
# sobrevivían M06, M08, M09, M11, M12, M13 y M16 (D:\vrp-trabajo\temporales\s213\verif_1201\VEREDICTO.md).
PAGES = os.path.join(ROOT, ".github", "workflows", "pages-deploy.yml")


def test_concurrencia_compartida_con_el_nrt_sin_cancelar(wf):
    """Mata M11 y M12. El sync y el NRT empujan a main: un grupo propio los haría pelear el push, y cancelar en curso
    abortaría un push a medias (del sync o del NRT)."""
    conc = wf.get("concurrency") or {}
    nrt_conc = yaml.safe_load(_leer(NRT)).get("concurrency") or {}
    assert conc.get("group") == "push-main" == nrt_conc.get("group"), (conc, nrt_conc)
    assert conc.get("cancel-in-progress") is False, conc


def test_ningun_permiso_de_job_pisa_actions_write(wf):
    """Mata M06: un `permissions` a nivel de job reemplaza entero al del workflow y dejaría al despacho sin permiso."""
    for nombre, job in wf["jobs"].items():
        perm = job.get("permissions")
        if perm is not None:
            assert isinstance(perm, dict) and perm.get("actions") == "write", (nombre, perm)


def test_el_despacho_usa_el_token_y_la_rama_principal(wf):
    """Mata M08 y M09: sin GH_TOKEN, `gh` no autentica; con otra rama, Pages publicaría lo que no está en main."""
    paso = next(p for p in wf["jobs"]["sync"]["steps"]
                if re.search(r"gh workflow run\s+pages-deploy\.yml", p.get("run") or ""))
    assert "github.token" in str((paso.get("env") or {}).get("GH_TOKEN") or ""), paso.get("env")
    assert re.search(r"--ref\s+main\b", paso["run"]), paso["run"]


def test_pages_acepta_el_despacho():
    """Mata M13: el GITHUB_TOKEN sólo dispara otro workflow por workflow_dispatch; sin él, el despacho falla."""
    on = yaml.safe_load(_leer(PAGES)).get("on")
    assert isinstance(on, dict) and "workflow_dispatch" in on, on


def test_sin_bucle_el_sync_solo_escucha_al_nrt(wf):
    """Mata M16: si el sync escuchara a Pages (que él mismo despacha) o a sí mismo, se dispararía en bucle."""
    nombre_nrt = yaml.safe_load(_leer(NRT))["name"]
    assert (_disparos(wf).get("workflow_run") or {}).get("workflows") == [nombre_nrt]
    # sin `name`, GitHub lo nombra por su ruta (así aparece en `gh run list`)
    nombre_sync = wf.get("name") or ".github/workflows/sync-mirova-csv.yml"
    carpeta = os.path.dirname(WF)
    for f in sorted(os.listdir(carpeta)):
        if not f.endswith((".yml", ".yaml")):
            continue
        on = yaml.safe_load(_leer(os.path.join(carpeta, f))).get("on")
        escucha = ((on or {}).get("workflow_run") or {}).get("workflows") or [] if isinstance(on, dict) else []
        assert nombre_sync not in escucha, f"{f} escucha al sync por workflow_run: bucle posible"
