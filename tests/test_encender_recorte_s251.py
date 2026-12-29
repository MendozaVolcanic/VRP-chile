# -*- coding: utf-8 -*-
"""S251: producción mide el borde de la escena como MIROVA (D48 y D49), y el tablero y los controles lo saben.

EL FENÓMENO. En el marco del cuadro el valor de una celda sale en parte de suelo que está afuera; MIROVA lo bota antes. Y MODIS, mirando
muy de lado, ve a veces menos de la mitad de la escena: MIROVA la mide igual. En producción eso vale para MODIS y VIIRS 375; VIIRS 750
sigue igual porque su prueba sellada NO CUMPLE.

QUÉ VIGILA. (1) Qué perfiles llevan las cuatro reglas, escrito y no heredado (A117). (2) VIIRS 750 mide lo mismo. (3) Una pasada con
más de la mitad vacía no sale como error, y tampoco como noche tranquila si el cráter quedó fuera de lo que se vio. (4) El tablero
marca este segundo escalón sin perder el primero, y sus globos no afirman la regla vieja. Los nulos llevan un control que da distinto.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
for _d in (RAIZ, RAIZ / "scripts", RAIZ / "tests"):
    sys.path.insert(0, str(_d))
import banco_paridad as bp  # noqa: E402
import comparacion_via_k as cvk  # noqa: E402
import controles_datos_publicados as cd  # noqa: E402
import pipeline.profile as PERFIL  # noqa: E402
import pipeline.reglas_mirova as RG  # noqa: E402
import scripts.auto_audit_weekly as aa  # noqa: E402
import scripts.build_serie_json as serie  # noqa: E402
import test_encender_viirs_s250 as S250  # noqa: E402
import test_recorte_cuadro_s251 as S251  # noqa: E402
from test_cambio_detector_s153 import HAY_NODE, node  # noqa: E402

FRONT = RAIZ / "frontend"
CUATRO = ("enable_modis_recorte_cuadro", "enable_v375_recorte_cuadro", "enable_modis_sin_corte_media_escena",
          "enable_modis_fondo_nulo_por_vecinas")
V750 = "enable_v750_recorte_cuadro"
CINCO = (*CUATRO, V750)
PROD, HISTORIA, ANTERIOR = "mirova_equivalent", "_s172_retro_s251", "_s172_retro_s250"
# los que no siguen a producción: escriben las cinco en false. El laboratorio y los preliminares (sombra_34, que sí lleva las de S250)
# también: nadie midió ahí estas reglas.
FIJOS = (*S250.FIJOS, *sorted(S250.LAB), ANTERIOR, "sombra_34", "_s172_retro_prelim_s251")
MARCAS = set(S251.MARCAS.values())
con_node = pytest.mark.skipif(not HAY_NODE, reason="el módulo se prueba con node")


# ------------------------------------------------------------------------------------------------ 1. perfiles
def constantes(perfil):
    codigo = ("import json, pipeline.profile as p; f = lambda v: sorted(map(str, v)) if isinstance(v, (set, frozenset)) else repr(v); "
              "print('@@' + json.dumps({k: f(v) for k, v in vars(p).items() if k.isupper()}))")
    r = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=dict(os.environ, VRP_PROFILE=perfil), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.split("@@")[1])


def distintas(a, b):
    a, b = constantes(a), constantes(b)
    return {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}


def test_produccion_mide_con_las_mismas_reglas_que_el_reproceso_de_la_historia():
    """Comparado como lo lee el código (A89). Si difirieran en algo más, la historia rehecha dejaría un escalón propio."""
    assert distintas(PROD, HISTORIA) == {"PROFILE_NAME", "DATA_SUBDIR"}
    assert distintas(PROD, ANTERIOR) == {"PROFILE_NAME", "DATA_SUBDIR"} | {k.upper() for k in CUATRO}, "control: sí ve las cuatro"


# Lo único en que difieren, resueltas TODAS las constantes, y por qué. Una diferencia nueva hace caer la prueba.
POR_QUE_DIFIEREN = {"PROFILE_NAME": "el nombre: el record dice con qué perfil se midió (regimen.perfil)",
                    "DATA_SUBDIR": "la carpeta: el reproceso no puede escribir sobre lo publicado"}


def medidas(perfil, *cambios):
    r = subprocess.run([sys.executable, str(RAIZ / "tests" / "_medir_con_perfil.py"), *cambios], cwd=RAIZ,
                       env=dict(os.environ, VRP_PROFILE=perfil, PYTHONIOENCODING="utf-8"), capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-2000:]
    d = json.loads(r.stdout.split("@@")[1])
    assert d["perfil"] == perfil
    return d["records"]


@pytest.fixture(scope="module")
def de_produccion():
    return medidas(PROD)


def test_produccion_y_la_historia_dan_el_mismo_record_entero(de_produccion):
    """POR QUÉ: de septiembre a diciembre la historia se recalculó con _s172_retro_s251. Si producción midiera distinto en algo, la serie
    quedaría con dos métodos y un escalón que no es del volcán. Cada perfil se carga entero en su propio proceso y se compara todo
    el record, reglas incluidas; ninguno nombra al perfil (eso lo agrega el almacén)."""
    a, b = constantes(PROD), constantes(HISTORIA)
    assert {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)} == set(POR_QUE_DIFIEREN)
    h = medidas(HISTORIA)
    assert len(h) == 8 and PROD not in json.dumps(de_produccion) and HISTORIA not in json.dumps(h)
    for k in h:
        assert json.dumps(de_produccion[k]) == json.dumps(h[k]), k
        assert de_produccion[k]["diag_codigo_mirova"]["reglas_mirova"] and h[k]["vrp_mw"] > 0, k     # no son dos escenas vacías
    assert {k.split()[-1].split("__")[0] for k in h if k.startswith("real")} == {"MODIS", "VIIRS750"}, "y VIIRS 375 va en las sintéticas"


@pytest.mark.parametrize("cambio,toca", [
    ("ENABLE_MODIS_RECORTE_CUADRO=false", "real Isluga MODIS"), ("ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA=false", "real Copahue MODIS"),
    ("ENABLE_V750_RECORTE_CUADRO=true", "real Isluga VIIRS750"), ("ENABLE_V375_RECORTE_CUADRO=false", "VIIRS375 noche"),
    ("ENABLE_V375_DIA_20_15=false", "VIIRS375 dia")])
def test_control_con_una_regla_cambiada_el_record_difiere(de_produccion, cambio, toca):
    otro = medidas(HISTORIA, cambio)
    distintos = [k for k in otro if json.dumps(otro[k]) != json.dumps(de_produccion[k])]
    assert any(k.startswith(toca) for k in distintos), distintos
    familia = toca.split()[-1] if toca.startswith("real") else "VIIRS375"
    assert all(familia in k for k in distintos), distintos          # y sólo en el sensor de esa regla


def test_produccion_escribe_las_cinco_y_viirs_750_queda_apagado():
    t = S250.escrito(PROD)
    assert {k: t.get(k) for k in CINCO} == {**dict.fromkeys(CUATRO, True), V750: False}


@pytest.mark.parametrize("perfil", FIJOS)
def test_los_perfiles_fijos_lo_escriben_apagado(perfil):
    assert {k: S250.escrito(perfil).get(k) for k in CINCO} == dict.fromkeys(CINCO, False)


def test_solo_las_llevan_produccion_su_historia_y_los_brazos_antiguos_que_la_extienden(monkeypatch):
    """Los brazos antiguos (los de S217) heredan todo de producción desde siempre y nadie los corre. Uno nuevo tiene que entrar aquí."""
    con = set()
    for n in sorted(PERFIL.VALID_PROFILES):
        t = S250.umbrales(n, monkeypatch)
        puestas = {k for k in CINCO if t.get(k)}
        assert puestas in (set(), set(CUATRO)), (n, puestas)
        if puestas and t.get("enable_v375_codigo_mirova"):
            con.add(n)
    assert con == S250.S217.PERFILES_CON_TECHO_Y_VIA_375 - set(FIJOS) and {PROD, HISTORIA} <= con


@pytest.mark.parametrize("familia,suma", [("MODIS", MARCAS), ("VIIRS375", {"recorte_cuadro_grilla"}), ("VIIRS750", set())])
def test_que_agrega_en_cada_sensor(monkeypatch, familia, suma):
    for v in S250.GRILLAS:
        for dia in (0, 1):
            a, b = (set(S250.vigentes(p, monkeypatch, v, familia, dia)) for p in (ANTERIOR, PROD))
            assert b - a == suma and a <= b, (v, dia)


# ------------------------------------------------------------------------------------------------ 2. pasadas reales
@pytest.fixture
def como(monkeypatch):
    return lambda perfil: S251._con_el_perfil(monkeypatch, perfil)


def test_viirs_750_no_cambia_y_las_pasadas_del_borde_dan_la_cifra_de_mirova(como):
    como(ANTERIOR)
    antes = {c: S251.real(c) for c in S251.CASOS}
    como(PROD)
    hoy = {c: S251.real(c) for c in S251.CASOS}
    v750 = "isluga_19sep_noaa21_750"
    assert repr(hoy.pop(v750)) == repr(antes[v750])
    for c, r in hoy.items():
        assert abs(r["vrp_mw"] - S251.CASOS[c][4]) <= 0.01, c
    assert antes["copahue_2022_terra"]["vrp_mw"] == 0.0 and antes["isluga_12sep_terra"]["vrp_mw"] != hoy["isluga_12sep_terra"]["vrp_mw"], "control"


def test_caulle_16mar_con_los_pixeles_nativos_no_vuelve(como, monkeypatch):
    """La pasada que originó la regla de S192 (MIROVA la dejó en 0; recorte de la imagen de NASA). La quitó el método de S248: con el de
    marzo la alertada reaparece, así que el 0 de hoy no es que la prueba no vea nada."""
    ruta, = (RAIZ / "tests" / "datos_s251_encender" / "PuyehueCordonCaulle").glob("MODIS__MOD021KM.A2026075.0310*.npz")
    def r():
        return S251.RV.medir(ruta, S251.T.V["PuyehueCordonCaulle"], "MODIS_TERRA")
    for perfil in (ANTERIOR, PROD):
        como(perfil)
        x = r()
        assert (x["vrp_mw"], x["n_anomalous_pixels"], x["diag_codigo_mirova"]["motivo_vacio"]) == (0.0, 0, None), perfil
    como("_s172_retro_paquete")
    monkeypatch.setattr(PERFIL, "ENABLE_MODIS_FILAS_GRADOS_FONDO", False)
    d = r()["diag_codigo_mirova"]
    assert d["motivo_vacio"] == "fondo_no_estimado" and d["alertados_sin_fondo"] == 1


# ------------------------------------------------------------------------------------------------ 3. media escena: ni error ni calma
def test_copahue_con_la_mitad_vacia_pasa_los_controles_de_lo_publicado(como):
    """54 % de la escena vacía y 59,9 MW: la potencia, los pases y el fondo calzan entre sí."""
    como(PROD)
    r = S251.real("copahue_2022_terra")
    v = cd.volcanes(RAIZ)["Copahue"]
    # la pasada es de 2022 y los controles miran desde 2025: misma hora y día del año, para que el Sol calce
    r.update(sensor="MODIS_TERRA", datetime_utc="2026-04-17 03:10", granule="MOD021KM.A2026107.0310.061.2026107120000.hdf",
             product_version="standard", processed_utc="2026-04-18T00:00:00Z", regimen={"perfil": PROD})
    malos = set(cd.controlar(r, v, cd.datetime(2026, 12, 30), {}))
    assert r["diag_codigo_mirova"]["celdas_sin_dato"] > 51 * 51 / 2 and r["vrp_mw"] > 59
    assert malos == set(), malos
    assert "potencia_distinta_a_sus_radiancias" in cd.controlar(dict(r, vrp_mw=50.0), v, cd.datetime(2026, 12, 30), {}), "control"


def media_escena(hasta_km, sin_posicion=True, foco=False):
    """Terra que ve sólo hasta `hasta_km` al este del centro, medida con lo de producción; como en la orilla real, sin posición tampoco."""
    rad, la, lo, ang = S251._media(foco=foco, hasta_km=hasta_km)
    if sin_posicion:
        nada = ~np.isfinite(rad["MIR"])
        la, lo = np.where(nada, np.nan, la), np.where(nada, np.nan, lo)
    r = S251.T.correr("MODIS", gr=(rad, la, lo, ang))
    return dict(r, sensor="MODIS_TERRA", datetime_utc="2026-11-13 03:10")


def test_sin_el_crater_a_la_vista_no_cuenta_como_noche_tranquila(como, monkeypatch, tmp_path):
    """La orilla pasa a 2 km del cráter: quedan celdas del 7 x 7 con dato, así que el record no lleva motivo, y el cráter no se vio."""
    como(PROD)
    ciega, vista = media_escena(-2.0), media_escena(3.5)
    for r in (ciega, vista):
        d = r["diag_codigo_mirova"]
        assert d["motivo_vacio"] is None and r["vrp_mw"] == 0.0 and r["n_anomalous_pixels"] == 0
    assert ciega["diag_codigo_mirova"]["crater_sin_posicion"] and not vista["diag_codigo_mirova"]["crater_sin_posicion"]
    assert ciega["diag_codigo_mirova"]["celdas_sin_dato"] >= 1300
    assert bp.media_escena_ciega(ciega) and not bp.media_escena_ciega(vista) and not bp.es_escena_invalida(ciega)


def _banco(tmp_path, records, filas):
    """Las pasadas de Villarrica etiquetadas por el banco como lo hace el auto-audit, y como las carga la comparación vía y K."""
    for vol in bp.VOLS:
        (tmp_path / f"{vol}.json").write_text(json.dumps({"records": records if vol == "Villarrica" else []}), encoding="utf-8")
    dias = sorted(r["datetime_utc"][:10] for r in records)
    coords, inner, v = bp._coords_por_volcan(), bp.inner_desde_html(), (dias[0], dias[-1])
    out = []
    for recs in (bp.cargar_nuestros(coords, inner, v, data=tmp_path, excluir_escenas_invalidas=True), cvk.evaluar(tmp_path, coords, inner, v)):
        bp.etiquetar(recs, *bp.indexar_referencia(filas, coords, v)[:3])
        out.append({r["dt"].strftime("%H:%M"): r for r in recs})
    assert cvk.escenas_sin_medir(tmp_path) == set()
    return out


def _fila(hora, tipo, mw):
    return {"volcano": "Villarrica", "sensor_bucket": "MODIS", "fecha_utc": hora, "source": "CONS", "tipo": tipo, "vrp_mw": mw, "dist_km": 0.0}


@con_node
def test_la_que_no_vio_el_crater_no_es_un_negativo_y_la_que_lo_vio_si(como, tmp_path):
    como(PROD)
    records = [media_escena(-2.0), dict(media_escena(3.5), datetime_utc="2026-11-13 05:20")]
    for por_hora in _banco(tmp_path, records, [_fila(f"2026-11-13 {h}:00", "RUTINA", 0.0) for h in ("03:10", "05:20")]):
        assert {h: (r["lab"], r["rutina_pasada"], r["neg_estricto"]) for h, r in por_hora.items()} == {
            "03:10": ("sin_info", False, False), "05:20": ("neg_limpio", True, True)}


# Villarrica 2026-09-25 08:05 Aqua, con las reglas del borde: MIROVA publicó 0,9 MW (ALERTA_TERMICA) y la vía 0, con 1.306 de 2.601 celdas vacías.
VILLARRICA = {"sensor": "MODIS_AQUA", "datetime_utc": "2026-09-25 08:05", "vrp_mw": 0.0, "n_anomalous_pixels": 0, "via_codigo_mirova": True,
              "primary_cluster": None, "distance_class": None, "anomaly_pixels": [], "diag_codigo_mirova": {
                  "motivo_vacio": None, "celdas_sin_dato": 1306, "crater_sin_posicion": True, "reglas_mirova": sorted(MARCAS)}}


@con_node
def test_una_alerta_de_mirova_en_una_pasada_ciega_sigue_siendo_una_perdida(tmp_path):
    """POR QUÉ: sacarla de la cuenta escondería que MIROVA vio calor y nosotros no."""
    assert bp.media_escena_ciega(VILLARRICA), "control: es de las que no vieron el cráter"
    filas = [_fila("2026-09-25 08:05:00", "ALERTA_TERMICA", 0.9)]
    for por_hora in _banco(tmp_path, [VILLARRICA], filas):
        assert (por_hora["08:05"]["lab"], bool(por_hora["08:05"]["pub"])) == ("pos", False)
    recs = {"Villarrica": [VILLARRICA]}
    n = aa.nuestros_por_noche(recs, ("2026-09-25", "2026-09-25"), aa.leer_frontera_k(), via_modis=aa.frontera_via_modis(recs))
    noche = ("Villarrica", "MODIS", "2026-09-25")
    assert n["fuera_de_detector"] == {}
    assert n["pasadas"][("Villarrica", "MODIS")] == [("2026-09-25 08:05", False)] and noche in n["vistos"]
    r = aa.recall_por_sensor({noche: 0.9}, n["vistos"], n["ours"], ["MODIS"], {"Villarrica"})["MODIS"]
    assert (r["n_noches"], r["noches_sin_datos"], r["recall_dash_pct"]) == (1, 0, 0.0)


REC = {"sensor": "MODIS_TERRA", "vrp_mw": 0.0, "n_anomalous_pixels": 0, "via_codigo_mirova": True}
D = {"motivo_vacio": None, "celdas_sin_dato": 1400, "crater_sin_posicion": True, "px_mir_hueco_crater": 0, "reglas_mirova": sorted(MARCAS)}


@pytest.mark.parametrize("cambio,diag,fuera", [
    ({}, {}, True), ({}, {"crater_sin_posicion": False, "px_mir_hueco_crater": 3}, True),
    ({}, {"crater_sin_posicion": False}, False),                                 # más de la mitad vacía, con el cráter a la vista
    ({}, {"celdas_sin_dato": 1299}, False),                                      # menos de la mitad vacía: como siempre
    ({}, {"reglas_mirova": ["modis_banda32_hibrida"]}, False), ({}, {"reglas_mirova": None}, False),
    ({"vrp_mw": 2.0, "n_anomalous_pixels": 1}, {}, False)])                      # vio calor: es una medición
def test_cuando_una_media_escena_no_cuenta(cambio, diag, fuera):
    r = {**REC, **cambio, "diag_codigo_mirova": {**D, **diag}}
    assert bp.media_escena_ciega(r) is fuera and not bp.es_escena_invalida(r)


def test_la_auditoria_semanal_usa_la_regla_del_banco():
    import inspect
    assert "from banco_paridad import es_escena_invalida" in inspect.getsource(aa)


# ------------------------------------------------------------------------------------------------ 4. tablero: la línea
REQ = S250.REQ
S250_MARCA, MODIS, V375, V7 = ["viirs_fondo_desde_sur"], "MODIS_AQUA", "VIIRS_NOAA21", "VIIRS_NOAA20_750"
BORDE = {MODIS: sorted(MARCAS), V375: ["recorte_cuadro_grilla"], V7: []}
DE_250 = "VIIRS y MODIS: cambio de método"
DE_251 = ["VIIRS 375 y MODIS: ya no usan suelo de fuera del cuadro", "MODIS: mide aunque falte media imagen"]


def r(dt, nivel, sensor, proc=None):
    """nivel 0: sin reglas; 1: las de S250; 2: además las del borde, en los sensores que las llevan."""
    reglas = (S250_MARCA if nivel else []) + (BORDE[sensor] if nivel == 2 else [])
    return {"datetime_utc": f"2026-12-{dt} 05:00", "sensor": sensor, "via_codigo_mirova": True, "processed_utc": proc,
            "diag_codigo_mirova": {"motivo_vacio": None, **({"reglas_mirova": reglas} if reglas else {})}}


def serie_de(*pasos, sensores=(MODIS, V375, V7)):
    return [r(dt, nivel, s) for s in sensores for dt, nivel in pasos]


def dibujar(*volcanes, etiqueta=None, ancho=None):
    """[textos, cambios por sensor]; ancho: cuánto mide cada letra, para probar el rótulo corto."""
    js = REQ + "const d = docFalso();" + "".join(f"M.notarRecords({json.dumps(v)}, d);" for v in volcanes) + f"""
    const c = chartFalso("time", Date.parse("2026-12-01T00:00:00Z"), Date.parse("2027-01-31T00:00:00Z"));
    c.data = {{ datasets: {json.dumps([{"label": etiqueta}] if etiqueta else [{}])} }};
    if ({json.dumps(ancho)}) c.ctx.measureText = t => ({{ width: t.length * {json.dumps(ancho)} }});
    M.crearPluginReglas().afterDatasetsDraw(c);
    const o = {{}}; for (const f of ["MODIS", "VIIRS375", "VIIRS750"]) o[f] = M.cambiosReglas(f).map(x => x.utc.slice(8, 10) + " " + x.hacia);
    process.stdout.write(JSON.stringify([c.trazos.filter(x => x[0] === "fillText").map(x => x[1]), o]));"""
    return node(js)


@con_node
def test_sin_reglas_o_con_las_mismas_en_toda_la_serie_no_hay_linea():
    for nivel in (0, 1, 2):
        assert dibujar(serie_de(("10", nivel), ("28", nivel)))[0] == []


@con_node
def test_con_lo_de_s250_sale_solo_la_primera():
    textos, o = dibujar(serie_de(("10", 0), ("28", 1), ("29", 1)))
    assert textos == [DE_250] and o == {k: ["28 nuevas"] for k in o}


@con_node
def test_el_segundo_escalon_se_suma_al_primero_y_dice_que_cambia_y_donde():
    """Un día de diferencia: no se funden en una, porque cambian cosas distintas."""
    textos, o = dibujar(serie_de(("10", 0), ("28", 1), ("29", 2), ("30", 2)))
    assert textos == [DE_250, *DE_251]
    assert o == {"MODIS": ["28 nuevas", "29 borde"], "VIIRS375": ["28 nuevas", "29 borde"], "VIIRS750": ["28 nuevas"]}


@con_node
def test_con_la_historia_rehecha_con_s250_queda_solo_el_segundo():
    assert dibujar(serie_de(("10", 1), ("29", 2)))[0] == DE_251
    assert dibujar(serie_de(("10", 2), ("29", 2)))[0] == []


@con_node
def test_si_la_serie_salta_de_una_vez_se_dicen_los_dos():
    textos, o = dibujar(serie_de(("10", 0), ("29", 2)))
    assert textos == [DE_250, *DE_251] and o["VIIRS750"] == ["29 nuevas"]


@con_node
def test_mezcla_de_volcanes_una_linea_por_escalon():
    """Uno ya rehecho, uno con lo de S250, uno que salta de una vez y uno sin pasada nueva: la línea va en la primera de cada escalón."""
    textos, o = dibujar(serie_de(("10", 2), ("29", 2)), serie_de(("10", 0), ("27", 1), ("30", 2)), serie_de(("10", 0), ("29", 2)),
                        serie_de(("10", 0), ("28", 0)))
    assert textos == [DE_250, *DE_251] and o["MODIS"] == ["27 nuevas", "29 borde"] and o["VIIRS750"] == ["27 nuevas"]


@con_node
def test_cada_grafico_habla_solo_de_su_sensor():
    v = serie_de(("10", 1), ("29", 2))
    assert dibujar(v, etiqueta="VIIRS 375m")[0] == ["VIIRS 375: ya no usa suelo de fuera del cuadro"]
    assert dibujar(v, etiqueta="MODIS (1km)")[0] == ["MODIS: ya no usa suelo de fuera del cuadro", DE_251[1]]
    assert dibujar(v, etiqueta="VIIRS 750m")[0] == []


@con_node
def test_si_se_revierte_lo_del_borde_se_dice():
    v = [dict(x, processed_utc=x["datetime_utc"]) for x in serie_de(("10", 1), ("20", 2), ("30", 1))]
    assert dibujar(v)[0] == [*DE_251, "VIIRS 375 y MODIS: vuelve el borde anterior"]


@con_node
def test_una_pasada_nueva_procesada_antes_del_cambio_no_es_una_vuelta_atras():
    """La del 27 se midió de nuevo con su versión definitiva, ya con las reglas; la del 28 se había medido antes de encenderlas."""
    v = [r("10", 1, MODIS, "2026-12-10T08:00:00Z"), r("27", 2, MODIS, "2026-12-30T08:00:00Z"), r("28", 1, MODIS, "2026-12-28T08:00:00Z")]
    assert dibujar(v)[0] == ["MODIS: ya no usa suelo de fuera del cuadro", DE_251[1]]
    v[2]["processed_utc"] = "2026-12-31T08:00:00Z"
    assert dibujar(v)[0][-1] == "MODIS: vuelve el borde anterior", "control"


@con_node
def test_si_el_texto_no_cabe_va_el_corto():
    v = serie_de(("10", 1), ("29", 2))
    assert dibujar(v, ancho=1)[0] == DE_251
    assert dibujar(v, ancho=5)[0] == ["VIIRS 375 y MODIS: nuevo borde"]


@con_node
def test_las_marcas_que_mira_el_tablero_son_las_que_produccion_agrega(monkeypatch):
    (m,) = node(REQ + "process.stdout.write(JSON.stringify([M.MARCAS_BORDE]));")
    suma = set()
    for f in S250.FAMILIAS:
        suma |= set(S250.vigentes(PROD, monkeypatch, "Lascar", f, 0)) - set(S250.vigentes(ANTERIOR, monkeypatch, "Lascar", f, 0))
    assert sorted(m) == sorted(suma) == sorted(MARCAS)


def test_acerca_de_explica_la_linea_y_no_dice_que_la_serie_es_de_un_solo_metodo():
    t = " ".join((FRONT / "index.html").read_text(encoding="utf-8").split())
    assert "sin escalón por cambio de método" not in t
    assert "una línea gris" in t and "suelo de fuera del cuadro" in t


# ------------------------------------------------------------------------------------------------ 5. tablero: los globos
def globos(sensor, motivo, reglas):
    e = {"sensor": sensor, "datetime_utc": "2026-12-30 03:10", "motivo_vacio": motivo, "vrp_mw": 0}
    rec = {**e, "diag_codigo_mirova": {"motivo_vacio": motivo, "reglas_mirova": reglas}}
    js = f"""const CraterNoMedido = require({json.dumps(str(FRONT / 'crater_no_medido.js'))});
    const leer = f => require("fs").readFileSync({json.dumps(str(FRONT))} + "/" + f, "utf8"), idx = leer("index.html").replace(/\\r/g, "");
    const funcion = n => {{ const i = idx.indexOf("\\nfunction " + n + "("); return idx.slice(i, idx.indexOf("\\n}}\\n", i) + 3); }};
    const [Miniaturas, rotuloPasadaSinPublicar] = new Function("CraterNoMedido", leer("miniaturas.js") + funcion("escenaSinDato") +
      funcion("rotuloPasadaSinPublicar") + "; return [Miniaturas, rotuloPasadaSinPublicar];")(CraterNoMedido);
    const rec = {json.dumps(rec)}, e = {json.dumps(e)};
    process.stdout.write(JSON.stringify([Miniaturas._estado(e, {{ recordDe: () => rec }}).title, rotuloPasadaSinPublicar(rec).title, Miniaturas._estado(e, {{}}).title]));"""
    return node(js)


TODAS = sorted(MARCAS)


@con_node
def test_escena_invalida_en_modis_no_dice_que_mirova_tampoco_la_mide():
    for t in globos("MODIS_TERRA", "escena_invalida", ["modis_banda32_hibrida"])[:2]:
        assert "la mitad o más" in t and "MIROVA tampoco" not in t and "MIROVA sí mide" in t
    for t in globos("MODIS_TERRA", "escena_invalida", TODAS)[:2]:
        assert "ninguna celda" in t and "la mitad o más" not in t and "MIROVA tampoco" not in t
    for t in globos("VIIRS_NOAA20", "escena_invalida", ["recorte_cuadro_grilla"]):
        assert "la mitad o más" in t and "MIROVA tampoco la mide" in t, "control: en VIIRS la regla sigue"


@con_node
def test_crater_no_evaluable_no_nombra_un_corte_que_ya_no_existe():
    for sensor in ("MODIS_TERRA", "VIIRS_NOAA20"):
        t = globos(sensor, "crater_no_evaluado", TODAS)[0]
        assert "media grilla" not in t and "el cráter no se miró" in t and "borde de la franja" in t


@con_node
def test_fondo_no_estimado_en_modis_dice_que_paso_con_cada_regla():
    viejo, nuevo = globos("MODIS_TERRA", "fondo_no_estimado", ["modis_banda32_hibrida"]), globos("MODIS_TERRA", "fondo_no_estimado", TODAS)
    for t in viejo[:2]:
        assert "no hubo suelo vecino" not in t and "MIROVA mide algunas" in t
    for t in nuevo[:2]:
        assert "no hubo suelo vecino" in t and "MIROVA mide algunas" not in t


@con_node
def test_en_modis_un_foco_junto_a_un_hueco_no_se_suma_con_fondo_cero():
    """Desde S248 MODIS resta la media de las vecinas: el aviso «puede estar sobreestimada» sería falso. En VIIRS sigue valiendo."""
    base = {"via_codigo_mirova": True, "vrp_mw": 3.0, "n_anomalous_pixels": 3,
            "diag_codigo_mirova": {"motivo_vacio": None, "alertados_sin_fondo": 1, "L_bk": 0.3}}
    m = {**base, "sensor": "MODIS_TERRA", "diag_codigo_mirova": {**base["diag_codigo_mirova"], "fondo": "vecinas"}}
    casos = [m, {**base, "sensor": "MODIS_TERRA"}, {**base, "sensor": "VIIRS_NOAA20"}, serie.liviano(m)]
    o = node(f"""const C = require({json.dumps(str(FRONT / 'crater_no_medido.js'))});
    process.stdout.write(JSON.stringify({json.dumps(casos)}.map(r => C.fondoNoEstimado(r))));""")
    assert o[0] is None and o[3] is None and o[1]["n"] == o[2]["n"] == 1


def test_lo_nuevo_del_tablero_no_lleva_guiones_largos():
    for f in ("cambio_detector.js", "miniaturas.js", "crater_no_medido.js"):
        t = (FRONT / f).read_text(encoding="utf-8")
        assert not re.search("[\u2013\u2014]", t), f
