# -*- coding: utf-8 -*-
"""S217 (seguimiento de los verificadores de #1270 y #1273): el issue FUERA DE BANDA del audit semanal se abre una vez
por semana, un problema distinto de la misma semana queda como comentario en ese issue, y el cuerpo dice si el
latest.json que cita llegó a main.

POR QUÉ. Desde #1270 el paso «Open issue if out of band» de .github/workflows/audit-weekly.yml corre aunque falle
«Commit results» (para no perder el aviso de la semana). Eso dejó dos ruidos que encontró el verificador de #1270:
  1. FUERA_DE_BANDA no tenía dedupe (DEGRADADO sí): un «Re-run jobs» tras el rojo del commit, o un disparo manual en la
     misma semana, abría un segundo issue de la misma semana.
  2. El cuerpo decía «Detalle: data/audit_continuous/latest.json» aunque en esa rama el archivo no hubiera llegado a
     main: quien abre el issue y mira main lee el latest.json de OTRA corrida.
Y el verificador de #1273 vio que el dedupe por semana, solo, callaba un problema distinto: un re-run o un disparo
manual con flags nuevos (el paso anterior refresca la referencia de MIROVA) no dejaba rastro y el issue abierto
conservaba los flags viejos.

Ahora el título lleva la semana ISO (`date -u +%G-W%V`) y el cuerpo una marca con el hash de los flags. Si ya hay un
issue abierto de la semana: con los mismos flags no se hace nada; con flags distintos se comenta ese issue con los
nuevos (ni otro issue ni silencio). Uno de otra semana o cerrado no bloquea (cada semana es una medición nueva; uno
cerrado ya se atendió). Si no se pueden listar los issues, se abre igual: un duplicado es ruido, un aviso perdido no.
El cuerpo compara el latest.json del runner con origin/main recién bajado y lo dice; si no puede comparar, SIN DATO.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el paso viejo? Sí: con un issue abierto de la semana el paso de
origin/main crea otro y su cuerpo no dice nada de main; el de e0cc75491 calla los flags nuevos (rojo_p2.txt y
rojo_r2_p24.txt en D:/vrp-trabajo/temporales/s217/seg_g1/). (2) ¿Puede pasar por no abrir nunca? No: los controles
exigen que se abra sin issues abiertos, con uno de otra semana, con uno cerrado y con la lista de issues caída.

Se ejecuta el texto real del paso en un repo git temporal (remoto desnudo con main y la copia del runner), con un `gh`
falso que respeta --state y --limit, devuelve los issues y guarda cada `issue create` e `issue comment`, y un `date`
que puede fijar el día (FAKE_DATE) para probar el borde de año de la semana ISO.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
AUDIT = RAIZ / ".github" / "workflows" / "audit-weekly.yml"
LATEST = "data/audit_continuous/latest.json"
SEP = "<<ARG>>"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None or shutil.which("git") is None,
                                reason="faltan bash o git")

# Issues abiertos: una línea por issue en GH_TITULOS (su número es la línea); «CERRADO:» al inicio = cerrado.
GH_FALSO = r"""#!/usr/bin/env bash
if [ "$1 $2" = "issue list" ]; then
  [ -n "$GH_FALLA_LIST" ] && { echo "gh: API caida" >&2; exit 1; }
  shift 2; state=open; limit=30; json=""
  while [ $# -gt 0 ]; do
    case "$1" in --state) state=$2; shift 2;; --limit) limit=$2; shift 2;; --json) json=$2; shift 2;; *) shift;; esac
  done
  [ "$json" = "number,title" ] || { echo "gh falso: issue list sin --json number,title" >&2; exit 3; }
  n=0; out=0
  while IFS= read -r linea || [ -n "$linea" ]; do
    n=$((n+1))
    case "$linea" in CERRADO:*) [ "$state" = all ] || continue; linea=${linea#CERRADO:};; esac
    [ "$out" -ge "$limit" ] && break
    printf '%s\t%s\n' "$n" "$linea"; out=$((out+1))
  done < "$GH_TITULOS"
  exit 0
fi
if [ "$1 $2" = "issue view" ]; then
  cat "$GH_CUERPOS/$3.txt" 2>/dev/null; exit 0
fi
if [ "$1 $2" = "issue create" ] || [ "$1 $2" = "issue comment" ]; then
  tipo=$2; shift 2
  n=$(ls "$GH_CREADOS" | wc -l)
  { printf '%s\n<<ARG>>\n' "$tipo"; for a in "$@"; do printf '%s\n<<ARG>>\n' "$a"; done; } > "$GH_CREADOS/c$n.txt"
  exit 0
fi
echo "gh falso: no se esperaba: $*" >&2; exit 2
"""

DATE_FALSO = r"""#!/usr/bin/env bash
real=/usr/bin/date; [ -x "$real" ] || real=/bin/date
if [ -n "$FAKE_DATE" ]; then exec "$real" -d "$FAKE_DATE" "$@"; fi
exec "$real" "$@"
"""


def _paso_issue():
    pasos = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))["jobs"]["audit"]["steps"]
    run = [p["run"] for p in pasos if p.get("name") == "Open issue if out of band"]
    assert len(run) == 1, "no se encontró el paso «Open issue if out of band» en audit-weekly.yml"
    return run[0]


def _latest(verdict, extra=""):
    return ('{"verdict": "%s", "flags": ["flag de prueba%s"], "plataformas": {"avisos": []}, '
            '"informado_aparte": {}, "cobertura": {"avisos": ["aviso de prueba"]}}\n' % (verdict, extra))


def _git(cwd, env, *args):
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


def _script(bin_, nombre, texto):
    f = bin_ / nombre
    f.write_text(texto, encoding="utf-8", newline="\n")
    f.chmod(0o755)


@pytest.fixture
def runner(tmp_path):
    env = dict(os.environ)
    home = tmp_path / "home"
    home.mkdir()
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    _script(bin_, "gh", GH_FALSO)
    _script(bin_, "date", DATE_FALSO)
    creados, cuerpos = tmp_path / "creados", tmp_path / "cuerpos"
    creados.mkdir()
    cuerpos.mkdir()
    (tmp_path / "titulos.txt").write_text("", encoding="utf-8")
    env.update(HOME=str(home), GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t",
               PATH=str(bin_) + os.pathsep + env.get("PATH", ""), GH_CREADOS=str(creados), GH_CUERPOS=str(cuerpos),
               GH_TITULOS=str(tmp_path / "titulos.txt"), GITHUB_SERVER_URL="https://github.com",
               GITHUB_REPOSITORY="o/r", GITHUB_RUN_ID="4242")
    for k in ("GH_FALLA_LIST", "FAKE_DATE"):
        env.pop(k, None)
    remoto = tmp_path / "remoto.git"
    _git(tmp_path, env, "init", "-q", "--bare", "-b", "main", str(remoto))
    copia = tmp_path / "copia"
    _git(tmp_path, env, "clone", "-q", str(remoto), str(copia))
    _git(copia, env, "checkout", "-q", "-b", "main")
    (copia / LATEST).parent.mkdir(parents=True)
    (copia / LATEST).write_text(_latest("FUERA_DE_BANDA"), encoding="utf-8", newline="\n")
    _git(copia, env, "add", LATEST)
    _git(copia, env, "commit", "-q", "-m", "semilla")
    _git(copia, env, "push", "-q", "-u", "origin", "main")
    semana = subprocess.run(["bash", "-c", "date -u +%G-W%V"], env=env, capture_output=True, text=True,
                            check=True).stdout.strip()
    return {"env": env, "copia": copia, "creados": creados, "cuerpos": cuerpos, "tmp": tmp_path, "semana": semana}


def _correr(r, latest=None, titulos=None):
    """Corre el paso; devuelve las acciones NUEVAS sobre issues (create o comment) y la salida."""
    if latest is not None:
        (r["copia"] / LATEST).write_text(latest, encoding="utf-8", newline="\n")
    if titulos is not None:
        Path(r["env"]["GH_TITULOS"]).write_text("".join(t + "\n" for t in titulos), encoding="utf-8", newline="\n")
    antes = {f.name for f in r["creados"].iterdir()}
    script = r["tmp"] / "paso.sh"
    script.write_text(_paso_issue(), encoding="utf-8", newline="\n")
    res = subprocess.run(["bash", "-e", str(script)], cwd=r["copia"], env=r["env"], capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    acciones = []
    for f in sorted(r["creados"].iterdir(), key=lambda f: int(f.stem[1:])):
        if f.name in antes:
            continue
        args = f.read_text(encoding="utf-8").split("\n" + SEP + "\n")
        a = {"tipo": args[0], "cuerpo": args[args.index("--body") + 1]}
        if a["tipo"] == "create":
            a["titulo"] = args[args.index("--title") + 1]
        else:
            a["numero"] = args[1]
        acciones.append(a)
    return acciones, res.stdout


def _abrir(r, titulos_antes=()):
    """Primera corrida de la semana: abre el issue; queda registrado como abierto con su cuerpo, detrás de los demás."""
    acc, _ = _correr(r, titulos=list(titulos_antes))
    assert [a["tipo"] for a in acc] == ["create"]
    numero = len(titulos_antes) + 1
    Path(r["env"]["GH_TITULOS"]).write_text("".join(t + "\n" for t in [*titulos_antes, acc[0]["titulo"]]),
                                            encoding="utf-8", newline="\n")
    (r["cuerpos"] / f"{numero}.txt").write_text(acc[0]["cuerpo"] + "\n", encoding="utf-8", newline="\n")
    return acc[0], numero


def test_sin_issues_abiertos_abre_uno_con_la_semana(runner):
    creados, _ = _correr(runner, titulos=[])
    assert [c["tipo"] for c in creados] == ["create"]
    assert f"(semana {runner['semana']})" in creados[0]["titulo"] and "FUERA DE BANDA" in creados[0]["titulo"]
    assert "\u2014" not in creados[0]["titulo"]   # sin guion largo (regla de redacción)


def test_re_run_con_los_mismos_flags_no_abre_ni_comenta(runner):
    """El re-run tras el rojo del commit abría un segundo issue de la misma semana."""
    _abrir(runner, ["Otro issue cualquiera"])
    acc, salida = _correr(runner)
    assert acc == [], "abrió un segundo issue o comentó sin que cambiaran los flags"
    assert "no se abre otro" in salida


def test_re_run_con_flags_nuevos_comenta_el_issue_de_la_semana(runner):
    """Verificador de #1273: un problema distinto de la misma semana no puede quedar callado."""
    _, numero = _abrir(runner, ["Otro issue cualquiera"])
    acc, _ = _correr(runner, latest=_latest("FUERA_DE_BANDA", " NUEVO"))
    assert [a["tipo"] for a in acc] == ["comment"], "con flags nuevos hay que comentar el issue abierto, y sólo eso"
    assert acc[0]["numero"] == str(numero)
    assert "flag de prueba NUEVO" in acc[0]["cuerpo"] and "NO llegó a main" in acc[0]["cuerpo"]
    # Registrado el comentario, otra corrida con esos mismos flags nuevos ya no repite.
    (runner["cuerpos"] / f"{numero}.txt").write_text(
        (runner["cuerpos"] / f"{numero}.txt").read_text(encoding="utf-8") + acc[0]["cuerpo"] + "\n",
        encoding="utf-8", newline="\n")
    acc2, _ = _correr(runner)
    assert acc2 == []


def test_dedupe_ve_el_issue_detras_de_otros_abiertos(runner):
    """El issue de la semana puede no ser el primero de la lista: la lista tiene que traer más de uno."""
    _abrir(runner, ["uno", "dos", "tres"])
    acc, _ = _correr(runner)
    assert acc == []


def test_uno_abierto_de_otra_semana_no_bloquea(runner):
    """Control: cada semana es una medición nueva; un issue viejo sin cerrar no apaga el aviso de esta."""
    creados, _ = _correr(runner, titulos=["⚠ Auto-audit semanal FUERA DE BANDA: 2000-01-03 (semana 2000-W01)"])
    assert [c["tipo"] for c in creados] == ["create"]


def test_uno_cerrado_de_la_misma_semana_no_bloquea(runner):
    """Un issue cerrado ya se atendió: si el problema vuelve en la semana, aviso nuevo."""
    creados, _ = _correr(runner, titulos=[f"CERRADO:⚠ Auto-audit semanal FUERA DE BANDA: x (semana {runner['semana']})"])
    assert [c["tipo"] for c in creados] == ["create"]


def test_la_semana_es_iso_en_el_borde_del_anio(runner):
    """El 2027-01-01 es de la semana ISO 2026-W53 (%G); con el año calendario (%Y) saldría 2027-W53, otra clave."""
    runner["env"]["FAKE_DATE"] = "2027-01-01 12:00 UTC"
    creados, _ = _correr(runner, titulos=[])
    assert "(semana 2026-W53)" in creados[0]["titulo"], creados[0]["titulo"]


def test_un_degradado_abierto_de_la_semana_no_bloquea_el_fuera_de_banda(runner):
    creados, _ = _correr(runner, titulos=[f"⚠ Auto-audit semanal DEGRADADO: 2000-01-01 (semana {runner['semana']})"])
    assert [c["tipo"] for c in creados] == ["create"]


def test_si_no_se_puede_listar_se_abre_igual(runner):
    """Un duplicado es ruido; un aviso perdido no se recupera."""
    runner["env"]["GH_FALLA_LIST"] = "1"
    creados, _ = _correr(runner, titulos=[f"⚠ Auto-audit semanal FUERA DE BANDA: x (semana {runner['semana']})"])
    assert [c["tipo"] for c in creados] == ["create"]


def test_el_cuerpo_dice_que_latest_esta_en_main(runner):
    creados, _ = _correr(runner, titulos=[])
    cuerpo = creados[0]["cuerpo"]
    assert "está en main" in cuerpo and "NO llegó a main" not in cuerpo and "SIN DATO" not in cuerpo


def test_el_cuerpo_dice_que_latest_no_llego_a_main(runner):
    """La rama de falla de #1270: el commit local no se empujó y main tiene el latest.json de otra corrida."""
    creados, _ = _correr(runner, latest=_latest("FUERA_DE_BANDA", " de esta corrida"), titulos=[])
    cuerpo = creados[0]["cuerpo"]
    assert "NO llegó a main" in cuerpo and "está en main" not in cuerpo
    assert "https://github.com/o/r/actions/runs/4242" in cuerpo


def test_sin_remoto_el_cuerpo_dice_sin_dato(runner):
    _git(runner["copia"], runner["env"], "remote", "set-url", "origin", str(runner["tmp"] / "no_existe.git"))
    creados, _ = _correr(runner, titulos=[])
    cuerpo = creados[0]["cuerpo"]
    assert "SIN DATO" in cuerpo and "está en main" not in cuerpo and "NO llegó a main" not in cuerpo


def test_degradado_sigue_con_su_dedupe_y_dice_si_llego_a_main(runner):
    latest = _latest("DEGRADADO")
    creados, _ = _correr(runner, latest=latest, titulos=["⚠ Auto-audit semanal DEGRADADO: 2000-01-01"])
    assert creados == []
    creados, _ = _correr(runner, latest=latest, titulos=[])
    assert len(creados) == 1 and "DEGRADADO" in creados[0]["titulo"]
    assert "NO llegó a main" in creados[0]["cuerpo"]
