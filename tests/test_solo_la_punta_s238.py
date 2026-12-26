# -*- coding: utf-8 -*-
"""S238: antes de subir, cada flujo trae sólo la punta de main, no la historia entera.

POR QUÉ. El NRT publica cada hora lo que vio el satélite. Los trabajos parten de un clon de un solo commit; si mientras corren
se mergea un PR, el merge trae como segundo padre una rama que nació antes de ese corte, y `git pull` baja todo lo que hay
detrás: en la corrida 51737324363 fueron unos 25.900 commits y 1 GB por volcán, y Planchón-Peteroa esperó 734 s con la pasada
ya medida. Se pide sólo la punta y se vuelve a aplicar encima el commit propio, diciendo cuál es (`--onto`), sin buscar una
base común que en un clon de un commit puede no existir.

QUÉ EXIGE. Con dos repos locales y los bloques REALES: (1) el merge ajeno no arrastra historia; (2) quedan las pasadas de los
dos y sólo se agrega el commit propio; (3) un reintento parte siempre del commit propio original; (4) todo flujo programado
usa la misma forma.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_dos_escritores_s236 import RECS, ROOT, WF, Juguete, _git, con_bash  # noqa: E402

FORMA = ('git fetch --no-tags --depth=1 origin main && { [ "$(git rev-parse FETCH_HEAD)" != "$SUBI" ] || exit 0; } '
         '&& git reset -q --keep "$PROPIO" '
         '&& git rebase -X theirs --onto FETCH_HEAD "$PROPIO^" && ')
# Sin programar o semanal, y sin apuro por publicar: siguen como estaban.
APARTE = {"audit-weekly.yml", "reproc-s120-eq16-villarrica.yml", "reproc-s124-ndc-focus.yml", "reproc-s124-villarrica-op-ab.yml"}


def _con_historia(j, n=30):
    """n commits, una rama vieja que nace al principio, y `yo` clonado con un solo commit, como en Actions."""
    for i in range(n):
        (j.otro / "historia.txt").write_text(f"{i}\n" * 50)
        j.subir(j.otro, f"historia {i}")
        if i == 2:
            _git(j.otro, "branch", "rama")
    j.yo = j._clon("yo2", "--depth", "1")


def _merge(j):
    _git(j.otro, "checkout", "-q", "rama")
    (j.otro / "pr.txt").write_text("x\n")
    _git(j.otro, "add", ".")
    _git(j.otro, "commit", "-qm", "PR")
    _git(j.otro, "checkout", "-q", "main")
    _git(j.otro, "merge", "-q", "--no-ff", "-m", "Merge PR", "rama")
    _git(j.otro, "push", "-q", "origin", "main")


@con_bash
@pytest.mark.parametrize("via", ["nrt", "parcial", "sombra"])
def test_un_merge_durante_la_corrida_no_baja_la_historia(tmp_path, via):
    base = [r for n, r in enumerate(RECS) if n not in (58, 59)]
    j = Juguete(tmp_path, via, base)
    _con_historia(j)
    antes = int(_git(j.remoto, "rev-list", "--count", "main"))
    j.escribir(j.otro, base + [RECS[58]], "2026-12-24T01:00:00Z")
    j.subir(j.otro, "otro escritor")
    _merge(j)
    j.escribir(j.yo, base + [RECS[59]], "2026-12-24T02:00:00Z")
    r = j.correr()
    assert r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS, "quedan las pasadas de los dos"
    assert int(_git(j.yo, "rev-list", "--count", "--all")) <= 4, "bajó la historia del merge"
    assert int(_git(j.remoto, "rev-list", "--count", "main")) == antes + 4, "otro, PR, merge y sólo un commit propio"
    assert _git(j.remoto, "show", "main:pr.txt") == "x\n", "lo que trajo el PR sigue"
    assert _git(j.remoto, "diff", "--name-only", "main^", "main").split() == [j.ruta]


FALLA_UN_PUSH = ('git() { if [ "$1" = push ] && [ ! -f .git/ya ]; then touch .git/ya; {entre}; return 1; fi; command git "$@"; }\n')


@con_bash
@pytest.mark.parametrize("mio, final", [(59, RECS), (58, RECS[:59])])
def test_si_el_primer_push_falla_el_segundo_intento_parte_del_commit_propio(tmp_path, mio, final):
    """Con una pasada nueva y con una idéntica a la que ya subió el otro (el commit propio queda vacío)."""
    base = [r for n, r in enumerate(RECS) if n not in (58, 59)]
    j = Juguete(tmp_path, "nrt", base)
    j.escribir(j.otro, base + [RECS[58]], "2026-12-24T01:00:00Z")
    (j.otro / "ajeno.txt").write_text("x\n")
    j.subir(j.otro, "otro 1")
    # Cambia un archivo que ya estaba: si el reintento volviera a aplicar la punta del intento anterior, lo desharía.
    (j.otro / "ajeno.txt").write_text("y\n")
    _git(j.otro, "add", ".")
    _git(j.otro, "commit", "-qm", "otro 2")
    j.escribir(j.yo, base + [RECS[mio]], "2026-12-24T01:00:00Z")
    entre = f'command git -C "{j.otro.as_posix()}" push -q origin HEAD:main'
    r = j.correr(FALLA_UN_PUSH.replace("{entre}", entre))
    assert (j.yo / ".git/ya").exists() and r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == final and _git(j.remoto, "show", "main:ajeno.txt") == "y\n"
    assert int(_git(j.remoto, "rev-list", "--count", "main")) == (4 if mio == 59 else 3)


@con_bash
@pytest.mark.parametrize("via", ["nrt", "parcial"])
def test_si_la_subida_llego_pero_respondio_error_termina_bien(tmp_path, via):
    """GitHub recibe el commit y la respuesta se corta. La punta de main pasa a ser el commit propio, sin padre a la vista:
    antes de reintentar hay que reconocerlo, o el trabajo queda rojo en todos los intentos con el dato ya publicado."""
    j = Juguete(tmp_path, via, RECS[:59])
    j.escribir(j.yo, RECS, "2026-12-24T02:00:00Z")
    r = j.correr('git() { if [ "$1" = push ] && [ ! -f .git/ya ]; then touch .git/ya; command git "$@"; return 1; fi; command git "$@"; }\n')
    assert (j.yo / ".git/ya").exists() and r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS and int(_git(j.remoto, "rev-list", "--count", "main")) == 2


@con_bash
def test_si_no_se_pudo_validar_nunca_termina_bien(tmp_path):
    """Lo propio ya estaba en main (queda vacío) y la revisión falla: no se intentó subir, así que no vale como publicado."""
    j = Juguete(tmp_path, "nrt", RECS[:58])
    j.escribir(j.otro, RECS[:59], "2026-12-24T02:00:00Z")
    j.subir(j.otro, "otro, idéntico")
    j.escribir(j.yo, RECS[:59], "2026-12-24T02:00:00Z")
    r = j.correr('python() { return 1; }\n')
    assert r.returncode != 0


@con_bash
def test_si_el_commit_propio_fallo_no_sale_verde(tmp_path):
    """Un `git commit` que falla (gancho, identidad) dejaba «Everything up-to-date» y el trabajo en verde sin publicar."""
    j = Juguete(tmp_path, "nrt", RECS[:59])
    antes = _git(j.remoto, "rev-parse", "main")
    j.escribir(j.yo, RECS, "2026-12-24T02:00:00Z")
    r = j.correr('git() { [ "$1" = commit ] && return 1; command git "$@"; }\n')
    assert r.returncode != 0 and _git(j.remoto, "rev-parse", "main") == antes


def test_todo_flujo_programado_trae_solo_la_punta():
    vistos = 0
    for f in [*sorted(WF.glob("*.yml")), ROOT / "scripts/publicar_parcial_nrt.sh"]:
        t = re.sub(r"(?m)^\s*#.*$", "", f.read_text(encoding="utf-8"))
        if f.name in APARTE:
            assert "git pull --rebase" in t, f"{f.name}: ya no hace falta en APARTE"
            continue
        assert "git pull" not in t, f"{f.name}: `git pull` baja la historia entera tras un merge"
        for bucle in re.findall(r"for attempt in .*?\n\s*done\n", t, re.S):
            if "git rebase -X" not in bucle:
                continue
            vistos += 1
            assert FORMA in bucle, f.name
        assert t.count(FORMA) == t.count("PROPIO=$(git rev-parse HEAD); SUBI=\n") == len(re.findall(r"&& SUBI=\$\(git rev-parse HEAD\) && git push( origin HEAD:main)? && exit 0", t)), f.name
    assert vistos == 18, vistos   # S241: 22 menos la sombra de los 11, la guardia K y sus vigilancias, más el aviso de protegidas


def test_el_sync_de_mirova_trae_solo_la_punta():
    t = (WF / "sync-mirova-csv.yml").read_text(encoding="utf-8")
    assert "git fetch --no-tags --depth=1 origin main || continue" in t
