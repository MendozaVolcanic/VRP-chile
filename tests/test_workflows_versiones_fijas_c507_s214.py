# -*- coding: utf-8 -*-
"""S214 (auditoría integral S213, C-507): los workflows que producen o reescriben lo publicado instalan sus librerías
en versiones fijas, y ninguna acción de GitHub se refiere a una rama o a `latest`.

POR QUÉ. El NRT, las sombras, las guardias y el barrido de huecos instalaban
`earthaccess numpy h5py scipy pyyaml pyproj` y `pyhdf` sin versión: cada corrida tomaba lo último de PyPI. Una versión
nueva de numpy o de scipy (`scipy.ndimage` arma los cúmulos) puede cambiar un VRP o una detección sin que cambie una
línea del repositorio y sin que ningún record lo diga; una de earthaccess puede cambiar el login o la búsqueda. Si
rompe, se ve (rojo); si cambia números, no se ve. Desde S214 esos workflows instalan con
`-c constraints-produccion.txt`, que fija las 38 librerías (y pip) en las versiones que el NRT resolvió el
2026-12-06 (corrida 47705027961; las sombras y las guardias de ese día resolvieron las mismas). Subir una versión
pasa a ser un cambio del repositorio, con PR y CI.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría si volviera una instalación sin fijar? Sí: contra origin/main sin el
arreglo fallan las de instalación (no hay archivo de restricciones ni `-c`). (2) ¿Podría pasar sin mirar nada? No: se
exige encontrar al menos una línea `pip install` en cada workflow de la lista y que la lista cubra todo workflow
programado que corre `scripts/run_pipeline.py`; los controles negativos de abajo prueban que el detector ve una línea
sin `-c` (también `python -m pip`, tras `&&` o con el `-c` en un comentario), una restricción con `>=` y una acción
`@main`. Además el archivo se compara con lo que el NRT instaló en esa corrida (tests/datos_c507/), así que una versión
exacta equivocada también se ve.
"""
import re
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
WF = RAIZ / ".github" / "workflows"
RESTRICCIONES = "constraints-produccion.txt"

# Workflows que escriben lo publicado por cron: los siete programados que corren el pipeline. nrt-monitor.yml y
# nrt-healthcheck.yml no instalan librerías del pipeline. Fuera, a propósito: reproc-historia-via.yml (reemplazo único
# de la historia, S180), porque tests/test_reproc_historia_via_s180.py exige que su job sea idéntico al de
# reproc-retro-paquete.yml, que es de una prueba sellada; y los probe-* y reproc-s1*, experimentos con su data_subdir.
PRODUCCION = ["nrt.yml", "sombra-34.yml", "sombra-codigo-mirova.yml", "guardia-k-modis.yml", "guardia-k-viirs.yml",
              "barrido-huecos.yml", "barrido-nrt-standard.yml"]


def _yml(nombre):
    return yaml.safe_load((WF / nombre).read_text(encoding="utf-8"))


def _runs(doc):
    for job in (doc.get("jobs") or {}).values():
        for paso in job.get("steps") or []:
            if paso.get("run"):
                yield paso["run"]


# Cualquier forma de instalar con pip: `pip install`, `pip3 install`, `python -m pip install`, `python3.11 -m pip
# install`, también después de `&&` o `;` en la misma línea. Se ignoran los comentarios de bash (`#` al inicio de la
# línea o tras un espacio), para que un `-c` escrito en un comentario no cuente.
PIP_INSTALL = re.compile(r"(?:\bpython[0-9.]*\s+-m\s+)?\bpip[0-9.]*\s+install\b")


def _lineas_pip(texto):
    """Cada orden de instalación con pip, normalizada a `pip install <argumentos>` y cortada en `&&`, `||`, `;`, `|`."""
    fuera = []
    for l in texto.splitlines():
        if l.lstrip().startswith("#"):
            continue
        l = re.split(r"\s#", l)[0]
        for m in PIP_INSTALL.finditer(l):
            resto = re.split(r"&&|\|\||;|\|", l[m.end():])[0]
            fuera.append(("pip install" + resto).strip())
    return fuera


def _sin_fijar(linea):
    """True si una línea `pip install` no usa el archivo de restricciones ni un `-r` con versiones exactas."""
    return not re.search(r"(?:-c|--constraint)\s+" + re.escape(RESTRICCIONES) + r"(?:\s|$)", linea)


def _paquetes(linea):
    """Nombres que la línea instala (sin opciones ni el argumento de -c/-r)."""
    toks = linea.split()[2:]
    fuera, salta = [], False
    for t in toks:
        if salta:
            salta = False
            continue
        if t in ("-c", "--constraint", "-r", "--requirement"):
            salta = True
            continue
        if t.startswith("-"):
            continue
        fuera.append(re.split(r"[=<>!~\[]", t)[0].lower().replace("_", "-"))
    return fuera


def _restricciones():
    p = RAIZ / RESTRICCIONES
    assert p.exists(), f"falta {RESTRICCIONES} en la raíz"
    lineas = (l.split("#")[0].strip() for l in p.read_text(encoding="utf-8").splitlines())
    return [l for l in lineas if l]


REFERENCIA = RAIZ / "tests" / "datos_c507" / "instalado_nrt_47705027961.txt"


def _norm(nombre):
    return nombre.lower().replace("_", "-")


def _malas_restricciones(lineas):
    return [l for l in lineas if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*==[A-Za-z0-9.+!-]+", l)]


@pytest.mark.parametrize("nombre", PRODUCCION)
def test_pip_install_de_produccion_usa_restricciones(nombre):
    lineas = [l for r in _runs(_yml(nombre)) for l in _lineas_pip(r)]
    assert lineas, f"{nombre}: no encontré ninguna línea pip install (el detector no estaría mirando nada)"
    malas = [l for l in lineas if _sin_fijar(l)]
    assert not malas, f"{nombre}: pip install sin -c {RESTRICCIONES}: {malas}"


def test_restricciones_son_versiones_exactas_y_cubren_lo_instalado():
    lineas = _restricciones()
    assert not _malas_restricciones(lineas), f"restricción sin == exacto: {_malas_restricciones(lineas)}"
    fijados = {l.split("==")[0].lower().replace("_", "-") for l in lineas}
    for nombre in PRODUCCION:
        for r in _runs(_yml(nombre)):
            for l in _lineas_pip(r):
                faltan = [p for p in _paquetes(l) if p not in fijados]
                assert not faltan, f"{nombre}: instala {faltan} sin versión en {RESTRICCIONES}"


def test_restricciones_coinciden_con_lo_que_instalo_el_nrt():
    """Una versión exacta equivocada (un error al copiar o una subida sin corrida que la respalde) también se ve.
    Referencia: tests/datos_c507/instalado_nrt_47705027961.txt, lo que pip imprimió en esa corrida; pip va aparte porque
    ya venía instalado (26.3). Subir una versión es cambiar los dos archivos citando la corrida que la instaló."""
    ref = {}
    for l in REFERENCIA.read_text(encoding="utf-8").splitlines():
        l = l.split("#")[0].strip()
        if l:
            nombre, version = l.rsplit("-", 1)
            ref[_norm(nombre)] = version
    ref["pip"] = "26.3"
    fijado = {_norm(l.split("==")[0]): l.split("==")[1] for l in _restricciones()}
    assert len(ref) == 39
    assert fijado == ref, {k: (fijado.get(k), ref.get(k)) for k in set(fijado) | set(ref) if fijado.get(k) != ref.get(k)}


def test_todo_workflow_programado_que_corre_el_pipeline_esta_en_la_lista():
    """Un workflow nuevo que corra el pipeline por cron no puede quedar fuera de la regla."""
    for f in sorted(WF.glob("*.yml")):
        doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        on = doc.get("on", doc.get(True)) or {}
        corre = any(re.search(r"python[0-9.]*\s+scripts/run_pipeline\.py", r) for r in _runs(doc))
        if corre and isinstance(on, dict) and "schedule" in on:
            assert f.name in PRODUCCION, f"{f.name} corre el pipeline por cron y no está en PRODUCCION"


def _acciones_sin_fijar(texto):
    malas = []
    for l in texto.splitlines():
        s = l.split("#")[0].strip().lstrip("- ").strip()
        if not s.startswith("uses:"):
            continue
        ref = s.split("uses:", 1)[1].strip().strip("'\"")
        if ref.startswith("./") or ref.startswith("docker://"):
            continue
        if "@" not in ref or ref.rsplit("@", 1)[1] in ("main", "master", "latest", "HEAD", "develop"):
            malas.append(ref)
    return malas


def test_ninguna_accion_por_rama_o_latest():
    for f in sorted(WF.glob("*.yml")):
        malas = _acciones_sin_fijar(f.read_text(encoding="utf-8"))
        assert not malas, f"{f.name}: acción sin versión fija: {malas}"


# Controles negativos: el detector ve lo que tiene que ver.
def test_control_detector_ve_lineas_malas():
    assert _sin_fijar("pip install earthaccess numpy")
    assert _sin_fijar("pip install numpy -c otro.txt")
    assert not _sin_fijar(f"pip install numpy -c {RESTRICCIONES}")
    assert _malas_restricciones(["numpy>=2.0", "scipy", "pyyaml==6.0.4"]) == ["numpy>=2.0", "scipy"]
    assert _paquetes(f"pip install --quiet earthaccess numpy==2.4.6 -c {RESTRICCIONES}") == ["earthaccess", "numpy"]
    # Otras formas de llamar a pip y el `-c` escondido en un comentario (mutantes P1 y P2 del verificador de #1208).
    assert _lineas_pip("python -m pip install requests\n") == ["pip install requests"]
    assert _lineas_pip("python3.11 -m pip install a -c x\n  pip3 install b && pip install c; echo") == [
        "pip install a -c x", "pip install b", "pip install c"]
    assert _lineas_pip(f"pip install a # -c {RESTRICCIONES}\n# pip install b\n") == ["pip install a"]
    assert all(_sin_fijar(l) for l in _lineas_pip("python -m pip install requests\npip install a # -c " + RESTRICCIONES))
    assert not _sin_fijar(_lineas_pip(f"python -m pip install numpy -c {RESTRICCIONES}")[0])
    assert _acciones_sin_fijar("      - uses: actions/checkout@main\n      - uses: foo/bar\n"
                               "      - uses: actions/setup-python@v6\n      - uses: ./local") == [
        "actions/checkout@main", "foo/bar"]
