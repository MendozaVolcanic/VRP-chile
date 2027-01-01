# -*- coding: utf-8 -*-
"""S250: producción mide con nueve reglas de MIROVA que faltaban en VIIRS y MODIS (D42 a D45 y D47), y todo lo demás lo sabe.

EL FENÓMENO. De día el suelo asoleado lejos del cráter pasaba por calor, y en los focos saturados o de varias celdas la cifra no
era la de MIROVA; en MODIS, un foco débil quedaba bajo el umbral por comparar con otra banda térmica. Encender las reglas cambia lo publicado sólo hacia adelante: por un tiempo la serie mezcla dos métodos.

QUÉ VIGILA. (1) Qué perfiles llevan las reglas, declarado (A117). (2) El laboratorio no ve menos que producción cerca del cráter.
(3) Los volcanes sin MIROVA no cambian. (4) Qué pasa con una pasada ya guardada cuando llega su versión definitiva. (5) El
tablero marca el escalón y no afirma el método viejo. Los nulos llevan un control que sí da distinto.
"""
import json
import os
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))
sys.path.insert(0, str(RAIZ / "experiments" / "_s180_reemplazo_via"))
import pipeline.profile as PERFIL  # noqa: E402
import pipeline.reglas_mirova as RG  # noqa: E402
import test_v375_saturadas_al_techo_s217 as S217  # noqa: E402
from test_cambio_detector_s153 import HAY_NODE, node  # noqa: E402

FRONT = RAIZ / "frontend"
NUEVE = ("enable_v375_techo_367k", "enable_v375_caja_centro", "enable_v375_caja_caulle", "enable_v375_dia_20_15",
        "enable_v375_piso_dia_004", "enable_viirs_fondo_desde_sur", "modis_banda32_noche", "modis_banda32_dia",
        "enable_modis_caja_propia")
ENCENDIDAS = {k: "hibrida" if "banda32" in k else True for k in NUEVE}
SIN = {k: "apagada" if "banda32" in k else False for k in NUEVE}
APAGADAS = ("enable_v375_caja_7km", "enable_v375_sin_corte_reflejo", "enable_modis_sin_corte_reflejo")
LAB = {"laboratorio"} | {p.stem for p in (RAIZ / "pipeline" / "profiles").glob("_s19[56]_lab_*.yaml")}
FIJOS = ("guardia_k_modis", "guardia_k_viirs", "experimental", "experimental_lowT", "experimental_ndc_focus",
         "sombra_codigo_mirova", "_s172_retro_k", "_s172_retro_paquete", "_s172_retro_s248", "_s190_ab_diurno_via_control",
         "_s190_ab_diurno_via_on")
VOLCANES = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}
GRILLAS = yaml.safe_load((RAIZ / "pipeline" / "grillas_mirova.yaml").read_text(encoding="utf-8"))["volcanes"]
FAMILIAS = ("VIIRS375", "VIIRS750", "MODIS")


def umbrales(perfil, mp):
    mp.setenv("VRP_PROFILE", perfil)
    return PERFIL._load_profile()["thresholds"]


def escrito(perfil):
    return yaml.safe_load((RAIZ / "pipeline" / "profiles" / f"{perfil}.yaml").read_text(encoding="utf-8"))["thresholds"]


def vigentes(perfil, mp, volcan, familia, dia):
    return RG.vigentes(RG.de_thresholds(umbrales(perfil, mp)), familia, volcan, dia)


# ------------------------------------------------------------------------------------------------ 1. perfiles
def test_produccion_enciende_las_nueve_y_ninguna_mas(monkeypatch):
    t = umbrales("mirova_equivalent", monkeypatch)
    assert {k: t[k] for k in NUEVE} == ENCENDIDAS
    assert {k: t[k] for k in APAGADAS} == dict.fromkeys(APAGADAS, False)


BORDE = {"VIIRS375": ["recorte_cuadro_grilla"], "MODIS": ["modis_fondo_nulo_por_vecinas", "modis_sin_corte_media_escena", "recorte_cuadro_grilla"],
         "VIIRS750": []}      # S251: las del borde de la escena, encendidas después; las vigila tests/test_encender_recorte_s251.py


@pytest.mark.parametrize("volcan,familia,dia,espera", [
    ("Lascar", "VIIRS375", 0, ["v375_caja_2500m", "v375_techo_367k", "viirs_fondo_desde_sur"]),
    ("Lascar", "VIIRS375", 1, ["v375_caja_2500m", "v375_dia_20_15", "v375_piso_dia_004", "v375_techo_367k", "viirs_fondo_desde_sur"]),
    ("Copahue", "VIIRS375", 0, ["v375_caja_2500m", "v375_techo_367k", "viirs_fondo_desde_sur"]),
    ("Tupungatito", "VIIRS375", 0, ["v375_techo_367k", "viirs_fondo_desde_sur"]),
    ("PuyehueCordonCaulle", "VIIRS375", 0, ["v375_caja_2500m_r-4000_-250_5000_8375", "v375_techo_367k", "viirs_fondo_desde_sur"]),
    ("Lascar", "VIIRS750", 1, ["viirs_fondo_desde_sur"]), ("Copahue", "MODIS", 0, ["modis_banda32_hibrida", "modis_caja_3500m"]),
    ("Chaiten", "MODIS", 0, ["modis_banda32_hibrida"]), ("Lascar", "MODIS", 1, ["modis_banda32_hibrida"])])
def test_que_reglas_rigen_en_produccion(monkeypatch, volcan, familia, dia, espera):
    assert vigentes("mirova_equivalent", monkeypatch, volcan, familia, dia) == sorted(espera + BORDE[familia])


@pytest.mark.parametrize("perfil", FIJOS)
def test_los_fijos_lo_declaran_apagado(perfil):
    """Declarado en el archivo y no heredado: lo heredado hoy es encendido."""
    assert {k: escrito(perfil).get(k) for k in NUEVE} == SIN


def test_los_que_llevan_las_reglas_con_la_via_son_los_declarados(monkeypatch):
    """Los históricos que extienden producción las heredan y no corren: son los de S217. Un perfil nuevo tiene que entrar aquí."""
    con = set()
    for n in sorted(PERFIL.VALID_PROFILES):
        t = umbrales(n, monkeypatch)
        puestas = {k for k in NUEVE if t.get(k) not in (None, False, "apagada")}
        assert puestas in (set(), set(NUEVE)), (n, puestas)
        if puestas and t.get("enable_v375_codigo_mirova"):
            con.add(n)
    assert con == (S217.PERFILES_CON_TECHO_Y_VIA_375 - {"_s172_retro_s248"}) | LAB


# ------------------------------------------------------------------------------------------------ 2. laboratorio
def test_el_laboratorio_tiene_la_caja_de_produccion_en_cada_volcan(monkeypatch):
    """Con la caja anterior exigiría 10 desviaciones donde producción exige 5, fuera de su zona A y en Cordón Caulle, que no la tiene."""
    p, f = (RG.de_thresholds(umbrales(x, monkeypatch)) for x in ("mirova_equivalent", "_s172_retro_paquete"))
    for lab in sorted(LAB):
        assert {k: escrito(lab).get(k) for k in NUEVE} == ENCENDIDAS, lab
        q = RG.de_thresholds(umbrales(lab, monkeypatch))
        for v in GRILLAS:
            assert [RG.caja(q, x, v) for x in FAMILIAS] == [RG.caja(p, x, v) for x in FAMILIAS], (lab, v)
    assert RG.caja(p, "VIIRS375", "Lascar") != RG.caja(f, "VIIRS375", "Lascar"), "control: la comparación ve la diferencia"


# ------------------------------------------------------------------------------------------------ 3. los que no tienen MIROVA
def test_los_volcanes_sin_mirova_llevan_las_reglas_generales(monkeypatch):
    """S251: los 42 miden con las reglas de los 11 que valen en cualquier volcán. Ninguna hecha para un volcán los toca, y siguen sólo de noche."""
    import plan_trozos_historia as PH
    assert {k: escrito("sombra_34").get(k) for k in NUEVE} == ENCENDIDAS and escrito("sombra_34")["enable_v375_saturadas_al_techo"] is True
    assert len(PH.LOS_34) >= 42
    for v in PH.LOS_34:
        assert vigentes("sombra_34", monkeypatch, v, "VIIRS375", 0) == ["v375_caja_2500m", "v375_techo_367k", "viirs_fondo_desde_sur"], v
        assert vigentes("sombra_34", monkeypatch, v, "VIIRS750", 0) == ["viirs_fondo_desde_sur"], v
        assert vigentes("sombra_34", monkeypatch, v, "MODIS", 0) == ["modis_banda32_hibrida"], v
    monkeypatch.setenv("VRP_PROFILE", "sombra_34")
    p = PERFIL._load_profile()["paths"]
    assert p["enable_daytime_viirs"] is False and p["enable_daytime_modis"] is False


# ------------------------------------------------------------------------------------------------ 4. lo ya guardado
V375 = "VIIRS_NOAA21"
NUEVAS = ["v375_caja_2500m", "v375_dia_20_15", "v375_piso_dia_004", "v375_techo_367k", "viirs_fondo_desde_sur"]


def rec(vrp, version, reglas=None, sensor=V375, dt="2026-12-20 19:06"):
    n = 1 if vrp else 0
    d = {"dayflag": 1, "motivo_vacio": None, "triangulos": "grados"}
    if reglas:
        d["reglas_mirova"] = reglas
    return {"datetime_utc": dt, "sensor": sensor, "vrp_mw": vrp, "n_anomalous_pixels": n, "product_version": version,
            "granule": f"g.{version}", "via_codigo_mirova": True, "distance_class": "far" if n else None,
            "primary_cluster": {"vrp_mw": vrp, "centroid_dist_km": 12.0} if n else None, "diag_codigo_mirova": d}


@pytest.fixture
def guardar(tmp_path, monkeypatch):
    import pipeline.store as ST
    ruta = tmp_path / "Lascar.json"
    monkeypatch.setattr(ST, "_load", lambda v: json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {"volcano": v, "records": []})
    monkeypatch.setattr(ST, "_save", lambda v, s: ruta.write_text(json.dumps(s), encoding="utf-8"))
    monkeypatch.setattr(ST, "_reject_daytime", lambda *a, **k: False)
    v = VOLCANES["Lascar"]

    def f(*rs):
        for r in rs:
            ST.append_record("Lascar", json.loads(json.dumps(r)), inner_radius_km=v["inner_radius_km"])
        return json.loads(ruta.read_text(encoding="utf-8"))["records"]
    return f


def reglas(r):
    return r["diag_codigo_mirova"].get("reglas_mirova")


def test_la_definitiva_trae_el_metodo_nuevo_a_una_pasada_ya_guardada(guardar):
    (r,) = guardar(rec(3.0, "nrt"), rec(2.5, "standard", NUEVAS))
    assert r["vrp_mw"] == 2.5 and reglas(r) == NUEVAS and r["product_version"] == "standard"


def test_una_pasada_real_saturada_da_la_cifra_de_mirova(tmp_path, monkeypatch):
    """Nevados de Chillán, 2026-12-03 19:42 UTC, con el perfil de producción tal cual. MIROVA publicó 113,55 MW."""
    rec = S217._correr(*S217._l1b_real(tmp_path))
    assert rec["vrp_mw"] == pytest.approx(S217.MIROVA_MW, abs=0.01) and reglas(rec) == sorted(NUEVAS + BORDE["VIIRS375"])
    monkeypatch.setattr(PERFIL, "ENABLE_V375_TECHO_367K", False)
    assert abs(S217._correr(*S217._l1b_real(tmp_path))["vrp_mw"] - S217.MIROVA_MW) > 2, "control: con el tope de la escala no la da"


def test_repetir_la_misma_version_no_reescribe_lo_guardado(guardar):
    for version in ("nrt", "standard"):
        r = guardar(rec(3.0, version), rec(2.5, version, NUEVAS))[0]
        assert r["vrp_mw"] == 3.0 and reglas(r) is None


def test_una_tarde_encendida_de_mas_no_se_apaga_sola_y_el_reemplazo_de_la_historia_si_la_corrige(guardar):
    """Límite conocido: si la definitiva da vuelta la alerta, store.py conserva la primera (R8FU-103). La historia la rehace."""
    (r,) = guardar(rec(3.0, "nrt"), rec(0.0, "standard", NUEVAS))
    assert r["vrp_mw"] == 3.0 and reglas(r) is None and r["standard_alternativo"]["vrp_mw"] == 0.0
    sys.path.insert(0, str(RAIZ / "experiments" / "_s249_historia"))
    import aplicar_historia as A
    n = dict(rec(0.0, "standard", NUEVAS), regimen={"perfil": "_s172_retro_s250", "codigo_sha": "a" * 40})
    s, inf = A.reemplazar({"volcano": "Lascar", "records": [r]}, {"volcano": "Lascar", "records": [n]}, [], "2026-12-20", "2026-12-20",
                          perfil="_s172_retro_s250")
    assert inf["reemplazados"] == 1 and s["records"][0]["vrp_mw"] == 0.0 and reglas(s["records"][0]) == NUEVAS


def test_lo_que_escribe_produccion_ya_esta_al_dia_para_la_historia(monkeypatch):
    """Si no, el reemplazo rehacería también lo nuevo, y el escalón pasaría a otra fecha."""
    for v in GRILLAS:
        for fam in FAMILIAS:
            for dia in (0, 1):
                a, b = (vigentes(p, monkeypatch, v, fam, dia) for p in ("mirova_equivalent", "_s172_retro_s251"))   # S251: antes, el de S250
                assert a == b and a, (v, fam, dia)
    assert vigentes("mirova_equivalent", monkeypatch, "Lascar", "MODIS", 0) != vigentes("_s172_retro_s248", monkeypatch, "Lascar", "MODIS", 0)


# ------------------------------------------------------------------------------------------------ 5. tablero
con_node = pytest.mark.skipif(not HAY_NODE, reason="el módulo se prueba con node")
REQ = f"const M = require({json.dumps(str(FRONT / 'cambio_detector.js'))});"


def r(dt, con=False, sensor=V375, via=True, motivo=None):
    return {"datetime_utc": dt, "sensor": sensor, "via_codigo_mirova": via,
            "diag_codigo_mirova": {"motivo_vacio": motivo, **({"reglas_mirova": ["viirs_fondo_desde_sur"]} if con else {})}}


def dibujar(*volcanes, etiqueta=None):
    ds = [{"label": etiqueta}] if etiqueta else [{}]
    js = REQ + "const d = docFalso();" + "".join(f"M.notarRecords({json.dumps(v)}, d);" for v in volcanes) + f"""
    const c = chartFalso("time", Date.parse("2026-12-01T00:00:00Z"), Date.parse("2027-01-31T00:00:00Z"));
    c.data = {{ datasets: {json.dumps(ds)} }};
    const si = M.crearPluginReglas().afterDatasetsDraw(c);
    process.stdout.write(JSON.stringify([si, c.trazos.filter(x => x[0] === "fillText").map(x => x[1]), M.cambiosReglas("VIIRS375")]));"""
    return node(js)


ENTRA = "VIIRS: cambio de método"


@con_node
def test_el_escalon_lleva_una_sola_linea_aunque_se_mezclen_los_primeros_dias():
    """La del 27 ya trae las reglas (llegó su definitiva) y la del 28 no: es la misma mezcla, no un ir y volver."""
    v = [r("2026-12-20 05:00"), r("2026-12-27 05:00", True), r("2026-12-28 05:00"), r("2026-12-30 05:00", True)]
    v += [dict(x, sensor="VIIRS_NOAA20_750") for x in v]
    w = [r("2026-12-20 05:00"), r("2026-12-29 05:00", True)]
    assert dibujar(v, w) == [True, [ENTRA], [{"utc": "2026-12-27T05:00:00.000Z", "hacia": "nuevas"}]]


@con_node
def test_con_la_historia_rehecha_o_sin_reglas_no_hay_linea():
    for con in (True, False):
        assert dibujar([r("2026-12-20 05:00", con), r("2026-12-30 05:00", con)]) == [False, [], []]


@con_node
def test_una_escena_sin_medir_o_de_k_no_dice_nada_del_metodo():
    v = [r("2026-12-20 05:00", motivo="escena_invalida"), r("2026-12-21 05:00", via="sin_grilla"), r("2026-12-30 05:00", True)]
    assert dibujar(v)[0] is False


@con_node
def test_si_se_revierte_tambien_se_marca():
    v = [r("2026-12-20 05:00"), r("2026-12-30 05:00", True), r("2027-01-10 05:00"), r("2027-01-11 05:00")]
    assert dibujar(v)[1] == ["VIIRS 375: cambio de método", "VIIRS 375: vuelve el método anterior"]


@con_node
def test_la_linea_dice_que_sensores_cambian_y_va_sola_si_es_en_los_mismos_dias():
    v = [r("2026-12-20 05:00"), r("2026-12-30 05:00", True)]
    v += [dict(x, sensor="VIIRS_NOAA20_750") for x in v]
    def modis(d):
        return [r("2026-12-20 07:00", sensor="MODIS_AQUA"), r(d, True, sensor="MODIS_AQUA")]
    assert dibujar(v + modis("2026-12-31 07:00"))[1] == ["VIIRS y MODIS: cambio de método"]
    assert dibujar(v + modis("2027-01-20 07:00"))[1] == ["VIIRS: cambio de método", "MODIS: cambio de método"]
    assert dibujar(v, etiqueta="MODIS (1km)")[0] is False
    assert dibujar(v, etiqueta="VIIRS 375m")[1] == ["VIIRS 375: cambio de método"]
    assert dibujar(v + modis("2026-12-31 07:00"), etiqueta="MODIS (1km)")[1] == ["MODIS: cambio de método"]


def test_el_indice_de_miniaturas_dice_la_banda_termica(tmp_path):
    """El gris de la misma escena cambia con la banda; las imágenes de antes y las de VIIRS no llevan la clave."""
    import numpy as np
    from pipeline.miniaturas import Recolector
    recs, rc = [], Recolector()
    for i, banda in enumerate((None, "B32")):
        x = {"datetime_utc": f"2026-12-{28 + i} 05:00", "sensor": "MODIS_AQUA", "granule": f"g{i}", "via_codigo_mirova": True, "vrp_mw": 0.0}
        rc.recoger("Lascar", dict(x, _miniatura={"u8": np.zeros((51, 51), np.uint8), "n": 51, "escala_nti": [0, 1], "alertadas": [],
                                                  "nti_p2": 0, "nti_p98": 1, **({"banda_tir": banda} if banda else {})}))
        recs.append(x)

    def bandas():
        ind = json.loads((tmp_path / "Lascar" / "indice.json").read_text(encoding="utf-8"))
        return {e["granule"]: e.get("banda_tir", "sin clave") for e in ind["familias"]["MODIS"]}
    rc.escribir_volcan("Lascar", recs, tmp_path)
    assert bandas() == {"g0": "sin clave", "g1": "B32"}
    Recolector().escribir_volcan("Lascar", recs, tmp_path)      # otra corrida, sin bajar nada: la conserva
    assert bandas() == {"g0": "sin clave", "g1": "B32"}


@con_node
def test_el_cambio_de_los_42_no_marca_los_graficos_de_los_11():
    """Las marcas son comunes a todos los volcanes. Los 42 cambian después: sin esto, los gráficos de los 11 mostrarían una segunda línea
    en una fecha en que a ellos no les cambió nada."""
    once = [r("2026-12-20 05:00"), r("2026-12-30 05:00", True)]
    otros = [r("2026-12-21 05:00"), r("2027-01-25 05:00", True)]
    assert len(dibujar(once + otros)[1]) == 1 and dibujar(otros)[0] is True          # control: por sí solos sí marcan
    for x in otros:
        x["regimen"] = {"perfil": "sombra_34"}
    assert dibujar(once + otros) == dibujar(once) and dibujar(otros)[0] is False


def test_las_vistas_apagan_la_linea_en_los_preliminares():
    idx, mos = ((FRONT / n).read_text(encoding="utf-8") for n in ("index.html", "mosaico.html"))
    assert idx.count("cambioReglas: false") == 2                       # preliminares y minigráfico
    # S253: las tarjetas del mosaico no dibujan ninguna marca de cambio de método, preliminares incluidos.
    assert "apagadas = { cambioDetector: false, cambioViaModis: false, cambioViaV375: false, cambioViaV750: false, cambioReglas: false }" in mos
    assert "...apagadas, legend:" in mos
    for t in (idx, mos):
        assert "sólo de noche, y sus pasadas antiguas se midieron sin los últimos ajustes. MIROVA no" in t and "mismo detector que los" not in t


SATURADA = {"vrp_mw": 113.55, "distance_class": "summit",
            "diag_codigo_mirova": {"px_saturados_crater": 2, "px_saturados_al_techo": 2, "vrp_mw_valor_archivo": 43.663}}


@con_node
def test_el_globo_de_una_saturada_dice_con_que_valor_entro():
    nueva = json.loads(json.dumps(SATURADA))
    nueva["diag_codigo_mirova"]["reglas_mirova"] = ["v375_techo_367k"]
    js = f"""const C = require({json.dumps(str(FRONT / 'crater_no_medido.js'))});
    const t = r => {{ const m = C.craterNoMedido(r); return [C.tituloCrater(m), C.tituloCrater(C.saturadaAlTecho(m)), C.textoCrater(m)]; }};
    process.stdout.write(JSON.stringify([t({json.dumps(nueva)}), t({json.dumps(SATURADA)})]));"""
    n, v = node(js)
    for t in n[:2]:
        assert "usa en esos píxeles el brillo de un cuerpo a 367 K" in t and "el tope de la escala del canal" not in t
    for t in v[:2]:
        assert "usa en esos píxeles el tope de la escala del canal" in t
    assert n[2] == v[2] == "sensor saturado: la cifra no es una medición"


def test_ningun_texto_publico_dice_que_mirova_usa_el_tope_de_la_escala():
    """D42: MIROVA lleva la saturada a la radiancia de 367 K. Decir que usa el tope de la escala quedó falso."""
    import re
    malo = re.compile(r"tope de (?:la )?escala[^.;:]{0,60}como\s+MIROVA|calza con la suya")
    assert malo.search("el tope de la escala, como\n        MIROVA, porque"), "control"
    for f in ("index.html", "diario.html", "mosaico.html", "crater_no_medido.js", "series.js", "diurno.js"):
        t = "\n".join(x for x in (FRONT / f).read_text(encoding="utf-8").splitlines() if not x.lstrip().startswith("//"))
        assert not malo.search(t), (f, malo.search(t).group(0))
    assert "367 K (4,543)" in (FRONT / "index.html").read_text(encoding="utf-8")
