# -*- coding: utf-8 -*-
"""S255: el paquete que vuelve a medir Cordón Caulle en VIIRS 375 con el borde norte de la caja en 8375 m.

POR QUÉ. Reescribe unos tres mil records publicados. Si trajera otro sensor, un día de menos o una pasada medida con la caja anterior,
el gráfico mostraría un escalón que no es del volcán."""
import gzip
import json
import re
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "experiments" / "_s249_historia"))
import aplicar_historia as A  # noqa: E402

AQUI = RAIZ / "experiments" / "_s255_caulle_reemplazo"
TEXTO = (AQUI / "aplicar_caulle.sh").read_text(encoding="utf-8")
V, PERFIL, DESDE, HASTA = "PuyehueCordonCaulle", "_s172_retro_s251", "2026-01-01", "2026-12-29"
SHAS = set(re.search(r"--codigo-sha ([\w,]+)", TEXTO).group(1).split(","))


@pytest.fixture(scope="module")
def paquete():
    u = json.loads(gzip.decompress((AQUI / "union" / f"{V}.json.gz").read_bytes()))
    return u, json.loads((AQUI / "union" / "informe_union.json").read_text(encoding="utf-8"))["volcanes"][V]


def test_el_guion_dice_lo_que_se_aprobo():
    for x in (f"--perfil {PERFIL} ", f"--volcanes {V} ", f"--desde {DESDE} ", f"--hasta {HASTA} ", "--max-sin-par 3 ", "--max-agregados 0 ",
              "--reglas-retiradas v375_caja_2500m_r-4000_-250_5000_8750 ", "--aplicar"):
        assert x in TEXTO


def test_la_union_trae_solo_viirs_375_completa_y_con_la_caja_nueva(paquete):
    u, inf = paquete
    A.validar_union(u, inf, V, DESDE, HASTA, SHAS, PERFIL)
    assert {r["sensor"] for r in u["records"]} == {"VIIRS_SNPP", "VIIRS_NOAA20", "VIIRS_NOAA21"}
    assert len({A.dia(r) for r in u["records"]}) == 363
    colado = json.loads(json.dumps(u))      # control: un solo record de otro commit tiene que rehusar todo
    colado["records"][7]["regimen"]["codigo_sha"] = "0" * 40
    with pytest.raises(A.Rehusado):
        A.validar_union(colado, inf, V, DESDE, HASTA, SHAS, PERFIL)


def test_ninguna_alerta_de_la_union_se_apoya_en_la_fila_43_salvo_con_umbral_de_lejos(paquete):
    """Una celda de esa fila todavía puede alertar si el calor es fuerte; en 2026 no pasa nunca."""
    u, _ = paquete
    assert not [A.clave(r) for r in u["records"] for p in r.get("anomaly_pixels") or [] if p["fila"] == 43 and 56 <= p["col"] <= 66]
    r, = [r for r in u["records"] if A.clave(r) == ("2026-11-29 04:36", "VIIRS_NOAA20")]
    assert r["vrp_mw"] == pytest.approx(0.775, abs=0.002) and r["n_anomalous_pixels"] == 6
