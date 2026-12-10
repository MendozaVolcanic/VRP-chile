# -*- coding: utf-8 -*-
"""S217: el commit del audit semanal no pisa la versión más nueva que otro haya empujado mientras corría.

POR QUÉ. El paso «Commit results» de .github/workflows/audit-weekly.yml empujaba con `git pull --rebase -X theirs`.
En un rebase, «theirs» es el commit propio que se reaplica: si entre el checkout y el push alguien empujó otra versión
de un archivo que el audit también cambia, el conflicto se resolvía en silencio a favor del audit, con su versión más
vieja, y el run salía verde. Además agregaba directorios enteros (`git add data/audit_continuous/
data/mirova_reference/mirova_v1_snapshot/`), donde viven archivos de otros dueños: las cuatro vigilancias y la
comparación escriben en data/audit_continuous/, y el sync horario (scripts/sync_mirova_csv.sh) es el único escritor
del OCR del snapshot (#1252). Si algo del run tocaba uno de esos, el audit lo commiteaba y con -X theirs le ganaba al
dueño.

LO QUE SE MIDIÓ ANTES (2026-12-10, D:/vrp-trabajo/temporales/s217/audit-theirs/): hoy ningún otro workflow escribe los
archivos que el audit commitea (latest.json, history.jsonl, el consolidado del snapshot y union_historica/): en el
remoto sus commits son del audit y, antes de julio, a mano. El OCR lo dejó de commitear #1252. El daño es latente, no
observado; el arreglo lo cierra sin costo: el audit agrega sólo sus archivos y rebasa sin -X theirs, así que un
cambio ajeno en un archivo suyo deja el run en rojo en vez de perderse.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el paso viejo? Sí: con `-X theirs` el remoto termina con la
versión del audit (la prueba del conflicto) y con el `git add` de directorio el OCR viejo del run entra al commit (la
de archivos ajenos); las dos se corrieron contra el paso de origin/main (rojo_antes.txt). (2) ¿Puede pasar por no
empujar nada? No: el control exige que, con un cambio ajeno en OTRO archivo, el audit empuje igual sus resultados.

Se ejecuta el texto real del paso en repos git temporales (un remoto desnudo, la copia del audit y la de otro
escritor), con `sleep` falso para no esperar los reintentos.
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
AUDIT = RAIZ / ".github" / "workflows" / "audit-weekly.yml"

LATEST = "data/audit_continuous/latest.json"
HISTORY = "data/audit_continuous/history.jsonl"
GUARDIA = "data/audit_continuous/guardia_modis_latest.json"
CONS = "data/mirova_reference/mirova_v1_snapshot/registro_vrp_consolidado.csv"
OCR = "data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv"
PROC = "data/mirova_reference/union_historica/procedencia.json"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None or shutil.which("git") is None,
                                reason="faltan bash o git")


def _paso_commit(texto=None):
    doc = yaml.safe_load(texto if texto is not None else AUDIT.read_text(encoding="utf-8"))
    pasos = [p["run"] for p in doc["jobs"]["audit"]["steps"] if p.get("name") == "Commit results"]
    assert len(pasos) == 1, "no se encontró el paso «Commit results» en audit-weekly.yml"
    return pasos[0]


def _env(tmp):
    env = dict(os.environ)
    home = tmp / "home"
    home.mkdir(exist_ok=True)
    env.update(HOME=str(home), GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    bin_ = tmp / "bin"
    bin_.mkdir(exist_ok=True)
    sleep = bin_ / "sleep"
    sleep.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8", newline="\n")
    sleep.chmod(0o755)
    env["PATH"] = str(bin_) + os.pathsep + env.get("PATH", "")
    return env


def _git(cwd, env, *args):
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


def _escribir(raiz, rel, texto):
    p = Path(raiz) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(texto, encoding="utf-8", newline="\n")


@pytest.fixture
def repos(tmp_path):
    """Remoto con main; copia del audit tras su corrida (archivos suyos cambiados); copia de otro escritor."""
    env = _env(tmp_path)
    remoto = tmp_path / "remoto.git"
    _git(tmp_path, env, "init", "-q", "--bare", "-b", "main", str(remoto))
    semilla = tmp_path / "semilla"
    _git(tmp_path, env, "clone", "-q", str(remoto), str(semilla))
    _git(semilla, env, "checkout", "-q", "-b", "main")
    for rel, txt in [(LATEST, '{"v": 0}\n'), (HISTORY, '{"h": 0}\n'), (GUARDIA, '{"g": 0}\n'),
                     (CONS, "llave,vrp\na,1\n"), (OCR, "Fecha_Satelite_UTC,vrp\nx,1\n"), (PROC, '{"p": 0}\n')]:
        _escribir(semilla, rel, txt)
    _git(semilla, env, "add", ".")
    _git(semilla, env, "commit", "-q", "-m", "semilla")
    _git(semilla, env, "push", "-q", "-u", "origin", "main")
    audit, otro = tmp_path / "audit", tmp_path / "otro"
    _git(tmp_path, env, "clone", "-q", str(remoto), str(audit))
    _git(tmp_path, env, "clone", "-q", str(remoto), str(otro))
    # Lo que deja la corrida del audit: sus cuatro salidas cambiadas.
    _escribir(audit, LATEST, '{"v": "audit"}\n')
    _escribir(audit, HISTORY, '{"h": 0}\n{"h": "audit"}\n')
    _escribir(audit, CONS, "llave,vrp\na,1\nb,2\n")
    _escribir(audit, PROC, '{"p": "audit"}\n')
    return {"env": env, "remoto": remoto, "audit": audit, "otro": otro, "tmp": tmp_path}


def _empuja_otro(r, cambios):
    for rel, txt in cambios.items():
        _escribir(r["otro"], rel, txt)
    _git(r["otro"], r["env"], "add", *cambios)
    _git(r["otro"], r["env"], "commit", "-q", "-m", "otro escritor")
    _git(r["otro"], r["env"], "push", "-q", "origin", "main")


def _correr_paso(r, texto_paso=None):
    script = r["tmp"] / "paso.sh"
    script.write_text(texto_paso or _paso_commit(), encoding="utf-8", newline="\n")
    return subprocess.run(["bash", str(script)], cwd=r["audit"], env=r["env"], capture_output=True, text=True)


def _en_remoto(r, rel):
    return _git(r["remoto"], r["env"], "show", f"main:{rel}")


def test_control_un_cambio_ajeno_en_otro_archivo_no_impide_empujar(repos):
    """Control: la carrera normal (una vigilancia empuja su archivo mientras corre el audit) se rebasa y se empuja."""
    _empuja_otro(repos, {GUARDIA: '{"g": "vigilancia"}\n'})
    res = _correr_paso(repos)
    assert res.returncode == 0, res.stdout + res.stderr
    assert _en_remoto(repos, GUARDIA) == '{"g": "vigilancia"}\n'
    assert _en_remoto(repos, LATEST) == '{"v": "audit"}\n'
    assert _en_remoto(repos, HISTORY).endswith('{"h": "audit"}\n')
    assert _en_remoto(repos, CONS).endswith("b,2\n")
    assert _en_remoto(repos, PROC) == '{"p": "audit"}\n'


@pytest.mark.parametrize("rel,suyo", [(LATEST, '{"v": "otro"}\n'), (CONS, "llave,vrp\na,1\nc,3\n")],
                         ids=["latest", "consolidado"])
def test_un_cambio_ajeno_en_un_archivo_del_audit_no_se_pisa(repos, rel, suyo):
    """Con -X theirs el remoto quedaba con la versión del audit y el run en verde: el cambio ajeno se perdía."""
    _empuja_otro(repos, {rel: suyo})
    res = _correr_paso(repos)
    assert _en_remoto(repos, rel) == suyo, "el audit pisó la versión más nueva de otro escritor"
    assert res.returncode != 0, "un conflicto en un archivo del audit tiene que dejar el run en rojo, no en verde"
    # Verificador de #1270 (N8b): sin `git rebase --abort` el runner queda a mitad de un rebase y los intentos
    # siguientes ni siquiera rebasan. Con él, el árbol vuelve al commit del audit, sin rebase pendiente.
    gitdir = Path(repos["audit"]) / ".git"
    assert not (gitdir / "rebase-merge").exists() and not (gitdir / "rebase-apply").exists(), \
        "el paso dejó un rebase a medias: falta `git rebase --abort` tras el intento fallido"
    assert _git(repos["audit"], repos["env"], "show", f"HEAD:{rel}") != suyo


def test_no_commitea_archivos_de_otros_duenos(repos):
    """Si el run dejó cambiado un archivo ajeno (el OCR del sync, el JSON de una vigilancia), no entra al commit
    del audit; el dueño ya empujó una versión más nueva y el remoto la conserva. Los resultados del audit sí se
    empujan."""
    _escribir(repos["audit"], OCR, "Fecha_Satelite_UTC,vrp\nviejo,0\n")
    _escribir(repos["audit"], GUARDIA, '{"g": "viejo del run"}\n')
    _empuja_otro(repos, {OCR: "Fecha_Satelite_UTC,vrp\nx,1\ny,2\n", GUARDIA: '{"g": "vigilancia"}\n'})
    res = _correr_paso(repos)
    assert res.returncode == 0, res.stdout + res.stderr
    assert _en_remoto(repos, OCR) == "Fecha_Satelite_UTC,vrp\nx,1\ny,2\n"
    assert _en_remoto(repos, GUARDIA) == '{"g": "vigilancia"}\n'
    assert _en_remoto(repos, LATEST) == '{"v": "audit"}\n'
    archivos = _git(repos["remoto"], repos["env"], "show", "--name-only", "--format=", "main").split()
    assert set(archivos) == {LATEST, HISTORY, CONS, PROC}, archivos


def test_el_paso_no_usa_x_theirs_ni_agrega_directorios_ajenos():
    paso = _paso_commit()
    assert "-X theirs" not in paso and "--strategy-option" not in paso
    # Verificador de #1270 (N6): un push forzado pisaría un commit ajeno llegado entre el pull y el push.
    assert "--force" not in paso and not re.search(r"git push[^\n]*\s-f\b", paso)
    # Una línea por `git add` (el verificador vio una tira de espacios de una continuación rota).
    assert not any(re.search(r"\S {3,}\S", ln) for ln in paso.splitlines() if "git add" in ln)
    adds = [ln.strip() for ln in paso.splitlines() if "git add" in ln]
    texto = " ".join(adds)
    for ajeno in ("data/audit_continuous/ ", "data/mirova_reference/mirova_v1_snapshot/ "):
        assert ajeno not in texto + " ", f"git add de directorio con archivos de otros dueños: {ajeno.strip()}"


def test_el_audit_mantiene_on_entre_comillas():
    """Norway Problem (A43)."""
    claves = list(yaml.safe_load(AUDIT.read_text(encoding="utf-8")).keys())
    assert "on" in claves and True not in claves, claves


def test_el_issue_se_abre_aunque_falle_el_commit():
    """Verificador de #1270 (gravedad 2): con un conflicto el paso «Commit results» sale en rojo y, sin condición,
    GitHub salta el paso del issue: se perdía el aviso FUERA_DE_BANDA o DEGRADADO de la semana, lo más importante del
    audit. Tiene que correr aunque el commit falle (latest.json ya está escrito en el runner) y sólo si el audit corrió.
    """
    pasos = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))["jobs"]["audit"]["steps"]
    audit = [p for p in pasos if p.get("run", "").strip() == "python scripts/auto_audit_weekly.py"]
    issue = [p for p in pasos if p.get("name") == "Open issue if out of band"]
    assert len(audit) == 1 and len(issue) == 1
    nombres = [p.get("name") for p in pasos]
    assert nombres.index("Commit results") < nombres.index("Open issue if out of band")
    cond = str(issue[0].get("if", ""))
    assert "always()" in cond or "!cancelled()" in cond, f"el paso del issue se salta si falla el commit: if={cond!r}"
    id_audit = audit[0].get("id")
    assert id_audit and re.search(rf"steps\.{id_audit}\.outcome\s*==\s*'success'", cond), \
        "el issue sólo debe leer un latest.json que el audit de esta corrida escribió"
    assert "steps.commit" not in cond and "success()" not in cond.replace("!cancelled()", "")


# ── R14FAB-106 (ronda 14 de Codex, acta aprobada por Nicolás el 2026-12-10, decisión 1). El paso corre con `set +e`:
# si `git commit` fallaba (un hook, una identidad rota, un índice bloqueado), el script seguía al bucle, `git pull
# --rebase --autostash` dejaba aparte los cambios sin commitear, `git push` decía «Everything up-to-date» y el paso
# salía 0 sin haber publicado nada. Con `-X theirs` (antes de #1270) el mismo caso salía 1; #1270 volvió silencioso un
# fallo que antes era ruidoso (repro del verificador con git real: D:/vrp-trabajo/temporales/s217/verif_r14/g106/).
# El commit fallido tiene que dejar el paso en rojo; el caso legítimo «sin cambios» sigue en verde.
def _hook_que_falla(r):
    hook = Path(r["audit"]) / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/usr/bin/env bash\necho 'pre-commit de prueba: falla'\nexit 1\n", encoding="utf-8", newline="\n")
    hook.chmod(0o755)


def test_un_commit_fallido_deja_el_paso_en_rojo(repos):
    antes = _git(repos["remoto"], repos["env"], "rev-parse", "main")
    _hook_que_falla(repos)
    res = _correr_paso(repos)
    assert _git(repos["remoto"], repos["env"], "rev-parse", "main") == antes, "con el commit fallido no se publica nada"
    assert _en_remoto(repos, LATEST) == '{"v": 0}\n'
    assert res.returncode != 0, ("un git commit fallido dejó el paso en verde sin publicar nada:\n"
                                 + res.stdout + res.stderr)


def test_un_commit_fallido_no_llega_al_push(repos):
    """El paso se detiene en el commit: no intenta empujar (ni rebasa con los resultados guardados aparte)."""
    _hook_que_falla(repos)
    res = _correr_paso(repos)
    salida = res.stdout + res.stderr
    assert "Everything up-to-date" not in salida and "push attempt" not in salida, salida
    assert _git(repos["audit"], repos["env"], "status", "--porcelain").strip(), \
        "los resultados del audit tienen que quedar en el árbol del runner, sin commitear ni perderse"


def test_control_sin_cambios_sigue_en_verde(repos):
    """El caso legítimo: el audit no cambió nada respecto de main. Sale 0 sin commit ni push."""
    _git(repos["audit"], repos["env"], "checkout", "--", ".")
    antes = _git(repos["remoto"], repos["env"], "rev-parse", "main")
    res = _correr_paso(repos)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "no changes" in res.stdout
    assert _git(repos["remoto"], repos["env"], "rev-parse", "main") == antes


def test_control_sin_cambios_con_hook_que_falla_sigue_en_verde(repos):
    """Sin cambios no se llama a git commit: un hook roto no vuelve rojo el caso legítimo."""
    _git(repos["audit"], repos["env"], "checkout", "--", ".")
    _hook_que_falla(repos)
    res = _correr_paso(repos)
    assert res.returncode == 0 and "no changes" in res.stdout, res.stdout + res.stderr
