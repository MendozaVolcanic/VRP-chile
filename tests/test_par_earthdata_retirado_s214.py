# -*- coding: utf-8 -*-
"""S214, decisión 10 del acta de la auditoría S213 (C-505), aprobada por Nicolás el 2026-12-07.

POR QUÉ: el par usuario y clave de NASA Earthdata (secretos EARTHDATA_USERNAME y EARTHDATA_PASSWORD) está vencido.
Si un workflow lo pasa y el token viene vacío, earthaccess intenta el login con ese par, hasta 8 veces por job, y la
cuenta de Earthdata se bloquea (regla A71). En la auditoría S213 lo pasaban 22 workflows activos: nrt.yml, con guarda
de token vacío desde S160, y 21 de despacho manual sin guarda (experiments/_s213_audit/vc/VEREDICTO.md, hallazgo 505).
Nicolás aprobó borrar los secretos después de quitarlos de los workflows. Estas pruebas cuidan las dos cosas:

1. Ningún workflow activo vuelve a pasar el par (ni como clave de `env`, ni como `secrets.` o expresión `${{ }}`).
   Los comentarios que lo nombran para explicar por qué no está quedan permitidos.
2. Todo paso que tiene EARTHDATA_TOKEN en su entorno y corre Python corta con `exit 1` si el token viene vacío, en el
   mismo paso antes del primer `python`, en un paso anterior del mismo job o en un job del que depende (`needs`). Así, aunque el secreto falte, ningún
   job llega a llamar a NASA sin token.

Los workflows de `.github/workflows/_archive/` no corren (GitHub sólo lee el primer nivel) y no se miran.
"""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
GUARDA = '-z "$EARTHDATA_TOKEN"'

# Clave de entorno o expresión que entrega el par a un paso. Un comentario que lo nombra no calza.
PAR_REF = re.compile(
    r"^\s*EARTHDATA_(USERNAME|PASSWORD)\s*:"
    r"|\$\{\{[^}]*\bEARTHDATA_(USERNAME|PASSWORD)\b",
    re.MULTILINE,
)
PYTHON = re.compile(r"\bpython3?\b")

# Pasos que leen el token sin llamar a NASA: no necesitan la guarda.
# - nrt-healthcheck.yml: scripts/token_edad.py sólo decodifica el vencimiento del token (vacío => «desconocido»).
EXCEPCIONES = {("nrt-healthcheck.yml", "Vencimiento del EARTHDATA_TOKEN")}


def _workflows_activos():
    return sorted(WF.glob("*.yml"))


def _cargar(f):
    return yaml.safe_load(f.read_text(encoding="utf-8"))


def _guarda_en(paso):
    run = paso.get("run") or ""
    return GUARDA in run and "exit 1" in run


def _job_previo_guardado(jobs, job, vistos=None):
    """True si algún job del que éste depende (`needs`, transitivo) corta por token vacío: si ése sale en rojo,
    GitHub no corre este job."""
    vistos = vistos or set()
    needs = jobs[job].get("needs") or []
    for previo in [needs] if isinstance(needs, str) else needs:
        if previo in vistos or previo not in jobs:
            continue
        vistos.add(previo)
        if any(_guarda_en(p) for p in jobs[previo].get("steps") or []) or _job_previo_guardado(jobs, previo, vistos):
            return True
    return False


def _pasos_con_token():
    """(workflow, job, nombre del paso, run, guardado_antes) de cada paso con el token en su entorno efectivo."""
    for f in _workflows_activos():
        y = _cargar(f)
        wenv = y.get("env") or {}
        jobs = y.get("jobs") or {}
        for job, j in jobs.items():
            jenv = j.get("env") or {}
            guardado = _job_previo_guardado(jobs, job)
            for paso in j.get("steps") or []:
                env = {**wenv, **jenv, **(paso.get("env") or {})}
                run = paso.get("run") or ""
                if "EARTHDATA_TOKEN" in env:
                    yield f.name, job, paso.get("name", ""), run, guardado
                if _guarda_en(paso):
                    guardado = True


def test_control_hay_workflows_con_token():
    """Control: si el filtro dejara de ver pasos con token, las pruebas de abajo pasarían sin mirar nada."""
    pasos = list(_pasos_con_token())
    nombres = {w for w, *_ in pasos}
    assert "nrt.yml" in nombres and "reproc-chunked.yml" in nombres, sorted(nombres)
    assert len(nombres) >= 40, len(nombres)


def test_control_el_patron_ve_el_par():
    """Control del patrón: calza la forma en que se pasaba el par y no un comentario que lo nombra."""
    assert PAR_REF.search("          EARTHDATA_USERNAME: ${{ secrets.EARTHDATA_USERNAME }}\n")
    assert PAR_REF.search("        env:\n          USR: ${{ secrets.EARTHDATA_PASSWORD }}\n")
    assert PAR_REF.search("      - run: echo ${{ env.EARTHDATA_USERNAME }}\n")
    assert not PAR_REF.search("      # Sin EARTHDATA_USERNAME ni EARTHDATA_PASSWORD: el par esta vencido\n")


def test_ningun_workflow_activo_pasa_el_par_usuario_y_clave():
    con_par = [f.name for f in _workflows_activos() if PAR_REF.search(f.read_text(encoding="utf-8"))]
    assert not con_par, (
        "workflows que vuelven a pasar el par usuario y clave vencido de Earthdata (A71, decisión 10 del acta "
        f"S213): {con_par}"
    )


def test_todo_paso_con_token_que_corre_python_corta_si_el_token_viene_vacio():
    sin = []
    for w, job, nombre, run, guardado in _pasos_con_token():
        if (w, nombre) in EXCEPCIONES:
            continue
        py = PYTHON.search(run)
        if not py or guardado:
            continue
        if GUARDA in run and "exit 1" in run and run.index(GUARDA) < py.start():
            continue
        sin.append((w, job, nombre))
    assert not sin, f"pasos con EARTHDATA_TOKEN que corren Python sin cortar antes por token vacío: {sin}"


def test_la_excepcion_sigue_existiendo():
    """Si el paso exceptuado cambia de nombre o desaparece, la excepción debe revisarse, no quedar muerta."""
    vistos = {(w, n) for w, _, n, _, _ in _pasos_con_token()}
    assert EXCEPCIONES <= vistos, EXCEPCIONES - vistos
