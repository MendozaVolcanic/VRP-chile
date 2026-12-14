# -*- coding: utf-8 -*-
"""Higiene de la ficha SDA publicable (S223).

POR QUÉ: la ficha es lo que un ciudadano, el CPLT o un auditor leen. Durante 55 versiones su columna de trazabilidad
publicó rutas del disco local (S218), y S223 encontró 155 rutas con letra de unidad, 16 guiones largos y la palabra
retirada del vocabulario del proyecto. Las rutas de trabajo fuera del repo se escriben sin unidad
(`vrp-trabajo/...`, `codex-vrp/...`; nota bajo «## Historial de versiones»). Y la cabecera de versión, que pone quien
mergea, tiene que nombrar la misma versión que la fila más reciente del historial.
"""
import re
from pathlib import Path

FICHA = Path(__file__).resolve().parents[1] / "docs" / "FICHA_SDA_VRP_CHILE.md"


def _texto():
    return FICHA.read_text(encoding="utf-8")


def test_sin_rutas_del_disco_local():
    t = _texto()
    malas = re.findall(r"(?<![\w/])[A-Za-z]:[\\/][^\s`)|]{0,60}", t) + re.findall(r"(?<![\w.])/[cd]/[^\s`)|]{0,60}", t)
    assert not malas, f"rutas del disco local en la ficha: {malas[:5]}"


def test_sin_guiones_largos_ni_medios():
    t = _texto()
    assert "—" not in t and "–" not in t, "la ficha usa guiones largos o medios; usar coma, dos puntos o paréntesis"


def test_sin_la_palabra_retirada():
    assert not re.search(r"\bpicos?\b", _texto(), flags=re.I), "usar «máximo» o «píxel más caliente»"


def test_cabecera_y_ultima_fila_nombran_la_misma_version():
    t = _texto()
    cab = re.search(r"\*\*Versión:\*\* (v\d+\.\d+), ", t)
    fila = re.search(r"^\| (v\d+\.\d+) \| \d{4}-\d{2}-\d{2} \|", t, flags=re.M)
    assert cab and fila, "no se encontró la cabecera de versión o la primera fila del historial"
    assert cab.group(1) == fila.group(1), f"cabecera {cab.group(1)} y última fila {fila.group(1)} no coinciden"


def test_toda_fila_del_historial_tiene_su_trazabilidad():
    """La fila sin la cuarta columna (v1.20 y v1.29 hasta S223) se ve vacía en la tabla publicada."""
    filas = [l for l in _texto().splitlines() if re.match(r"^\| v\d+\.\d+ \| \d{4}-\d{2}-\d{2} \|", l)]
    cortas = [l[:9] for l in filas if l.count(" | ") < 3 or len(l.rstrip(" |").rsplit(" | ", 1)[-1].strip()) < 4]
    assert filas and not cortas, f"filas sin trazabilidad: {cortas}"
