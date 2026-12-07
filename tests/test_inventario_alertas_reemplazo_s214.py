# -*- coding: utf-8 -*-
"""S214, decisión 5 del acta de la auditoría S213 (D-601), aprobada por Nicolás el 2026-12-07: inventario de alertas
perdidas antes de cada reemplazo de historia.

POR QUÉ: el reemplazo de la serie de los 11 con la vía (2026-11-12 21:37 UTC) borró la alerta de Cordón Caulle de
VIIRS 375 NOAA-20 del 2026-11-07 06:30 (0,339 MW, cráter, 4 píxeles; MIROVA publicó 0,36 MW) y nada avisó
(experiments/_s213_audit/vd/VEREDICTO.md, 601). El caso real va como dato de prueba: las dos versiones del record,
sacadas tal cual de git (commit 60ae3ce93, antes, y 21ea8166b, el reemplazo) a
tests/datos_s214_inventario/caso_pcc_20261107_0630.json.

LAS DOS PREGUNTAS DEL INSTRUMENTO. ¿Puede dar rojo? Sí: con el caso real sale 1 y lista la pérdida. ¿Puede dar verde
sin mirar? Los controles: sin cambios no compara nada; si el reemplazo conserva la alerta (aunque cambie otro campo)
no hay pérdida; el predicado del tablero publica el record de antes y no el de después (si node no corriera, ese
control cae).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import inventario_alertas_reemplazo as inv  # noqa: E402

CASO = json.loads((ROOT / "tests" / "datos_s214_inventario" / "caso_pcc_20261107_0630.json")
                  .read_text(encoding="utf-8"))
ANTES, DESPUES = CASO["antes_60ae3ce93"], CASO["despues_21ea8166b"]
CARPETA = "data/mirova_equivalent"
VOL = "PuyehueCordonCaulle"
node = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")

# Un record que no cambia, para que el archivo no sea sólo el caso.
QUIETO = {"datetime_utc": "2026-11-06 06:10", "sensor": "VIIRS_NOAA20", "vrp_mw": 0}


def _arbol(raiz, records):
    p = Path(raiz) / CARPETA / f"{VOL}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"volcano": VOL, "updated": "x", "records": records}), encoding="utf-8")
    return raiz


def _explicaciones(tmp_path, alertas, completar=True):
    """Registro de prueba. Con completar=True agrega aprobado_por y fecha a las entradas que no los traen."""
    if completar:
        alertas = [{"aprobado_por": "prueba", "fecha": "2026-12-07", **a} for a in alertas]
    p = tmp_path / "explicaciones.json"
    p.write_text(json.dumps({"alertas": alertas}), encoding="utf-8")
    return str(p)


def _correr(tmp_path, despues, explicaciones=None, extra=()):
    antes = _arbol(tmp_path / "antes", [QUIETO, ANTES])
    desp = _arbol(tmp_path / "despues", despues)
    salida = tmp_path / "inventario.json"
    argv = ["--antes-dir", str(antes), "--despues-dir", str(desp), "--carpeta", CARPETA,
            "--explicaciones", explicaciones or _explicaciones(tmp_path, []), "--salida", str(salida), *extra]
    return inv.main(argv), json.loads(salida.read_text(encoding="utf-8")) if salida.exists() else None


@node
def test_control_el_tablero_publica_el_record_de_antes_y_no_el_de_despues():
    inner = inv.radios_inner()[VOL]
    assert inner == 20.0
    assert inv.publicados([ANTES, DESPUES], inner) == [1, 0]


@node
def test_caso_real_cordon_caulle_bloquea_el_reemplazo(tmp_path, capsys):
    codigo, res = _correr(tmp_path, [QUIETO, DESPUES])
    assert codigo == 1
    assert [(p["volcan"], p["sensor"], p["datetime_utc"], p["despues"]) for p in res["sin_explicar"]] == \
        [(VOL, "VIIRS_NOAA20", "2026-11-07 06:30", "sin publicar")]
    assert res["perdidas"][0]["vrp_antes"] == 0.339
    assert "SIN EXPLICAR" in capsys.readouterr().out


@node
def test_con_explicacion_registrada_el_reemplazo_sigue(tmp_path):
    exp = _explicaciones(tmp_path, [{"volcan": VOL, "sensor": "VIIRS_NOAA20", "datetime_utc": "2026-11-07 06:30",
                                     "explicacion": "la vía no alerta la celda decisiva (ETI 0,958 del umbral)",
                                     "aprobado_por": "prueba"}])
    codigo, res = _correr(tmp_path, [QUIETO, DESPUES], exp)
    assert codigo == 0
    assert len(res["perdidas"]) == 1 and res["sin_explicar"] == []


@node
def test_una_explicacion_vacia_no_vale(tmp_path):
    exp = _explicaciones(tmp_path, [{"volcan": VOL, "sensor": "VIIRS_NOAA20", "datetime_utc": "2026-11-07 06:30",
                                     "explicacion": "  "}])
    assert _correr(tmp_path, [QUIETO, DESPUES], exp)[0] != 0


@node
def test_el_record_que_desaparece_tambien_es_perdida(tmp_path):
    codigo, res = _correr(tmp_path, [QUIETO])
    assert codigo == 1 and res["sin_explicar"][0]["despues"] == "ausente"


@node
def test_control_si_la_alerta_sigue_no_hay_perdida(tmp_path):
    otra = dict(ANTES, processed_utc="2026-12-07T00:00:00Z")      # cambió, pero sigue publicada
    codigo, res = _correr(tmp_path, [QUIETO, otra])
    assert codigo == 0 and res["perdidas"] == [] and res["archivos_cambiados"] == 1


def test_control_sin_cambios_no_compara_nada(tmp_path):
    codigo, res = _correr(tmp_path, [QUIETO, ANTES])
    assert codigo == 0 and res["archivos_cambiados"] == 0 and res["perdidas"] == []


@node
def test_lee_la_historia_de_antes_desde_git(tmp_path):
    """Como en aplicar-reemplazo.yml: antes = una referencia de git, después = el árbol de trabajo."""
    repo = tmp_path / "repo"
    _arbol(repo, [QUIETO, ANTES])
    g = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
    g("init", "-q")
    g("add", "-A")
    g("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "antes")
    _arbol(repo, [QUIETO, DESPUES])
    codigo = inv.main(["--antes", "HEAD", "--repo", str(repo), "--despues-dir", str(repo), "--carpeta", CARPETA,
                       "--explicaciones", _explicaciones(tmp_path, [])])
    assert codigo == 1


def test_una_referencia_que_no_existe_es_error_y_no_verde(tmp_path):
    repo = tmp_path / "repo"
    _arbol(repo, [QUIETO])
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    assert inv.main(["--antes", "no-existe", "--repo", str(repo), "--despues-dir", str(repo),
                     "--carpeta", CARPETA, "--explicaciones", _explicaciones(tmp_path, [])]) == 2


def test_el_registro_de_explicaciones_del_repo_se_lee():
    data = json.loads(inv.EXPLICACIONES_DEFECTO.read_text(encoding="utf-8"))
    assert isinstance(data["alertas"], list)
    for e in data["alertas"]:
        assert {"volcan", "sensor", "explicacion", "aprobado_por", "fecha"} <= set(e)
        assert "datetime_utc" in e or {"desde", "hasta"} <= set(e)
        assert str(e["explicacion"]).strip()


# ── enchufe en los workflows que reemplazan historia ────────────────────────────────────────────

def _run(wf, contiene):
    y = yaml.safe_load((ROOT / ".github" / "workflows" / wf).read_text(encoding="utf-8"))
    for j in y["jobs"].values():
        for s in j.get("steps") or []:
            if contiene in (s.get("run") or ""):
                return s["run"]
    raise AssertionError(f"{wf}: no hay paso con {contiene!r}")


def test_aplicar_reemplazo_inventaria_antes_de_commitear():
    run = _run("aplicar-reemplazo.yml", 'bash "$SCRIPT"')
    i_script, i_inv = run.index('bash "$SCRIPT"'), run.index("inventario_alertas_reemplazo.py")
    assert i_script < i_inv < run.index("git commit")
    linea = next(l for l in run.splitlines() if "inventario_alertas_reemplazo.py" in l)
    assert "--antes origin/main" in linea
    assert "|| true" not in linea and "set +e" not in run[:i_inv]
    assert "set -euo pipefail" in run


def test_backfill_con_overwrite_inventaria_antes_de_commitear():
    run = _run("backfill-tier-a.yml", "inventario_alertas_reemplazo.py")
    linea = next(l for l in run.splitlines() if "inventario_alertas_reemplazo.py" in l)
    assert "--antes HEAD" in linea and "data/mirova_equivalent" in linea
    y = yaml.safe_load((ROOT / ".github" / "workflows" / "backfill-tier-a.yml").read_text(encoding="utf-8"))
    pasos = next(iter(y["jobs"].values()))["steps"]
    nombres = [s.get("name", "") for s in pasos]
    i_inv = next(i for i, s in enumerate(pasos) if "inventario_alertas_reemplazo.py" in (s.get("run") or ""))
    i_commit = next(i for i, s in enumerate(pasos) if "git push" in (s.get("run") or ""))
    assert i_inv < i_commit, nombres


# ── explicación por tramo (un cambio de detector aprobado borra muchas alertas a la vez) ─────────

@node
def test_un_tramo_explicado_cubre_la_perdida(tmp_path):
    exp = _explicaciones(tmp_path, [{"volcan": VOL, "sensor": "VIIRS_NOAA20", "desde": "2026-11-01 00:00",
                                     "hasta": "2026-11-12 23:59", "explicacion": "reemplazo K a vía aprobado",
                                     "aprobado_por": "prueba"}])
    assert _correr(tmp_path, [QUIETO, DESPUES], exp)[0] == 0


@node
def test_un_tramo_que_no_alcanza_no_cubre(tmp_path):
    exp = _explicaciones(tmp_path, [{"volcan": VOL, "sensor": "VIIRS_NOAA20", "desde": "2026-11-08 00:00",
                                     "hasta": "2026-11-12 23:59", "explicacion": "otro tramo"}])
    assert _correr(tmp_path, [QUIETO, DESPUES], exp)[0] == 1


@node
def test_otro_sensor_u_otro_volcan_no_cubren(tmp_path):
    exp = _explicaciones(tmp_path, [
        {"volcan": VOL, "sensor": "VIIRS_NOAA21", "datetime_utc": "2026-11-07 06:30", "explicacion": "x"},
        {"volcan": "Lascar", "sensor": "VIIRS_NOAA20", "desde": "2026-01-01 00:00", "hasta": "2026-12-31 23:59",
         "explicacion": "x"}])
    assert _correr(tmp_path, [QUIETO, DESPUES], exp)[0] == 1



# ── verificador de #1218 ─────────────────────────────────────────────────────────────────────────────────────────

PASADA = {"volcan": VOL, "sensor": "VIIRS_NOAA20", "datetime_utc": "2026-11-07 06:30", "explicacion": "x"}


@pytest.mark.parametrize("quitar", ["aprobado_por", "fecha", "sensor", "volcan"])
def test_el_registro_exige_volcan_sensor_aprobado_por_y_fecha(tmp_path, quitar):
    e = {**PASADA, "aprobado_por": "Nicolás", "fecha": "2026-12-07"}
    e.pop(quitar)
    exp = _explicaciones(tmp_path, [e], completar=False)
    assert _correr(tmp_path, [QUIETO, DESPUES], exp)[0] == 2


@pytest.mark.parametrize("cambio", [
    {"sensor": "*"},                                           # comodín de sensor
    {"volcan": "*"},                                           # comodín de volcán
    {"desde": "0000", "hasta": "9999"},                        # tramo sin fechas
    {"desde": "2024-01-01 00:00", "hasta": "2026-12-31 23:59"},  # tramo de casi 3 años
    {"desde": "2026-11-12 00:00", "hasta": "2026-11-01 00:00"},  # al revés
])
def test_tramo_comodin_o_sin_acotar_no_vale(tmp_path, cambio):
    e = {"volcan": VOL, "sensor": "VIIRS_NOAA20", "desde": "2026-11-01 00:00", "hasta": "2026-11-12 23:59",
         "explicacion": "x", **cambio}
    assert _correr(tmp_path, [QUIETO, DESPUES], _explicaciones(tmp_path, [e]))[0] == 2


def test_un_tramo_que_termina_antes_no_cubre(tmp_path):
    e = {"volcan": VOL, "sensor": "VIIRS_NOAA20", "desde": "2026-11-01 00:00", "hasta": "2026-11-07 06:29",
         "explicacion": "x"}
    assert _correr(tmp_path, [QUIETO, DESPUES], _explicaciones(tmp_path, [e]))[0] == 1


@node
def test_un_vrp_positivo_que_el_tablero_no_publica_es_perdida(tmp_path):
    """El predicado es el del tablero, no «vrp_mw > 0»: la misma alerta pasada a «far» sigue con VRP y ya no se publica."""
    lejos = dict(ANTES, distance_class="far")
    assert lejos["vrp_mw"] > 0
    assert inv.publicados([lejos], inv.radios_inner()[VOL]) == [0]
    codigo, res = _correr(tmp_path, [QUIETO, lejos])
    assert codigo == 1 and res["sin_explicar"][0]["despues"] == "sin publicar"


def test_aplicar_reemplazo_inventaria_las_tres_carpetas():
    assert inv.CARPETAS_DEFECTO == ["data/mirova_equivalent", "data/historia_34", "data/sombra_34"]
    linea = next(l for l in _run("aplicar-reemplazo.yml", 'bash "$SCRIPT"').splitlines()
                 if "inventario_alertas_reemplazo.py" in l)
    assert "--carpeta" not in linea


def _paso_con(wf, contiene):
    y = yaml.safe_load((ROOT / ".github" / "workflows" / wf).read_text(encoding="utf-8"))
    for j in y["jobs"].values():
        pasos = j.get("steps") or []
        for i, s in enumerate(pasos):
            if contiene in (s.get("run") or ""):
                return pasos, i
    raise AssertionError(f"{wf}: no hay paso con {contiene!r}")


def test_el_if_del_backfill_es_overwrite():
    pasos, i = _paso_con("backfill-tier-a.yml", "inventario_alertas_reemplazo.py")
    assert pasos[i]["if"].replace(" ", "") == "${{github.event.inputs.overwrite=='true'}}"


def test_nrt_con_overwrite_inventaria_antes_de_commitear():
    """nrt.yml despachado a mano con overwrite=true reemplaza data/mirova_equivalent: pasa por el mismo candado."""
    pasos, i = _paso_con("nrt.yml", "inventario_alertas_reemplazo.py")
    paso = pasos[i]
    cond = paso["if"].replace(" ", "")
    assert "github.event.inputs.overwrite=='true'" in cond and "steps.filter.outputs.skip!='true'" in cond
    linea = next(l for l in paso["run"].splitlines() if "inventario_alertas_reemplazo.py" in l)
    assert "--antes HEAD" in linea and "--carpeta data/mirova_equivalent" in linea and "|| true" not in linea
    assert "continue-on-error" not in paso
    j = next(k for k, s in enumerate(pasos) if s.get("name") == "Commit updated data files")
    assert i < j
    # el commit no corre si el inventario falla: su if no lleva always() ni !cancelled()
    assert "always()" not in str(pasos[j].get("if")) and "cancelled()" not in str(pasos[j].get("if"))


# S215: los records de los 34 (data/historia_34, data/sombra_34) traen distance_class vacío y el tablero se la calcula
# antes de decidir (derivarClaseSombra de frontend/index.html, con el centroide del cúmulo contra 5 km). Sin esa misma
# derivación el predicado no publicaba ninguno y el inventario no podía ver una alerta perdida de los 34: San Pedro
# daba 0 publicadas contra 16 del tablero (agente s215-sanpedro, control_identidad*_salida.txt).
def _sin_clase(r, dist_km):
    r = json.loads(json.dumps(r))
    r["distance_class"] = None
    r["primary_cluster"]["centroid_dist_km"] = dist_km
    return r


def _correr_34(tmp_path, carpeta, antes_recs, despues_recs):
    for lado, recs in (("antes", antes_recs), ("despues", despues_recs)):
        p = tmp_path / lado / carpeta / "SanPedro.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"volcano": "SanPedro", "records": recs}), encoding="utf-8")
    salida = tmp_path / "inventario.json"
    rc = inv.main(["--antes-dir", str(tmp_path / "antes"), "--despues-dir", str(tmp_path / "despues"),
                   "--carpeta", carpeta, "--explicaciones", _explicaciones(tmp_path, []), "--salida", str(salida)])
    return rc, json.loads(salida.read_text(encoding="utf-8"))


@node
@pytest.mark.parametrize("carpeta", ["data/historia_34", "data/sombra_34"])
def test_los_34_sin_clase_ven_la_alerta_perdida_como_el_tablero(tmp_path, carpeta):
    rc, d = _correr_34(tmp_path, carpeta, [QUIETO, _sin_clase(ANTES, 0.583)], [QUIETO])
    assert rc == 1 and len(d["sin_explicar"]) == 1, d


@node
@pytest.mark.parametrize("carpeta", ["data/historia_34", "data/sombra_34"])
def test_control_los_34_con_el_cumulo_lejos_no_publican(tmp_path, carpeta):
    rc, d = _correr_34(tmp_path, carpeta, [QUIETO, _sin_clase(ANTES, 20.0)], [QUIETO])
    assert rc == 0 and d["perdidas"] == [], d


@node
def test_la_clase_de_los_11_no_se_deriva(tmp_path):
    """En data/mirova_equivalent el tablero no deriva la clase: un record sin clase no publica ahí."""
    rc, d = _correr_34(tmp_path, "data/mirova_equivalent", [QUIETO, _sin_clase(ANTES, 0.583)], [QUIETO])
    assert rc == 0 and d["perdidas"] == [], d


# S215, verificador limpio de d574fff7a (s215/verif_1218c/VEREDICTO.md): la alerta de los 34 que sigue publicada
# después del reemplazo (con otro campo cambiado) no es pérdida: el lado «después» también deriva la clase.
@node
@pytest.mark.parametrize("carpeta", ["data/historia_34", "data/sombra_34"])
def test_los_34_alerta_conservada_con_otro_campo_cambiado_no_es_perdida(tmp_path, carpeta):
    a = _sin_clase(ANTES, 0.583)
    d = json.loads(json.dumps(a))
    d["t_max_k"] = (d.get("t_max_k") or 300) + 1.0
    rc, res = _correr_34(tmp_path, carpeta, [QUIETO, a], [QUIETO, d])
    assert rc == 0 and res["perdidas"] == [], res


# La grafía de la carpeta no apaga la derivación (antes «./data/sombra_34» daba 0 pérdidas sin mirar).
@node
@pytest.mark.parametrize("carpeta", ["data/sombra_34/", "./data/sombra_34", r"data\sombra_34", "./data/historia_34/"])
def test_la_grafia_de_la_carpeta_no_apaga_la_clase_derivada(tmp_path, carpeta):
    norm = inv.normalizar_carpeta(carpeta)
    for lado, recs in (("antes", [QUIETO, _sin_clase(ANTES, 0.583)]), ("despues", [QUIETO])):
        p = tmp_path / lado / norm / "SanPedro.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"volcano": "SanPedro", "records": recs}), encoding="utf-8")
    salida = tmp_path / "inventario.json"
    rc = inv.main(["--antes-dir", str(tmp_path / "antes"), "--despues-dir", str(tmp_path / "despues"),
                   "--carpeta", carpeta, "--explicaciones", _explicaciones(tmp_path, []), "--salida", str(salida)])
    res = json.loads(salida.read_text(encoding="utf-8"))
    assert rc == 1 and len(res["sin_explicar"]) == 1, (rc, res)
    assert inv.normalizar_carpeta(carpeta) in inv.CARPETAS_CLASE_DERIVADA


def test_el_inner_por_defecto_es_el_del_tablero_para_los_34():
    import re
    src = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    m = re.search(r'fuente:\s*"sombra_34",\s*inner_radius_km:\s*([\d.]+)', src)
    assert m, "no encontré el inner de los 34 en frontend/index.html"
    assert float(m.group(1)) == inv.INNER_DEFECTO
