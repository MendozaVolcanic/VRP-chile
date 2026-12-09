# -*- coding: utf-8 -*-
"""S216 (R12FZ-110, decisión 3 del acta de la ronda 12 de Codex): un cambio sólo del OCR regenera los JSON por volcán.

POR QUÉ: el tablero no lee los CSV de MIROVA, lee data/mirova/<volcán>.json, que arma
scripts/rebuild_mirova_from_consolidado.py con el consolidado Y el OCR. scripts/sync_mirova_csv.sh los regeneraba sólo
cuando cambiaba el consolidado: si llegaba una fila sólo por OCR (la lectura de los gráficos de MIROVA), el CSV nuevo
se commiteaba pero el tablero seguía mostrando la referencia vieja hasta el siguiente cambio del consolidado (el
verificador midió 3 de 72 commits del OCR desde el 1-nov, 0,84 h de mediana de rezago).

Se corre el script REAL con `bash`, un `curl` falso que sirve los CSV de prueba y un rebuild falso que anota a qué
volcanes se llamó. Se salta si no hay `bash`.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
SH = RAIZ / "scripts" / "sync_mirova_csv.sh"
OCR_REL = "data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv"
CAB_OCR = "timestamp,Fecha_Satelite_UTC,Volcan\n"
CONS = "timestamp,Fecha_Satelite_UTC,Volcan\n1,2026-12-01 05:00:00,Lascar\n"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="falta bash")

CURL_FALSO = """#!/usr/bin/env bash
# Sirve el CSV de prueba según la URL; si el archivo no existe, falla como un curl sin red.
out=""; url=""
while [ $# -gt 0 ]; do
  case "$1" in
    -o) out="$2"; shift 2;;
    --connect-timeout|--max-time) shift 2;;
    -*) shift;;
    *) url="$1"; shift;;
  esac
done
case "$url" in
  *registro_vrp_consolidado.csv) src="$FALSO/consolidado.csv";;
  *registro_vrp_ocr.csv) src="$FALSO/ocr.csv";;
  *) exit 6;;
esac
[ -f "$src" ] || exit 22
cp "$src" "$out"
"""

REBUILD_FALSO = """import sys
with open("rebuild.log", "a", encoding="utf-8") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\\n")
"""


def _escribir(p, texto):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(texto)


def _correr(tmp_path, cons_vigente, cons_nuevo, ocr_vigente, ocr_nuevo):
    arbol, falso, bin_ = tmp_path / "arbol", tmp_path / "falso", tmp_path / "bin"
    (arbol / "scripts").mkdir(parents=True)
    shutil.copy(SH, arbol / "scripts" / "sync_mirova_csv.sh")
    _escribir(arbol / "scripts" / "rebuild_mirova_from_consolidado.py", REBUILD_FALSO)
    _escribir(arbol / "scripts" / "avisar_llaves_perdidas_consolidado.py", "")
    _escribir(arbol / "latest_consolidado.csv", cons_vigente)
    _escribir(arbol / OCR_REL, ocr_vigente)
    if cons_nuevo is not None:
        _escribir(falso / "consolidado.csv", cons_nuevo)
    if ocr_nuevo is not None:
        _escribir(falso / "ocr.csv", ocr_nuevo)
    falso.mkdir(exist_ok=True)
    _escribir(bin_ / "curl", CURL_FALSO)
    os.chmod(bin_ / "curl", 0o755)
    # `python` del script: el mismo intérprete de la prueba, por delante del PATH.
    _escribir(bin_ / "python", f'#!/usr/bin/env bash\nexec "{Path(sys.executable).as_posix()}" "$@"\n')
    os.chmod(bin_ / "python", 0o755)
    salida = tmp_path / "github_output"
    salida.write_text("", encoding="utf-8")
    env = dict(os.environ, FALSO=falso.as_posix(), GITHUB_OUTPUT=salida.as_posix())
    # En Windows (Git Bash) «D:/x» lleva dos puntos y rompe el PATH: se pasa como «/d/x».
    ruta_bin = bin_.as_posix()
    if len(ruta_bin) > 1 and ruta_bin[1] == ":":
        ruta_bin = "/" + ruta_bin[0].lower() + ruta_bin[2:]
    r = subprocess.run(["bash", "-c", f'export PATH="{ruta_bin}:$PATH"; type curl; bash scripts/sync_mirova_csv.sh'],
                       cwd=arbol, env=env, capture_output=True, text=True, timeout=120)
    log = arbol / "rebuild.log"
    llamados = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    out = dict(l.split("=", 1) for l in salida.read_text(encoding="utf-8").splitlines() if "=" in l)
    # Control del instrumento: el curl que corrió es el falso (si no, la prueba bajaría los CSV reales de la red).
    assert f"curl is {ruta_bin}/curl" in r.stdout, r.stdout
    return r, llamados, out


def _tier_a():
    """Los 11 que vigila MIROVA, de la fuente de verdad (volcanoes.yaml, mirova_monitored), no de una lista copiada."""
    with open(RAIZ / "volcanoes.yaml", encoding="utf-8") as fh:
        vs = yaml.safe_load(fh)["volcanoes"]
    return sorted(v["name"] for v in vs if v.get("mirova_monitored"))


def _regenerados(llamados):
    """Volcanes (stem del JSON) que se regeneraron, con repeticiones, ordenados."""
    return sorted(l.split()[0] for l in llamados)


OCR_VIEJO = CAB_OCR + "1,2026-12-01 05:00:00,Lascar\n"
OCR_NUEVO = OCR_VIEJO + "2,2026-12-02 05:00:00,Villarrica\n"


def test_solo_el_ocr_cambia_regenera_los_11(tmp_path):
    """El caso del hallazgo: el consolidado igual, el OCR con una fila nueva."""
    r, llamados, out = _correr(tmp_path, CONS, CONS, OCR_VIEJO, OCR_NUEVO)
    assert r.returncode == 0, r.stdout + r.stderr
    assert out.get("changed") == "false" and out.get("ocr_changed") == "true", out
    assert len(llamados) == 11, f"con sólo el OCR nuevo no se regeneró ningún JSON del tablero: {llamados}"
    # Verificador limpio de #1246: contar 11 no basta; un volcán repetido en lugar de otro dejaría uno congelado.
    assert _regenerados(llamados) == _tier_a(), _regenerados(llamados)
    assert any(l.startswith("Villarrica Villarrica ") for l in llamados)
    assert all(f"--ocr {OCR_REL}" in l and "--source latest_consolidado.csv" in l for l in llamados), llamados


def test_solo_el_consolidado_cambia_regenera_los_11(tmp_path):
    r, llamados, out = _correr(tmp_path, CONS, CONS + "2,2026-12-02 05:00:00,Lascar\n", OCR_VIEJO, OCR_VIEJO)
    assert r.returncode == 0, r.stdout + r.stderr
    assert out.get("changed") == "true" and out.get("ocr_changed") == "false", out
    assert _regenerados(llamados) == _tier_a(), _regenerados(llamados)


def test_nada_cambia_no_regenera(tmp_path):
    """Control negativo: sin cambios no se toca ningún JSON (no hay commit vacío ni trabajo de más)."""
    r, llamados, out = _correr(tmp_path, CONS, CONS, OCR_VIEJO, OCR_VIEJO)
    assert r.returncode == 0, r.stdout + r.stderr
    assert out.get("changed") == "false" and out.get("ocr_changed") == "false", out
    assert llamados == []


def test_ocr_truncado_no_regenera(tmp_path):
    """Un OCR más corto que el vigente es truncamiento: se descarta, no se regenera con él."""
    r, llamados, out = _correr(tmp_path, CONS, CONS, OCR_NUEVO, OCR_VIEJO)
    assert r.returncode == 0, r.stdout + r.stderr
    assert out.get("ocr_bad") == "true" and out.get("ocr_changed") == "false", out
    assert llamados == []


def test_ocr_que_no_baja_no_regenera(tmp_path):
    r, llamados, out = _correr(tmp_path, CONS, CONS, OCR_VIEJO, None)
    assert r.returncode == 0, r.stdout + r.stderr
    assert out.get("ocr_bad") == "true" and out.get("ocr_changed") == "false", out
    assert llamados == []
