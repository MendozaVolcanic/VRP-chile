# -*- coding: utf-8 -*-
"""Pruebas del reemplazo de la serie VIIRS 750 de Copahue con la caja `circulo` (S222, PR #1327).

POR QUÉ. El script escribe en `data/` (A45). Cada regla de su docstring tiene aquí una prueba que la rompe si cambia:
sólo VIIRS 750 de Copahue, la ventana, el par por pasada, la regla de «misma detección» (se conserva el record
publicado y sólo cambia la caja anotada), el record del reproceso cuando la detección cambia, las pasadas de día que el
reproceso no cubre, el tope de sin par (todo o nada) y que el reproceso venga del commit con `circulo`. Calcadas de
tests/test_aplicar_pcc_crater_s184.py. La prueba sobre los datos reales corre el ENSAYO (no escribe) con la unión
commiteada.
"""
from __future__ import annotations

import gzip
import json
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
CARPETA = RAIZ / "experiments" / "_s222_copahue_circulo_aplicar"
sys.path.insert(0, str(CARPETA))
import aplicar_copahue_v750 as ap  # noqa: E402

V = ap.VOLCAN


def rec(dt, sensor, vrp=0.0, celdas=(), sha=ap.CODIGO_SHA, perfil=ap.PERFIL, via=True, fp=None, roi="circulo",
        dayflag=0, n=None, extra=None):
    r = {"datetime_utc": dt, "sensor": sensor, "vrp_mw": vrp, "via_codigo_mirova": via,
         "n_anomalous_pixels": len(celdas) if n is None else n,
         "anomaly_pixels": [{"fila": f, "col": c, "bt_k": 300.0} for f, c in celdas],
         "regimen": {"perfil": perfil, "codigo_sha": sha, "origen": "actions"},
         "diag_codigo_mirova": {"roi": roi, "dayflag": dayflag}}
    if fp:
        r["first_processed_utc"] = fp
    if extra:
        r.update(extra)
    return r


def pub(dt, sensor="VIIRS_NOAA20_750", **kw):
    """Record publicado con la caja vieja (`def`) y otro código."""
    kw.setdefault("sha", "viejo")
    kw.setdefault("perfil", "_s172_retro_paquete")
    kw.setdefault("roi", "def")
    return rec(dt, sensor, **kw)


def op(*records):
    return {"volcano": V, "records": list(records)}


def inf_union(desde="2025-02-15", hasta="2025-02-20", huecos=()):
    return {"volcanes": {V: {"desde": desde, "hasta": hasta, "huecos": list(huecos)}}}


def _por(store):
    return {(r["datetime_utc"], r["sensor"]): r for r in store["records"]}


# --- misma detección: se conserva el publicado y sólo cambia la caja anotada -----------------------------------

def test_misma_deteccion_conserva_el_publicado_y_solo_anota_la_caja():
    p = pub("2025-02-16 05:00", vrp=0.0, fp="2025-02-16T09:00:00Z",
            extra={"distance_class": "far", "final_hotspot_dist_km": 12.3})
    u = rec("2025-02-16 05:00", "VIIRS_NOAA20_750", vrp=0.0, fp="2026-12-13T00:00:00Z",
            extra={"distance_class": "summit", "final_hotspot_dist_km": 1.0})
    store, inf = ap.reemplazar(op(p), op(u), "2025-02-15", "2025-02-20")
    r = store["records"][0]
    esperado = json.loads(json.dumps(p))
    esperado["diag_codigo_mirova"]["roi"] = "circulo"
    assert r == esperado
    assert inf["misma_deteccion_conservados"] == 1 and inf["reemplazados_por_cambio"] == 0
    assert inf["cambios"] == []


def test_misma_deteccion_con_pixeles_compara_celdas_vrp_y_conteo():
    p = pub("2025-02-16 05:00", vrp=5.074, celdas=[(36, 33), (36, 34)])
    u = rec("2025-02-16 05:00", "VIIRS_NOAA20_750", vrp=5.074, celdas=[(36, 34), (36, 33)])
    store, inf = ap.reemplazar(op(p), op(u), "2025-02-15", "2025-02-20")
    assert store["records"][0]["regimen"]["codigo_sha"] == "viejo"
    assert store["records"][0]["diag_codigo_mirova"]["roi"] == "circulo"
    assert inf["misma_deteccion_conservados"] == 1


# --- detección distinta: entra el record del reproceso ------------------------------------------------------------

@pytest.mark.parametrize("u_kw", [
    {"vrp": 0.422, "celdas": [(36, 33)]},           # 0 -> potencia (el caso del A/B, 2026-08-10 05:54)
    {"vrp": 0.0, "celdas": [(36, 33)], "n": 0},     # sólo cambia la celda
    {"vrp": 0.0, "celdas": [], "n": 1},             # sólo cambia el conteo
    {"vrp": 0.001, "celdas": []},                   # sólo cambia la potencia
])
def test_deteccion_distinta_entra_el_reproceso_y_conserva_first_processed(u_kw):
    p = pub("2025-02-16 05:00", vrp=0.0, fp="2025-02-16T09:00:00Z")
    u = rec("2025-02-16 05:00", "VIIRS_NOAA20_750", fp="2026-12-13T00:00:00Z", **u_kw)
    store, inf = ap.reemplazar(op(p), op(u), "2025-02-15", "2025-02-20")
    r = store["records"][0]
    assert r["regimen"]["codigo_sha"] == ap.CODIGO_SHA
    assert r["first_processed_utc"] == "2025-02-16T09:00:00Z"
    assert inf["reemplazados_por_cambio"] == 1 and inf["misma_deteccion_conservados"] == 0
    c = inf["cambios"][0]
    assert c["clave"] == ["2025-02-16 05:00", "VIIRS_NOAA20_750"]
    assert c["vrp_antes"] == 0.0 and c["vrp_despues"] == u_kw["vrp"]


def test_sin_first_processed_en_el_publicado_no_hereda_el_del_reproceso():
    u = rec("2025-02-16 05:00", "VIIRS_NOAA20_750", vrp=1.0, celdas=[(1, 1)], fp="2026-12-13T00:00:00Z")
    store, _ = ap.reemplazar(op(pub("2025-02-16 05:00")), op(u), "2025-02-15", "2025-02-20")
    assert "first_processed_utc" not in store["records"][0]


def test_pixel_sin_fila_o_columna_no_cuenta_como_misma_deteccion():
    p = pub("2025-02-16 05:00", vrp=1.0, celdas=[(3, 4)])
    p["anomaly_pixels"][0].pop("col")
    u = rec("2025-02-16 05:00", "VIIRS_NOAA20_750", vrp=1.0, celdas=[(3, 4)])
    store, inf = ap.reemplazar(op(p), op(u), "2025-02-15", "2025-02-20")
    assert inf["reemplazados_por_cambio"] == 1
    assert store["records"][0]["regimen"]["codigo_sha"] == ap.CODIGO_SHA


# --- alcance: sólo VIIRS 750 de Copahue en la ventana ----------------------------------------------------------

def test_solo_v750_en_la_ventana_y_bordes_inclusivos():
    modis = pub("2025-02-16 03:00", "MODIS_AQUA", vrp=2.0)
    v375 = pub("2025-02-16 05:00", "VIIRS_NOAA20", vrp=3.0)
    fuera = [pub(f"2025-02-{d} 05:00", vrp=9.0) for d in (14, 21)]
    dentro = [pub(f"2025-02-{d} 05:00", vrp=9.0, celdas=[(1, 1)]) for d in (15, 20)]
    union = op(*[rec(f"2025-02-{d} 05:00", "VIIRS_NOAA20_750", vrp=0.1, celdas=[(2, 2)]) for d in (14, 15, 20, 21)],
               rec("2025-02-16 05:00", "VIIRS_NOAA20", vrp=99.0),  # el 375 de la unión no se usa
               rec("2025-02-22 05:00", "VIIRS_NOAA21_750", vrp=0.1))
    store, inf = ap.reemplazar(op(modis, v375, *fuera, *dentro), union, "2025-02-15", "2025-02-20")
    por = _por(store)
    assert por[("2025-02-16 03:00", "MODIS_AQUA")] == modis
    assert por[("2025-02-16 05:00", "VIIRS_NOAA20")] == v375
    assert por[("2025-02-14 05:00", "VIIRS_NOAA20_750")] == fuera[0]
    assert por[("2025-02-21 05:00", "VIIRS_NOAA20_750")] == fuera[1]
    assert por[("2025-02-15 05:00", "VIIRS_NOAA20_750")]["vrp_mw"] == 0.1
    assert por[("2025-02-20 05:00", "VIIRS_NOAA20_750")]["vrp_mw"] == 0.1
    assert inf["reemplazados_por_cambio"] == 2 and inf["agregados"] == 0 and inf["tras_ventana_sin_tocar"] == 1
    assert len(store["records"]) == 6 and inf["otros_sensores_intactos"] == 2


def test_publicado_ya_con_circulo_no_se_toca():
    """El NRT escribe con `circulo` desde el merge de #1327: esa pasada ya es de la detección vigente."""
    p = rec("2025-02-20 05:00", "VIIRS_NOAA20_750", vrp=0.0, sha="nrt", perfil="mirova_equivalent")
    u = rec("2025-02-20 05:00", "VIIRS_NOAA20_750", vrp=0.5, celdas=[(1, 1)])
    sin = rec("2025-02-20 06:00", "VIIRS_NOAA21_750", sha="nrt", perfil="mirova_equivalent")
    store, inf = ap.reemplazar(op(p, sin), op(u), "2025-02-15", "2025-02-20")
    assert store["records"] == [p, sin]
    assert inf["ya_circulo_sin_tocar"] == 2 and inf["sin_par_conservados"] == 0
    assert inf["reemplazados_por_cambio"] == 0


def test_pasada_de_dia_sin_par_se_conserva_y_se_lista_aparte():
    """El perfil del reproceso no procesa VIIRS de día: sin par no es una descarga fallida."""
    dia = pub("2025-02-16 18:00", vrp=0.0, dayflag=1)
    store, inf = ap.reemplazar(op(dia), op(), "2025-02-15", "2025-02-20")
    assert store["records"] == [dia]
    assert inf["sin_par_conservados"] == 0 and inf["fraccion_sin_par"] == 0.0
    assert inf["dia_sin_reproceso_conservados"] == 1
    assert inf["dia_sin_reproceso_claves"] == [["2025-02-16 18:00", "VIIRS_NOAA20_750"]]


def test_sin_par_nocturno_se_conserva_y_agregados_se_suman():
    union = op(rec("2025-02-17 05:00", "VIIRS_NOAA21_750", vrp=0.5))
    store, inf = ap.reemplazar(op(pub("2025-02-16 05:00", vrp=4.0)), union, "2025-02-15", "2025-02-20")
    assert inf["sin_par_conservados"] == 1 and inf["fraccion_sin_par"] == 1.0
    assert inf["agregados"] == 1
    assert [r["vrp_mw"] for r in store["records"]] == [4.0, 0.5]


def test_la_clave_distingue_sensor_y_tolera_formato_del_instante():
    pubs = [pub("2025-02-16 05:00", "VIIRS_NOAA20_750", vrp=9.0), pub("2025-02-16 05:00", "VIIRS_NOAA21_750", vrp=8.0)]
    union = op(rec("2025-02-16T05:00:00Z", "VIIRS_NOAA20_750", vrp=0.2),
               rec("2025-02-16 05:00", "VIIRS_NOAA21_750", vrp=0.3))
    store, inf = ap.reemplazar(op(*pubs), union, "2025-02-15", "2025-02-20")
    assert {r["sensor"]: r["vrp_mw"] for r in store["records"]} == {"VIIRS_NOAA20_750": 0.2, "VIIRS_NOAA21_750": 0.3}
    assert inf["reemplazados_por_cambio"] == 2 and inf["agregados"] == 0 and inf["sin_par_conservados"] == 0


def test_empates_conservan_el_orden_publicado():
    pubs = [pub("2025-02-16 05:00"), pub("2025-02-16 05:00", "VIIRS_NOAA20"), pub("2025-02-16 05:00", "MODIS_AQUA")]
    store, _ = ap.reemplazar(op(*pubs), op(rec("2025-02-16 05:00", "VIIRS_NOAA20_750")), "2025-02-15", "2025-02-20")
    assert [r["sensor"] for r in store["records"]] == ["VIIRS_NOAA20_750", "VIIRS_NOAA20", "MODIS_AQUA"]


def test_no_modifica_las_entradas_y_es_idempotente():
    o = op(pub("2025-02-16 05:00", vrp=10.1, celdas=[(1, 1)]), pub("2025-02-17 05:00"))
    u = op(rec("2025-02-16 05:00", "VIIRS_NOAA20_750", vrp=0.35, celdas=[(2, 2)]),
           rec("2025-02-17 05:00", "VIIRS_NOAA20_750"), rec("2025-02-18 05:00", "VIIRS_NOAA20_750"))
    o0, u0 = json.dumps(o), json.dumps(u)
    s1, inf1 = ap.reemplazar(o, u, "2025-02-15", "2025-02-20")
    s2, inf2 = ap.reemplazar(s1, u, "2025-02-15", "2025-02-20")
    assert json.dumps(o) == o0 and json.dumps(u) == u0
    assert inf1["reemplazados_por_cambio"] == 1 and inf1["misma_deteccion_conservados"] == 1 and inf1["agregados"] == 1
    assert s1 == s2 and inf2["ya_circulo_sin_tocar"] == 3 and inf2["agregados"] == 0


def test_tras_la_ventana_informa_lo_que_queda_con_otra_caja():
    pubs = [pub("2025-02-21 05:00"), rec("2025-02-22 05:00", "VIIRS_NOAA20_750")]
    _, inf = ap.reemplazar(op(*pubs), op(), "2025-02-15", "2025-02-20")
    assert inf["tras_ventana_sin_tocar"] == 2 and inf["tras_ventana_con_otra_caja"] == 1


# --- rehúsos -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("cambio", [
    {"sha": "otro"}, {"perfil": "mirova_equivalent"}, {"via": False}, {"via": None}, {"via": 1}, {"roi": "def"},
    {"roi": None}])
def test_union_de_otro_codigo_perfil_caja_o_sin_via_se_rehusa(cambio):
    u = op(rec("2025-02-16 05:00", "VIIRS_NOAA20_750", **cambio))
    with pytest.raises(ap.Rehusado):
        ap.validar_union(u, inf_union(), "2025-02-15", "2025-02-20")


def test_union_de_otro_volcan_se_rehusa():
    with pytest.raises(ap.Rehusado):
        ap.validar_union({"volcano": "PuyehueCordonCaulle", "records": []}, inf_union(), "2025-02-15", "2025-02-20")


def test_union_con_huecos_o_corta_se_rehusa():
    u = op(rec("2025-02-16 05:00", "VIIRS_NOAA20_750"))
    ap.validar_union(u, inf_union(), "2025-02-15", "2025-02-20")
    for iu in (inf_union(huecos=["2025-02-17"]), inf_union(desde="2025-02-16"), inf_union(hasta="2025-02-19")):
        with pytest.raises(ap.Rehusado):
            ap.validar_union(u, iu, "2025-02-15", "2025-02-20")


def test_pasada_repetida_se_rehusa():
    r = rec("2025-02-16 05:00", "VIIRS_NOAA20_750")
    with pytest.raises(ap.Rehusado):
        ap.reemplazar(op(pub("2025-02-16 05:00")), op(r, r), "2025-02-15", "2025-02-20")
    with pytest.raises(ap.Rehusado):
        ap.reemplazar(op(pub("2025-02-16 05:00"), pub("2025-02-16 05:00")), op(r), "2025-02-15", "2025-02-20")


def test_store_de_otro_volcan_se_rehusa():
    with pytest.raises(ap.Rehusado):
        ap.reemplazar({"volcano": "Lascar", "records": []}, op(), "2025-02-15", "2025-02-20")


def test_publicado_sin_diagnostico_de_la_via_se_rehusa():
    p = pub("2025-02-16 05:00")
    p.pop("diag_codigo_mirova")
    with pytest.raises(ap.Rehusado):
        ap.reemplazar(op(p), op(rec("2025-02-16 05:00", "VIIRS_NOAA20_750")), "2025-02-15", "2025-02-20")


# --- todo o nada por la línea de comandos ------------------------------------------------------------------------

def _arbol(tmp_path, publicados, union_recs, hasta="2025-02-20"):
    datos = tmp_path / "datos"
    datos.mkdir()
    (datos / f"{V}.json").write_text(json.dumps(op(*publicados)), encoding="utf-8")
    u = tmp_path / "u.json.gz"
    u.write_bytes(gzip.compress(json.dumps(op(*union_recs)).encode("utf-8")))
    iu = tmp_path / "iu.json"
    iu.write_text(json.dumps(inf_union(hasta=hasta)), encoding="utf-8")
    return datos, u, iu


def _main(datos, u, iu, informe, tope, aplicar):
    args = ["--datos", str(datos), "--union", str(u), "--informe-union", str(iu), "--max-sin-par", str(tope),
            "--informe", str(informe)]
    return ap.main(args + (["--aplicar"] if aplicar else []))


def test_todo_o_nada_sobre_el_tope_no_escribe(tmp_path):
    pubs = [pub(f"2025-02-1{d} 05:00") for d in range(5, 10)]
    datos, u, iu = _arbol(tmp_path, pubs, [rec("2025-02-15 05:00", "VIIRS_NOAA20_750")])
    antes = (datos / f"{V}.json").read_bytes()
    informe = tmp_path / "inf.json"
    assert _main(datos, u, iu, informe, 0.02, True) == 2
    assert (datos / f"{V}.json").read_bytes() == antes
    inf = json.loads(informe.read_text(encoding="utf-8"))
    assert inf["aplicado"] is False and inf["sin_par_conservados"] == 4 and "rehusado" in inf


def test_ensayo_no_escribe_y_aplicar_si(tmp_path):
    pubs = [pub("2025-02-16 05:00", vrp=10.1, celdas=[(1, 1)])]
    datos, u, iu = _arbol(tmp_path, pubs, [rec("2025-02-16 05:00", "VIIRS_NOAA20_750", vrp=0.35, celdas=[(2, 2)])])
    antes = (datos / f"{V}.json").read_bytes()
    assert _main(datos, u, iu, tmp_path / "inf.json", 0, False) == 0
    assert (datos / f"{V}.json").read_bytes() == antes
    assert _main(datos, u, iu, tmp_path / "inf.json", 0, True) == 0
    assert json.loads((datos / f"{V}.json").read_text(encoding="utf-8"))["records"][0]["vrp_mw"] == 0.35


def test_dia_nocturno_publicado_sin_v750_en_la_union_se_rehusa_aunque_el_tope_lo_permita(tmp_path):
    pubs = [pub(f"2025-02-1{d} 05:00") for d in (5, 6)]
    union = [rec("2025-02-15 05:00", "VIIRS_NOAA20_750"), rec("2025-02-16 05:00", "VIIRS_NOAA20")]
    datos, u, iu = _arbol(tmp_path, pubs, union)
    antes = (datos / f"{V}.json").read_bytes()
    informe = tmp_path / "inf.json"
    assert _main(datos, u, iu, informe, 1, True) == 2 and (datos / f"{V}.json").read_bytes() == antes
    assert json.loads(informe.read_text(encoding="utf-8"))["dias_v750_publicados_sin_union"] == ["2025-02-16"]


@pytest.mark.parametrize("cambio", [{"sha": "otro"}, {"roi": "def"}, {"perfil": "otro"}])
def test_correr_valida_la_union_antes_de_escribir(tmp_path, cambio):
    pubs = [pub("2025-02-16 05:00", vrp=10.1, celdas=[(1, 1)])]
    datos, u, iu = _arbol(tmp_path, pubs, [rec("2025-02-16 05:00", "VIIRS_NOAA20_750", vrp=0.35, **cambio)])
    antes = (datos / f"{V}.json").read_bytes()
    assert _main(datos, u, iu, tmp_path / "inf.json", 1, True) == 2
    assert (datos / f"{V}.json").read_bytes() == antes


def test_agregados_sobre_el_tope_se_rehusan_y_no_escriben(tmp_path):
    """Verificador S222, hallazgo 1: una pasada sólo del reproceso no entra sin aviso."""
    pubs = [pub("2025-02-16 05:00")]
    union = [rec("2025-02-16 05:00", "VIIRS_NOAA20_750"), rec("2025-02-17 05:00", "VIIRS_NOAA20_750", vrp=0.5)]
    datos, u, iu = _arbol(tmp_path, pubs, union)
    antes = (datos / f"{V}.json").read_bytes()
    informe = tmp_path / "inf.json"
    assert _main(datos, u, iu, informe, 0, True) == 2
    assert (datos / f"{V}.json").read_bytes() == antes
    assert json.loads(informe.read_text(encoding="utf-8"))["agregados"] == 1
    assert ap.main(["--datos", str(datos), "--union", str(u), "--informe-union", str(iu), "--max-sin-par", "0",
                    "--max-agregados", "1", "--informe", str(informe), "--aplicar"]) == 0


def test_escribe_con_indent_2_sin_dejar_temporal(tmp_path):
    datos, u, iu = _arbol(tmp_path, [pub("2025-02-16 05:00")], [rec("2025-02-16 05:00", "VIIRS_NOAA20_750")])
    assert _main(datos, u, iu, tmp_path / "inf.json", 0, True) == 0
    texto = (datos / f"{V}.json").read_text(encoding="utf-8")
    assert texto == json.dumps(json.loads(texto), indent=2)
    assert sorted(p.name for p in datos.iterdir()) == [f"{V}.json"]


def test_el_sh_no_tolera_sin_par():
    sh = (CARPETA / "aplicar_copahue_v750.sh").read_text(encoding="utf-8")
    assert '"${MAX_SIN_PAR:-0}"' in sh and "--aplicar" in sh and "set -euo pipefail" in sh


def test_el_commit_del_reproceso_tiene_la_caja_circulo_en_copahue():
    """POR QUÉ: CODIGO_SHA es la prueba de que la unión es de `circulo` y no de `def`."""
    r = subprocess.run(["git", "show", f"{ap.CODIGO_SHA}:pipeline/grillas_mirova.yaml"], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        pytest.skip("commit del reproceso ausente en este clon (checkout superficial)")
    linea = [x for x in r.stdout.splitlines() if x.strip().startswith(f"{V}:")]
    assert len(linea) == 1 and "roi_v750: circulo" in linea[0]


def test_chequeo_caja_cuenta_lo_que_no_es_circulo():
    import chequeo_caja_copahue as cc
    s = op(pub("2025-02-14 05:00"), rec("2025-02-16 05:00", "VIIRS_NOAA20_750"),
           pub("2025-02-16 06:00", "VIIRS_NOAA21_750"), pub("2025-02-16 06:00", "VIIRS_NOAA21"))
    n, caja, otras = cc.contar(s, "2025-02-15")
    assert n == 2 and caja == {"circulo": 1, "def": 1}
    assert otras == [("2025-02-16 06:00", "VIIRS_NOAA21_750", "def")]


def test_chequeo_caja_separa_las_de_dia_anteriores_a_1327_con_0_mw():
    import chequeo_caja_copahue as cc
    s = op(pub("2026-11-26 17:48", dayflag=1),                       # explicada
           rec("2026-12-13 18:00", "VIIRS_NOAA20_750", dayflag=1),   # ya circulo
           pub("2026-11-27 17:30", dayflag=1, vrp=0.5, celdas=[(1, 1)]),  # de día con potencia: sin explicar
           pub("2026-12-13 18:30", dayflag=1),                       # de día posterior a #1327: sin explicar
           pub("2026-11-27 05:00"))                                  # nocturna: sin explicar
    explicadas, resto = cc.clasificar(s, "2025-02-15")
    assert [e[0] for e in explicadas] == ["2026-11-26 17:48"]
    assert [x[0] for x in resto] == ["2026-11-27 17:30", "2026-12-13 18:30", "2026-11-27 05:00"]
    assert cc.frase(explicadas, []) == "1 sin circulo: 1 de día anteriores a #1327, sin reproceso, todas 0 MW"
    assert cc.frase(explicadas, resto).endswith("; 3 SIN EXPLICAR")


@pytest.mark.skipif(not ap.UNION.exists(), reason="unión aún no commiteada")
def test_ensayo_sobre_los_datos_reales():
    """Vale antes y después de aplicar: en la ventana, toda pasada nocturna queda con `circulo`."""
    inf = ap.correr(RAIZ / "data" / "mirova_equivalent", ap.UNION, ap.INFORME_UNION, None, 0.0, aplicar=False)
    assert inf["aplicado"] is False
    assert inf["sin_par_conservados"] == 0
    assert inf["v750_en_ventana_sin_circulo_tras_reemplazo"] == inf["dia_sin_reproceso_sin_circulo"]
