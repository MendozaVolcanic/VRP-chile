# -*- coding: utf-8 -*-
"""S254: el paquete que rehace el 29-dic-2026 en los 11 volcanes. POR QUÉ: reescribe records publicados; un record de otro
commit, de otro perfil o una rápida que no sea de Aqua se vería como un escalón que no es del volcán."""
import gzip
import json
import re
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "experiments" / "_s249_historia"))
sys.path.insert(0, str(RAIZ / "tests"))
import aplicar_historia as A  # noqa: E402
import caja_caulle_hasta_s255 as CAJA  # noqa: E402

AQUI = RAIZ / "experiments" / "_s254_dia29"
TEXTO = (AQUI / "aplicar_dia29.sh").read_text(encoding="utf-8")
PERFIL, DIA = "_s172_retro_s251", "2026-12-29"
SHAS = set(re.search(r"--codigo-sha ([\w,]+)", TEXTO).group(1).split(","))


@pytest.fixture(autouse=True)
def _caja_de_su_fecha(monkeypatch):
    CAJA.poner(monkeypatch, A.RG)


def _gz(nombre):
    return json.loads(gzip.decompress((AQUI / "union" / nombre).read_bytes()))


def test_el_guion_dice_lo_que_se_aprobo():
    for x in (f"--perfil {PERFIL} ", f"--desde {DIA} ", f"--hasta {DIA} ", "--max-sin-par 0 ", "--max-agregados 0 ", "--aplicar"):
        assert x in TEXTO
    assert len(SHAS) == 2 and all(re.fullmatch(r"[0-9a-f]{40}", s) for s in SHAS)


@pytest.mark.parametrize("volcan", A.LOS_11)
def test_la_union_es_de_un_solo_metodo(volcan):
    u, inf = _gz(f"{volcan}.json.gz"), json.loads((AQUI / "union" / "informe_union.json").read_text(encoding="utf-8"))["volcanes"]
    A.validar_union(u, inf[volcan], volcan, DIA, DIA, SHAS, PERFIL)
    rap = _gz("rapidas_aqua.json.gz")["volcanes"].get(volcan, [])
    A.validar_rapidas(rap, volcan, SHAS, PERFIL)
    assert {A.clave(r) for r in rap} == {A.clave(r) for r in u["records"] if r["sensor"] == "MODIS_AQUA"}   # Isluga no tuvo pasada de Aqua ese día
    assert {A.dia(r) for r in u["records"]} == {DIA}
    colado = json.loads(json.dumps(u))   # control: un record de otro commit tiene que rehusar todo
    colado["records"][3]["regimen"]["codigo_sha"] = "0" * 40
    with pytest.raises(A.Rehusado):
        A.validar_union(colado, inf[volcan], volcan, DIA, DIA, SHAS, PERFIL)
