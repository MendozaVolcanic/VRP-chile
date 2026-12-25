# -*- coding: utf-8 -*-
"""A-09 y V18-A2-701 (S236): dos procesos que publican pasadas del mismo volcán a la vez no se borran una a la otra.

POR QUÉ. Cada pasada del satélite es una observación que no se repite. El NRT y los barridos escriben el mismo archivo por
volcán; si uno sube mientras el otro procesa, `git pull --rebase -X theirs` mezcla los dos JSON como texto, y cuando las dos
pasadas nuevas quedan pegadas (0 o 1 record entre ellas) se queda sólo con la del que sube último. El archivo sigue siendo
válido y el trabajo sale verde: la pasada desaparece del tablero sin aviso (ronda 18 de Codex).

QUÉ EXIGE. Se corren los bloques REALES de commit de los flujos contra un remoto de juguete. (1) Quedan las dos pasadas.
(2) En una clave repetida gana la recién procesada. (3) Lo que un escritor borró a propósito sigue borrado. (4) Si nadie más
tocó el archivo, el commit sube tal cual. (5) Si no se puede garantizar, no se sube y el trabajo sale rojo con el volcán.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
V = "Lascar"
BASH = shutil.which("bash") if sys.platform != "win32" else next(
    (p for p in (r"C:\Program Files\Git\bin\bash.exe",) if Path(p).exists()), None)
con_bash = pytest.mark.skipif(BASH is None, reason="sin bash")


def _bloque(flujo, trabajo):
    pasos = yaml.safe_load((WF / flujo).read_text(encoding="utf-8"))["jobs"][trabajo]["steps"]
    return next(p["run"] for p in pasos if "git push" in (p.get("run") or ""))


def _guion(via):
    if via == "parcial":
        txt = (ROOT / "scripts/publicar_parcial_nrt.sh").read_text(encoding="utf-8").replace('"$1"', V)
    else:
        txt = _bloque(*RUTAS[via][:2])
    for k, v in (("matrix.volcano", V), ("matrix.carpeta", "mirova_equivalent")):
        txt = txt.replace("${{ %s }}" % k, v)
    assert "${{" not in txt
    corto = re.sub(r"(?m)^\s*sleep [^\n]+$", "  :", txt)     # la espera entre intentos sólo alarga la prueba
    assert corto != txt
    return corto


RUTAS = {"nrt": ("nrt.yml", "process", "mirova_equivalent"),
         "parcial": (None, None, "mirova_equivalent"),
         "huecos": ("barrido-huecos.yml", "process", "mirova_equivalent"),
         "huecos_sombra": ("barrido-huecos.yml", "sombra", "sombra_34"),
         "standard": ("barrido-nrt-standard.yml", "reprocesar", "mirova_equivalent"),
         # S238: la sombra diaria choca con los dos barridos; los rellenos a mano, con los barridos del mismo volcán.
         "sombra": ("sombra-34.yml", "process", "sombra_34"),
         "tier_a": ("backfill-tier-a.yml", "backfill", "mirova_equivalent"),
         "geometria": ("backfill-geometry.yml", "geometry", "mirova_equivalent")}


def _r(i, **k):
    """Record de varias líneas, como los de store.py, para que git los mezcle igual que en producción."""
    return {"datetime_utc": f"2026-12-{1 + i // 24:02d} {i % 24:02d}:06", "sensor": "VIIRS_NOAA20", "vrp_mw": 0.0,
            "product_version": "nrt", "granule": f"VNP{i:05d}", "processed_utc": f"p{i}", **k}


RECS = [_r(i) for i in range(60)]


def _k(r):
    return r["datetime_utc"], r["sensor"]


def _git(cwd, *a, check=True):
    return subprocess.run(["git", *a], cwd=cwd, check=check, capture_output=True, text=True, encoding="utf-8").stdout


class Juguete:
    """Remoto bare y dos clones: `yo` (superficial, como actions/checkout) y `otro`."""

    def __init__(self, base, via, records):
        self.via, self.dir, self.remoto = via, base, base / "remoto.git"
        self.ruta = f"data/{RUTAS[via][2]}/{V}.json"
        _git(base, "init", "-q", "--bare", "-b", "main", str(self.remoto))
        self.otro = self._clon("otro")
        (self.otro / "scripts").mkdir()
        for n in ("validar_parcial_nrt.py", "validar_tras_rebase.py", "unir_cobertura.py"):
            if (ROOT / "scripts" / n).exists():
                shutil.copy(ROOT / "scripts" / n, self.otro / "scripts" / n)
        self.escribir(self.otro, records, "2026-12-24T00:00:00Z")
        _git(self.otro, "checkout", "-q", "-B", "main")
        self.subir(self.otro, "base")
        self.yo = self._clon("yo", "--depth", "1")

    def _clon(self, nombre, *extra):
        d = self.dir / nombre
        subprocess.run(["git", "clone", "-q", "-c", "core.autocrlf=false", *extra, self.remoto.as_uri(), str(d)], check=True, capture_output=True)
        for k, v in (("user.name", nombre), ("user.email", "x@local")):
            _git(d, "config", k, v)
        return d

    def escribir(self, clon, records, updated, ruta=None):
        p = clon / (ruta or self.ruta)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", newline="\n") as f:
            json.dump({"volcano": V, "updated": updated,
                       "records": sorted(records, key=lambda r: r["datetime_utc"])}, f, indent=2)

    def subir(self, clon, mensaje):
        _git(clon, "add", ".")
        _git(clon, "commit", "-qm", mensaje)
        _git(clon, "push", "-q", "origin", "HEAD:main")

    def correr(self, antes=""):
        env = dict(os.environ, VRP_START="2026-12-01", VRP_END="2026-12-03", PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
                   PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        g = self.dir / "bloque.sh"
        g.write_bytes((antes + _guion(self.via)).replace("\r\n", "\n").encode("utf-8"))
        return subprocess.run([BASH, *([] if self.via == "parcial" else ["-e"]), str(g)], cwd=self.yo, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")

    def publicado(self, ruta=None):
        return json.loads(_git(self.remoto, "show", f"main:{ruta or self.ruta}"))["records"]


@pytest.fixture
def juguete(tmp_path):
    return lambda via, records: Juguete(tmp_path, via, records)


def _choque(j, base, remota, local):
    j.escribir(j.otro, base + [remota], "2026-12-24T01:00:00Z")
    j.subir(j.otro, "otro escritor")
    j.escribir(j.yo, base + [local], "2026-12-24T02:00:00Z")
    return j.correr()


# ── los casos del veredicto, por cada ruta de commit ──
@con_bash
@pytest.mark.parametrize("via", list(RUTAS))
@pytest.mark.parametrize("donde, ia, ib", [("mismo punto al final", 58, 59), ("mismo punto al medio", 30, 31),
                                           ("un record entre medio", 57, 59), ("lejos", 5, 59)])
def test_quedan_las_dos_pasadas(juguete, via, donde, ia, ib):
    base = [r for n, r in enumerate(RECS) if n not in (ia, ib)]
    j = juguete(via, base)
    r = _choque(j, base, RECS[ia], RECS[ib])
    assert r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS
    assert int(_git(j.remoto, "rev-list", "--count", "main")) == 3, "un solo commit por escritor"


# ── casos legítimos: nada de esto se bloquea ──
@con_bash
def test_sin_otro_escritor_el_commit_sube_tal_cual(juguete):
    j = juguete("nrt", RECS[:59])
    j.escribir(j.yo, RECS, "2026-12-24T02:00:00Z")
    bytes_mios = (j.yo / j.ruta).read_bytes()
    r = j.correr()
    assert r.returncode == 0, r.stdout + r.stderr
    assert _git(j.remoto, "show", f"main:{j.ruta}").encode() == bytes_mios


@con_bash
def test_dos_volcanes_a_la_vez(juguete):
    j = juguete("nrt", RECS[:59])
    otra = "data/mirova_equivalent/Llaima.json"
    j.escribir(j.otro, RECS, "2026-12-24T01:00:00Z", otra)
    j.subir(j.otro, "NRT update Llaima")
    j.escribir(j.yo, RECS, "2026-12-24T02:00:00Z")
    r = j.correr()
    assert r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS and j.publicado(otra) == RECS


@con_bash
@pytest.mark.parametrize("via", list(RUTAS))
def test_el_remoto_cambia_entre_validar_y_empujar(juguete, via):
    """Un gancho local de pre-push hace que otro escritor suba justo después de validar: ese push se rechaza y el
    intento siguiente tiene que conservar las TRES pasadas (la que ya estaba, la que se coló y la propia)."""
    base = [r for n, r in enumerate(RECS) if n not in (57, 58, 59)]
    j = juguete(via, base)
    j.escribir(j.otro, base + [RECS[57]], "2026-12-24T01:00:00Z")
    j.subir(j.otro, "otro 1")
    j.escribir(j.otro, base + RECS[57:59], "2026-12-24T01:30:00Z")
    _git(j.otro, "commit", "-qam", "otro 2")
    gancho = j.yo / ".git/hooks/pre-push"
    gancho.parent.mkdir(exist_ok=True)
    gancho.write_bytes(f'#!/bin/sh\n[ -f .git/usado ] && exit 0\ntouch .git/usado\nunset GIT_DIR\n'
                       f'git -C "{j.otro.as_posix()}" push -q origin HEAD:main\n'.encode())
    gancho.chmod(0o755)
    j.escribir(j.yo, base + [RECS[59]], "2026-12-24T02:00:00Z")
    r = j.correr()
    assert (j.yo / ".git/usado").exists(), "el segundo escritor no llegó a colarse"
    assert r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS


@con_bash
def test_overwrite_gana_lo_recien_procesado_y_no_pisa_lo_ajeno(juguete):
    """Reproceso con overwrite: cambia el record 58. Otro escritor cambió el 58 y el 10 y agregó el 59."""
    j = juguete("nrt", RECS[:59])
    ajeno = [dict(r) for r in RECS]
    ajeno[58]["vrp_mw"], ajeno[10]["vrp_mw"] = 7.0, 3.0
    j.escribir(j.otro, ajeno, "2026-12-24T01:00:00Z")
    j.subir(j.otro, "otro")
    mio = [dict(r) for r in RECS[:59]]
    mio[58]["vrp_mw"] = 9.0
    j.escribir(j.yo, mio, "2026-12-24T02:00:00Z")
    r = j.correr()
    assert r.returncode == 0, r.stdout + r.stderr
    p = {_k(x): x["vrp_mw"] for x in j.publicado()}
    assert len(p) == 60 and p[_k(RECS[58])] == 9.0 and p[_k(RECS[10])] == 3.0 and _k(RECS[59]) in p


@con_bash
@pytest.mark.parametrize("quien", ["yo", "otro"])
def test_una_clave_quitada_a_proposito_no_se_bloquea_ni_revive(juguete, quien):
    """Limpieza de repetidos, cese de un satélite o pasada que queda con otra hora: la clave vieja se va y la nueva entra."""
    j = juguete("nrt", RECS[:58])
    limpio, normal = RECS[:20] + RECS[21:58] + [RECS[59]], RECS[:59]
    j.escribir(j.otro, limpio if quien == "otro" else normal, "2026-12-24T01:00:00Z")
    j.subir(j.otro, "otro")
    j.escribir(j.yo, limpio if quien == "yo" else normal, "2026-12-24T02:00:00Z")
    r = j.correr()
    assert r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS[:20] + RECS[21:]


@con_bash
def test_la_misma_pasada_en_los_dos_no_queda_repetida(juguete):
    """Copahue 2026-11-18 (S190): la misma pasada procesada dos veces quedó con dos records."""
    j = juguete("nrt", RECS[:58])
    r = _choque(j, RECS[:58], _r(58, vrp_mw=1.0), _r(58, vrp_mw=2.0))
    assert r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS[:58] + [_r(58, vrp_mw=2.0)]


@con_bash
def test_archivo_nuevo_de_un_volcan(juguete):
    """Primera vez de un volcán en la sombra: el archivo no existe ni en la base ni en el remoto."""
    j = juguete("huecos_sombra", RECS[:3])
    nueva = f"data/mirova_equivalent/{V}.json"
    j.via, j.ruta = "huecos", nueva
    j.escribir(j.yo, RECS, "2026-12-24T02:00:00Z")
    r = j.correr()
    assert r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS


# ── lo que sí se detiene ──
@con_bash
@pytest.mark.parametrize("via", list(RUTAS))
def test_si_no_se_puede_garantizar_queda_rojo_y_no_sube(juguete, via):
    """El JSON publicado quedó ilegible en main mientras se procesaba: no hay cómo saber qué pasadas trae."""
    j = juguete(via, RECS[:58])
    (j.otro / j.ruta).write_bytes((j.otro / j.ruta).read_bytes()[:-40])
    j.subir(j.otro, "roto")
    antes = _git(j.remoto, "rev-parse", "main")
    j.escribir(j.yo, RECS[:59], "2026-12-24T02:00:00Z")
    r = j.correr()
    assert r.returncode != 0 and _git(j.remoto, "rev-parse", "main") == antes
    assert re.search(rf"::error::.*{V}", r.stdout), r.stdout


# ── la guarda final, sola (no depende de que la unión esté bien hecha) ──
def _modulo():
    spec = importlib.util.spec_from_file_location("vtr", ROOT / "scripts/validar_tras_rebase.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_la_guarda_ve_una_pasada_perdida_de_cualquiera_de_los_dos():
    m = _modulo()
    base, propio, remoto = RECS[:10], RECS[:10] + [RECS[11]], RECS[:11]
    assert m.perdidas(base, propio, remoto, RECS[:12]) == set()
    assert m.perdidas(base, propio, remoto, propio) == {_k(RECS[10])}
    assert m.perdidas(base, propio, remoto, remoto) == {_k(RECS[11])}
    assert m.perdidas(base, base[1:], base, base[1:]) == set(), "borrada a propósito"


@con_bash
def test_si_la_union_falla_la_guarda_no_deja_subir(juguete):
    """La unión, saboteada para perder la pasada ajena: el trabajo tiene que salir rojo."""
    j = juguete("nrt", RECS[:58])
    guion = j.otro / "scripts/validar_tras_rebase.py"
    txt = guion.read_text(encoding="utf-8")
    assert txt.count("def unir(base, propio, remoto):") == 1
    guion.write_text(txt.replace("def main(", "def unir(base, propio, remoto):\n    return propio\n\n\ndef main(", 1),
                     encoding="utf-8")
    j.subir(j.otro, "sabotaje")
    _git(j.yo, "pull", "-q", "origin", "main")
    r = _choque(j, RECS[:58], RECS[58], RECS[59])
    assert r.returncode != 0 and _k(RECS[59]) not in {_k(x) for x in j.publicado()}


# ── los flujos ──
def test_toda_ruta_valida_entre_el_rebase_y_el_push():
    for via in RUTAS:
        t = _guion(via)
        assert re.search(r'git fetch --no-tags --depth=1 origin main && \{ \[ "\$\(git rev-parse FETCH_HEAD\)" != "\$SUBI" \] \|\| exit 0; \} && git reset -q --keep "\$PROPIO" && git rebase -X theirs --onto FETCH_HEAD "\$PROPIO\^" && python scripts/validar_tras_rebase\.py "\$PROPIO" '
                         r"&& SUBI=\$\(git rev-parse HEAD\) && git push( origin HEAD:main)? && exit 0", t), via
        assert t.index("git commit") < t.index("PROPIO=$(git rev-parse HEAD)") < t.index("for attempt in"), via


def test_nrt_no_dice_que_gana_el_remoto():
    t = (WF / "nrt.yml").read_text(encoding="utf-8")
    assert "aceptando lo del remoto" not in t and "aceptar el remoto" not in t
