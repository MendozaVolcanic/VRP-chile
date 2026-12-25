# -*- coding: utf-8 -*-
"""S214, decisión 8 del acta de la auditoría S213 (F-806, VF-02), aprobada por Nicolás el 2026-12-07: el barrido semanal
de huecos también para los 42 volcanes de la sombra.

POR QUÉ: la sombra diaria (sombra-34.yml) mira hoy y los 7 días anteriores; una pasada que no pudo buscar ni bajar
no vuelve nunca, y en el tablero de los preliminares esa noche se lee como «sin anomalía». El job `sombra` de
barrido-huecos.yml barre los días 9 a 30 con el perfil y la carpeta de la sombra, sólo las pasadas sin record.
Estas pruebas cuidan que barra los mismos volcanes que la sombra diaria, con su perfil, sin reemplazar nada, sin
escribir antes del 2026-11-03, sin escribir en la carpeta de producción y sin chocar en push con la sombra diaria.
"""
import re
import sys
from datetime import date
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ventana_sombra  # noqa: E402

WF = ROOT / ".github" / "workflows" / "barrido-huecos.yml"
SOMBRA = ROOT / ".github" / "workflows" / "sombra-34.yml"


def _y(p):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def _job():
    return _y(WF)["jobs"]["sombra"]


def _sin_comentarios(texto):
    """Quita líneas de comentario y comentarios al final de línea: un flag que sólo vive en un comentario del `run` no
    cuenta (verificador de #1215, H2)."""
    lineas = []
    for linea in (texto or "").splitlines():
        if linea.lstrip().startswith("#"):
            continue
        lineas.append(re.sub(r"\s+#.*$", "", linea))
    return "\n".join(lineas)


def _pasos():
    """Los pasos del job `sombra` con el `run` ya sin comentarios."""
    return [dict(s, run=_sin_comentarios(s.get("run"))) for s in _job()["steps"]]


def _paso(nombre_contiene):
    return next(s for s in _pasos() if nombre_contiene in s["run"])


def test_barre_los_mismos_volcanes_que_la_sombra_diaria():
    mios = _job()["strategy"]["matrix"]["volcano"]
    sombra = _y(SOMBRA)["jobs"]["process"]["strategy"]["matrix"]["volcano"]
    assert sorted(mios) == sorted(sombra)
    assert len(mios) == len(set(mios)) and len(mios) >= 42


def test_no_repite_los_11_del_nrt():
    """Los 11 los barre el job `process` con el perfil de producción; aquí no deben aparecer."""
    once = set(_y(WF)["jobs"]["process"]["strategy"]["matrix"]["volcano"])
    assert once and not once & set(_job()["strategy"]["matrix"]["volcano"])


def test_perfil_de_la_sombra_solo_sin_record_y_sin_overwrite():
    run = _paso("run_pipeline.py")["run"]
    assert "--profile sombra_34" in run
    assert "--solo-sin-record" in run
    assert "--overwrite" not in run and "mirova_equivalent" not in run


def test_ventana_dias_9_a_30_recortada_en_el_inicio_de_la_sombra():
    run = _paso("run_pipeline.py")["run"]
    assert "scripts/ventana_sombra.py --barrido" in run
    assert run.index("ventana_sombra.py --barrido") < run.index("run_pipeline.py")


@pytest.mark.parametrize("hoy, esperado", [
    (date(2026, 12, 7), (date(2026, 11, 7), date(2026, 11, 28))),   # hoy: días 9 a 30 enteros
    (date(2026, 11, 20), (date(2026, 11, 3), date(2026, 11, 11))),  # recorte por abajo en el 2026-11-03
    (date(2026, 11, 12), (date(2026, 11, 3), date(2026, 11, 3))),   # primer día con algo que barrer
    (date(2026, 11, 11), None),                                     # todavía nada: el día 9 es anterior al inicio
])
def test_ventana_barrido(hoy, esperado):
    assert ventana_sombra.ventana_barrido(hoy) == esperado


def test_ventana_barrido_por_linea_de_comandos(capsys):
    assert ventana_sombra.main(["--barrido", "--hoy", "2026-12-07"]) == 0
    assert capsys.readouterr().out.strip() == "2026-11-07 2026-11-28"
    assert ventana_sombra.main(["--barrido", "--hoy", "2026-11-10"]) == 0
    assert capsys.readouterr().out.strip() == ""
    # --barrido no se combina con una ventana pedida a mano
    assert ventana_sombra.main(["--barrido", "--start", "2026-11-05", "--end", "2026-11-06"]) == 2


def test_solo_token_y_corta_si_falta():
    paso = _paso("run_pipeline.py")
    assert set(paso["env"]) == {"EARTHDATA_TOKEN"}
    run = paso["run"]
    assert run.index('-z "$EARTHDATA_TOKEN"') < run.index("python")
    assert "exit 1" in run


def test_corre_despues_de_los_11_y_aunque_alguno_falle():
    job = _job()
    assert job["needs"] == "process"
    assert job["if"].replace(" ", "") == "${{!cancelled()}}"


def test_control_un_flag_comentado_no_cuenta():
    assert "--solo-sin-record" not in _sin_comentarios("  # --solo-sin-record\n  python x.py  # --solo-sin-record")
    assert "--solo-sin-record" in _sin_comentarios("  python x.py --solo-sin-record")


def test_publica_las_pasadas_no_medidas_como_los_11():
    """H1 del verificador de #1215: un día con búsqueda fallida que el barrido recupera debe dejar de verse «no medido».
    Mismo script y mismos argumentos que el job de los 11 (y que cobertura-sombra-34.yml), con los records de la
    sombra; no tumba el commit de los datos si falla."""
    pub = _paso("cobertura_publicada.py")
    run = pub["run"]
    for arg in ('--entrada "cobertura_barrido/${{ matrix.volcano }}.json"', '--volcan "${{ matrix.volcano }}"',
                '--archivo "data/cobertura/${{ matrix.volcano }}.json"',
                '--records "data/sombra_34/${{ matrix.volcano }}.json"'):
        assert arg in run, arg
    assert pub.get("continue-on-error") is True
    assert "!cancelled()" in pub["if"]
    nombres = [s.get("name") for s in _job()["steps"]]
    assert nombres.index(pub["name"]) < next(i for i, s in enumerate(_pasos()) if "git push" in s["run"])
    # el mismo paso que el job de los 11
    once = next(s for s in _y(WF)["jobs"]["process"]["steps"] if "cobertura_publicada.py" in (s.get("run") or ""))
    assert once["name"] == pub["name"]


def test_commitea_solo_los_json_del_volcan_con_reintento_y_sin_push_main():
    commit = next(s for s in _pasos() if "git push" in s["run"])
    assert re.findall(r'git add "([^"]+)"', commit["run"]) == ["data/sombra_34/${{ matrix.volcano }}.json",
                                                              "data/cobertura/${{ matrix.volcano }}.json"]
    assert "git rebase -X theirs --onto FETCH_HEAD" in commit["run"] and "for attempt in" in commit["run"]
    assert "!cancelled()" in commit["if"]
    d = _y(WF)
    assert d["concurrency"]["group"] == "barrido-huecos"
    assert "concurrency" not in _job()


def test_techos_de_tiempo():
    """A15: el paso de la sombra diaria tarda hasta ~10 min con 8 días; el primer barrido de un volcán sin historia
    baja 22 días. 60 min de paso y 80 de job, como el job de los 11."""
    job = _job()
    paso = _paso("run_pipeline.py")
    assert paso["timeout-minutes"] == 60 and job["timeout-minutes"] == 80
    assert job["strategy"]["max-parallel"] <= 8 and job["strategy"]["fail-fast"] is False
