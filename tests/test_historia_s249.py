# -*- coding: utf-8 -*-
"""S249: rehacer la historia de los 11 con el detector vigente (plan tasks/S248_PLAN_HISTORIA.md, etapa 0).

POR QUÉ. La serie publicada mezcla dos formas de repartir el calor. Reemplazarla toca datos publicados: un record que
entra mal, una alerta que se borra sin aviso o una versión rápida de Aqua pisada no se notan mirando el gráfico. Cada regla
del reemplazo tiene aquí el caso que la hace fallar.
"""
import copy
import gzip
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for d in ("experiments/_s172_retro_paquete", "experiments/_s180_reemplazo_via", "experiments/_s249_historia"):
    sys.path.insert(0, str(ROOT / d))
import aplicar_historia as A  # noqa: E402
import plan_trozos as PT  # noqa: E402
import plan_trozos_historia as PH  # noqa: E402
import unir_trozos as U  # noqa: E402

NUEVO = "_s172_retro_s248"
S250 = "_s172_retro_s250"
SHA = "a" * 40
T1, T2 = "2026-09-05 05:00", "2026-09-06 05:00"
V375, AQUA = "VIIRS_NOAA20", "MODIS_AQUA"
ONCE = ",".join(PT.TIER_A)
VENT_E1 = "2026-09-01:2026-09-30,2026-10-01:2026-10-16,2026-10-17:2026-12-27"


# ---------------------------------------------------------------- perfil, planificador y unidor
def _constantes(perfil):
    codigo = ("import json, pipeline.profile as p; f = lambda v: sorted(map(str, v)) if isinstance(v, (set, frozenset)) else "
              "repr(v); print('@@' + json.dumps({k: f(v) for k, v in vars(p).items() if k.isupper()}))")
    r = subprocess.run([sys.executable, "-c", codigo], cwd=ROOT, env=dict(os.environ, VRP_PROFILE=perfil),
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads([x for x in r.stdout.splitlines() if x.startswith("@@")][0][2:])


def test_el_perfil_nuevo_es_produccion_salvo_nombre_y_carpeta():
    """S250: producción enciende las reglas que cumplieron su prueba, y la historia tiene que rehacerse con las mismas: si no, quedaría
    un escalón. El perfil de S248 queda como el método anterior. S251: lo mismo con las del borde de la escena (D48 y D49), y el que mide
    como producción es _s172_retro_s251."""
    p, n, v = _constantes("mirova_equivalent"), _constantes("_s172_retro_s251"), _constantes(NUEVO)
    dif = lambda a, b: {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
    assert dif(p, n) == {"PROFILE_NAME", "DATA_SUBDIR"}
    assert dif(p, v) == {"PROFILE_NAME", "DATA_SUBDIR"} | REGLAS_S250 | REGLAS_S251
    assert v["DATA_SUBDIR"] == repr(NUEVO)


def test_planifica_la_etapa_1_con_los_11_y_sin_huecos():
    jobs, saltados = PH.planificar(NUEVO, ONCE, VENT_E1)
    assert saltados == [] and {j["vol"] for j in jobs} == set(PT.TIER_A)
    assert all(sum(j["dias"] for j in jobs if j["vol"] == v) == 118 for v in PT.TIER_A)
    assert {j["esperado"] for j in jobs} == {"via"} and len(jobs) <= PT.MAX_JOBS


REGLAS_S250 = {"ENABLE_V375_TECHO_367K", "ENABLE_V375_CAJA_CENTRO", "ENABLE_V375_CAJA_CAULLE",
               "ENABLE_V375_DIA_20_15", "ENABLE_V375_PISO_DIA_004", "MODIS_BANDA32_NOCHE", "ENABLE_VIIRS_FONDO_DESDE_SUR",
               "MODIS_BANDA32_DIA", "ENABLE_MODIS_CAJA_PROPIA"}
REGLAS_S251 = {"ENABLE_MODIS_RECORTE_CUADRO", "ENABLE_V375_RECORTE_CUADRO", "ENABLE_MODIS_SIN_CORTE_MEDIA_ESCENA",
               "ENABLE_MODIS_FONDO_NULO_POR_VECINAS"}


def test_el_perfil_de_s250_es_el_de_s248_mas_las_reglas_nuevas():
    v, n = _constantes(NUEVO), _constantes(S250)
    assert {k for k in v.keys() | n.keys() if v.get(k) != n.get(k)} == {"PROFILE_NAME", "DATA_SUBDIR"} | REGLAS_S250
    assert n["DATA_SUBDIR"] == repr(S250)


def test_el_perfil_de_s250_se_planifica_y_se_une_como_el_vigente(tmp_path):
    assert PH.planificar(S250, ONCE, VENT_E1) == PH.planificar(NUEVO, ONCE, VENT_E1)
    with pytest.raises(SystemExit):
        PH.planificar(S250, "Calbuco", "2026-09-01:2026-09-10")
    _trozo(tmp_path / "r", [rec250(T1, V375)])
    s, _ = U.unir([tmp_path / "r"], perfil=S250)
    assert s["Lascar"]["perfil"] == S250 and marca(s["Lascar"]["records"][0]) == M375      # la marca pasa por el unidor
    with pytest.raises(U.Rehusado):
        U.unir([tmp_path / "r"], perfil=NUEVO)


def test_el_perfil_con_dia_no_corre_en_los_42():
    """En los 42 no se publica el día: con este perfil saldrían pasadas diurnas que nadie decidió publicar."""
    with pytest.raises(SystemExit):
        PH.planificar(NUEVO, "Calbuco", "2026-09-01:2026-09-10")
    assert PH.planificar(PH.PERFIL_VIA, "Calbuco", "2026-09-01:2026-09-10")[0]


def _trozo(base, recs):
    d = base / "trozo-Lascar-1-2026-09-01_2026-09-20-intento-1"
    d.mkdir(parents=True)
    (d / "Lascar.json").write_text(json.dumps({"volcano": "Lascar", "records": recs}), encoding="utf-8")


def test_el_unidor_acepta_el_perfil_pedido_y_no_mezcla(tmp_path):
    _trozo(tmp_path / "r", [rec(T1, V375)])
    s, _ = U.unir([tmp_path / "r"], perfil=NUEVO)
    assert s["Lascar"]["perfil"] == NUEVO and len(s["Lascar"]["records"]) == 1
    with pytest.raises(U.Rehusado):
        U.unir([tmp_path / "r"])
    with pytest.raises(U.Rehusado):
        U.unir([tmp_path / "r"], perfil="mirova_equivalent")


# ---------------------------------------------------------------- reemplazo
def rec(dt, sensor, vrp=0.0, nuevo=True, version="standard", motivo=None, perfil=NUEVO, sha=SHA, **kw):
    d = {"motivo_vacio": motivo}
    if nuevo:
        d["triangulos"] = "grados"
        if sensor.startswith("MODIS"):
            d["fondo"] = "vecinas"
    r = {"datetime_utc": dt, "sensor": sensor, "vrp_mw": vrp, "n_anomalous_pixels": int(vrp > 0),
         "via_codigo_mirova": True, "product_version": version, "granule": f"{sensor}-{version}", "distance_class": None,
         "final_hotspot_dist_km": None, "primary_cluster": {"vrp_mw": vrp} if vrp else None, "diag_codigo_mirova": d,
         "regimen": {"perfil": perfil, "codigo_sha": sha}, "first_processed_utc": "nuevo"}
    r.update(kw)
    return r


def pub(dt, sensor, vrp=0.0, nuevo=False, **kw):
    kw.setdefault("first_processed_utc", "viejo")
    return rec(dt, sensor, vrp, nuevo=nuevo, perfil=kw.pop("perfil", "mirova_equivalent"), sha="b" * 40, **kw)


def store(*recs):
    return {"volcano": "Lascar", "updated": "x", "records": list(recs)}


def correr(publicados, nuevos, rapidas=(), desde="2026-09-01", hasta="2026-09-30"):
    return A.reemplazar(store(*publicados), store(*nuevos), list(rapidas), desde, hasta)


def test_reemplaza_y_conserva_la_fecha_de_primera_publicacion():
    s, inf = correr([pub(T1, V375, 1.0)], [rec(T1, V375, 1.4)])
    assert s["records"][0]["vrp_mw"] == 1.4 and s["records"][0]["first_processed_utc"] == "viejo"
    assert inf["reemplazados"] == 1 and inf["cambios"][0]["vrp_antes"] == 1.0
    p = pub(T1, V375)
    del p["first_processed_utc"]
    assert "first_processed_utc" not in correr([p], [rec(T1, V375)])[0]["records"][0]


def test_no_toca_lo_que_ya_trae_el_metodo_nuevo():
    p = pub(T1, V375, 2.0, nuevo=True)
    s, inf = correr([p], [rec(T1, V375, 9.0)])
    assert s["records"] == [p] and inf["ya_con_metodo_nuevo"] == 1 and inf["reemplazados"] == 0


def test_modis_necesita_las_dos_marcas():
    p = pub(T1, AQUA, 2.0)
    p["diag_codigo_mirova"]["triangulos"] = "grados"      # sin el fondo de vecinas: todavía es del método anterior
    assert correr([p], [rec(T1, AQUA, 3.0)])[1]["reemplazados"] == 1


def test_fuera_de_la_ventana_no_se_toca():
    a, b = pub("2026-08-31 23:59", V375, 1.0), pub("2026-10-01 00:00", V375, 1.0)
    s, inf = correr([a, b], [rec("2026-08-31 23:59", V375, 5.0), rec("2026-10-01 00:00", V375, 5.0)])
    assert s["records"] == [a, b] and inf["agregados"] == 0


def test_sin_par_se_conserva_y_se_lista():
    p = pub(T1, V375, 1.0)
    s, inf = correr([p, pub(T2, V375)], [rec(T2, V375)])
    assert s["records"][0] == p and inf["sin_par"] == [[T1, V375, 1.0]]


def test_una_escena_no_medida_no_borra_una_alerta_medida():
    p = pub(T1, V375, 1.0)
    s, inf = correr([p, pub(T2, V375)], [rec(T1, V375, motivo="sunglint"), rec(T2, V375, motivo="sunglint")])
    assert s["records"][0] == p and inf["alerta_conservada_por_no_medida"] == [[T1, V375, 1.0, "sunglint"]]
    assert inf["reemplazados"] == 1      # el 0 sin alerta sí pasa a «no medida»


def test_la_definitiva_no_pisa_la_rapida_de_aqua():
    p = pub(T1, AQUA, 1.0, version="nrt")
    s, inf = correr([p], [rec(T1, AQUA, 2.0)])
    assert s["records"] == [p] and inf["aqua_rapida_conservada"] == [[T1, AQUA, 1.0]]
    # en VIIRS las dos versiones miden lo mismo: ahí la definitiva sí entra
    assert correr([pub(T1, V375, 1.0, version="nrt")], [rec(T1, V375, 2.0)])[1]["reemplazados"] == 1


@pytest.mark.parametrize("version", ["nrt", "standard"])
def test_la_rapida_rescatada_entra_con_la_definitiva_al_lado(version):
    s, inf = correr([pub(T1, AQUA, 1.0, version=version)], [rec(T1, AQUA, 2.0)], [rec(T1, AQUA, 3.0, version="nrt")])
    r = s["records"][0]
    assert r["vrp_mw"] == 3.0 and r["product_version"] == "nrt" and inf["con_rapida_rescatada"] == 1
    assert r["standard_alternativo"] == {
        "product_version": "standard", "granule": "MODIS_AQUA-standard", "vrp_mw": 2.0, "n_anomalous_pixels": 1,
        "via_codigo_mirova": True, "distance_class": None, "final_hotspot_dist_km": None, "vrp_tablero_mw": 2.0}


def test_la_rapida_rescatada_sin_medir_no_se_usa():
    s, _ = correr([pub(T1, AQUA, 1.0)], [rec(T1, AQUA, 2.0)], [rec(T1, AQUA, version="nrt", motivo="escena_invalida")])
    assert s["records"][0]["vrp_mw"] == 2.0


def test_una_version_rapida_no_reemplaza_a_una_definitiva_fuera_del_rescate():
    p = pub(T1, V375, 1.0)
    s, inf = correr([p], [rec(T1, V375, 2.0, version="nrt")])
    assert s["records"] == [p] and inf["version_menor"] == [[T1, V375, 1.0]]


def test_agrega_y_lista_lo_que_no_estaba_en_orden():
    s, inf = correr([pub(T2, V375)], [rec(T1, V375, 0.5), rec(T2, V375)])
    assert [r["datetime_utc"] for r in s["records"]] == [T1, T2]
    assert inf["agregados_claves"] == [[T1, V375, 0.5]] and inf["dias_nuevos"] == ["2026-09-05"]


def test_no_modifica_las_entradas():
    p, n = [pub(T1, AQUA, 1.0)], [rec(T1, AQUA, 2.0)]
    rap = [rec(T1, AQUA, 3.0, version="nrt")]
    antes = copy.deepcopy((p, n, rap))
    correr(p, n, rap)
    assert (p, n, rap) == antes


@pytest.mark.parametrize("mal", [
    dict(perfil="_s172_retro_paquete"), dict(sha="c" * 40), dict(via_codigo_mirova=False), dict(nuevo=False)])
def test_rehusa_una_union_que_no_es_del_codigo_nuevo(mal):
    with pytest.raises(A.Rehusado):
        A.validar_union(store(rec(T1, V375, **mal)), {"huecos": [], "desde": "2026-09-01", "hasta": "2026-09-30"},
                        "Lascar", "2026-09-01", "2026-09-30", {SHA})


def test_una_escena_no_medida_sin_marca_no_entra_pero_no_bota_la_union():
    n = rec(T1, V375, nuevo=False, motivo="crater_no_evaluado")
    A.validar_union(store(n), {"huecos": [], "desde": "2026-09-01", "hasta": "2026-09-30"}, "Lascar", "2026-09-01",
                    "2026-09-30", {SHA})
    p = pub(T1, V375)
    s, inf = correr([p], [n])
    assert s["records"] == [p] and inf["sin_marca"] == [[T1, V375, 0.0]]


@pytest.mark.parametrize("inf", [{"huecos": ["2026-09-03"], "desde": "2026-09-01", "hasta": "2026-09-30"},
                                 {"huecos": [], "desde": "2026-09-02", "hasta": "2026-09-30"},
                                 {"huecos": [], "desde": "2026-09-01", "hasta": "2026-09-29"}])
def test_rehusa_una_union_con_dias_que_faltan(inf):
    with pytest.raises(A.Rehusado):
        A.validar_union(store(rec(T1, V375)), inf, "Lascar", "2026-09-01", "2026-09-30", {SHA})


def test_rehusa_pasadas_repetidas():
    with pytest.raises(A.Rehusado):
        correr([pub(T1, V375), pub(T1, V375)], [])
    with pytest.raises(A.Rehusado):
        correr([], [rec(T1, V375), rec(T1, V375)])
    with pytest.raises(A.Rehusado):
        correr([], [], [rec(T1, V375, version="nrt")])      # un rescate que no es de Aqua
    with pytest.raises(A.Rehusado):
        correr([], [], [rec(T1, AQUA, version="nrt", perfil="mirova_equivalent")])


# ---------------------------------------------------------------- corrida completa: todo o nada, repetible, reversible
def _montar(tmp, publicados, nuevos, rapidas=()):
    datos, union = tmp / "datos", tmp / "union"
    datos.mkdir(), union.mkdir()
    vol, informe = {}, {"volcanes": {}}
    for v in publicados:
        s = dict(store(*publicados[v]), volcano=v)
        (datos / f"{v}.json").write_text(json.dumps(s, indent=2), encoding="utf-8", newline="\n")
        U.escribir_gz(union / f"{v}.json.gz", dict(store(*nuevos[v]), volcano=v))
        informe["volcanes"][v] = {"huecos": [], "desde": "2026-09-01", "hasta": "2026-09-30"}
    (union / "informe_union.json").write_text(json.dumps(informe), encoding="utf-8")
    U.escribir_gz(union / "rapidas_aqua.json.gz", {"volcanes": {"Lascar": list(rapidas)}})
    return ["--datos", str(datos), "--union", str(union), "--desde", "2026-09-01", "--hasta", "2026-09-30", "--volcanes",
            ",".join(publicados), "--codigo-sha", SHA, "--max-sin-par", "0", "--max-agregados", "0",
            "--informe", str(tmp / "informe.json")], datos


def _leer(datos):
    return {p.name: p.read_bytes() for p in sorted(datos.iterdir())}


def test_ensayo_no_escribe_y_aplicar_es_repetible(tmp_path):
    args, datos = _montar(tmp_path, {"Lascar": [pub(T1, V375, 1.0)]}, {"Lascar": [rec(T1, V375, 1.5)]})
    antes = _leer(datos)
    assert A.main(args) == 0 and _leer(datos) == antes
    assert A.main(args + ["--aplicar"]) == 0
    una = _leer(datos)
    assert una != antes and b"\r" not in una["Lascar.json"]
    assert A.main(args + ["--aplicar"]) == 0 and _leer(datos) == una


def test_si_un_volcan_se_rehusa_no_se_escribe_ninguno(tmp_path):
    args, datos = _montar(tmp_path, {"Copahue": [pub(T1, V375, 1.0)], "Lascar": [pub(T1, V375, 1.0), pub(T2, V375)]},
                          {"Copahue": [rec(T1, V375, 2.0)], "Lascar": [rec(T1, V375, 2.0)]})
    antes = _leer(datos)
    assert A.main(args + ["--aplicar"]) == 2 and _leer(datos) == antes
    assert "sin par" in json.loads((tmp_path / "informe.json").read_text(encoding="utf-8"))["rehusado"]


def test_los_agregados_tienen_tope(tmp_path):
    args, datos = _montar(tmp_path, {"Lascar": [pub(T1, V375)]}, {"Lascar": [rec(T1, V375), rec(T2, V375)]})
    assert A.main(args + ["--aplicar"]) == 2
    args[args.index("--max-agregados") + 1] = "1"
    assert A.main(args + ["--aplicar"]) == 0


def test_la_vuelta_atras_repone_la_ventana_y_deja_lo_que_escribio_el_nrt(tmp_path):
    previo = store(pub(T1, V375, 1.0), pub("2026-10-02 05:00", V375, 1.0))
    actual, _ = A.reemplazar(previo, store(rec(T1, V375, 2.0), rec(T2, V375, 0.3)), [], "2026-09-01", "2026-09-30")
    nrt = pub("2026-09-07 05:00", V375, 4.0, nuevo=True)
    actual["records"].insert(2, nrt)
    vuelto, inf = A.restaurar(actual, previo, "2026-09-01", "2026-09-30")
    assert vuelto["records"] == [previo["records"][0], nrt, previo["records"][1]]
    assert inf["repuestos"] == 1 and inf["quitados"] == 1


# ---------------------------------------------------------------- hallazgos del verificador limpio (S249)
BIEN = {"huecos": [], "desde": "2026-09-01", "hasta": "2026-09-30"}


@pytest.mark.parametrize("campo", [
    {"primary_cluster": {"vrp_mw": 0.09}}, {"distance_class": "far"}, {"n_anomalous_pixels": 7},
    {"final_hotspot_dist_km": 3.0}, {"final_hotspot_lat": -23.0}, {"product_version": "nrt"}])
def test_el_informe_lista_todo_cambio_que_el_tablero_muestra(campo):
    p = pub(T1, V375, 1.0, product_version="nrt") if "product_version" in campo else pub(T1, V375, 1.0)
    if "product_version" in campo:
        campo = {"product_version": "standard"}
    _, inf = correr([p], [rec(T1, V375, 1.0, **campo)])
    assert len(inf["cambios"]) == 1
    assert correr([pub(T1, V375, 1.0)], [rec(T1, V375, 1.0)])[1]["cambios"] == []


def test_el_informe_lista_que_una_pasada_pasa_a_no_medida():
    _, inf = correr([pub(T1, V375)], [rec(T1, V375, motivo="sunglint")])
    assert inf["cambios"][0]["motivo_despues"] == "sunglint"


@pytest.mark.parametrize("mal", [dict(sha="c" * 40), dict(via_codigo_mirova=False), dict(perfil="otro"), dict(nuevo=False),
                                 dict(version="standard")])
def test_las_rapidas_se_validan_como_la_union(mal):
    with pytest.raises(A.Rehusado):
        A.validar_rapidas([rec(T1, AQUA, 1.0, **{"version": "nrt", **mal})], "Lascar", {SHA})
    A.validar_rapidas([rec(T1, AQUA, 1.0, version="nrt")], "Lascar", {SHA})


def test_sin_archivo_de_rapidas_se_rehusa_salvo_que_se_pida(tmp_path):
    args, datos = _montar(tmp_path, {"Lascar": [pub(T1, V375)]}, {"Lascar": [rec(T1, V375)]})
    (tmp_path / "union" / "rapidas_aqua.json.gz").unlink()
    assert A.main(args + ["--aplicar"]) == 2
    assert A.main(args + ["--aplicar", "--sin-rapidas"]) == 0


def test_una_pasada_agregada_tambien_usa_su_rapida():
    s, inf = correr([], [rec(T1, AQUA, 2.0)], [rec(T1, AQUA, 3.0, version="nrt")])
    assert s["records"][0]["vrp_mw"] == 3.0 and s["records"][0]["standard_alternativo"]["vrp_mw"] == 2.0
    assert inf["agregados_claves"] == [[T1, AQUA, 3.0]] and inf["rapidas_sin_pasada_publicada"] == []


def test_una_rapida_sin_pasada_en_ningun_lado_se_lista():
    s, inf = correr([], [], [rec(T1, AQUA, 3.0, version="nrt")])
    assert s["records"] == [] and inf["rapidas_sin_pasada_publicada"] == [[T1, AQUA]]


def test_el_alternativo_sale_solo_de_una_definitiva_medida():
    for n in (rec(T1, AQUA, 2.0, version="nrt"), rec(T1, AQUA, motivo="escena_invalida")):
        s, _ = correr([pub(T1, AQUA, 1.0)], [n], [rec(T1, AQUA, 3.0, version="nrt")])
        assert s["records"][0]["vrp_mw"] == 3.0 and "standard_alternativo" not in s["records"][0]


def test_una_alerta_sin_diagnostico_tambien_se_protege():
    p = pub(T1, V375, 1.0)
    del p["diag_codigo_mirova"]
    s, inf = correr([p], [rec(T1, V375, motivo="sunglint")])
    assert s["records"] == [p] and len(inf["alerta_conservada_por_no_medida"]) == 1


def test_lo_que_no_estaba_medido_se_reemplaza():
    """Una alerta exige píxeles y potencia; un record sin medir no protege nada, tampoco una rápida de Aqua sin medir."""
    sin_px = pub(T1, V375, 1.0, n_anomalous_pixels=0)
    sin_mw = pub(T2, V375, 0.0, n_anomalous_pixels=2)
    assert correr([sin_px, sin_mw], [rec(T1, V375, motivo="x"), rec(T2, V375, motivo="x")])[1]["reemplazados"] == 2
    assert correr([pub(T1, V375, 1.0, motivo="x")], [rec(T1, V375, motivo="y")])[1]["reemplazados"] == 1
    assert correr([pub(T1, AQUA, version="nrt", motivo="x")], [rec(T1, AQUA, 2.0)])[1]["reemplazados"] == 1


def test_las_rapidas_fuera_de_la_ventana_no_entran():
    s, inf = correr([], [], [rec("2026-10-05 05:00", AQUA, 3.0, version="nrt")])
    assert s["records"] == [] and inf["rapidas_sin_pasada_publicada"] == []


def test_un_agregado_sin_marca_no_entra_y_los_dias_nuevos_son_solo_los_nuevos():
    s, inf = correr([pub(T1, V375)], [rec(T1, V375), rec("2026-09-05 06:00", V375), rec(T2, V375, nuevo=False, motivo="x")])
    assert len(s["records"]) == 2 and inf["sin_marca"] == [[T2, V375, 0.0]] and inf["dias_nuevos"] == []


def test_la_hora_con_t_es_la_misma_pasada():
    p = pub("2026-09-05T05:00:00Z", V375, 1.0)
    assert correr([p], [rec(T1, V375, 2.0)])[1]["reemplazados"] == 1


def test_rehusa_un_json_de_otro_volcan(tmp_path):
    with pytest.raises(A.Rehusado):
        A.validar_union(store(rec(T1, V375)), BIEN, "Copahue", "2026-09-01", "2026-09-30", {SHA})
    args, datos = _montar(tmp_path, {"Lascar": [pub(T1, V375)]}, {"Lascar": [rec(T1, V375)]})
    s = json.loads((datos / "Lascar.json").read_text())
    (datos / "Lascar.json").write_text(json.dumps(dict(s, volcano="Copahue")))
    assert A.main(args + ["--aplicar"]) == 2


def test_el_tope_de_sin_par_suma_entre_volcanes(tmp_path):
    p = [pub(T1, V375), pub(T2, V375)]
    args, _ = _montar(tmp_path, {"Copahue": p, "Lascar": p}, {"Copahue": [rec(T1, V375)], "Lascar": [rec(T1, V375)]})
    args[args.index("--max-sin-par") + 1] = "1"
    assert A.main(args) == 2
    args[args.index("--max-sin-par") + 1] = "2"
    assert A.main(args) == 0


@pytest.mark.parametrize("campo,valor", [("--desde", "2026-9-01"), ("--hasta", "2026-08-01"), ("--desde", "2027-01-01")])
def test_rehusa_una_ventana_mal_escrita_o_vacia(tmp_path, campo, valor):
    args, _ = _montar(tmp_path, {"Lascar": [pub(T1, V375)]}, {"Lascar": [rec(T1, V375)]})
    args[args.index(campo) + 1] = valor
    assert A.main(args) == 2


def _vuelta(tmp, args, datos, previo, *extra):
    (tmp / "previo").mkdir(exist_ok=True)
    (tmp / "previo" / "Lascar.json").write_text(json.dumps(previo))
    return A.main(["--datos", str(datos), "--restaurar-desde", str(tmp / "previo"), "--desde", "2026-09-01", "--hasta",
                   "2026-09-30", "--volcanes", "Lascar", "--informe", str(tmp / "v.json"), "--aplicar", *extra])


def test_la_vuelta_atras_completa_deja_los_mismos_bytes_y_tiene_tope(tmp_path):
    args, datos = _montar(tmp_path, {"Lascar": [pub(T1, V375, 1.0)]}, {"Lascar": [rec(T1, V375, 2.0), rec(T2, V375)]})
    antes = _leer(datos)
    previo = json.loads(antes["Lascar.json"])
    args[args.index("--max-agregados") + 1] = "1"
    assert A.main(args + ["--aplicar"]) == 0
    puesto = _leer(datos)
    assert _vuelta(tmp_path, args, datos, dict(previo, volcano="Copahue")) == 2      # serie previa de otro volcán
    assert _vuelta(tmp_path, args, datos, previo) == 2                               # quitaría 1 y el tope es 0
    assert _leer(datos) == puesto
    assert _vuelta(tmp_path, args, datos, previo, "--max-quitados", "1") == 0
    assert _leer(datos) == antes


def test_la_vuelta_atras_respeta_la_ventana_y_dice_lo_que_deja_del_nrt():
    previo = store(pub(T1, V375, 1.0))
    fuera = rec("2026-10-05 05:00", V375, 9.0)
    nrt = pub(T1, V375, 4.0, nuevo=True)
    vuelto, inf = A.restaurar(store(nrt, fuera), previo, "2026-09-01", "2026-09-30")
    assert vuelto["records"] == [nrt, fuera] and inf["del_nrt_sin_tocar"] == [[T1, V375, 4.0]]


# ---------------------------------------------------------------- segunda vuelta del verificador: mutaciones que sobrevivían
def test_el_guion_valida_las_rapidas_que_recibe(tmp_path):
    args, _ = _montar(tmp_path, {"Lascar": [pub(T1, AQUA)]}, {"Lascar": [rec(T1, AQUA)]},
                      [rec(T1, AQUA, 1.0, version="nrt", sha="c" * 40)])
    assert A.main(args) == 2


def test_una_rapida_sin_medir_no_entra_ni_en_una_agregada_y_se_lista():
    mala = rec(T1, AQUA, version="nrt", motivo="sunglint")
    assert correr([], [rec(T1, AQUA, 2.0)], [mala])[0]["records"][0]["vrp_mw"] == 2.0
    assert correr([pub(T1, AQUA)], [rec(T1, AQUA, 2.0)], [mala])[1]["rapidas_sin_usar"] == [[T1, AQUA, "sunglint"]]
    assert len(correr([pub(T1, AQUA, nuevo=True)], [], [rec(T1, AQUA, 1.0, version="nrt")])[1]["rapidas_sin_usar"]) == 1


def test_rehusa_un_volcan_sin_nada_publicado_en_la_ventana(tmp_path):
    args, _ = _montar(tmp_path, {"Lascar": [pub("2026-10-05 05:00", V375)]}, {"Lascar": []})
    assert A.main(args) == 2


def test_restaurar_rehusa_la_serie_de_otro_volcan():
    with pytest.raises(A.Rehusado):
        A.restaurar(store(), dict(store(), volcano="Copahue"), "2026-09-01", "2026-09-30")


def test_el_informe_mira_la_distancia_del_cumulo():
    a, b = ({"vrp_mw": 1.0, "centroid_dist_km": x} for x in (1.0, 6.0))
    _, inf = correr([pub(T1, V375, 1.0, primary_cluster=a)], [rec(T1, V375, 1.0, primary_cluster=b)])
    assert inf["cambios"][0]["cambia"] == ["dist_cumulo_km"]


def test_un_error_al_escribir_no_deja_la_serie_a_medias(tmp_path):
    (tmp_path / "A.json").write_text("viejo")
    with pytest.raises(TypeError):
        A._escribir(tmp_path, {"A": {"x": 1}, "B": {"x": object()}})
    assert (tmp_path / "A.json").read_text() == "viejo" and [p.name for p in tmp_path.iterdir()] == ["A.json"]


# ---------------------------------------------------------------- S250: la marca de las reglas nuevas
# POR QUÉ: desde el 28-dic el vivo escribe con los triángulos y el fondo nuevos. Con sólo esas dos marcas, sus records de
# VIIRS 375 y MODIS pasarían por «ya al día» frente a un reproceso que además trae otra caja, otro techo y otra banda.
M375 = ["v375_caja_2500m", "v375_techo_367k", "viirs_fondo_desde_sur"]
M750 = ["viirs_fondo_desde_sur"]
DIA = ["v375_dia_20_15", "v375_piso_dia_004"]


def marca(r):
    return r["diag_codigo_mirova"].get("reglas_mirova")


def con_marca(r, reglas, dayflag=0):
    r["diag_codigo_mirova"]["dayflag"] = dayflag
    if reglas:
        r["diag_codigo_mirova"]["reglas_mirova"] = reglas
    return r


def rec250(dt, sensor, vrp=0.0, reglas=None, dayflag=0, **kw):
    if reglas is None:
        reglas = {V375: M375, "VIIRS_NOAA20_750": M750, AQUA: ["modis_banda32_hibrida"]}.get(sensor, [])
    return con_marca(rec(dt, sensor, vrp, **{"perfil": S250, **kw}), reglas, dayflag)


def correr250(publicados, nuevos, rapidas=()):
    return A.reemplazar(store(*publicados), store(*nuevos), list(rapidas), "2026-09-01", "2026-09-30", perfil=S250)


@pytest.mark.parametrize("sensor", [V375, AQUA])
def test_lo_que_escribio_el_vivo_desde_el_28_dic_no_pasa_por_al_dia(sensor):
    p = con_marca(pub(T1, sensor, 1.0, nuevo=True), [])
    s, inf = correr250([p], [rec250(T1, sensor, 1.4)])
    assert inf["ya_con_metodo_nuevo"] == 0 and inf["reemplazados"] == 1 and s["records"][0]["vrp_mw"] == 1.4
    assert correr([p], [rec(T1, sensor, 1.4)])[1]["ya_con_metodo_nuevo"] == 1        # frente al perfil anterior sí


def test_viirs_750_se_rehace_por_el_fondo_y_despues_ya_esta_al_dia():
    p = con_marca(pub(T1, "VIIRS_NOAA20_750", 1.0, nuevo=True), [])
    assert correr250([p], [rec250(T1, "VIIRS_NOAA20_750", 1.4)])[1]["reemplazados"] == 1
    p = con_marca(p, M750)
    assert correr250([p], [rec250(T1, "VIIRS_NOAA20_750", 1.4)])[1]["ya_con_metodo_nuevo"] == 1


def test_con_las_mismas_reglas_ya_esta_al_dia():
    p = con_marca(pub(T1, V375, 1.0, nuevo=True), M375)
    s, inf = correr250([p], [rec250(T1, V375, 1.4)])
    assert s["records"] == [p] and inf["ya_con_metodo_nuevo"] == 1


@pytest.mark.parametrize("reglas,dayflag", [
    ([], 0), (["v375_techo_367k"], 0), (["v375_caja_3000m", "v375_techo_367k"], 0), (sorted(M375 + DIA), 0),
    (M375, 1), (sorted(M375 + DIA + ["v375_sin_corte_reflejo"]), 1)])
def test_rehusa_una_union_medida_con_otras_reglas(reglas, dayflag):
    with pytest.raises(A.Rehusado):
        A.validar_union(store(rec250(T1, V375, 1.0, reglas=reglas, dayflag=dayflag)), BIEN, "Lascar", "2026-09-01", "2026-09-30",
                        {SHA}, perfil=S250)


@pytest.mark.parametrize("volcan,sensor,dayflag,reglas", [
    ("Lascar", V375, 0, M375), ("Lascar", V375, 1, sorted(M375 + DIA)),
    ("PuyehueCordonCaulle", V375, 0, ["v375_caja_2500m_r-4000_-250_5000_8750", "v375_techo_367k", "viirs_fondo_desde_sur"]), ("Tupungatito", V375, 0, ["v375_techo_367k", "viirs_fondo_desde_sur"]), ("Copahue", AQUA, 0, ["modis_banda32_hibrida", "modis_caja_3500m"])])
def test_acepta_la_marca_que_corresponde_a_cada_volcan_y_luz(volcan, sensor, dayflag, reglas):
    u = dict(store(rec250(T1, sensor, 1.0, reglas=reglas, dayflag=dayflag)), volcano=volcan)
    A.validar_union(u, BIEN, volcan, "2026-09-01", "2026-09-30", {SHA}, perfil=S250)
    s, inf = A.reemplazar(dict(store(pub(T1, sensor, 0.5, nuevo=True)), volcano=volcan), u, [], "2026-09-01", "2026-09-30",
                          perfil=S250)
    assert inf["reemplazados"] == 1 and inf["quedan_con_metodo_anterior"] == 0


def test_una_rapida_medida_con_la_banda_31_no_entra_con_el_perfil_nuevo():
    with pytest.raises(A.Rehusado):
        A.validar_rapidas([rec250(T1, AQUA, 1.0, reglas=[], version="nrt")], "Lascar", {SHA}, perfil=S250)
    A.validar_rapidas([rec250(T1, AQUA, 1.0, version="nrt")], "Lascar", {SHA}, perfil=S250)


def test_la_corrida_completa_pide_decir_el_perfil(tmp_path):
    args, datos = _montar(tmp_path, {"Lascar": [pub(T1, V375, 1.0, nuevo=True)]}, {"Lascar": [rec250(T1, V375, 1.5)]})
    assert A.main(args + ["--aplicar"]) == 2                         # la unión es de otro perfil que el de siempre
    assert A.main(args + ["--aplicar", "--perfil", S250]) == 0
    una = _leer(datos)
    assert json.loads(una["Lascar.json"])["records"][0]["vrp_mw"] == 1.5
    assert json.loads((tmp_path / "informe.json").read_text(encoding="utf-8"))["perfil"] == S250
    assert A.main(args + ["--aplicar", "--perfil", S250]) == 0 and _leer(datos) == una


def test_la_vuelta_atras_repone_tambien_lo_del_perfil_nuevo():
    previo = store(pub(T1, V375, 1.0))
    actual, _ = correr250(previo["records"], [rec250(T1, V375, 2.0)])
    assert A.restaurar(actual, previo, "2026-09-01", "2026-09-30")[0]["records"] == previo["records"]


def test_leer_el_perfil_no_deja_cambiado_el_entorno(monkeypatch):
    monkeypatch.setenv("VRP_PROFILE", "sombra_34")
    A.flags_de.cache_clear()
    A.flags_de(S250)
    assert os.environ["VRP_PROFILE"] == "sombra_34"


def test_un_reproceso_con_menos_reglas_no_pisa_lo_medido_con_mas():
    """Si producción adopta una regla, volver a correr el perfil anterior la quitaría de la historia sin aviso."""
    p = con_marca(pub(T1, V375, 3.0, nuevo=True), M375)
    with pytest.raises(A.Rehusado, match="no trae"):
        correr([p], [rec(T1, V375, 5.0)])
    s, _ = correr([dict(p, datetime_utc="2026-10-05 05:00"), pub(T1, V375, 3.0)], [rec(T1, V375, 5.0)])   # fuera de la ventana no molesta
    assert len(s["records"]) == 2


def test_el_informe_cuenta_lo_que_queda_con_el_metodo_anterior():
    _, inf = correr([pub(T1, V375, 3.0), pub(T2, V375, 3.0)], [rec(T1, V375, 5.0)])
    assert inf["quedan_con_metodo_anterior"] == 1
