"""Contrato del workflow diario de la capa SWIR (`.github/workflows/swir-diario.yml`, S216).

POR QUÉ. Un secret ausente en GitHub Actions llega como texto vacío, no como error: sin una guarda, el flujo correría
verde durante semanas sin mirar Landsat (detector de pipelines zombie del CLAUDE.md global). Y la capa es experimental
respecto de la producción: no puede tocar `pipeline/` ni los datos de la vista clon de MIROVA, ni competir por el
grupo de concurrencia del NRT.
"""
from pathlib import Path
import re

import yaml

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows" / "swir-diario.yml"


def _wf():
    txt = WF.read_text(encoding="utf-8")
    return txt, yaml.safe_load(txt)


def _pasos():
    _, d = _wf()
    return d["jobs"]["swir"]["steps"]


def _paso(nombre):
    for p in _pasos():
        if p.get("name") == nombre:
            return p
    raise AssertionError(f"no hay paso {nombre!r}")


def test_on_entre_comillas_y_cron_diario():
    txt, d = _wf()
    assert '"on":' in txt and "on" in d and True not in d  # A43
    crones = [c["cron"] for c in d["on"]["schedule"]]
    assert crones == ["40 4 * * *"]
    assert "workflow_dispatch" in d["on"]


def test_concurrencia_propia_con_reintento_y_sin_push_main():
    txt, d = _wf()
    assert d["concurrency"]["group"] == "swir-diario"
    assert d["concurrency"]["cancel-in-progress"] is False
    assert re.search(r"for attempt in .*\n(?:.*\n){0,6}.*git push", txt)


def test_credenciales_vacias_fallan_y_landsat_no_corre_sin_ellas():
    cred = _paso("Exigir credenciales USGS")
    assert '-z "$USGS_USERNAME"' in cred["run"] and '-z "$USGS_M2M_TOKEN"' in cred["run"]
    assert "exit 1" in cred["run"]
    landsat = _paso("Landsat 8/9 (USGS M2M)")
    assert landsat["if"] == "steps.cred.outcome == 'success'"
    nombres = [p.get("name") for p in _pasos()]
    assert nombres.index("Exigir credenciales USGS") < nombres.index("Landsat 8/9 (USGS M2M)")


def test_secrets_solo_en_los_pasos_que_los_usan():
    for p in _pasos():
        env = p.get("env") or {}
        usa = any("secrets." in str(v) for v in env.values())
        if p.get("name") in ("Exigir credenciales USGS", "Landsat 8/9 (USGS M2M)"):
            assert usa
        else:
            assert not usa, f"el paso {p.get('name')!r} recibe secrets que no necesita"
        assert "secrets." not in (p.get("run") or ""), "un secret no se interpola en el script"


def test_falla_en_voz_alta_si_algun_sensor_no_termino_bien():
    p = _paso("Falla en voz alta")
    for s in ("steps.s2.outcome", "steps.cred.outcome", "steps.landsat.outcome"):
        assert f"{s} != 'success'" in p["if"]
    assert "gh issue create" in p["run"] and p["run"].rstrip().endswith("exit 1")


def test_solo_escribe_data_swir_y_no_toca_la_produccion():
    txt, _ = _wf()
    commit = _paso("Commit de data/swir")["run"]
    adds = re.findall(r"git add (\S+)", commit)
    assert adds == ["data/swir"]
    codigo = "\n".join(l for l in txt.splitlines() if not l.lstrip().startswith("#"))
    for prohibido in ("pipeline/", "data/mirova_equivalent", "run_pipeline.py", "push-main"):
        assert prohibido not in codigo


def test_checkout_disperso_con_lo_que_lee_y_escribe():
    _, d = _wf()
    co = _pasos()[0]
    assert co["uses"].startswith("actions/checkout@")
    patrones = co["with"]["sparse-checkout"].split()
    assert set(patrones) == {"swir", "data/swir", "tests"}


def test_dependencias_fijas():
    inst = _paso("Instalar dependencias (versiones fijas)")["run"]
    assert inst.strip() == "pip install -r swir/requirements-swir.txt"
    reqs = (ROOT / "swir" / "requirements-swir.txt").read_text(encoding="utf-8").splitlines()
    paquetes = [l.split("#")[0].strip() for l in reqs if l.split("#")[0].strip()]
    assert paquetes and all("==" in p for p in paquetes), paquetes
    assert any(p.startswith("scipy==") for p in paquetes), "el piso A usa scipy"


PRUEBAS_CAPA = ["tests/test_swir_lectores_s216.py", "tests/test_swir_leer_s216.py", "tests/test_swir_piso_a_s216.py",
                "tests/test_swir_piso_b_s216.py", "tests/test_swir_registro_s216.py", "tests/test_swir_correr_s216.py"]


def test_pruebas_de_la_capa_corren_en_312_sin_saltos_antes_de_procesar():
    # POR QUÉ: el CI del repo usa Python 3.11 sin rasterio y salta las pruebas de lectura real (en la
    # re-verificación de #1263 sólo 27 de 58 mutaciones morían sin rasterio). El flujo diario tiene rasterio: corre
    # aquí esas pruebas y no publica nada si fallan o si alguna se salta.
    p = _paso("Pruebas de la capa (Python 3.12, sin saltos)")
    run = p["run"]
    assert "--noconftest" in run  # el conftest del repo importa pipeline/, que este flujo no baja
    for f in PRUEBAS_CAPA:
        assert f in run, f
    assert "skipped" in run and "exit 1" in run
    assert not p.get("continue-on-error")
    nombres = [x.get("name") for x in _pasos()]
    assert nombres.index("Pruebas de la capa (Python 3.12, sin saltos)") < nombres.index("Sentinel-2 L1C (sin credencial)")
    assert "failure()" in _paso("Falla en voz alta")["if"]


def test_python_compatible_con_rasterio_fijado():
    # POR QUÉ: rasterio 1.5.0 exige Python 3.12; con 3.11 el pip install falla y el flujo no corre.
    py = next(p for p in _pasos() if p.get("uses", "").startswith("actions/setup-python"))["with"]["python-version"]
    assert py == "3.12"
