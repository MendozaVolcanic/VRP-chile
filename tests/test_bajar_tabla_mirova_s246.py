# -*- coding: utf-8 -*-
"""S246: la tabla de MIROVA llega aunque raw.githubusercontent.com esté caído, y una página de error no pasa por tabla.

POR QUÉ. Sin la tabla de esta noche no hay aviso: el 2026-12-28 un 503 botó dos avisos diarios en una hora. Se prueba con un
curl falso que responde según la vía; no usa la red.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
_git = shutil.which("git")
_b = Path(_git).resolve().parents[1] / "bin" / "bash.exe" if os.name == "nt" and _git else None
BASH = str(_b) if _b and _b.exists() else shutil.which("bash")
TABLA = "timestamp,Fecha_Satelite_UTC,VRP_MW\\n1,2026-12-28 05:00:00,2.0\\n"
CURL = """#!/usr/bin/env bash
echo "$*" >> "$REG"
while [ $# -gt 0 ]; do case "$1" in -o) O="$2"; shift;; https://*) U="$1";; esac; shift; done
case "$U" in *raw.githubusercontent*) M=$RAW;; *) M=$API;; esac
case "$M" in ok) printf "%s" > "$O";; html) printf "<html>error</html>\\nx\\n" > "$O";; vacia) printf "timestamp,Fecha_Satelite_UTC\\n" > "$O";; *) exit 22;; esac
""" % TABLA


def correr(tmp_path, raw, api, token="t0"):
    (tmp_path / "bin").mkdir()
    (tmp_path / "curl_falso.sh").write_text(CURL, encoding="utf-8", newline="\n")
    guion = (RAIZ / "scripts" / "bajar_tabla_mirova.sh").read_text(encoding="utf-8")
    (tmp_path / "g.sh").write_text('curl() { bash ./curl_falso.sh "$@"; }\n' + guion, encoding="utf-8", newline="\n")
    env = dict(os.environ, RAW=raw, API=api, REG="reg.txt", GH_TOKEN=token)
    r = subprocess.run([BASH, "g.sh", "ref"], cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8")
    reg = (tmp_path / "reg.txt").read_text(encoding="utf-8").splitlines()
    return r, reg


@pytest.mark.parametrize("raw,api,ok,llamadas", [
    ("ok", "cae", True, 2), ("cae", "ok", True, 4), ("html", "ok", True, 4), ("vacia", "ok", True, 4),
    ("cae", "cae", False, 2), ("cae", "html", False, 2)])
def test_la_tabla_llega_o_falla_en_voz_alta(tmp_path, raw, api, ok, llamadas):
    r, reg = correr(tmp_path, raw, api)
    assert (r.returncode == 0) is ok, r.stdout + r.stderr
    assert len(reg) == llamadas
    if ok:
        for f in ("registro_vrp_consolidado.csv", "registro_vrp_ocr.csv"):
            assert (tmp_path / "ref" / f).read_text(encoding="utf-8").startswith("timestamp,Fecha_Satelite_UTC")
    else:
        assert "::error::" in r.stdout
    assert all("--retry-all-errors" in x and "--retry-max-time 60" in x for x in reg)
    assert not any("t0" in x for x in reg if "raw.githubusercontent" in x), "el token sólo va a la API"


def test_sin_token_tambien_corre(tmp_path):
    r, reg = correr(tmp_path, "cae", "ok", token="")
    assert r.returncode == 0 and not any("Authorization" in x for x in reg)


@pytest.mark.parametrize("wf", ["aviso-protegidas.yml", "comparacion-via-k.yml"])
def test_los_dos_flujos_diarios_lo_usan(wf):
    d = yaml.safe_load((RAIZ / ".github" / "workflows" / wf).read_text(encoding="utf-8"))
    pasos = next(iter(d["jobs"].values()))["steps"]
    p = [x for x in pasos if "bajar_tabla_mirova.sh" in x.get("run", "")]
    assert len(p) == 1 and p[0]["env"] == {"GH_TOKEN": "${{ github.token }}"}
    assert not any("raw.githubusercontent.com/MendozaVolcanic/Mirova-v1" in x.get("run", "") for x in pasos)
