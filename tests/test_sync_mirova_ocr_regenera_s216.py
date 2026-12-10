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

REBUILD_FALSO = """import os, sys
with open("rebuild.log", "a", encoding="utf-8") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\\n")
# R13FAA-108: FALLA_STEM hace fallar el rebuild de ese volcán (como un CSV con una fila que el rebuild no digiere).
if sys.argv[1] in os.environ.get("FALLA_STEM", "").split():
    sys.exit(1)
"""


def _escribir(p, texto):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(texto)


def _correr(tmp_path, cons_vigente, cons_nuevo, ocr_vigente, ocr_nuevo, falla="", mismo_arbol=False):
    """Corre el script. `falla`: volcanes cuyo rebuild falla. `mismo_arbol`: corre otra vez sobre el árbol que dejó
    la corrida anterior (el sync siguiente), sin reescribir los CSV vigentes."""
    arbol, falso, bin_ = tmp_path / "arbol", tmp_path / "falso", tmp_path / "bin"
    if mismo_arbol:
        (arbol / "rebuild.log").unlink(missing_ok=True)
    else:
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
    env = dict(os.environ, FALSO=falso.as_posix(), GITHUB_OUTPUT=salida.as_posix(), FALLA_STEM=falla)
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


# ── S216, R13FAA-108 (ronda 13 de Codex, decisión 3 del acta aprobada por Nicolás el 2026-12-09) ─────────────────────
# Si el rebuild de un volcán falla, el script seguía con salida 0 y un WARN: el workflow commiteaba el CSV nuevo y dejaba
# el JSON viejo del tablero sin aviso, y el sync siguiente, con los CSV iguales, no regeneraba nada (el verificador lo
# reprodujo: D:/vrp-trabajo/temporales/s216/verif_r13/rep_108.txt). Ahora: los demás volcanes se regeneran y se
# commitean igual, el script escribe rebuild_fallo=true (el workflow termina en rojo en un paso final, como con
# ocr_bad) y deja data/mirova/.rebuild_pendiente con los volcanes que fallaron, que hace que el sync siguiente vuelva a
# regenerar aunque los CSV no cambien.

PENDIENTE = "data/mirova/.rebuild_pendiente"


def test_r13faa108_rebuild_que_falla_avisa_y_deja_pendiente(tmp_path):
    r, llamados, out = _correr(tmp_path, CONS, CONS, OCR_VIEJO, OCR_NUEVO, falla="Villarrica")
    assert r.returncode == 0, r.stdout + r.stderr      # sale 0 para que el workflow commitee lo que sí se regeneró
    assert out.get("ocr_changed") == "true" and out.get("rebuild_fallo") == "true", out
    assert _regenerados(llamados) == _tier_a(), "los otros 10 se regeneran igual"
    assert "::error::" in r.stdout and "Villarrica" in r.stdout, r.stdout
    pendiente = tmp_path / "arbol" / PENDIENTE
    assert pendiente.exists() and pendiente.read_text(encoding="utf-8").split() == ["Villarrica"]


def test_r13faa108_el_sync_siguiente_reintenta_aunque_nada_cambie(tmp_path):
    _correr(tmp_path, CONS, CONS, OCR_VIEJO, OCR_NUEVO, falla="Villarrica")
    r, llamados, out = _correr(tmp_path, None, CONS, None, OCR_NUEVO, mismo_arbol=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert out.get("changed") == "false" and out.get("ocr_changed") == "false", out
    assert _regenerados(llamados) == _tier_a(), f"el sync siguiente no reintentó: {llamados}"
    assert out.get("reintento") == "true" and out.get("rebuild_fallo") == "false", out
    assert not (tmp_path / "arbol" / PENDIENTE).exists(), "con el rebuild sano la marca se quita"


def test_r13faa108_si_vuelve_a_fallar_sigue_pendiente(tmp_path):
    _correr(tmp_path, CONS, CONS, OCR_VIEJO, OCR_NUEVO, falla="Villarrica Lascar")
    r, llamados, out = _correr(tmp_path, None, CONS, None, OCR_NUEVO, falla="Lascar", mismo_arbol=True)
    assert out.get("rebuild_fallo") == "true" and out.get("reintento") == "true", out
    assert (tmp_path / "arbol" / PENDIENTE).read_text(encoding="utf-8").split() == ["Lascar"]


def test_r13faa108_control_sin_fallo_no_marca(tmp_path):
    r, llamados, out = _correr(tmp_path, CONS, CONS, OCR_VIEJO, OCR_NUEVO)
    assert out.get("rebuild_fallo") == "false" and out.get("reintento") == "false", out
    assert not (tmp_path / "arbol" / PENDIENTE).exists()


WF = RAIZ / ".github" / "workflows" / "sync-mirova-csv.yml"


def _pasos():
    with open(WF, encoding="utf-8") as fh:
        wf = yaml.safe_load(fh)
    assert "on" in wf, "Norway Problem (A43): la clave «on» tiene que ir entre comillas"
    return wf["jobs"]["sync"]["steps"]


def test_r13faa108_el_workflow_termina_en_rojo_si_fallo_un_rebuild():
    pasos = _pasos()
    nombres = [p.get("name", "") for p in pasos]
    i_push = next(i for i, p in enumerate(pasos) if p.get("id") == "push")
    falla = [i for i, p in enumerate(pasos)
             if "rebuild_fallo" in str(p.get("if", "")) and "exit 1" in str(p.get("run", ""))]
    assert len(falla) == 1, nombres
    paso = pasos[falla[0]]
    assert falla[0] > i_push, "el paso rojo va después del push: lo regenerado se commitea igual"
    cond = paso["if"].replace(" ", "")
    assert cond.startswith("always()&&"), cond
    assert "steps.bajar.outputs.rebuild_fallo=='true'" in cond and "steps.push.outputs.rebuild_fallo=='true'" in cond


def test_r13faa108_el_reintento_sin_cambios_se_commitea():
    """Un sync que sólo reintenta (CSV iguales) igual tiene que commitear los JSON regenerados y la marca quitada."""
    push = next(p for p in _pasos() if p.get("id") == "push")
    assert "steps.bajar.outputs.reintento == 'true'" in push["if"], push["if"]
    assert "data/mirova/" in push["run"]
