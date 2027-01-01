# -*- coding: utf-8 -*-
"""S254: el paquete que reemplaza enero a agosto de 2026 en los 11 volcanes.

POR QUÉ. El reemplazo reescribe unos 28 mil records publicados y, en su variante completa, agrega otros tantos de día. Si la unión
trajera un día de menos, un record medido con otras reglas o de otro commit, el gráfico mostraría un escalón que no es del volcán."""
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

AQUI = RAIZ / "experiments" / "_s254_etapa2_reemplazo"
PERFIL, DESDE, HASTA = "_s172_retro_s251", "2026-01-01", "2026-08-31"
VARIANTES = [("aplicar_etapa2.sh", "union"), ("aplicar_etapa2_noche.sh", "union_noche")]


@pytest.fixture(autouse=True)
def _caja_de_su_fecha(monkeypatch):
    CAJA.poner(monkeypatch, A.RG)


def _gz(ruta):
    return json.loads(gzip.decompress(ruta.read_bytes()))


@pytest.mark.parametrize("guion,union", VARIANTES)
def test_el_guion_apunta_a_su_union_y_no_escribe_de_mas(guion, union):
    texto = (AQUI / guion).read_text(encoding="utf-8")
    for x in (f"--perfil {PERFIL} ", f"--desde {DESDE} ", f"--hasta {HASTA} ", "--max-sin-par 0 ", "--sin-rapidas", "--aplicar",
              f'--union "$AQUI/{union}" '):
        assert x in texto
    tope = int(re.search(r"--max-agregados (\d+)", texto).group(1))
    assert (tope == 0) == (union == "union_noche")


@pytest.mark.parametrize("guion,union", VARIANTES)
@pytest.mark.parametrize("volcan", A.LOS_11)
def test_la_union_esta_completa_y_es_de_un_solo_metodo(volcan, guion, union):
    shas = set(re.search(r"--codigo-sha ([\w,]+)", (AQUI / guion).read_text(encoding="utf-8")).group(1).split(","))
    u = _gz(AQUI / union / f"{volcan}.json.gz")
    inf = json.loads((AQUI / union / "informe_union.json").read_text(encoding="utf-8"))["volcanes"][volcan]
    A.validar_union(u, inf, volcan, DESDE, HASTA, shas, PERFIL)
    assert len({A.dia(r) for r in u["records"]}) == 243
    colado = json.loads(json.dumps(u))   # control: un solo record de otro commit tiene que rehusar todo
    colado["records"][7]["regimen"]["codigo_sha"] = "0" * 40
    with pytest.raises(A.Rehusado):
        A.validar_union(colado, inf, volcan, DESDE, HASTA, shas, PERFIL)


def test_las_propuestas_no_sirven_como_aprobadas():
    """Van sin aprobador a propósito: el inventario tiene que rechazarlas hasta que el dueño diga que sí."""
    sys.path.insert(0, str(RAIZ / "scripts"))
    import inventario_alertas_reemplazo as I
    propuestas = AQUI / "alertas_perdidas_propuestas.json"
    datos = json.loads(propuestas.read_text(encoding="utf-8"))["alertas"]
    assert datos and all(e["explicacion"] and not e["aprobado_por"] for e in datos)
    with pytest.raises(ValueError):
        I.cargar_explicaciones(propuestas)
