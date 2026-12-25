# -*- coding: utf-8 -*-
"""R9FW-111 (S234): un archivo viejo que NASA rechaza no deja sin publicar la noche de hoy.

POR QUÉ, COMO GEÓLOGO. El NRT mira 8 días y partía por el más viejo. LANCE guarda sus archivos cerca de una semana: el de
hace 6 o 7 días es justo el que NASA ya sacó o rechaza. Del 2026-11-05 al 2026-12-22 cayeron 148 trabajos; 87 por un 401
al descargar, 83 de ellos en archivos de 6 o 7 días, y 60 por agotar los 50 minutos. En casi todos la corrida murió antes
de llegar a la noche que el turno esperaba ver.

QUÉ EXIGE. (1) Con --dia-nuevo-primero se procesa hoy primero; sin él, el orden de siempre (guardia, sombras, reprocesos).
(2) La falla sigue saliendo como falla: el trabajo queda rojo. (3) Las miniaturas y grillas de lo ya procesado se escriben
antes de la falla: --omitir-repetidos no vuelve a bajar esas pasadas, así que después no habría de dónde sacarlas. (4) Lo
procesado se publica sólo si el JSON es válido y no pierde ninguna pasada publicada.
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
NRT = ROOT / ".github" / "workflows" / "nrt.yml"
_spec = importlib.util.spec_from_file_location("run_pipeline_s234", ROOT / "scripts" / "run_pipeline.py")
rp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rp)


class _Minis:
    """Recolector falso: cuenta pasadas de la corrida y anota cuándo se escribió."""

    def __init__(self):
        self.n, self.escrituras = 0, []

    def cantidad(self, volcan):
        return self.n

    def escribir_volcan(self, volcan, records):
        self.escrituras.append(self.n)
        return {"familias": {}}


def _correr(monkeypatch, tmp_path, *extra, falla_en=None, vacios=()):
    vistos, minis = [], _Minis()

    def process_date(volcano, date, **k):
        vistos.append(date.date())
        if falla_en is not None and len(vistos) == falla_en:
            raise RuntimeError("EARTHDATA_CREDENTIAL_INVALID [download]")
        if len(vistos) not in vacios:
            minis.n += 1

    monkeypatch.setattr(rp, "process_date", process_date)
    monkeypatch.setattr(rp, "_MINIATURAS", minis)
    monkeypatch.setattr(rp.store, "get_records", lambda *a, **k: [])
    exportadas = []
    monkeypatch.setattr(rp.grillas_pasada, "exportar", lambda *a, **k: exportadas.append(minis.n) or [])
    monkeypatch.setattr(sys, "argv", ["run_pipeline.py", "--profile", "mirova_equivalent", "--volcano", "Isluga",
                                      "--miniaturas", "--grillas-dir", str(tmp_path / "g"), *extra])
    error = None
    try:
        rp.main()
    except SystemExit as e:
        assert not e.code
    except RuntimeError as e:
        error = e
    return vistos, minis, exportadas, error


@pytest.fixture(autouse=True)
def _sin_efectos():
    from pipeline import mirova_v750_codigo as m
    antes = (m.GENERAR_MINIATURA, m.GUARDAR_GRILLA)
    yield
    m.GENERAR_MINIATURA, m.GUARDAR_GRILLA = antes


def test_con_la_bandera_hoy_va_primero(monkeypatch, tmp_path):
    vistos, *_ = _correr(monkeypatch, tmp_path, "--dia-nuevo-primero")
    assert len(vistos) == 8 and vistos == sorted(vistos, reverse=True)
    assert abs((datetime.utcnow().date() - vistos[0]).days) <= 1


def test_control_sin_la_bandera_el_orden_no_cambia(monkeypatch, tmp_path):
    vistos, *_ = _correr(monkeypatch, tmp_path)
    assert len(vistos) == 8 and vistos == sorted(vistos)


def test_la_bandera_tambien_vale_para_un_rango(monkeypatch, tmp_path):
    vistos, *_ = _correr(monkeypatch, tmp_path, "--dia-nuevo-primero", "--start", "2026-12-15", "--end", "2026-12-18")
    assert [d.day for d in vistos] == [18, 17, 16, 15]


def test_una_falla_en_el_dia_viejo_deja_procesado_lo_nuevo_con_sus_imagenes(monkeypatch, tmp_path):
    vistos, minis, exportadas, error = _correr(monkeypatch, tmp_path, "--dia-nuevo-primero", falla_en=8)
    assert error is not None, "la falla tiene que seguir saliendo: el trabajo queda rojo"
    assert minis.n == 7 and minis.escrituras[-1] == 7 and exportadas[-1] == 7


def test_un_dia_sin_nada_nuevo_no_reescribe_imagenes(monkeypatch, tmp_path):
    _, minis, _, _ = _correr(monkeypatch, tmp_path, "--dia-nuevo-primero", vacios=(2, 3, 4, 5, 6, 7, 8))
    assert minis.escrituras == [1, 1], "una vez tras el único día con datos y la de cierre"


def test_sin_nada_nuevo_igual_se_escribe_al_final(monkeypatch, tmp_path):
    """La escritura de cierre se conserva: el índice sigue al store aunque la corrida no haya traído nada."""
    _, minis, _, _ = _correr(monkeypatch, tmp_path, "--dia-nuevo-primero", vacios=range(1, 9))
    assert minis.escrituras == [0]


# ── el 401 real de LANCE: con el orden nuevo la regla S210 lo deja como falla de esa pasada ──
def _bajar_dias(monkeypatch, tmp_path, dias):
    import time
    import pipeline.fetch as fetch
    from tests.test_nrt_omitir_repetidos_s211 import Granulo, VOLCAN
    monkeypatch.setattr(time, "sleep", lambda s: None)
    monkeypatch.setattr(fetch, "auth", lambda: None)
    fetch.limpiar_fallas()
    viejo = datetime(2026, 12, 11)

    def buscar(clave, lat, lon, radio, date, *a, **k):
        if not clave.startswith("MODIS_AQUA"):
            return []
        pref = "MYD021KM" if clave.endswith("L1B") else "MYD03"
        return [Granulo(f"{pref}.A{date:%Y%j}.0600.061.2026352000000.NRT.hdf", f"{date:%Y-%m-%d}",
                        "nrt3.modaps.eosdis.nasa.gov")]

    def bajar(granulos, local_path):
        if any(viejo.strftime("A%Y%j") in g.data_links()[0] for g in granulos):
            raise RuntimeError(f"Download failed for {granulos[0].data_links()[0]}. Status code: 401")
        rutas = []
        for g in granulos:
            p = Path(local_path) / g.data_links()[0].split("/")[-1]
            p.write_bytes(b"x")
            rutas.append(str(p))
        return rutas

    monkeypatch.setattr(fetch, "search_granules", buscar)
    monkeypatch.setattr(fetch.earthaccess, "download", bajar)
    bajados = []
    try:
        for d in dias:
            r = fetch.fetch_for_volcano(VOLCAN, d, tmp_path / f"{d:%Y%m%d}", nighttime_only=False)
            if r.get("MODIS_AQUA"):
                bajados.append(d.day)
        return bajados, list(fetch.fallas_de_cobertura()), None
    except fetch.EarthdataCredentialError as e:
        return bajados, list(fetch.fallas_de_cobertura()), e
    finally:
        fetch.limpiar_fallas()


DIAS = [datetime(2026, 12, 11) + timedelta(days=i) for i in range(8)]


def test_del_viejo_al_nuevo_el_401_pierde_la_noche_de_hoy(monkeypatch, tmp_path):
    """El caso del 17 y 18 de diciembre, reproducido: control de que la causa es el orden."""
    bajados, _, error = _bajar_dias(monkeypatch, tmp_path, DIAS)
    assert error is not None and bajados == []


def test_del_nuevo_al_viejo_el_mismo_401_queda_como_falla_de_esa_pasada(monkeypatch, tmp_path):
    bajados, fallas, error = _bajar_dias(monkeypatch, tmp_path, DIAS[::-1])
    assert error is None and bajados == [18, 17, 16, 15, 14, 13, 12]
    assert len(fallas) == 1 and "401" in str(fallas[0])


# ── validación de lo procesado antes de publicarlo ──
def _validar(antes, despues):
    from scripts import validar_parcial_nrt as v
    return v.problemas(antes, despues)


def _r(dt, s="VIIRS_NOAA20", **k):
    return dict(datetime_utc=dt, sensor=s, vrp_mw=0, **k)


A = {"records": [_r("2026-12-21 05:00"), _r("2026-12-21 05:50", "MODIS_AQUA")]}


def test_validar_acepta_lo_mismo_mas_una_pasada():
    assert _validar(A, {"records": A["records"] + [_r("2026-12-22 05:10")]}) == []


@pytest.mark.parametrize("malo", [
    None, [], {}, {"records": []},
    {"records": A["records"][:1]},                                   # se pierde una pasada publicada
    {"records": A["records"] + [_r("2026-12-20 05:00")]},            # desordenado
    {"records": A["records"] + [{"sensor": "VIIRS_NOAA20"}]},        # sin fecha
    {"records": A["records"] + [A["records"][-1]]},                  # repetida
])
def test_validar_rechaza(malo):
    assert _validar(A, malo)


# ── nrt.yml ──
def _pasos():
    return yaml.safe_load(NRT.read_text(encoding="utf-8"))["jobs"]["process"]["steps"]


def _paso_parcial():
    pasos = _pasos()
    i = next(k for k, p in enumerate(pasos) if "publicar_parcial_nrt.sh" in (p.get("run") or ""))
    return pasos, i


def test_solo_nrt_pide_el_dia_nuevo_primero():
    con = [p.name for p in NRT.parent.glob("*.yml") if "--dia-nuevo-primero" in p.read_text(encoding="utf-8")]
    assert con == ["nrt.yml"]
    corrida = next(p for p in _pasos() if p.get("id") == "pipeline_mireq")["run"]
    llamada = corrida[corrida.index("python scripts/run_pipeline.py"):]
    assert "--dia-nuevo-primero" in llamada


def test_el_paso_parcial_solo_corre_si_el_pipeline_fallo_y_sin_overwrite():
    pasos, i = _paso_parcial()
    cond = re.sub(r"\s", "", pasos[i]["if"])
    assert cond == ("${{!cancelled()&&steps.filter.outputs.skip!='true'&&steps.pipeline_mireq.outcome=='failure'"
                    "&&github.event.inputs.overwrite!='true'&&github.ref=='refs/heads/main'}}")
    assert "continue-on-error" not in pasos[i]
    nombres = [p.get("name") for p in pasos]
    assert nombres.index("Publicar pasadas no medidas") < i < nombres.index("Subir grillas de las pasadas nuevas")


def test_el_commit_normal_no_cambio():
    p = next(p for p in _pasos() if p.get("name") == "Commit updated data files")
    assert p["if"] == "steps.filter.outputs.skip != 'true'"


BASH = shutil.which("bash") if sys.platform != "win32" else next(
    (p for p in (r"C:\Program Files\Git\bin\bash.exe",) if Path(p).exists()), None)


def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True, encoding="utf-8").stdout


@pytest.fixture
def repo(tmp_path):
    """Un remoto de verdad y un clon con el volcán publicado, como en el runner."""
    remoto, clon = tmp_path / "remoto.git", tmp_path / "clon"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remoto)], check=True)
    subprocess.run(["git", "clone", "-q", str(remoto), str(clon)], check=True, capture_output=True)
    for k, v in (("user.name", "t"), ("user.email", "t@t"), ("core.autocrlf", "false")):
        _git(clon, "config", k, v)
    for sub in ("mirova_equivalent", "miniaturas/Isluga"):
        (clon / "data" / sub).mkdir(parents=True)
    (clon / "data/mirova_equivalent/Isluga.json").write_text(json.dumps(A), encoding="utf-8")
    (clon / "data/miniaturas/Isluga/indice.json").write_text("{}", encoding="utf-8")
    (clon / "scripts").mkdir()
    for n in ("validar_parcial_nrt.py", "validar_tras_rebase.py", "unir_cobertura.py", "publicar_parcial_nrt.sh"):
        shutil.copy(ROOT / "scripts" / n, clon / "scripts" / n)
    guion = clon / "scripts/publicar_parcial_nrt.sh"   # sin la espera entre intentos: sólo alarga la prueba
    sin_espera = re.sub(rb"\n  sleep [^\n]+", b"", guion.read_bytes().replace(b"\r\n", b"\n"))
    assert b"sleep" not in sin_espera
    guion.write_bytes(sin_espera)
    _git(clon, "checkout", "-q", "-B", "main")
    _git(clon, "add", ".")
    _git(clon, "commit", "-qm", "base")
    _git(clon, "push", "-q", "origin", "main")
    return clon, remoto


def _publicar(clon):
    import os
    env = dict(os.environ, PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"])
    return subprocess.run([BASH, "scripts/publicar_parcial_nrt.sh", "Isluga"], cwd=clon, env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


@pytest.mark.skipif(BASH is None, reason="sin bash")
def test_publica_lo_valido_y_llega_al_remoto(repo):
    clon, remoto = repo
    nuevo = {"records": A["records"] + [_r("2026-12-22 05:10")]}
    (clon / "data/mirova_equivalent/Isluga.json").write_text(json.dumps(nuevo), encoding="utf-8")
    (clon / "data/miniaturas/Isluga/nueva.png").write_bytes(b"png")
    (clon / "data/cobertura").mkdir()
    (clon / "data/cobertura/Isluga.json").write_text("{}", encoding="utf-8")
    (clon / "data/ajeno.txt").write_text("no va", encoding="utf-8")
    r = _publicar(clon)
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(_git(remoto, "show", "main:data/mirova_equivalent/Isluga.json")) == nuevo
    subidos = _git(remoto, "ls-tree", "-r", "--name-only", "main").split()
    assert {"data/miniaturas/Isluga/nueva.png", "data/cobertura/Isluga.json"} <= set(subidos)
    assert "data/ajeno.txt" not in subidos, "sólo los archivos de este volcán"
    assert "parcial" in _git(remoto, "log", "-1", "--format=%s", "main")


@pytest.mark.skipif(BASH is None, reason="sin bash")
def test_no_publica_un_json_que_pierde_pasadas(repo):
    clon, remoto = repo
    antes = _git(remoto, "rev-parse", "main")
    (clon / "data/mirova_equivalent/Isluga.json").write_text(json.dumps({"records": A["records"][:1]}), encoding="utf-8")
    r = _publicar(clon)
    assert r.returncode != 0 and _git(remoto, "rev-parse", "main") == antes


@pytest.mark.skipif(BASH is None, reason="sin bash")
def test_desde_otra_rama_no_sube_nada_a_main(repo):
    """Verificador limpio, gravedad 4: el push va a main y arrastraba los commits sin revisar de la rama despachada."""
    clon, remoto = repo
    antes = _git(remoto, "rev-parse", "main")
    _git(clon, "checkout", "-q", "-b", "prueba")
    (clon / "codigo.py").write_text("sin revisar", encoding="utf-8")
    _git(clon, "add", "codigo.py")
    _git(clon, "commit", "-qm", "sin revisar")
    (clon / "data/mirova_equivalent/Isluga.json").write_text(
        json.dumps({"records": A["records"] + [_r("2026-12-22 05:10")]}), encoding="utf-8")
    r = _publicar(clon)
    assert r.returncode != 0 and _git(remoto, "rev-parse", "main") == antes


def _otro_clon(remoto, destino):
    subprocess.run(["git", "clone", "-q", str(remoto), str(destino)], check=True, capture_output=True)
    for k, v in (("user.name", "o"), ("user.email", "o@o"), ("core.autocrlf", "false")):
        _git(destino, "config", k, v)
    return destino


@pytest.mark.skipif(BASH is None, reason="sin bash")
def test_otro_volcan_que_sube_en_medio_no_se_pierde(repo, tmp_path):
    """Los 11 volcanes suben casi juntos. El primer push se rechaza a propósito (como si otro ganara la carrera justo
    ahí): tiene que reintentar, y quedan los dos volcanes."""
    clon, remoto = repo
    otro = _otro_clon(remoto, tmp_path / "otro")
    (otro / "data/mirova_equivalent/Llaima.json").write_text(json.dumps(A), encoding="utf-8")
    _git(otro, "add", ".")
    _git(otro, "commit", "-qm", "otro volcán")
    _git(otro, "push", "-q", "origin", "HEAD:main")
    gancho = remoto / "hooks" / "pre-receive"
    gancho.write_bytes(b'#!/bin/sh\nif [ ! -f usado ]; then touch usado; echo "rechazo de prueba"; exit 1; fi\nexit 0\n')
    gancho.chmod(0o755)
    nuevo = {"records": A["records"] + [_r("2026-12-22 05:10")]}
    (clon / "data/mirova_equivalent/Isluga.json").write_text(json.dumps(nuevo), encoding="utf-8")
    r = _publicar(clon)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (remoto / "usado").exists(), "el rechazo de prueba no se ejecutó"
    assert json.loads(_git(remoto, "show", "main:data/mirova_equivalent/Isluga.json")) == nuevo
    assert json.loads(_git(remoto, "show", "main:data/mirova_equivalent/Llaima.json")) == A


@pytest.mark.skipif(BASH is None, reason="sin bash")
def test_choque_en_el_mismo_archivo_se_resuelve_solo(repo, tmp_path):
    """`-X theirs`: si el mismo JSON cambió en main mientras tanto, el rebase no se queda pegado y la pasada nueva llega."""
    clon, remoto = repo
    otro = _otro_clon(remoto, tmp_path / "otro")
    ajeno = {"records": A["records"] + [_r("2026-12-22 05:10", nota="otra corrida")]}
    (otro / "data/mirova_equivalent/Isluga.json").write_text(json.dumps(ajeno), encoding="utf-8")
    _git(otro, "commit", "-qam", "otra corrida")
    _git(otro, "push", "-q", "origin", "HEAD:main")
    nuevo = {"records": A["records"] + [_r("2026-12-22 05:10")]}
    (clon / "data/mirova_equivalent/Isluga.json").write_text(json.dumps(nuevo), encoding="utf-8")
    r = _publicar(clon)
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(_git(remoto, "show", "main:data/mirova_equivalent/Isluga.json")) == nuevo


@pytest.mark.skipif(BASH is None, reason="sin bash")
def test_sin_cambios_no_hace_commit(repo):
    clon, remoto = repo
    antes = _git(remoto, "rev-parse", "main")
    r = _publicar(clon)
    assert r.returncode == 0 and _git(remoto, "rev-parse", "main") == antes


@pytest.mark.skipif(BASH is None, reason="sin bash")
def test_un_indice_de_miniaturas_cortado_no_se_publica_pero_el_dato_si(repo):
    clon, remoto = repo
    nuevo = {"records": A["records"] + [_r("2026-12-22 05:10")]}
    (clon / "data/mirova_equivalent/Isluga.json").write_text(json.dumps(nuevo), encoding="utf-8")
    (clon / "data/miniaturas/Isluga/indice.json").write_text('{"volcan": "Isl', encoding="utf-8")
    r = _publicar(clon)
    assert r.returncode == 0, r.stdout + r.stderr
    assert _git(remoto, "show", "main:data/miniaturas/Isluga/indice.json") == "{}"
    assert json.loads(_git(remoto, "show", "main:data/mirova_equivalent/Isluga.json")) == nuevo
