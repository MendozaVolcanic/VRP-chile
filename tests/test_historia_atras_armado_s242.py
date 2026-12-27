# -*- coding: utf-8 -*-
"""S242: scripts/armar_historia_atras.py arma data/historia_atras/<Volcan>/<año>.json.gz desde los trozos bajados.

POR QUÉ. La historia anterior al 2025-02-15 se reprocesa de a un año por vuelta y llega en trozos. Un trozo de otro
detector, una pasada repetida o un año a medio escribir quedarían como historia publicada de un volcán y nadie los vería.

QUÉ FIJA: el año de cada pasada decide su archivo; se rehúsa (sin escribir nada) otro perfil, un record sin la marca de
la vía, una clave repetida y toda pasada desde el 2025-02-15; en un choque gana lo que ya estaba; sin --aplicar no se
escribe; si falla la escritura de un archivo se deshacen los demás; el gzip es reproducible; el informe dice los huecos;
y la clase cumbre o lejana de los 11 queda medida desde el centro de MIROVA, igual que lo ya publicado (S231).
"""
import copy
import gzip
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import armar_historia_atras as A  # noqa: E402

PERFIL = "_s172_retro_paquete"


def rec(dt, sensor="VIIRS_SNPP", vrp=0.0, perfil=PERFIL, **kw):
    r = {"datetime_utc": dt, "sensor": sensor, "vrp_mw": vrp, "via_codigo_mirova": True, "regimen": {"perfil": perfil}}
    r.update(kw)
    return r


def trozo(run, v, i, a, b, recs, intento=1):
    d = run / f"trozo-{v}-{i}-{a}_{b}-intento-{intento}"
    d.mkdir(parents=True)
    (d / f"{v}.json").write_text(json.dumps({"volcano": v, "records": recs}), encoding="utf-8")


def correr(tmp, *extra):
    return A.main([str(tmp / "run"), "--salida", str(tmp / "sal"), "--informe", str(tmp / "inf.json"), *extra])


def leer(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def test_cada_pasada_va_al_archivo_de_su_anio(tmp_path):
    trozo(tmp_path / "run", "Calbuco", 1, "2024-12-30", "2025-01-02",
          [rec("2025-01-01 05:00", "VIIRS_NOAA20_750"), rec("2024-12-31 23:59", "MODIS_AQUA")])
    assert correr(tmp_path, "--aplicar") == 0
    d = tmp_path / "sal" / "Calbuco"
    assert sorted(p.name for p in d.iterdir()) == ["2024.json.gz", "2025.json.gz"]
    a, b = leer(d / "2024.json.gz"), leer(d / "2025.json.gz")
    assert {k: a[k] for k in ("volcano", "perfil", "anio", "satelites")} == {
        "volcano": "Calbuco", "perfil": PERFIL, "anio": 2024, "satelites": ["AQUA"]}
    assert b["satelites"] == ["NOAA20"] and [r["datetime_utc"] for r in b["records"]] == ["2025-01-01 05:00"]
    assert b["records"][0]["regimen"] == {"perfil": PERFIL}          # el record va completo
    crudo = (d / "2024.json.gz").read_bytes()
    assert crudo[4:8] == b"\0\0\0\0" and b"\n" not in gzip.decompress(crudo)   # mtime 0 y JSON compacto


def test_ensayo_no_escribe(tmp_path):
    trozo(tmp_path / "run", "Calbuco", 1, "2024-01-01", "2024-01-02", [rec("2024-01-01 05:00")])
    assert correr(tmp_path) == 0
    assert not (tmp_path / "sal").exists()
    assert json.loads((tmp_path / "inf.json").read_text(encoding="utf-8"))["aplicado"] is False


@pytest.mark.parametrize("malo", [
    rec("2024-01-02 05:00", perfil="mirova_equivalent"),
    rec("2024-01-02 05:00", via_codigo_mirova=False),
    rec("2024-01-02 05:00", via_codigo_mirova=None),
    rec("2024-01-01 05:00"),                       # clave repetida
    rec("2024-01-02T05:00:00Z"),                   # otra forma de escribir la hora no cruzaría con lo publicado
])
def test_rehusa_todo_si_un_record_no_corresponde(tmp_path, malo):
    trozo(tmp_path / "run", "Antuco", 1, "2024-01-01", "2024-01-02", [rec("2024-01-01 05:00")])
    trozo(tmp_path / "run", "Calbuco", 1, "2024-01-01", "2024-01-02", [rec("2024-01-01 05:00"), malo])
    assert correr(tmp_path, "--aplicar") == 2
    assert not (tmp_path / "sal").exists()         # tampoco Antuco, que venía bien


@pytest.mark.parametrize("dt,sale", [("2025-02-14 23:59", 0), ("2025-02-15 00:00", 2)])
def test_nada_desde_el_corte(tmp_path, dt, sale):
    trozo(tmp_path / "run", "Calbuco", 1, "2025-02-14", "2025-02-15", [rec(dt)])
    assert correr(tmp_path, "--aplicar") == sale


def test_gana_lo_que_ya_estaba_y_repetir_no_cambia_nada(tmp_path):
    trozo(tmp_path / "run", "Calbuco", 1, "2024-01-01", "2024-01-02", [rec("2024-01-01 05:00", vrp=1.0)])
    assert correr(tmp_path, "--aplicar") == 0
    (tmp_path / "run").rename(tmp_path / "run_viejo")
    trozo(tmp_path / "run", "Calbuco", 1, "2024-01-01", "2024-01-05",
          [rec("2024-01-01 05:00", vrp=9.0), rec("2024-01-04 05:00", "MODIS_TERRA", 2.0)])
    assert correr(tmp_path, "--aplicar") == 0
    p = tmp_path / "sal" / "Calbuco" / "2024.json.gz"
    d = leer(p)
    assert [(r["datetime_utc"], r["vrp_mw"]) for r in d["records"]] == [("2024-01-01 05:00", 1.0), ("2024-01-04 05:00", 2.0)]
    assert d["satelites"] == ["SNPP", "TERRA"]
    i = json.loads((tmp_path / "inf.json").read_text(encoding="utf-8"))["volcanes"]["Calbuco"]["anios"]["2024"]
    assert (i["ya_estaban"], i["nuevos"], i["total"]) == (1, 1, 2)
    antes = (p.read_bytes(), p.stat().st_mtime_ns)
    assert correr(tmp_path, "--aplicar") == 0
    assert (p.read_bytes(), p.stat().st_mtime_ns) == antes


def test_un_archivo_existente_danado_detiene_todo(tmp_path):
    trozo(tmp_path / "run", "Antuco", 1, "2024-01-01", "2024-01-02", [rec("2024-01-01 05:00")])
    trozo(tmp_path / "run", "Calbuco", 1, "2024-01-01", "2024-01-02", [rec("2024-01-01 05:00")])
    p = tmp_path / "sal" / "Calbuco" / "2024.json.gz"
    p.parent.mkdir(parents=True)
    p.write_bytes(b"cortado")
    assert correr(tmp_path, "--aplicar") == 2
    assert p.read_bytes() == b"cortado" and not (tmp_path / "sal" / "Antuco").exists()


def test_si_falla_una_escritura_se_deshacen_las_demas(tmp_path, monkeypatch):
    for v in ("Antuco", "Calbuco"):
        trozo(tmp_path / "run", v, 1, "2024-01-01", "2024-01-02", [rec("2024-01-01 05:00")])
    real = A.os.replace

    def falla(a, b):
        if "Calbuco" in str(b):
            raise OSError("disco lleno")
        return real(a, b)

    monkeypatch.setattr(A.os, "replace", falla)
    with pytest.raises(OSError):
        correr(tmp_path, "--aplicar")
    assert [p for p in (tmp_path / "sal").rglob("*") if p.is_file()] == []


def test_el_informe_dice_huecos_y_dias_sin_pasadas(tmp_path):
    trozo(tmp_path / "run", "Calbuco", 1, "2024-01-01", "2024-01-03", [rec("2024-01-01 05:00"), rec("2024-01-03 05:00")])
    trozo(tmp_path / "run", "Calbuco", 2, "2024-01-06", "2024-01-06", [rec("2024-01-06 05:00")])
    assert correr(tmp_path) == 0
    v = json.loads((tmp_path / "inf.json").read_text(encoding="utf-8"))["volcanes"]["Calbuco"]
    assert v["huecos"] == ["2024-01-04", "2024-01-05"]               # días que ningún trozo cubrió
    a = v["anios"]["2024"]
    assert a["dias_con_pasadas"] == 3 and a["dias_sin_pasadas"] == ["2024-01-02", "2024-01-04", "2024-01-05"]


def test_sin_trozos_no_dice_que_termino_bien(tmp_path):
    (tmp_path / "run").mkdir()
    assert correr(tmp_path, "--aplicar") == 2


# ── La clase cumbre o lejana, con la regla de lo publicado (S231) ─────────────────────────────────────────────────────
def _publicado(v):
    p = RAIZ / "data" / "mirova_equivalent" / f"{v}.json"
    if not p.exists():
        pytest.skip("sin data/mirova_equivalent en este checkout")
    return [r for r in json.loads(p.read_text(encoding="utf-8"))["records"] if r.get("origen_dist_clase")]


def test_la_clase_reproduce_la_publicada():
    """Control: a records ya publicados se les quita el origen, y al rehacerlo sale lo publicado."""
    pub = _publicado("Villarrica")
    assert len(pub) > 100
    for r in pub:
        s = copy.deepcopy(r)
        pc = s["primary_cluster"]
        for k in ("origen_dist_clase", "origen_clase_lat", "origen_clase_lon"):
            del s[k]
        pc["centroid_dist_km"] = pc.pop("centroid_dist_vent_km", 0.0)
        s["distance_class"] = "summit"
        for p in s.get("anomaly_pixels") or []:
            p.pop("dist_clase_km", None)
        A.clase_desde_centro("Villarrica", [s])
        assert s["distance_class"] == r["distance_class"], r["datetime_utc"]
        assert abs(s["primary_cluster"]["centroid_dist_km"] - r["primary_cluster"]["centroid_dist_km"]) <= 0.0015
        assert abs(s["origen_clase_lat"] - r["origen_clase_lat"]) <= 2e-5


def test_la_clase_cambia_solo_en_los_11_y_una_vez():
    # Tupungatito: el centro de MIROVA está a 2,8 km del cráter, así que un foco puede cambiar de lado
    base = rec("2024-01-01 05:00", vrp=1.0, distance_class="summit", primary_cluster={
        "vrp_mw": 1.0, "centroid_lat": -33.49, "centroid_lon": -69.80, "centroid_dist_km": 6.5})
    r = copy.deepcopy(base)
    assert A.clase_desde_centro("Tupungatito", [r]) == 1             # cuántas cambian de clase
    assert r["distance_class"] == "far" and r["primary_cluster"]["centroid_dist_vent_km"] == 6.5
    una = copy.deepcopy(r)
    assert A.clase_desde_centro("Tupungatito", [r]) == 0 and r == una
    c = copy.deepcopy(base)
    assert A.clase_desde_centro("Calbuco", [c]) == 0 and c == base    # preliminar: sin radio propio, el tablero la deriva


def test_el_corte_es_el_mismo_que_usa_el_tablero():
    js = (RAIZ / "frontend" / "historia_atras.js").read_text(encoding="utf-8")
    assert f'const CORTE = "{A.CORTE}"' in js
