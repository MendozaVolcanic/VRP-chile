# -*- coding: utf-8 -*-
"""S244. Bajada manual de las noches Landsat que faltan (laboratorio): qué se pide, qué se guarda y cuándo se detiene. Sin red."""
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from swir import termico_noches as tn

RAIZ = Path(__file__).resolve().parents[1]
FLUJO = RAIZ / ".github/workflows/termico-noches.yml"


def esc(id_):
    return {"id_escena": id_, "entity_id": "E" + id_, "fecha": id_.split("_")[3]}


A = "LC08_L1GT_119158_20260107_20260115_02_T2"
A2 = "LC08_L1GT_119159_20260107_20260115_02_T2"
B = "LC09_L1GT_119158_20260115_20260115_02_T2"
C = "LC08_L1GT_120158_20260114_20260122_02_T2"


@pytest.fixture
def serie():
    s = json.loads((RAIZ / "data/laboratorio_termico/chillan_crater/serie.json").read_text(encoding="utf-8"))
    s["noches_sin_bajar"] = ["2026-01-07", "2026-01-14", "2026-01-15"]
    s["tomas"] = [t for t in s["tomas"] if t["dia"] or t["fecha_utc"] >= "2026-09"]
    # El juicio se rehace aquí: el guardado cuenta las noches que esta prueba saca, y cambia cada vez que se baja una tanda.
    s["veredicto"] = tn.juzgar(s["tomas"], s["desde"], s["hasta"])
    return s


@pytest.fixture(scope="module")
def geo():
    return tn.geometria("chillan_crater")


def tb(geo, calor=10.0):
    t = 5 - 6.5 * geo.z / 1000
    t[geo.crater] += calor
    return t


def correr(serie, geo, escenas, leer, **k):
    return tn.correr(serie, geo, escenas, leer, **k)


def test_geometria_guardada_da_los_mismos_controles_que_la_serie(serie, geo):
    assert [[round(x - geo.cx), round(y - geo.cy)] for x, y in geo.controles] == [c[:2] for c in serie["controles_m"]]


def test_no_vuelve_a_pedir_una_noche_que_ya_esta(serie, geo):
    ya = next(t["id"] for t in serie["tomas"] if not t["dia"])
    pedidas = []
    correr(serie, geo, [esc(ya)], lambda e: pedidas.append(e) or 1 / 0)
    assert pedidas == []


def test_guarda_la_noche_la_saca_de_las_faltantes_y_rehace_el_juicio(serie, geo):
    antes = serie["veredicto"]["12_meses"]["noche"]["n"]
    r = correr(serie, geo, [esc(A)], lambda e: (tb(geo), "2026-01-07T03:19:00Z"))
    t = next(t for t in serie["tomas"] if t["id"] == A)
    assert t["dia"] is False and t["despejada"] and t["plataforma"] == "L8" and t["dif"] == pytest.approx(10, abs=.6)
    assert serie["noches_sin_bajar"] == ["2026-01-14", "2026-01-15"]
    assert serie["veredicto"]["12_meses"]["noche"]["n"] == antes + 1
    assert serie["tomas"] == sorted(serie["tomas"], key=lambda t: t["fecha_utc"]) and r["leidas"] == 1 and r["codigo"] == 0


def test_escena_sin_datos_en_el_crater_prueba_la_vecina_del_mismo_paso(serie, geo):
    vacia = np.full(geo.z.shape, np.nan)
    r = correr(serie, geo, [esc(A2), esc(A)], lambda e: ((vacia if e["id_escena"] == A else tb(geo)), "2026-01-07T03:19:00Z"))
    ids = {t["id"] for t in serie["tomas"]}
    assert A2 in ids and A not in ids and r["leidas"] == 1


def test_noche_que_falla_sigue_faltando_con_su_motivo(serie, geo):
    def leer(e):
        if e["id_escena"] == A:
            raise RuntimeError("no se pudo leer B10 (RasterioIOError)")
        return tb(geo), "2026-01-15T03:19:00Z"
    r = correr(serie, geo, [esc(A), esc(B)], leer, pausa=0)
    assert "2026-01-07" in serie["noches_sin_bajar"] and "2026-01-15" not in serie["noches_sin_bajar"]
    assert r["fallas"][0]["id"] == A and r["codigo"] == 1


def test_ante_el_limite_de_usgs_se_detiene_y_no_insiste(serie, geo):
    pedidas = []

    def leer(e):
        pedidas.append(e["id_escena"])
        raise RuntimeError("M2M download-request: RATE_LIMIT_USER_AUTH")
    r = correr(serie, geo, [esc(A), esc(C), esc(B)], leer, pausa=0)
    assert len(pedidas) == 1 and r["codigo"] == 1 and r["quedan"] == 3


def test_se_detiene_por_tiempo_y_dice_cuantas_quedan(serie, geo):
    reloj = iter([0, 10, 999, 999, 999])
    r = correr(serie, geo, [esc(A), esc(C), esc(B)], lambda e: (tb(geo), "2026-01-15T03:19:00Z"), max_s=60, reloj=lambda: next(reloj))
    assert r["leidas"] == 1 and r["quedan"] == 2 and r["codigo"] == 1


def test_la_reserva_de_villarrica_se_levanta_al_no_faltar_noches(serie, geo):
    serie["area"] = {**serie["area"], "id": "villarrica_crater"}
    serie["noches_sin_bajar"] = ["2026-01-07", "2026-01-15"]
    correr(serie, geo, [esc(A)], lambda e: (tb(geo), "2026-01-07T03:19:00Z"))
    assert serie["reservas"]["12_meses"]["noche"]
    correr(serie, geo, [esc(B)], lambda e: (tb(geo), "2026-01-15T03:19:00Z"))
    assert serie["reservas"] == {}


def test_lo_mas_nuevo_primero(serie, geo):
    orden = []
    correr(serie, geo, [esc(A), esc(B), esc(C)], lambda e: orden.append(e["fecha"]) or (tb(geo), "2026-01-15T03:19:00Z"))
    assert orden == ["20260115", "20260114", "20260107"]


class Cliente:
    def __init__(self, faltan=()):
        self.faltan = faltan

    def urls(self, entity, id_, archivos):
        return {k: "u" + v for k, v in archivos.items() if k not in self.faltan}


def mtl(sol):
    return f"""GROUP = X
  LANDSAT_PRODUCT_ID = "{A}"
  SUN_ELEVATION = {sol}
  DATE_ACQUIRED = 2026-01-07
  SCENE_CENTER_TIME = "03:19:10.1234567Z"
  RADIANCE_MULT_BAND_10 = 3.8000E-04
  RADIANCE_ADD_BAND_10 = 0.10000
  K1_CONSTANT_BAND_10 = 799.0284
  K2_CONSTANT_BAND_10 = 1329.2405
END_GROUP = X"""


def test_leer_escena_convierte_con_los_coeficientes_de_su_mtl(monkeypatch, geo):
    dn = np.full(geo.z.shape, 20000, np.uint16)
    dn[0, 0] = 0
    monkeypatch.setattr("swir.noche_landsat._leer_banda", lambda url, nombre, g: dn)
    monkeypatch.setattr("swir.lector_landsat._bajar_mtl", lambda url, id_: mtl(-30.5))
    t, fecha = tn.leer_escena(esc(A), Cliente(), geo)
    assert t[5, 5] == pytest.approx(1329.2405 / np.log(799.0284 / 7.7 + 1) - 273.15, abs=1e-3)
    assert np.isnan(t[0, 0]) and fecha == "2026-01-07T03:19:10Z"


def test_leer_escena_rechaza_una_de_dia_y_una_incompleta(monkeypatch, geo):
    monkeypatch.setattr("swir.lector_landsat._bajar_mtl", lambda url, id_: mtl(40))
    with pytest.raises(ValueError, match="nocturna"):
        tn.leer_escena(esc(A), Cliente(), geo)
    with pytest.raises(RuntimeError, match="no entregó"):
        tn.leer_escena(esc(A), Cliente(faltan=("b10",)), geo)


# ── El flujo ──
@pytest.fixture(scope="module")
def flujo():
    return yaml.safe_load(FLUJO.read_text(encoding="utf-8"))


def test_flujo_solo_a_mano_sin_escribir_en_el_repo(flujo):
    assert list(flujo["on"]) == ["workflow_dispatch"]
    assert flujo["permissions"] == {"contents": "read", "actions": "read"}
    assert "git push" not in FLUJO.read_text(encoding="utf-8")


def test_flujo_comparte_el_turno_con_el_laboratorio_nhi(flujo):
    nhi = yaml.safe_load((RAIZ / ".github/workflows/laboratorio-nhi.yml").read_text(encoding="utf-8"))
    g = flujo["concurrency"]
    assert nhi["concurrency"]["group"].startswith(g["group"] + "$") and g["cancel-in-progress"] is False
    assert len(flujo["jobs"]) == 1 and "strategy" not in next(iter(flujo["jobs"].values()))


def test_flujo_da_las_credenciales_a_un_solo_paso_y_ninguna_de_nasa(flujo):
    pasos = next(iter(flujo["jobs"].values()))["steps"]
    con = [p for p in pasos if "USGS_M2M_TOKEN" in str(p.get("env"))]
    assert len(con) == 1 and "swir.termico_noches" in con[0]["run"]
    assert "EARTHDATA" not in FLUJO.read_text(encoding="utf-8")


def test_flujo_sube_lo_leido_aunque_termine_en_rojo(flujo):
    sube = next(p for p in next(iter(flujo["jobs"].values()))["steps"] if "upload-artifact" in str(p.get("uses")))
    assert "always()" in sube["if"] and sube["with"]["if-no-files-found"] == "error"


def test_flujo_el_tope_del_guion_cabe_en_el_del_trabajo(flujo):
    t = next(iter(flujo["jobs"].values()))
    assert t["timeout-minutes"] >= 1.3 * tn.MAX_MIN


def test_flujo_se_reanuda_desde_una_corrida_anterior(flujo):
    """POR QUÉ: el resultado no va a main. Sin partir de la corrida anterior, relanzar volvería a pedir las mismas noches."""
    pasos = next(iter(flujo["jobs"].values()))["steps"]
    i = next(k for k, p in enumerate(pasos) if "download-artifact" in str(p.get("uses")))
    baja = next(k for k, p in enumerate(pasos) if "swir.termico_noches" in str(p.get("run")))
    sube = next(p for p in pasos if "upload-artifact" in str(p.get("uses")))
    assert i < baja and "previa" in pasos[i]["if"] and "previa" in pasos[i]["with"]["run-id"]
    assert pasos[i]["with"]["name"] == sube["with"]["name"]
    assert pasos[i]["with"]["path"] == sube["with"]["path"] == "data/laboratorio_termico"
    assert flujo["on"]["workflow_dispatch"]["inputs"]["previa"]["required"] is False


def test_flujo_manual_no_entra_a_la_vigilancia_de_cadencia():
    """La vigilancia de cadencia alerta si un flujo no corre en sus horas. Éste corre sólo a mano: ahí sería alarma perpetua."""
    js = (RAIZ / "scripts/nrt_monitor_decision.js")
    if js.exists():                    # el propio flujo no baja scripts/
        assert "termico-noches.yml" not in js.read_text(encoding="utf-8")


def test_el_motivo_de_una_falla_no_lleva_la_url(serie, geo, capsys):
    def leer(e):
        raise RuntimeError("falló https://usgs.example/x.TIF?X-Amz-Signature=secreta")
    r = correr(serie, geo, [esc(A)], leer, pausa=0)
    assert "secreta" not in r["fallas"][0]["motivo"] + capsys.readouterr().out
