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

# Cualquier línea de código (no comentario) que junte EARTHDATA con USERNAME o PASSWORD, en cualquier forma: clave de
# `env`, `secrets.X`, `secrets['X']` o un nombre armado con format() o concatenación (verificador de #1214: con el
# patrón anterior, `secrets[format('EARTHDATA_{0}','PASSWORD')]` pasaba). Se busca sobre el texto sin comentarios
# (`_sin_comentarios`), así que los comentarios que nombran el par para explicar su ausencia siguen permitidos.
PAR_REF = re.compile(r"EARTHDATA.*(USERNAME|PASSWORD)|(USERNAME|PASSWORD).*EARTHDATA", re.IGNORECASE)
PYTHON = re.compile(r"\bpython3?\b")

# Pasos que leen el token sin llamar a NASA: no necesitan la guarda.
# - nrt-healthcheck.yml: scripts/token_edad.py sólo decodifica el vencimiento del token (vacío => «desconocido»).
EXCEPCIONES = {("nrt-healthcheck.yml", "Vencimiento del EARTHDATA_TOKEN")}


def _workflows_activos():
    # GitHub ejecuta .yml y .yaml del primer nivel (verificador de #1214: un .yaml nuevo pasaba sin mirarse).
    return sorted([*WF.glob("*.yml"), *WF.glob("*.yaml")])


def _sin_comentarios(texto):
    """Quita las líneas de comentario y los comentarios al final de línea (YAML y shell): una guarda o un uso del
    par que sólo vive en un comentario no cuenta."""
    lineas = []
    for linea in texto.splitlines():
        if linea.lstrip().startswith("#"):
            continue
        lineas.append(re.sub(r"\s+#.*$", "", linea))
    return "\n".join(lineas)


def _cargar(f):
    return yaml.safe_load(f.read_text(encoding="utf-8"))


def _guarda_en(paso):
    run = _sin_comentarios(paso.get("run") or "")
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
                run = _sin_comentarios(paso.get("run") or "")
                if "EARTHDATA_TOKEN" in env:
                    yield f.name, job, paso.get("name", ""), run, guardado
                if _guarda_en(paso):
                    guardado = True


def test_control_hay_workflows_con_token():
    """Control: si el filtro dejara de ver pasos con token, las pruebas de abajo pasarían sin mirar nada."""
    pasos = list(_pasos_con_token())
    nombres = {w for w, *_ in pasos}
    # S241: el piso era 40 y contaba sobre todo flujos de estudios cerrados, que se retiraron (quedaron 30). Un piso
    # así obliga a tocarlo en cada retiro. Lo que el filtro no puede dejar de ver son los que corren solos o publican.
    vivos = {"nrt.yml", "sombra-34.yml", "barrido-huecos.yml", "barrido-nrt-standard.yml", "backfill-tier-a.yml",
             "reproc-chunked.yml", "reproc-historia-via.yml"}
    assert vivos <= nombres, sorted(vivos - nombres)
    assert len(nombres) >= 15, len(nombres)


def test_control_el_patron_ve_el_par():
    """Control del patrón: calza la forma en que se pasaba el par y no un comentario que lo nombra."""
    assert PAR_REF.search("          EARTHDATA_USERNAME: ${{ secrets.EARTHDATA_USERNAME }}\n")
    assert PAR_REF.search("        env:\n          USR: ${{ secrets.EARTHDATA_PASSWORD }}\n")
    assert PAR_REF.search("      - run: echo ${{ env.EARTHDATA_USERNAME }}\n")
    assert PAR_REF.search("          X: ${{ secrets[format('EARTHDATA_{0}', 'PASSWORD')] }}\n")
    assert PAR_REF.search("          X: ${{ secrets['EARTHDATA_' + 'USERNAME'] }}\n")
    assert not PAR_REF.search(_sin_comentarios("      # Sin EARTHDATA_USERNAME ni EARTHDATA_PASSWORD: vencido\n"))
    assert not PAR_REF.search(_sin_comentarios("          EARTHDATA_TOKEN: x  # sin EARTHDATA_PASSWORD\n"))


def test_control_una_guarda_comentada_no_es_guarda():
    assert _guarda_en({"run": 'if [ -z "$EARTHDATA_TOKEN" ]; then\n  exit 1\nfi\npython x.py'})
    assert not _guarda_en({"run": '# if [ -z "$EARTHDATA_TOKEN" ]; then\n#   exit 1\n# fi\npython x.py'})


def test_ningun_workflow_activo_pasa_el_par_usuario_y_clave():
    con_par = [f.name for f in _workflows_activos()
               if PAR_REF.search(_sin_comentarios(f.read_text(encoding="utf-8")))]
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
