# -*- coding: utf-8 -*-
"""S252: el paquete que reemplaza septiembre a diciembre de 2026 en los 11 volcanes.

POR QUÉ. El reemplazo reescribe unos 23 mil records publicados. Si la unión trajera un día de menos, un record medido con otras reglas o
de otro commit, el gráfico mostraría un escalón que no es del volcán. Aquí se comprueba el paquete antes de que el flujo lo use."""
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

AQUI = RAIZ / "experiments" / "_s252_etapa1"
TEXTO = (AQUI / "aplicar_etapa1.sh").read_text(encoding="utf-8")
PERFIL, DESDE, HASTA = "_s172_retro_s251", "2026-09-01", "2026-12-28"
SHA = re.search(r"--codigo-sha (\w+)", TEXTO).group(1)


@pytest.fixture(autouse=True)
def _caja_de_su_fecha(monkeypatch):
    CAJA.poner(monkeypatch, A.RG)


def _gz(nombre):
    return json.loads(gzip.decompress((AQUI / "union" / nombre).read_bytes()))


def test_el_guion_dice_lo_que_se_aprobo():
    for x in (f"--perfil {PERFIL} ", f"--desde {DESDE} ", f"--hasta {HASTA} ", "--max-sin-par 15 ", "--max-agregados 0 ", "--aplicar"):
        assert x in TEXTO
    assert re.fullmatch(r"[0-9a-f]{40}", SHA)


@pytest.mark.parametrize("volcan", A.LOS_11)
def test_la_union_esta_completa_y_es_de_un_solo_metodo(volcan):
    u, inf = _gz(f"{volcan}.json.gz"), json.loads((AQUI / "union" / "informe_union.json").read_text(encoding="utf-8"))["volcanes"]
    A.validar_union(u, inf[volcan], volcan, DESDE, HASTA, {SHA}, PERFIL)
    A.validar_rapidas(_gz("rapidas_aqua.json.gz")["volcanes"].get(volcan, []), volcan, {SHA}, PERFIL)
    assert len({A.dia(r) for r in u["records"]}) == 119
    colado = json.loads(json.dumps(u))   # control: un solo record de otro commit tiene que rehusar todo
    colado["records"][7]["regimen"]["codigo_sha"] = "0" * 40
    with pytest.raises(A.Rehusado):
        A.validar_union(colado, inf[volcan], volcan, DESDE, HASTA, {SHA}, PERFIL)
