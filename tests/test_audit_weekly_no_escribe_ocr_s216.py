# -*- coding: utf-8 -*-
"""S216 (hueco de alcance del verificador de #1246): el OCR del snapshot sólo lo escribe el sync.

POR QUÉ: el tablero no lee los CSV de MIROVA, lee data/mirova/<volcán>.json, que arma
scripts/rebuild_mirova_from_consolidado.py con el consolidado Y el OCR. Desde #1246, scripts/sync_mirova_csv.sh
regenera esos JSON cuando el OCR cambia. Pero el cambio se detecta por borde (`cmp` contra el OCR commiteado):
si otro camino commitea el OCR nuevo antes, el sync siguiente lo ve igual (ocr_changed=false) y el tablero queda con
la referencia vieja hasta el próximo cambio del consolidado. Ese otro camino era .github/workflows/audit-weekly.yml,
que bajaba el OCR a la misma ruta y lo commiteaba sin regenerar nada (y sin las defensas del sync contra un OCR
vacío o truncado).

El arreglo no duplica el rebuild en el audit: deja al sync como único escritor del OCR del snapshot. Esta prueba
fija esa invariante para todos los workflows, no sólo para el audit:
  1. ningún paso de ningún workflow escribe en la ruta del snapshot (copias en $RUNNER_TEMP sí valen);
  2. el paso de refresco del audit, ejecutado con un curl falso, no toca el OCR (prueba de comportamiento,
     independiente de cómo esté escrito el comando);
  3. el sync sigue siendo quien lo escribe.
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
WF = RAIZ / ".github" / "workflows"
AUDIT = WF / "audit-weekly.yml"
SYNC_SH = RAIZ / "scripts" / "sync_mirova_csv.sh"
OCR_REL = "data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv"

# Escritura en la ruta del snapshot: `-o RUTA`, `> RUTA`, `>> RUTA`, `tee RUTA`, `cp/mv/install ... RUTA`,
# `--output RUTA`. La ruta puede ir entre comillas o con ./ delante.
_RUTA = r"""["']?(?:\./)?data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr\.csv"""
ESCRITURA = re.compile(
    r"(?:(?:^|\s)(?:-o|--output)\s*|>>?\s*|\btee\s+(?:-a\s+)?)" + _RUTA
    + r"|\b(?:cp|mv|install)\b[^\n]*\s" + _RUTA)


def _pasos_run(path):
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    for nombre_job, job in (doc.get("jobs") or {}).items():
        for paso in job.get("steps") or []:
            if isinstance(paso, dict) and "run" in paso:
                yield nombre_job, paso.get("name", "?"), paso["run"]


def test_el_audit_mantiene_on_entre_comillas():
    """Norway Problem (A43): sin comillas, yaml lee `on` como True y el workflow pierde sus disparadores."""
    claves = list(yaml.safe_load(AUDIT.read_text(encoding="utf-8")).keys())
    assert "on" in claves and True not in claves, claves


def test_el_patron_de_escritura_reconoce_lo_que_hacia_el_audit():
    """Control del instrumento (A110): el patrón tiene que reconocer la línea que había en origin/main antes del
    arreglo, y no confundir una copia a $RUNNER_TEMP ni un `git add`."""
    assert ESCRITURA.search("curl -fsSL -o " + OCR_REL + " \\")
    assert ESCRITURA.search('curl -fsSL "$URL" > ' + OCR_REL)
    assert ESCRITURA.search("cp /tmp/x.csv ./" + OCR_REL)
    assert not ESCRITURA.search('curl -fsSL -o "$RUNNER_TEMP/ref/registro_vrp_ocr.csv" \\')
    assert not ESCRITURA.search("git add " + OCR_REL)
    assert not ESCRITURA.search("python x.py --ocr " + OCR_REL)


def test_ningun_workflow_escribe_el_ocr_del_snapshot():
    culpables = []
    for wf in sorted(WF.glob("*.yml")) + sorted(WF.glob("*.yaml")):
        for job, paso, run in _pasos_run(wf):
            if ESCRITURA.search(run):
                culpables.append(f"{wf.name} / {job} / {paso}")
    assert not culpables, (
        "estos pasos escriben el OCR del snapshot sin pasar por scripts/sync_mirova_csv.sh, así que el sync "
        "siguiente lo ve sin cambios y no regenera los JSON del tablero: " + "; ".join(culpables))


CURL_FALSO = """#!/usr/bin/env bash
# Escribe algo en cualquier destino -o (o en stdout), como un curl con red.
out=""
while [ $# -gt 0 ]; do
  case "$1" in
    -o|--output) out="$2"; shift 2;;
    *) shift;;
  esac
done
tabla() { printf "bajado,por,curl,Fecha_Satelite_UTC\\n1,2,3,4\\n"; }
if [ -n "$out" ]; then mkdir -p "$(dirname "$out")"; tabla > "$out"; else tabla; fi
"""


@pytest.mark.skipif(shutil.which("bash") is None, reason="falta bash")
def test_el_refresco_del_audit_no_toca_el_ocr(tmp_path):
    pasos = [run for _, nombre, run in _pasos_run(AUDIT) if "Refresh ground truth" in nombre]
    assert len(pasos) == 1, "no se encontró el paso de refresco en audit-weekly.yml"
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    curl = bin_ / "curl"
    curl.write_text(CURL_FALSO, encoding="utf-8", newline="\n")
    curl.chmod(0o755)
    ocr = tmp_path / OCR_REL
    ocr.parent.mkdir(parents=True)
    ocr.write_text("timestamp,Fecha_Satelite_UTC,Volcan\n", encoding="utf-8", newline="\n")
    antes = ocr.read_bytes()
    # S249: la descarga vive en scripts/bajar_tabla_mirova.sh, que el paso llama desde la raíz del repo.
    (tmp_path / "scripts").mkdir()
    shutil.copy(RAIZ / "scripts" / "bajar_tabla_mirova.sh", tmp_path / "scripts")
    paso = tmp_path / "paso.sh"
    paso.write_text(pasos[0], encoding="utf-8", newline="\n")
    env = dict(os.environ, RUNNER_TEMP=(tmp_path / "temporal").as_posix())
    env["PATH"] = bin_.as_posix() + os.pathsep + env.get("PATH", "")
    r = subprocess.run(["bash", "-c", f'export PATH="{bin_.as_posix()}:$PATH"; bash -eu paso.sh'],
                       cwd=tmp_path, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    # Control: el curl falso sí corrió (el consolidado del snapshot cambió); si no, la prueba no mide nada.
    cons = tmp_path / "data/mirova_reference/mirova_v1_snapshot/registro_vrp_consolidado.csv"
    assert cons.exists() and "bajado,por,curl" in cons.read_text(encoding="utf-8")
    assert ocr.read_bytes() == antes, "el paso de refresco del audit reescribió el OCR del snapshot"


def test_el_sync_sigue_siendo_quien_escribe_el_ocr():
    """Si el sync dejara de escribirlo, nadie lo refrescaría y la referencia se congelaría sin aviso (S126)."""
    texto = SYNC_SH.read_text(encoding="utf-8")
    assert "OCR=" + OCR_REL in texto
    assert 'mv "$OCR.new" "$OCR"' in texto
