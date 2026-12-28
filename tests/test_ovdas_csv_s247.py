# -*- coding: utf-8 -*-
"""S247: los CSV que lee el programa que llena la base de OVDAS (scripts/build_ovdas_csv.js).

POR QUÉ. Esa base se llena a mano. Si el archivo dijera algo distinto del tablero, repitiera una pasada o escribiera 0
donde no se midió, el error quedaría guardado en la base y nadie lo vería.

QUÉ FIJA: (1) cada estado del tablero va a su ubicación, con 0 sólo si se midió y vacío si no; (2) la clave no se repite y
lo diario manda sobre la historia; (3) la distancia de Chillán sale del Nicanor; (4) los preliminares van aparte; (5) un
volcán ilegible se nombra y no tumba a los demás; (6) si el predicado cambia, no se escribe nada; (7) el despliegue lo
arma y la vigilancia del sitio lo exige.
"""
import csv
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
GUION = RAIZ / "scripts" / "build_ovdas_csv.js"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="sin node")
HOY = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
LISTA = json.loads(subprocess.run(
    ["node", "-e", "console.log(JSON.stringify(require(process.argv[1]).VOLCANOES))", str(RAIZ / "frontend" / "volcanes.js")],
    capture_output=True, text=True, encoding="utf-8", check=True).stdout) if shutil.which("node") else []


def _r(hora="06:00", mw=0.7, km=1.0, clase="summit", sensor="VIIRS_NOAA21", dia=HOY, **extra):
    r = {"datetime_utc": f"{dia} {hora}", "sensor": sensor, "vrp_mw": mw, "via_codigo_mirova": True,
         "n_anomalous_pixels": 1 if mw else 0, "distance_class": clase if mw else None, "final_hotspot_dist_km": km if mw else None,
         "final_hotspot_source": "codigo_mirova", "product_version": "standard", "processed_utc": f"{dia}T09:00:01Z",
         "primary_cluster": {"vrp_mw": mw, "centroid_dist_km": km, "n_pixels": 1} if mw else None}
    r.update(extra)
    return r


def _armar(tmp, datos, frontend=None):
    """datos = {(carpeta, volcán): records}; los volcanes que no se nombran llevan una pasada sin calor."""
    data = tmp / "data"
    for v in LISTA:
        carpeta = "sombra_34" if v.get("fuente") == "sombra_34" else "mirova_equivalent"
        datos.setdefault((carpeta, v["name"]), [_r(mw=0)])
    for (carpeta, v), recs in datos.items():
        (data / carpeta).mkdir(parents=True, exist_ok=True)
        (data / carpeta / f"{v}.json").write_text(recs if isinstance(recs, str) else json.dumps({"records": recs}), encoding="utf-8")
    p = subprocess.run(["node", str(GUION), str(data), str(frontend or RAIZ / "frontend"), str(tmp / "sal")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p, tmp / "sal"


def _leer(sal, nombre, volcan):
    with open(sal / nombre, encoding="utf-8", newline="") as f:
        return [x for x in csv.DictReader(f) if x["volcan"] == volcan]


def test_cada_estado_va_a_su_ubicacion_y_lo_no_medido_queda_vacio(tmp_path):
    p, sal = _armar(tmp_path, {("mirova_equivalent", "Villarrica"): [
        _r("06:00", 0.7, 1.2), _r("06:10", 12.5, 14.0, "far"), _r("06:20", 0),
        _r("06:30", 0, diag_codigo_mirova={"motivo_vacio": "escena_invalida"}),
        _r("06:40", 0, diag_codigo_mirova={"motivo_vacio": "sunglint"}),
        _r("06:50", 3.0, 0.4, sensor="VIIRS_SNPP_750", product_version="nrt"), _r("08:30", 5.0, 0.4, sensor="MODIS_AQUA")]})
    assert p.returncode == 0, p.stderr
    f = _leer(sal, "vrp_reciente.csv", "Villarrica")
    assert [(x["vrp_mw"], x["distancia_km"], x["ubicacion"]) for x in f] == [
        ("0.7", "1.2", "cumbre"), ("12.5", "14", "lejana"), ("0", "", "sin_deteccion"), ("", "", "sin_medir"),
        ("", "", "sin_medir"), ("3", "0.4", "cumbre"), ("5", "0.4", "cumbre")]
    assert [(x["sensor"], x["satelite"]) for x in f[-3:]] == [("VIIRS375", "NOAA-21"), ("VIIRS750", "Suomi NPP"), ("MODIS", "Aqua")]
    assert [x["version"] for x in f[-2:]] == ["provisoria", "definitiva"]
    assert f[0]["hora_utc"] == f"{HOY} 06:00:00" and f[0]["actualizado_utc"] == f"{HOY} 09:00:01"


def test_la_cifra_que_no_es_una_medicion_limpia_lleva_aviso(tmp_path):
    d = lambda **k: {"diag_codigo_mirova": k}   # noqa: E731
    _, sal = _armar(tmp_path, {("mirova_equivalent", "Villarrica"): [
        _r("06:00"), _r("06:10", **d(px_saturados_crater=2)), _r("06:20", **d(px_mir_hueco_crater=1)),
        _r("06:30", **d(px_saturados_crater=1, px_mir_hueco_crater=1)), _r("06:40", 0, **d(px_mir_hueco_crater=1))]})
    f = _leer(sal, "vrp_reciente.csv", "Villarrica")
    assert [(x["ubicacion"], x["aviso"]) for x in f] == [("cumbre", ""), ("cumbre", "saturado"), ("cumbre", "crater_incompleto"),
                                                         ("cumbre", "saturado crater_incompleto"), ("sin_medir", "")]


@pytest.mark.parametrize("sin_dato,avisos", [([], 0), (["Copahue"], 1)])
def test_la_vigilancia_avisa_si_un_volcan_quedo_sin_leer(tmp_path, sin_dato, avisos):
    s = importlib.util.spec_from_file_location("vig_s247", RAIZ / "scripts" / "vigilar_pages_servido.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    e = tmp_path / "estado.json"
    e.write_text(json.dumps({"sin_dato": sin_dato}), encoding="utf-8")
    with tarfile.open(tmp_path / "a.tar", "w") as t:
        t.add(e, "./data/ovdas/estado.json")
    out = [x for x in m.faltantes(tmp_path / "a.tar", m.manifiesto_desde_tar(tmp_path / "a.tar")) if "base de OVDAS queda sin" in x["detalle"]]
    assert len(out) == avisos and all("Copahue" in x["detalle"] for x in out)


def test_dia_y_noche(tmp_path):
    _, sal = _armar(tmp_path, {("mirova_equivalent", "Lascar"): [_r("06:00"), _r("17:30")]})
    assert [x["turno"] for x in _leer(sal, "vrp_reciente.csv", "Lascar")] == ["noche", "dia"]


def test_chillan_se_mide_desde_el_nicanor(tmp_path):
    enc = {"final_hotspot_lat": -36.8673, "final_hotspot_lon": -71.3776}
    p, sal = _armar(tmp_path, {("mirova_equivalent", "NevadosDeChillan"): [_r(km=0.48, **enc)]})
    assert _leer(sal, "vrp_reciente.csv", "NevadosDeChillan")[0]["distancia_km"] == "0"
    v = json.loads((sal / "estado.json").read_text(encoding="utf-8"))["volcanes"]
    assert (v["NevadosDeChillan"]["distancia_desde"], v["NevadosDeChillan"]["distancia_lat"]) == ("cráter Nicanor", -36.8673)
    assert v["Villarrica"]["distancia_desde"] == "cráter" and v["Osorno"]["distancia_desde"] == "punto del catálogo"


def test_preliminares_aparte_y_lo_diario_manda_sobre_la_historia(tmp_path):
    p, sal = _armar(tmp_path, {("sombra_34", "Osorno"): [_r(mw=2.0, clase=None)],
                               ("historia_34", "Osorno"): [_r(mw=9.0, clase=None), _r(dia="2025-03-01", mw=1.0, km=8.0, clase=None)]})
    assert p.returncode == 0, p.stderr
    f = _leer(sal, "preliminares_historia.csv", "Osorno")
    assert [(x["vrp_mw"], x["ubicacion"]) for x in f] == [("1", "lejana"), ("2", "cumbre")]
    assert len(_leer(sal, "preliminares_reciente.csv", "Osorno")) == 1
    once = {x["name"] for x in LISTA if x.get("fuente") != "sombra_34"}
    for n in ("vrp_reciente.csv", "vrp_historia.csv", "preliminares_reciente.csv"):
        with open(sal / n, encoding="utf-8", newline="") as h:
            vs = {x["volcan"] for x in csv.DictReader(h)}
        assert vs == (once if n.startswith("vrp") else {x["name"] for x in LISTA} - once)


def test_los_anios_anteriores_entran_en_la_historia(tmp_path):
    d = tmp_path / "data" / "historia_atras" / "Llaima"
    d.mkdir(parents=True)
    with gzip.open(d / "2024.json.gz", "wt", encoding="utf-8") as f:
        json.dump({"records": [_r(dia="2024-05-01")]}, f)
    _, sal = _armar(tmp_path, {})
    assert [x["hora_utc"][:10] for x in _leer(sal, "vrp_historia.csv", "Llaima")] == ["2024-05-01", HOY]
    assert len(_leer(sal, "vrp_reciente.csv", "Llaima")) == 1


def test_un_volcan_ilegible_se_nombra_y_los_demas_salen(tmp_path):
    p, sal = _armar(tmp_path, {("mirova_equivalent", "Copahue"): '{"records": [', ("mirova_equivalent", "Isluga"): [_r(sensor="OTRO_X")]})
    e = json.loads((sal / "estado.json").read_text(encoding="utf-8"))
    assert p.returncode == 2 and sorted(e["sin_dato"]) == ["Copahue", "Isluga"] and len(e["volcanes"]) == len(LISTA) - 2
    assert _leer(sal, "vrp_reciente.csv", "Villarrica") and not _leer(sal, "vrp_reciente.csv", "Copahue")


def test_estado_trae_la_huella_y_las_filas_de_cada_archivo(tmp_path):
    _, sal = _armar(tmp_path, {})
    e = json.loads((sal / "estado.json").read_text(encoding="utf-8"))
    assert len(e["archivos"]) == 4 and e["ultima_pasada_utc"] == {g: f"{HOY} 06:00:00" for g in ("vrp", "preliminares")}
    for n, a in e["archivos"].items():
        b = (sal / n).read_bytes()
        assert (a["bytes"], a["sha256"], a["filas"]) == (len(b), hashlib.sha256(b).hexdigest(), b.count(b"\n") - 1)
        assert b.split(b"\n")[0].decode().split(",") == e["columnas"]


@pytest.mark.parametrize("viejo,nuevo", [
    ("const enCrater = mirovaEqVrpDisplay(r, innerKm, false) > 0;", "const enCrater = true;"),
    ("function distanciaDePasada(", "function distanciaDeOtraPasada("),
])
def test_si_la_regla_del_tablero_cambia_no_se_escribe_nada(tmp_path, viejo, nuevo):
    fe = tmp_path / "frontend"
    fe.mkdir()
    for f in (RAIZ / "frontend").glob("*.js"):
        shutil.copy(f, fe)
    s = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")
    assert s.count(viejo) == 1
    (fe / "index.html").write_text(s.replace(viejo, nuevo), encoding="utf-8")
    p, sal = _armar(tmp_path, {}, fe)
    assert p.returncode == 1 and not sal.exists()


def test_el_despliegue_lo_arma_y_la_vigilancia_lo_exige():
    y = (RAIZ / ".github" / "workflows" / "pages-deploy.yml").read_text(encoding="utf-8")
    assert re.search(r"^\s+node scripts/build_ovdas_csv\.js data frontend _site/data/ovdas \|\| echo", y, re.M)
    v = (RAIZ / "scripts" / "vigilar_pages_servido.py").read_text(encoding="utf-8")
    assert "+ list(OVDAS) +" in v and "+ OVDAS" in v


def test_la_explicacion_nombra_cada_columna_y_cada_archivo(tmp_path):
    _, sal = _armar(tmp_path, {})
    t = (sal / "LEEME.txt").read_text(encoding="utf-8")
    e = json.loads((sal / "estado.json").read_text(encoding="utf-8"))
    assert all(re.search(rf"^  {re.escape(x)} ", t, re.M) for x in e["columnas"] + list(e["archivos"]))
