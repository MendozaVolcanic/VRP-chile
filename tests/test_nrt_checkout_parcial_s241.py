# -*- coding: utf-8 -*-
"""S241 (C1): el NRT baja sólo las carpetas que usa, y ninguna que use puede faltar.

POR QUÉ. Cada hora, once trabajos copiaban el repositorio entero (381 MB, 65 a 92 s) antes de mirar la primera pasada del
satélite: más de un tercio del trabajo era copiar estudios e historia que el NRT no lee. Con la copia parcial el riesgo cambia
de lado: si un paso lee un archivo que no se bajó, para él «no existe». Un volcán con años de historia parecería nuevo, o
`git add` no agregaría nada y la pasada quedaría sin publicar, en los dos casos sin un error a la vista.

QUÉ EXIGE.
1. Toda ruta del repositorio que nombra un paso de nrt.yml, o un guion .sh que llama, viene en el checkout.
2. También las que nombra en su código cada guion de Python que corre, y todo lo que éste importa.
3. También la carpeta de datos del perfil que corre.
4. Con dos repos locales, un clon parcial de verdad y el paso REAL de commit: la pasada llega a main y no se borra ni se
   toca nada de lo que el clon no trae.
Lo que se arma por pedazos en tiempo de ejecución no se ve leyendo el código: si agregas una lectura así, agrega la carpeta.
"""
from __future__ import annotations

import ast
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_dos_escritores_s236 import RECS, ROOT, WF, Juguete, _git, con_bash  # noqa: E402

NORMAL, OVERWRITE, EXPERIMENTAL = {}, {"overwrite": "true"}, {"profile": "experimental"}
EXTRA = re.compile(r"\$\{\{ github\.event\.inputs\.(\w+) == '(\w+)' && '([\w/]+)' \|\| '' \}\}")

# Rutas que el código nombra y el NRT no llega a usar. Cada una con su motivo; si deja de hacer falta, se quita de aquí.
NO_SE_LEEN = {
    ("scripts/inventario_alertas_reemplazo.py", "data/historia_34"): "carpeta por defecto; nrt.yml pasa --carpeta",
    ("scripts/inventario_alertas_reemplazo.py", "data/sombra_34"): "carpeta por defecto; nrt.yml pasa --carpeta",
}
# El inventario importa el banco de paridad por el predicado del tablero, y el banco arrastra estos módulos. Las rutas que
# nombran son la referencia de MIROVA y las listas del audit semanal, que el inventario no usa. Comprobado registrando cada
# archivo que consulta el paso real (S241): sólo mira tres listas de perdidas_aceptadas.py, que si faltan cuentan como vacías.
SOLO_SE_IMPORTAN = {"scripts/referencia_mirova_unificada.py", "scripts/clase_mirova.py", "scripts/auto_audit_weekly.py",
                    "scripts/perdidas_aceptadas.py"}


def _pasos():
    return yaml.safe_load((WF / "nrt.yml").read_text(encoding="utf-8"))["jobs"]["process"]["steps"]


def _con():
    return next(p for p in _pasos() if str(p.get("uses", "")).startswith("actions/checkout@"))["with"]


def _lista(entradas):
    """Las carpetas que pide el checkout según las opciones del despacho (el cron no trae ninguna)."""
    salida = []
    for linea in _con()["sparse-checkout"].splitlines():
        m = EXTRA.fullmatch(linea.strip())
        if m:
            linea = m[3] if entradas.get(m[1]) == m[2] else ""
        assert "${{" not in linea, f"expresión que esta prueba no sabe leer: {linea}"
        if linea.strip():
            salida.append(linea.strip())
    return salida


def _viene(ruta, lista):
    """Regla del modo cono de git: la carpeta pedida entera, más los archivos sueltos de la raíz y de las carpetas de arriba."""
    ruta = ruta.rstrip("/")
    if any(ruta == c or ruta.startswith(c + "/") for c in lista):
        return True
    padre = ruta.rpartition("/")[0]
    return ruta not in _carpetas() and (not padre or any(c.startswith(padre + "/") for c in lista))


@lru_cache
def _archivos():
    return frozenset(_git(ROOT, "-c", "core.quotepath=off", "ls-files").splitlines())


@lru_cache
def _carpetas():
    return frozenset("/".join(a.split("/")[:n]) for a in _archivos() for n in range(1, a.count("/") + 1))


@lru_cache
def _arriba():
    return frozenset(c for c in _carpetas() if "/" not in c)


def _rutas_en_texto(texto):
    """Rutas del repositorio en un guion de consola o de Python incrustado, sin contar los comentarios."""
    texto = re.sub(r"(?m)^\s*#.*$", "", texto).replace("${{ matrix.volcano }}", "Lascar")
    texto = re.sub(r"\$\{?VOLCAN\}?|\$1|\{vol\}", "Lascar", texto)
    alt = "|".join(sorted(map(re.escape, _arriba()), key=len, reverse=True))
    return {m[0].rstrip(".,") for m in re.finditer(rf"(?<![\w./-])(?:{alt})/[\w./*-]+", texto)}


def _entradas(paso):
    cond = str(paso.get("if", "")).replace(" ", "")
    if "github.event.inputs.overwrite=='true'" in cond:
        return OVERWRITE
    return EXPERIMENTAL if "&&github.event.inputs.profile=='experimental'" in cond else NORMAL


def _textos(paso):
    """El texto del paso y el de cada guion .sh que llama."""
    propio = "\n".join([paso.get("run") or "", *(str(v) for v in (paso.get("with") or {}).values())])
    return [propio] + [(ROOT / g).read_text(encoding="utf-8") for g in re.findall(r"scripts/\w+\.sh", propio)]


def _que_corren():
    """(nombre, entradas, texto) de los pasos, sin el checkout."""
    return [(p.get("name"), _entradas(p), t) for p in _pasos()
            if not str(p.get("uses", "")).startswith("actions/checkout@") for t in _textos(p)]


# ── Python: qué importa y qué rutas nombra ──────────────────────────────────────────────────────────────────────────────
def _importa(arbol):
    for n in ast.walk(arbol):
        nombres = []
        if isinstance(n, ast.Import):
            nombres = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            base = ("pipeline." if n.level else "") + (n.module or "")
            nombres = [base] + [f"{base.rstrip('.')}.{a.name}" for a in n.names]
        for x in nombres:
            for r in (x.replace(".", "/") + ".py", f"scripts/{x}.py"):
                if r in _archivos():
                    yield r


def _pedazos(n):
    """Los textos fijos de `ROOT / "data" / "x"` (o de os.path.join), en orden; None si un pedazo no es fijo."""
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
        return _pedazos(n.left) + _pedazos(n.right)
    fijo = isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value not in (".", "..")
    return [n.value if fijo else None]


def _nombra(arbol):
    sueltos = {id(n.value) for n in ast.walk(arbol) if isinstance(n, ast.Expr)}          # docstrings
    tramos = {id(n.left) for n in ast.walk(arbol) if isinstance(n, ast.BinOp)}           # el comienzo de una ruta más larga
    candidatos = []
    for n in ast.walk(arbol):
        une = isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "join"
        if une or isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) and id(n) not in tramos:
            p = [x for a in n.args for x in _pedazos(a)] if une else _pedazos(n)
            while p and p[0] is None:
                p = p[1:]
            fijo = p[:p.index(None)] if None in p else p
            candidatos.append("/".join(fijo))
        elif isinstance(n, ast.JoinedStr) and isinstance(n.values[0], ast.Constant):
            candidatos.append(n.values[0].value.rpartition("/")[0])
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in sueltos and "/" in n.value:
            candidatos.append(n.value)
    # Sólo lo que existe en el repositorio. «data» a secas no dice qué carpeta: la de cada perfil la mira otra prueba.
    limpias = {c.rstrip("/") for c in candidatos}
    return {c for c in limpias if "/" in c and (c in _archivos() or c in _carpetas())}


@lru_cache
def _codigo(guion):
    """{archivo de Python: rutas que nombra}, para el guion y todo lo que importa."""
    visto, cola = {}, [guion]
    while cola:
        f = cola.pop()
        if f in visto:
            continue
        arbol = ast.parse((ROOT / f).read_text(encoding="utf-8"))
        visto[f] = _nombra(arbol)
        cola += _importa(arbol)
    return visto


def _guiones():
    return {(g, tuple(e.items())) for _n, e, t in _que_corren()
            for g in re.findall(r"(?<![\w/])scripts/\w+\.py", re.sub(r"(?m)^\s*#.*$", "", t))}


# ── Pruebas ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_las_carpetas_pedidas_existen_y_van_en_modo_cono():
    """Un nombre mal escrito no da error en git: esa carpeta simplemente no llega."""
    assert "sparse-checkout-cone-mode" not in _con()
    todas = set(_lista({"overwrite": "true", "profile": "experimental"}))
    assert todas and todas <= _carpetas(), todas - _carpetas()


def test_el_cron_no_baja_lo_que_no_usa():
    lista = _lista(NORMAL)
    for c in ("experiments/x/y.json", "docs/x.md", "frontend/x.js", "data/historia_34/x.json", "data/laboratorio_nhi/x/y.png",
              "data/experimental_v2/x.json", "tests/x.py"):
        assert not _viene(c, lista), c


def test_toda_ruta_que_nombra_un_paso_viene_en_el_checkout():
    faltan, vistas = [], set()
    for nombre, entradas, texto in _que_corren():
        for r in _rutas_en_texto(texto):
            vistas.add(r)
            if not _viene(r, _lista(entradas)):
                faltan.append((nombre, r))
    assert not faltan, f"nrt.yml nombra rutas que su checkout no trae: agrégalas a sparse-checkout. {faltan}"
    assert {"scripts/run_pipeline.py", "data/mirova_equivalent/Lascar.json", "data/miniaturas/Lascar", "data/cobertura/Lascar.json",
            "scripts/validar_parcial_nrt.py"} <= vistas, f"la búsqueda dejó de ver rutas conocidas: {sorted(vistas)}"


def test_todo_lo_que_nombra_el_codigo_que_corre_viene_en_el_checkout():
    faltan, archivos, usadas = [], set(), set()
    for guion, entradas in _guiones():
        lista = _lista(dict(entradas))
        for f, rutas in _codigo(guion).items():
            archivos.add(f)
            for r in rutas | {f}:
                if _viene(r, lista):
                    continue
                if (f, r) in NO_SE_LEEN:
                    usadas.add((f, r))
                elif f in SOLO_SE_IMPORTAN and guion == "scripts/inventario_alertas_reemplazo.py" and r != f:
                    usadas.add(f)
                else:
                    faltan.append((guion, f, r))
    assert not faltan, f"código que corre en nrt.yml lee rutas que el checkout no trae: {faltan}"
    sobran = (set(NO_SE_LEEN) | SOLO_SE_IMPORTAN) - usadas
    assert not sobran, f"excepciones que ya no hacen falta: {sobran}"
    assert {"pipeline/store.py", "pipeline/mirova_v750_codigo.py", "scripts/unir_cobertura.py", "scripts/banco_paridad.py"} <= archivos
    assert "scripts/ceses_esperados.json" in _codigo("scripts/run_pipeline.py")["pipeline/fetch.py"], "control: lee rutas armadas con /"
    assert "docs/alertas_perdidas_explicadas.json" in _codigo("scripts/inventario_alertas_reemplazo.py")["scripts/inventario_alertas_reemplazo.py"]


def test_la_carpeta_de_datos_de_cada_perfil_viene_en_el_checkout():
    """Sin ella, store.py toma el volcán por nuevo y escribe un archivo con sólo la pasada de hoy."""
    vistos = {}
    for _n, entradas, texto in _que_corren():
        for perfil in re.findall(r"--profile (\w+)", texto):
            cfg = yaml.safe_load((ROOT / f"pipeline/profiles/{perfil}.yaml").read_text(encoding="utf-8"))
            vistos[perfil] = f"data/{cfg['output']['data_subdir']}"
            assert _viene(vistos[perfil] + "/Lascar.json", _lista(entradas)), vistos[perfil]
    assert vistos == {"mirova_equivalent": "data/mirova_equivalent", "experimental": "data/experimental_v2"}


@con_bash
@pytest.mark.parametrize("via", ["nrt", "parcial"])
def test_en_un_clon_parcial_la_pasada_llega_y_lo_demas_queda_igual(tmp_path, via):
    """El clon como lo deja actions/checkout (un commit, sin contenidos, sólo las carpetas de nrt.yml). Mientras corre, un merge
    agrega, cambia y borra archivos que el clon no trae, y otro escritor sube el mismo volcán."""
    base = [r for n, r in enumerate(RECS) if n not in (58, 59)]
    j = Juguete(tmp_path, via, base)
    _git(j.remoto, "config", "uploadpack.allowFilter", "true")
    _git(j.remoto, "config", "uploadpack.allowAnySHA1InWant", "true")
    for ruta, txt in (("experiments/a/grande.txt", "a\n" * 99), ("docs/x.md", "x\n"), ("data/historia_34/B.json", "{}\n"),
                      ("volcanoes.yaml", "v\n")):
        (j.otro / ruta).parent.mkdir(parents=True, exist_ok=True)
        (j.otro / ruta).write_text(ruta + txt, newline="\n")
    j.subir(j.otro, "estudios")
    j.yo = j._clon("parcial", "--depth", "1", "--filter=blob:none", "--no-checkout")
    _git(j.yo, "sparse-checkout", "set", *_lista(NORMAL))
    _git(j.yo, "checkout", "-q", "main")
    assert (j.yo / "volcanoes.yaml").exists() and not (j.yo / "experiments").exists() and not (j.yo / "docs").exists()

    (j.otro / "docs/x.md").write_text("cambia\n", newline="\n")
    (j.otro / "experiments/b.txt").write_text("nuevo\n", newline="\n")
    _git(j.otro, "rm", "-q", "experiments/a/grande.txt")
    j.escribir(j.otro, base + [RECS[58]], "2026-12-24T01:00:00Z")
    j.subir(j.otro, "merge y otro escritor")
    ajeno = _git(j.remoto, "rev-parse", "main").strip()

    j.escribir(j.yo, base + [RECS[59]], "2026-12-24T02:00:00Z")
    r = j.correr()
    assert r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS, "quedan las pasadas de los dos"
    assert _git(j.remoto, "diff", "--name-status", ajeno, "main").split() == ["M", j.ruta], "el commit sólo trae lo suyo"
