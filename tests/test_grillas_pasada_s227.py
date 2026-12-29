"""Grillas de cada pasada para los GeoTIFF (S227): lo que el NRT entrega al repositorio vrp-chile-geotiff.

POR QUÉ estas pruebas: el GeoTIFF se va a medir en QGIS, así que un valor, una esquina o un píxel alertado corridos serían
un error que nadie vería a simple vista. Y el NRT no puede cambiar: ni el record, ni la miniatura, ni el color de la
corrida dependen de que esto funcione. Sin red: gránulos sintéticos.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline import grillas_pasada as GP  # noqa: E402
from pipeline import miniaturas as MINI  # noqa: E402
from pipeline import mirova_v750_codigo as MV  # noqa: E402

PASOS = {"VIIRS375": 375.0, "VIIRS750": 750.0, "MODIS": 1000.0}
SENSORES = {"VIIRS375": "VIIRS_NOAA20", "VIIRS750": "VIIRS_NOAA20_750", "MODIS": "MODIS_AQUA"}


@pytest.fixture(autouse=True)
def _sin_reglas_s250(monkeypatch):
    """S250: producción lleva reglas nuevas; la escena de MODIS no trae la banda 32; la grilla con ella la prueba tests/test_reglas_mirova_s250.py."""
    from test_v375_saturadas_al_techo_s217 import sin_reglas_s250
    sin_reglas_s250(monkeypatch)


def _escena(familia):
    n = MV.n_celdas(PASOS[familia])
    rng = np.random.default_rng(7)
    mir, tir = 0.3 + 0.05 * rng.random((n, n)), 7.0 + rng.random((n, n))
    mir[0, :3] = np.nan          # borde de franja, fila del norte
    al = [[0, n - 1], [n // 2, n // 2 + 1], [n - 1, 0]]      # dos esquinas opuestas: cazan filas o columnas volteadas
    for f, c in al:
        mir[f, c] = 3.21
    return mir, tir, al


def _record(familia, **k):
    r = {"datetime_utc": "2026-12-14 18:54", "sensor": SENSORES[familia], "granule": "G1.nc",
         "product_version": "standard", "vrp_mw": 1.5, "via_codigo_mirova": True, "sensor_zenith_deg": 12.0,
         "regimen": {"codigo_sha": "abc123"}, "diag_codigo_mirova": {"dayflag": 1, "motivo_vacio": None}}
    r.update(k)
    return r


def _recolector(monkeypatch, familia, volcan="NevadosDeChillan", **k):
    monkeypatch.setattr(MV, "GUARDAR_GRILLA", True)
    mir, tir, al = _escena(familia)
    rec = _record(familia, **k)
    rc = MINI.Recolector()
    rc.recoger(volcan, dict(rec, _miniatura=MV.miniatura_nti(mir, tir, al, familia)))
    return rc, rec, mir, tir, al


def _leer(ruta):
    with np.load(ruta, allow_pickle=False) as z:
        return {k: z[k] for k in z.files if k != "meta"}, json.loads(str(z["meta"]))


def test_apagada_por_defecto_la_miniatura_no_lleva_grilla():
    assert MV.GUARDAR_GRILLA is False
    assert "grilla" not in MV.miniatura_nti(*_escena("MODIS"), "MODIS")


def test_encendida_no_cambia_nada_mas_de_la_miniatura(monkeypatch):
    a = MV.miniatura_nti(*_escena("VIIRS375"), "VIIRS375")
    monkeypatch.setattr(MV, "GUARDAR_GRILLA", True)
    b = MV.miniatura_nti(*_escena("VIIRS375"), "VIIRS375")
    b.pop("grilla")
    assert np.array_equal(a.pop("u8"), b.pop("u8")) and a == b


@pytest.mark.parametrize("familia", list(PASOS))
def test_valores_alertados_y_esquina_son_los_del_detector(tmp_path, monkeypatch, familia):
    rc, rec, mir, tir, al = _recolector(monkeypatch, familia)
    rutas = GP.exportar("NevadosDeChillan", rc, [rec], tmp_path)
    assert [p.name for p in rutas] == [f"NevadosDeChillan_20261214_1854_{SENSORES[familia]}.npz"]
    z, m = _leer(rutas[0])
    assert z["mir"].dtype == z["tir"].dtype == z["nti"].dtype == np.float32
    np.testing.assert_array_equal(z["mir"], mir.astype(np.float32))
    np.testing.assert_array_equal(z["tir"], tir.astype(np.float32))
    np.testing.assert_array_equal(z["nti"], ((mir - tir) / (mir + tir)).astype(np.float32))
    assert np.argwhere(z["alertado"] == 1).tolist() == al
    g = MV.grilla_del_volcan("NevadosDeChillan", paso_m=PASOS[familia])
    assert (m["epsg"], m["ul_x"], m["ul_y"], m["paso_m"], m["n"]) == (g["epsg"], g["ul_x"], g["ul_y"], g["paso"], g["n"])


@pytest.mark.parametrize("familia", list(PASOS))
def test_por_el_camino_real_el_record_no_cambia_y_la_grilla_es_la_del_remuestreo(monkeypatch, familia):
    """El gránulo entra por la vía completa: la grilla guardada es la que sale de remuestrear_grilla, calculada aparte, y
    el record y la imagen son los mismos que con la grilla apagada."""
    from tests.test_miniaturas_por_pasada import _granulo_sintetico, _villarrica
    monkeypatch.setattr(MV, "GENERAR_MINIATURA", True)
    v = _villarrica()

    def correr(encendida):
        monkeypatch.setattr(MV, "GUARDAR_GRILLA", encendida)
        rad, la, lo, ang = _granulo_sintetico(v["lat"], v["lon"], familia)
        rec = MV.calcular_vrp_granulo(rad, la, lo, ang, v["name"], v["lat"], v["lon"], 5.0, "SINTETICO", familia=familia)
        return rec, rec.pop(MINI.CLAVE), (rad, la, lo)

    rec0, mini0, _ = correr(False)
    rec1, mini1, (rad, la, lo) = correr(True)
    mir, tir = mini1.pop("grilla")
    assert json.dumps(rec0, sort_keys=True, default=str) == json.dumps(rec1, sort_keys=True, default=str)
    assert rec1["vrp_mw"] > 0
    assert np.array_equal(mini0.pop("u8"), mini1.pop("u8")) and mini0 == mini1
    cfg = MV.FAMILIAS[familia]
    g = MV.grilla_del_volcan(v["name"], paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
    if familia == "MODIS":   # S248: producción quita antes las filas que repiten el barrido anterior
        la = np.where(MV.filas_repetidas_modis(la), np.nan, la)
    espera = MV.remuestrear_grilla(la, lo, rad[cfg["bandas"][0]], rad[cfg["bandas"][1]], g, en_grados=True)
    np.testing.assert_array_equal(mir, espera[0])
    np.testing.assert_array_equal(tir, espera[1])


def test_metadatos_de_la_pasada(tmp_path, monkeypatch):
    rc, rec, *_ = _recolector(monkeypatch, "VIIRS375")
    _, m = _leer(GP.exportar("NevadosDeChillan", rc, [rec], tmp_path)[0])
    assert m["datetime_utc"] == "2026-12-14 18:54" and m["sensor"] == "VIIRS_NOAA20" and m["granule"] == "G1.nc"
    assert m["product_version"] == "standard" and m["codigo_sha"] == "abc123" and m["vrp_mw"] == 1.5
    assert (m["banda_mir"], m["banda_tir"], m["lambda_mir_um"], m["lambda_tir_um"]) == ("I04", "I05", 3.74, 11.45)


def test_solo_la_pasada_que_el_store_guardo(tmp_path, monkeypatch):
    """Si el store rechazó el gránulo (ya tenía el Standard), el TIF diría otra cosa que el tablero."""
    rc, rec, *_ = _recolector(monkeypatch, "MODIS")
    assert GP.exportar("NevadosDeChillan", rc, [dict(rec, granule="OTRO.hdf")], tmp_path) == []
    assert GP.exportar("NevadosDeChillan", rc, [], tmp_path) == []
    assert list(tmp_path.rglob("*")) == []


def test_volcan_sin_mirova_no_exporta(tmp_path, monkeypatch):
    rc, rec, *_ = _recolector(monkeypatch, "MODIS", volcan="Osorno")
    assert GP.exportar("Osorno", rc, [rec], tmp_path) == []
    cfg = yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))
    assert GP.VOLCANES == {v["name"] for v in cfg["volcanoes"] if v.get("mirova_monitored")}


def test_run_pipeline_atrapa_la_falla_y_enciende_solo_con_el_argumento():
    src = (RAIZ / "scripts" / "run_pipeline.py").read_text(encoding="utf-8")
    assert re.search(r"if args\.grillas_dir:\s*\n\s*mirova_v750_codigo\.GUARDAR_GRILLA = True", src)
    i = src.index("grillas_pasada.exportar(")
    assert "try:" in src[i - 200:i] and "except Exception" in src[i:i + 400]


def test_nrt_sube_las_grillas_sin_poder_botar_ni_atrasar_la_corrida():
    """Después del commit de los datos, con tope de tiempo y sin cambiar el color del job."""
    pasos = yaml.safe_load((RAIZ / ".github/workflows/nrt.yml").read_text(encoding="utf-8"))["jobs"]["process"]["steps"]
    nombres = [p.get("name") for p in pasos]
    i = nombres.index("Subir grillas de las pasadas nuevas")
    p = pasos[i]
    assert i > nombres.index("Commit updated data files")
    assert p["continue-on-error"] is True and p["timeout-minutes"] <= 3
    assert p["with"]["if-no-files-found"] == "ignore" and p["with"]["name"] == "grillas-${{ matrix.volcano }}"
    corrida = next(p for p in pasos if p.get("id") == "pipeline_mireq")["run"]
    # la carpeta que se escribe es la que se sube: si no, todo queda verde y no llega ninguna grilla
    carpeta = re.search(r"--grillas-dir (\S+)", corrida).group(1)
    assert p["with"]["path"] == f"{carpeta}/*.npz"
    assert p["if"] == next(q for q in pasos if q.get("name") == "Subir resumen de cobertura")["if"]
    assert "grillas_nrt/" in (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()
