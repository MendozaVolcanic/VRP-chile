"""S234: ficha nocturna de Landsat para Villarrica (laboratorio). ¿El calor de un aviso está en el cráter?

Dos preguntas del instrumento (GUIA_MAESTRA_AUDITORIAS.md §3):
1. Si la regla se corriera de lo sellado (umbral, radio, nube) o la ficha confundiera «no hay toma» con «no se pudo
   leer», ¿fallaría alguna prueba? Sí: un cono sintético por estado, con casos justo a cada lado de cada umbral.
2. Nulo: un cono frío y despejado sin brillo tiene que dar «despejado, sin luz», no una detección.
La igualdad con las 488 noches ya leídas la comprueba experiments/_s234_ficha_nocturna/reproducir.py (los recortes
pesan 390 MB y no están en el repo).
"""
import ast
import datetime as dt
import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
import yaml

from swir import noche_landsat as nl

RAIZ = Path(__file__).resolve().parent.parent
FRONT = RAIZ / "frontend" / "experimental"
WF = RAIZ / ".github" / "workflows" / "laboratorio-nhi.yml"


# ── Cono sintético: 467 × 467 píxeles de 30 m, cumbre en el centro, 21 controles a 1,5 km ──
def _geo():
    n, x0, y0 = 467, 0.0, 14010.0
    cx, cy = 7005.0, 7005.0
    x = x0 + (np.arange(n) + .5) * 30; y = y0 - (np.arange(n) + .5) * 30
    xx, yy = np.meshgrid(x, y)
    z = 2800 - 0.3 * np.hypot(xx - cx, yy - cy)
    ang = np.linspace(0, 2 * np.pi, 21, endpoint=False)
    ctl = np.c_[cx + 3500 * np.cos(ang), cy + 3500 * np.sin(ang)]
    return nl.Geometria(z, x0, y0, cx, cy, ctl)


GEO = _geo()


def _escena(puntos=(), grad=-7.0, corona=0.0):
    """b7 y temperatura de brillo de una noche. puntos: (este_m, norte_m, radiancia) desde el centro."""
    b7 = np.full(GEO.z.shape, 0.004)
    for e, n, v in puntos:
        i, j = GEO.pixel(e, n); b7[i, j] = v
    tb = 5.0 + grad * GEO.z / 1000
    tb = np.where((GEO.d >= 350) & (GEO.d <= 1000), tb + corona, tb)
    return b7, tb


def _estado(*a, **k):
    return nl.estado(nl.medir(*_escena(*a, **k), GEO))


def test_un_caso_por_estado():
    assert _estado([(30, 0, 5.0)]) == "luz"
    assert _estado([(30, 0, 5.0)], grad=-2.0) == "luz_nube"
    assert _estado() == "sin_luz"
    assert _estado(grad=-2.0) == "tapado"
    assert _estado([(30, 0, 5.0), (3000, 0, 9.0)]) == "revisar"


def test_umbral_de_radiancia_y_controles():
    assert _estado([(0, 0, 0.11)]) == "luz"
    assert _estado([(0, 0, 0.09)]) == "sin_luz", "bajo 0,1 W/m2/sr/um no es detección"
    # Un control más brillante que el cráter: la luz del cráter no se distingue del ruido de esa noche.
    x, y = GEO.controles[0]
    assert _estado([(0, 0, 0.2), (x - GEO.cx, y - GEO.cy, 0.3)]) == "sin_luz"


def test_radio_del_crater_y_de_la_busqueda_ciega():
    assert _estado([(240, 0, 1.0)]) == "luz"
    assert _estado([(330, 0, 1.0)]) == "sin_luz", "fuera de los 250 m no cuenta como luz en el cráter"
    assert _estado([(0, 0, 1.0), (4900, 0, 2.0)]) == "revisar"
    assert _estado([(0, 0, 1.0), (5200, 0, 2.0)]) == "luz", "la búsqueda ciega llega a 5 km"


def test_regla_de_nube_en_sus_bordes():
    assert _estado(grad=-5.1) == "sin_luz" and _estado(grad=-4.9) == "tapado"
    # Nube posada sólo en la cumbre: la corona más de 5 grados bajo lo que da la recta.
    assert _estado(corona=-4.0) == "sin_luz" and _estado(corona=-7.0) == "tapado"


def test_foco_distancia_y_rumbo():
    m = nl.medir(*_escena([(90, 0, 4.0)]), GEO)
    assert m["foco"]["dist_m"] == pytest.approx(90, abs=1) and m["foco"]["rumbo"] == "este"
    assert m["foco"]["n_px"] == 1
    assert nl.medir(*_escena([(0, -90, 4.0)]), GEO)["foco"]["rumbo"] == "sur"
    assert "foco" not in nl.medir(*_escena(), GEO)


def test_sin_datos_en_el_crater_no_es_una_respuesta():
    b7, tb = _escena([(0, 0, 9.0)]); i, j = GEO.pixel(0, 0); b7[i, j] = np.nan
    assert nl.estado(nl.medir(b7, tb, GEO)) == "sin_datos"
    b7, tb = _escena(); tb[:, :200] = np.nan
    assert nl.estado(nl.medir(b7, tb, GEO)) == "sin_datos"


# Enmienda del 2026-12-24 (S236): sin la corona y los 21 controles completos, la toma no responde.
# Nulo del instrumento: con todo completo la misma escena sí responde, así que «sin datos» no sale siempre.
@pytest.mark.parametrize("disco", range(21))
@pytest.mark.parametrize("entero", [True, False])
def test_un_control_sin_dato_deja_la_toma_sin_datos(disco, entero):
    # POR QUÉ los 21, uno por uno: si faltaba el primero, max() devolvía NaN y un cráter brillante salía «despejado, sin
    # luz»; si faltaba otro, se ignoraba y podía salir «luz» contra menos controles que los declarados.
    b7, tb = _escena([(30, 0, 5.0)])
    completa = nl.medir(b7, tb, GEO)
    assert nl.estado(completa) == "luz" and completa["n_controles"] == 21 and "faltan" not in completa
    k = GEO.discos[disco]
    if entero:
        b7[k] = np.nan
    else:
        i, j = np.argwhere(k)[0]; b7[i, j] = np.nan
    m = nl.medir(b7, tb, GEO)
    assert nl.estado(m) == "sin_datos" and m["n_controles"] == 20 and m["faltan"] == ["controles"]
    assert not {"v", "control", "detecta", "despejada"} & set(m), "sin medida no hay nada que se lea como calma"


@pytest.mark.parametrize("px", [1, None])
def test_corona_sin_dato_deja_la_toma_sin_datos(px):
    b7, tb = _escena([(30, 0, 5.0)])
    for i, j in np.argwhere(GEO.corona)[:px]:
        tb[i, j] = np.nan
    m = nl.medir(b7, tb, GEO)
    assert nl.estado(m) == "sin_datos" and m["faltan"] == ["corona"] and m["n_controles"] == 21


def test_causas_juntas_y_toma_guardada():
    b7 = np.full(GEO.z.shape, np.nan); m = nl.medir(b7, b7, GEO)
    assert m["faltan"] == ["termico", "crater", "corona", "controles"] and m["n_controles"] == 0
    t = nl.armar_toma("x", "landsat-8", "T2", "2026-11-27T03:25:10Z", m)
    assert t["estado"] == "sin_datos" and t["n_controles"] == 0 and t["faltan"] == m["faltan"]
    json.dumps(t, allow_nan=False)
    t = nl.armar_toma("x", "landsat-8", "T2", "2026-11-27T03:25:10Z", nl.medir(*_escena(), GEO))
    assert t["n_controles"] == 21 and "faltan" not in t


def test_luz_lejos_del_crater_queda_sin_anunciar():
    m = nl.medir(*_escena([(3000, 0, 9.0)]), GEO)
    assert nl.estado(m) == "sin_luz"
    assert not {"lejos", "fuera"} & set(m), "la ficha no anuncia luz lejos del cráter"


def test_geometria_del_repo():
    g = nl.cargar_geometria()
    assert g.z.shape == (467, 467) and len(g.controles) == 21 and g.epsg == 32618
    c = nl.cargar_config()
    from pyproj import Transformer
    x, y = Transformer.from_crs(4326, g.epsg, always_xy=True).transform(c["lon"], c["lat"])
    assert abs(x - g.cx) < 0.1 and abs(y - g.cy) < 0.1
    assert c["volcan"] == "Villarrica"


# ── Cruce de avisos y tomas ──
def _toma(id_, t, estado="luz", cat="T2", plat="landsat-8"):
    return {"id": id_, "fecha_utc": t, "plataforma": plat, "categoria": cat, "estado": estado}


def _vrp(*filas):
    return [list(f) for f in filas]


def test_noche_utc():
    assert nl.noche("2026-11-27 05:54") == "2026-11-27"
    assert nl.noche("2026-11-26 23:50") == "2026-11-27", "la tarde UTC es la noche que sigue"


def test_fichas_aviso_con_toma_sin_toma_y_toma_sin_aviso():
    vrp = {"vrp_chile": _vrp(("2026-11-27 05:54", 0.30, "VIIRS_SNPP"), ("2026-11-30 05:54", 0.14, "VIIRS_NOAA20")),
           "mirova_tabla": _vrp(("2026-11-27 05:54", 0.34, "VIIRS375"))}
    tomas = [_toma("a", "2026-11-27T03:25:10Z"), _toma("b", "2026-12-04T03:31:00Z", "sin_luz")]
    f = {x["noche"]: x for x in nl.armar_fichas(vrp, tomas, [])}
    assert set(f) == {"2026-11-27", "2026-11-30", "2026-12-04"}
    a = f["2026-11-27"]
    assert a["respuesta"] == "luz" and a["toma"] == "a" and a["dif_min"] == -149
    assert a["aviso"] == {"t": "2026-11-27 05:54", "mw": 0.34, "fuente": "MIROVA", "sensor": "VIIRS375"}
    assert a["otra"]["fuente"] == "VRP Chile" and a["otra"]["mw"] == 0.30
    s = f["2026-11-30"]
    assert s["respuesta"] == "sin_toma" and s["toma"] is None
    assert s["antes"] == ["a", 3] and s["despues"] == ["b", 4]
    n = f["2026-12-04"]
    assert n["aviso"] is None and n["respuesta"] == "sin_luz" and n["toma"] == "b"


def test_dos_avisos_la_misma_noche_gana_el_mayor():
    f = nl.armar_fichas({"vrp_chile": _vrp(("2026-08-24 05:36", 0.85, "A"), ("2026-08-24 06:30", 2.21, "B"))}, [], [])
    assert len(f) == 1 and f[0]["aviso"]["mw"] == 2.21 and f[0]["aviso"]["t"].endswith("06:30")


def test_toma_a_mas_de_12_horas_no_responde():
    vrp = {"vrp_chile": _vrp(("2026-11-27 05:54", 1.0, "A"))}
    f = {x["noche"]: x for x in nl.armar_fichas(vrp, [_toma("a", "2026-11-26T03:31:00Z")], [])}
    assert f["2026-11-27"]["respuesta"] == "sin_toma" and f["2026-11-27"]["antes"] == ["a", 1]


def test_toma_sin_leer_no_es_no_hay_toma():
    vrp = {"vrp_chile": _vrp(("2026-11-27 05:54", 1.0, "A"))}
    pend = [{"id": "p", "fecha": "2026-11-27", "plataforma": "landsat-8", "motivo": "RuntimeError"}]
    assert nl.armar_fichas(vrp, [], pend)[0]["respuesta"] == "sin_leer"
    f = nl.armar_fichas(vrp, [_toma("a", "2026-11-27T03:25:10Z", "sin_datos")], [])
    assert f[0]["respuesta"] == "sin_datos"


# ── VRP: sólo de noche y sólo de la cumbre ──
def test_vrp_solo_noche_y_cumbre(tmp_path):
    d = tmp_path / "data" / "mirova_equivalent"; d.mkdir(parents=True)
    base = {"vrp_mw": 1.0, "solar_zenith_deg": 120, "sensor": "S", "distance_class": "summit",
            "primary_cluster": {"vrp_mw": 0.9}}
    rec = [{**base, "datetime_utc": "2026-01-01 05:00"}, {**base, "datetime_utc": "2026-01-02 05:00", "distance_class": "far"},
           {**base, "datetime_utc": "2026-01-03 18:00", "solar_zenith_deg": 40},
           {**base, "datetime_utc": "2026-01-04 05:00", "vrp_mw": 0, "primary_cluster": None}]
    (d / "Villarrica.json").write_text(json.dumps({"records": rec}), encoding="utf-8")
    assert nl.vrp_chile("Villarrica", tmp_path) == [["2026-01-01 05:00", 0.9, "S"]]
    (tmp_path / "latest_consolidado.csv").write_text(
        "Fecha_Satelite_UTC,Volcan,Sensor,VRP_MW,Distancia_km\n"
        "2026-11-27 05:54:02,Villarrica,VIIRS375,0.34,0.84\n2026-11-14 05:54:01,Villarrica,VIIRS375,1.13,30.06\n"
        "2026-09-15 18:42:01,Villarrica,VIIRS375,0.41,0.53\n2026-09-25 05:05:00,Villarrica,MODIS,0.0,0.0\n"
        "2026-11-27 05:54:02,Llaima,VIIRS375,0.9,0.84\n", encoding="utf-8")
    assert nl.vrp_mirova(tmp_path, nl.cargar_config()) == [["2026-11-27 05:54", 0.34, "VIIRS375"]]


# ── Corrida ──
class _Cliente:
    def __init__(self, escenas):
        self.escenas = escenas

    def buscar_escenas(self, *a):
        return self.escenas

    def salir(self):
        pass


def _esc(id_, dn="NIGHT", lejos=False):
    d = 3 if lejos else 0
    h = {"type": "Polygon", "coordinates": [[[-73 + d, -40.5], [-71 + d, -40.5], [-71 + d, -38.5], [-73 + d, -38.5], [-73 + d, -40.5]]]}
    return {"displayId": id_, "entityId": "E" + id_, "spatialCoverage": h,
            "metadata": [{"fieldName": "Day/Night Indicator", "value": dn}]}


N1 = "LC08_L1GT_120157_20261127_20261127_02_RT"
N1D = "LC08_L1GT_120157_20261127_20261210_02_T2"
N2 = "LC09_L1GT_121157_20261126_20261126_02_T2"


def _arbol(tmp_path):
    (tmp_path / "data" / "mirova_equivalent").mkdir(parents=True)
    (tmp_path / "data" / "mirova_equivalent" / "Villarrica.json").write_text(json.dumps({"records": [
        {"datetime_utc": "2026-11-27 05:54", "vrp_mw": 0.3, "solar_zenith_deg": 120, "sensor": "S", "distance_class": "summit",
         "primary_cluster": {"vrp_mw": 0.3}}]}), encoding="utf-8")
    (tmp_path / "latest_consolidado.csv").write_text("Fecha_Satelite_UTC,Volcan,Sensor,VRP_MW,Distancia_km\n", encoding="utf-8")


def _correr(tmp_path, monkeypatch, escenas, leer=None, ahora="2026-12-23T12:00:00"):
    leidas = []

    def falso(item, cliente, geo):
        leidas.append(item["id_escena"])
        b7, tb = _escena([(30, 0, 5.0)])
        f = item["fecha"]
        return b7, tb, f"{f[:4]}-{f[4:6]}-{f[6:]}T03:25:10Z"
    monkeypatch.setattr(nl, "cargar_geometria", lambda *a: GEO)
    monkeypatch.setattr(nl, "leer_escena", leer or falso)
    monkeypatch.setattr(nl.time, "sleep", lambda s: None)
    rc = nl.correr(nl.cargar_config(), "2026-11-01", "2026-12-23", tmp_path, _Cliente(escenas),
                   dt.datetime.fromisoformat(ahora + "+00:00"))
    s = json.loads((tmp_path / nl.SALIDA / "serie.json").read_text(encoding="utf-8"))
    e = json.loads((tmp_path / nl.SALIDA / "estado.json").read_text(encoding="utf-8"))
    return rc, s, e, leidas


def test_corrida_lee_sólo_noche_y_reemplaza_la_preliminar(tmp_path, monkeypatch):
    _arbol(tmp_path)
    dia, fuera = "LC08_L1TP_233087_20261120_20261121_02_T1", "LC08_L1GT_120157_20261119_20261120_02_T2"
    rc, s, e, leidas = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(N2), _esc(dia, "DAY"), _esc(fuera, lejos=True)])
    assert rc == 0 and sorted(leidas) == sorted([N1, N2])
    assert [t["id"] for t in s["tomas"]] == [N2, N1]
    assert next(x for x in s["fichas"] if x["noche"] == "2026-11-27")["toma"] == N1
    rec = tmp_path / nl.SALIDA / "recortes"
    assert {p.name for p in rec.iterdir()} == {f"{i}{s_}.png" for i in (N1, N2) for s_ in ("", "_10km")}
    # Segunda corrida igual: no relee. Con la definitiva: reemplaza y borra los recortes de la preliminar.
    antes = (tmp_path / nl.SALIDA / "serie.json").read_bytes()
    _, _, _, leidas = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(N2)])
    assert leidas == [] and (tmp_path / nl.SALIDA / "serie.json").read_bytes() == antes
    _, s, _, leidas = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(N1D), _esc(N2)])
    assert leidas == [N1D] and [t["id"] for t in s["tomas"]] == [N2, N1D]
    assert not (rec / f"{N1}.png").exists() and (rec / f"{N1D}.png").exists()
    assert next(x for x in s["fichas"] if x["noche"] == "2026-11-27")["toma"] == N1D
    # USGS deja de listar la preliminar o la definitiva: nada se pierde ni se duplica.
    _, s, _, leidas = _correr(tmp_path, monkeypatch, [_esc(N1)])
    assert leidas == [] and [t["id"] for t in s["tomas"]] == [N2, N1D]


def test_toma_que_falla_queda_pendiente_y_se_reintenta(tmp_path, monkeypatch):
    _arbol(tmp_path)

    def rota(item, cliente, geo):
        raise RuntimeError("no se pudo leer B7 (RasterioIOError)")
    rc, s, e, _ = _correr(tmp_path, monkeypatch, [_esc(N1)], rota)
    assert rc == 1 and s["tomas"] == [] and s["pendientes"][0]["id"] == N1
    assert s["fichas"][0]["respuesta"] == "sin_leer", "una toma sin leer no es «no hay toma»"
    assert e["revisado_utc"] == "2026-12-23T12:00:00Z", "el catálogo sí se revisó"
    rc, s, e, _ = _correr(tmp_path, monkeypatch, [_esc(N1)])
    assert rc == 0 and s["pendientes"] == [] and s["fichas"][0]["respuesta"] == "luz"


def _lector(estados, leidas):
    """Lector falso: por escena, «ok» (cráter brillando) o «roto» (el mismo cráter, con un control sin dato)."""
    def leer(item, cliente, geo):
        id_ = item["id_escena"]; leidas.append(id_)
        b7, tb = _escena([(30, 0, 5.0)])
        if estados[id_] == "falla":
            raise RuntimeError("no se pudo leer B7 (RasterioIOError)")
        if estados[id_] == "roto":
            b7[GEO.discos[0]] = np.nan
        f = item["fecha"]
        return b7, tb, f"{f[:4]}-{f[4:6]}-{f[6:]}T03:25:10Z"
    return leer


def test_sin_datos_se_guarda_con_su_causa_y_se_reintenta(tmp_path, monkeypatch):
    _arbol(tmp_path); est, n = {N1D: "roto"}, []
    rec = tmp_path / nl.SALIDA / "recortes"
    for _ in range(2):
        rc, s, e, _x = _correr(tmp_path, monkeypatch, [_esc(N1D)], _lector(est, n))
        t = s["tomas"][0]
        assert rc == 0 and t["estado"] == "sin_datos" and t["n_controles"] == 20 and t["faltan"] == ["controles"]
        assert s["fichas"][0]["respuesta"] == "sin_datos" and not list(rec.glob("*.png"))
    assert n == [N1D, N1D], "cada corrida la vuelve a leer"
    est[N1D] = "falla"        # una relectura que falla no borra lo que ya se sabía de esa noche
    rc, s, e, _x = _correr(tmp_path, monkeypatch, [_esc(N1D)], _lector(est, n))
    assert rc == 1 and s["tomas"][0]["estado"] == "sin_datos"
    est[N1D] = "ok"; n.clear()
    rc, s, e, _x = _correr(tmp_path, monkeypatch, [_esc(N1D)], _lector(est, n))
    assert rc == 0 and s["fichas"][0]["respuesta"] == "luz" and (rec / f"{N1D}.png").exists()
    _correr(tmp_path, monkeypatch, [_esc(N1D)], _lector(est, n))
    assert n == [N1D], "con respuesta ya no se relee"


def test_sin_datos_prueba_la_otra_escena_del_mismo_paso(tmp_path, monkeypatch):
    _arbol(tmp_path); otra, n = N1D.replace("_120157_", "_120158_"), []
    _, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1D), _esc(otra)], _lector({N1D: "roto", otra: "ok"}, n))
    assert n == [N1D, otra] and [t["id"] for t in s["tomas"]] == [otra] and s["fichas"][0]["respuesta"] == "luz"
    n.clear(); _correr(tmp_path, monkeypatch, [_esc(N1D), _esc(otra)], _lector({}, n))
    assert n == []


# ── S238: la escena elegida no se puede leer ──
# POR QUÉ. Cuando el satélite pasa sobre Villarrica, el volcán suele quedar en dos escenas vecinas de la misma noche. Si el
# archivo de una falla, la otra vio el mismo cráter a la misma hora: no mirarla deja sin respuesta una noche que sí la tenía.
N1V = N1D.replace("_120157_", "_120158_")        # la fila vecina, misma noche y mismo satélite


def test_si_la_elegida_falla_se_lee_la_otra_de_la_misma_noche(tmp_path, monkeypatch):
    _arbol(tmp_path); n = []
    rc, s, e, _x = _correr(tmp_path, monkeypatch, [_esc(N1D), _esc(N1V)], _lector({N1D: "falla", N1V: "ok"}, n))
    assert n == [N1D] * 3 + [N1V], "primero se insiste con la elegida"
    assert rc == 0 and e["error"] is None and s["pendientes"] == []
    t, f = s["tomas"][0], s["fichas"][0]
    assert t["id"] == N1V and t["en_lugar_de"] == [{"id": N1D, "causa": "no se pudo leer B7 (RasterioIOError)"}]
    assert f["respuesta"] == "luz" and f["toma"] == N1V
    assert f["por_que"] == f"Se usó {N1V} porque la elegida no sirvió: {N1D}, no se pudo leer B7 (RasterioIOError)."
    # Con respuesta, la noche queda cerrada: no se vuelve a pedir nada y la explicación sigue ahí.
    n.clear(); _, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1D), _esc(N1V)], _lector({}, n))
    assert n == [] and s["fichas"][0] == f


@pytest.mark.parametrize("primera,segunda,respuesta", [("falla", "falla", "sin_leer"), ("falla", "roto", "sin_datos"),
                                                       ("roto", "falla", "sin_datos"), ("roto", "roto", "sin_datos")])
def test_si_ninguna_sirve_es_no_medido_y_nunca_calma(tmp_path, monkeypatch, primera, segunda, respuesta):
    _arbol(tmp_path); n, est = [], {N1D: primera, N1V: segunda}
    for _ in range(2):                            # la segunda corrida las vuelve a intentar a las dos
        n.clear()
        rc, s, e, _x = _correr(tmp_path, monkeypatch, [_esc(N1D), _esc(N1V)], _lector(est, n))
        assert set(n) == {N1D, N1V}
        assert n.count(N1V) == 1, "la otra va con un solo intento por corrida"
        f = s["fichas"][0]
        assert f["respuesta"] == respuesta and f["por_que"].startswith("No medido: ")
        assert f["por_que"].count(N1D) == f["por_que"].count(N1V) == 1, f["por_que"]
        assert not any(t["estado"] in ("sin_luz", "tapado") for t in s["tomas"])
        # La lectura que falló queda a la vista aunque la otra haya llegado incompleta: si dura, la corrida se pone roja.
        assert {p["id"] for p in s["pendientes"]} == {i for i, x in est.items() if x == "falla"}
        assert rc == (1 if "falla" in est.values() else 0), e
    est.update({N1D: "ok"})
    rc, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1D), _esc(N1V)], _lector(est, []))
    assert rc == 0 and s["pendientes"] == [] and s["fichas"][0]["respuesta"] == "luz"
    assert "por_que" not in s["fichas"][0], "se usó la elegida: no hay nada que explicar"


def test_cadena_de_tres_escenas_prueba_todas(tmp_path, monkeypatch):
    """La preliminar es la última que se prueba, y sólo si las dos definitivas no sirvieron."""
    _arbol(tmp_path); n = []
    est = {N1D: "falla", N1V: "roto", N1: "ok"}
    _, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(N1V), _esc(N1D)], _lector(est, n))
    assert list(dict.fromkeys(n)) == [N1D, N1V, N1] and s["tomas"][0]["id"] == N1
    assert [x["id"] for x in s["tomas"][0]["en_lugar_de"]] == [N1D, N1V]
    assert s["tomas"][0]["en_lugar_de"][1]["causa"] == "llegó incompleta (controles)"


def test_definitiva_que_falla_no_cambia_la_preliminar_por_otra_preliminar(tmp_path, monkeypatch):
    _arbol(tmp_path); n, otra = [], N1.replace("_120157_", "_120158_")
    _correr(tmp_path, monkeypatch, [_esc(N1)], _lector({N1: "ok"}, []))
    est = {N1D: "falla", otra: "ok", N1V: "falla"}
    _, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(otra), _esc(N1D)], _lector(est, n))
    assert set(n) == {N1D} and s["tomas"][0]["id"] == N1 and s["pendientes"] == []
    assert "en_lugar_de" not in s["tomas"][0] and "por_que" not in s["fichas"][0], "la preliminar no reemplazó a nadie"
    n.clear(); est[N1V] = "ok"                    # con la otra definitiva disponible, sí se mejora la preliminar
    _, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(N1D), _esc(N1V)], _lector(est, n))
    assert set(n) == {N1D, N1V} and s["tomas"][0]["id"] == N1V


def test_la_que_fallo_sigue_pendiente_aunque_un_dia_no_se_pueda_releer(tmp_path, monkeypatch):
    """Una falló y la otra llegó incompleta; al día siguiente USGS no responde. Si la noche dejara de estar pendiente, al
    pasar los 30 días de búsqueda nadie la volvería a pedir y quedaría sin medir para siempre, en verde."""
    _arbol(tmp_path); est = {N1D: "falla", N1V: "roto"}
    _correr(tmp_path, monkeypatch, [_esc(N1D), _esc(N1V)], _lector(est, []))
    rc = nl.correr(nl.cargar_config(), "2026-12-20", "2026-12-24", tmp_path, None, dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc))
    s = nl.leer_serie(tmp_path / nl.SALIDA)
    assert rc == 1 and [p["id"] for p in s["pendientes"]] == [N1D]
    pedido = []

    class Cli(_Cliente):
        def buscar_escenas(self, *a):
            pedido.append(a[4]); return self.escenas
    monkeypatch.setattr(nl, "leer_escena", _lector({N1D: "ok"}, []))
    rc = nl.correr(nl.cargar_config(), "2026-12-29", "2027-01-28", tmp_path, Cli([_esc(N1D)]), dt.datetime(2027, 1, 28, 12, tzinfo=dt.timezone.utc))
    s = nl.leer_serie(tmp_path / nl.SALIDA)
    assert pedido == ["2026-11-27"] and rc == 0 and s["pendientes"] == [] and s["fichas"][0]["respuesta"] == "luz"


def test_una_preliminar_que_usgs_ya_retiro_no_queda_pendiente(tmp_path, monkeypatch):
    """La preliminar falló; después sólo existe la definitiva, incompleta. Lo que falta es de la escena, no una lectura."""
    _arbol(tmp_path); est = {N1: "falla", N1D: "roto"}
    _correr(tmp_path, monkeypatch, [_esc(N1)], _lector(est, []))
    rc, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1D)], _lector(est, []))
    assert rc == 0 and s["pendientes"] == [] and s["fichas"][0]["respuesta"] == "sin_datos"


def test_un_error_sin_texto_tambien_es_una_falla(tmp_path, monkeypatch):
    _arbol(tmp_path); n = []; ok = _lector({N1V: "ok"}, n)

    def leer(item, cliente, geo):
        if item["id_escena"] == N1D:
            raise TimeoutError()
        return ok(item, cliente, geo)
    _, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1D), _esc(N1V)], leer)
    assert n == [N1V] and s["tomas"][0]["en_lugar_de"] == [{"id": N1D, "causa": "TimeoutError"}]


def test_la_frase_nombra_cada_escena_una_vez():
    p = [{"id": "a", "motivo": "a: USGS no entregó ['b7']", "fecha": "x"}]
    assert nl.por_que(None, p) == "No medido: a, USGS no entregó ['b7']."


def test_el_limite_de_usgs_no_prueba_la_otra(tmp_path, monkeypatch):
    _arbol(tmp_path); n = []

    def limite(item, cliente, geo):
        n.append(item["id_escena"]); raise RuntimeError("M2M download-options: RATE_LIMIT_USER_AUTH")
    rc, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1D), _esc(N1V)], limite)
    assert rc == 1 and n == [N1D] and s["fichas"][0]["respuesta"] == "sin_leer"
    assert [p["id"] for p in s["pendientes"]] == [N1D], "la otra no se pidió: no se anota como fallida"


def test_definitiva_sin_datos_no_borra_la_respuesta_de_la_preliminar(tmp_path, monkeypatch):
    _arbol(tmp_path); est, n = {N1: "ok", N1D: "roto"}, []
    _correr(tmp_path, monkeypatch, [_esc(N1)], _lector(est, n))
    _, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(N1D)], _lector(est, n))
    assert [t["id"] for t in s["tomas"]] == [N1] and s["fichas"][0]["respuesta"] == "luz"
    est[N1D] = "ok"
    _, s, _, _x = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(N1D)], _lector(est, n))
    assert [t["id"] for t in s["tomas"]] == [N1D] and n == [N1, N1D, N1D]


def test_la_serie_nunca_se_escribe_con_nan(tmp_path, monkeypatch):
    _arbol(tmp_path); _correr(tmp_path, monkeypatch, [_esc(N1)])
    c = tmp_path / nl.SALIDA; antes = {p: p.read_bytes() for p in c.rglob("*") if p.is_file()}
    s = nl.leer_serie(c); s["tomas"] = [{**s["tomas"][0], "id": "otro", "control": float("nan")}]
    with pytest.raises(ValueError):
        nl.cerrar(nl.cargar_config(), s, c, tmp_path)
    assert {p: p.read_bytes() for p in c.rglob("*") if p.is_file()} == antes, "ni la serie ni los recortes cambian"


def test_serie_publicada_es_json_estricto_y_las_tomas_viejas_no_se_reescriben():
    """Las tomas leídas antes de la enmienda no guardan cuántos controles tenían dato: conservan su estado, y una nueva
    sólo puede tener respuesta con los 21."""
    ruta = RAIZ / nl.SALIDA / "serie.json"
    if not ruta.exists():
        pytest.skip("sin la serie en este árbol")

    def malo(x):
        raise AssertionError(f"{x} en serie.json")
    s = json.loads(ruta.read_text(encoding="utf-8"), parse_constant=malo)
    for t in s["tomas"]:
        if t["estado"] != "sin_datos":
            assert t.get("n_controles", 21) == 21 and "faltan" not in t, t["id"]


def test_limite_de_usgs_para_de_inmediato(tmp_path, monkeypatch):
    _arbol(tmp_path); n = []

    def limite(item, cliente, geo):
        n.append(1); raise RuntimeError("M2M download-options: RATE_LIMIT_USER_AUTH")
    rc, s, e, _ = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(N2)], limite)
    assert rc == 1 and len(n) == 1 and len(s["pendientes"]) == 2


def test_catalogo_caido_no_mueve_la_fecha_de_revision(tmp_path, monkeypatch):
    _arbol(tmp_path)
    _correr(tmp_path, monkeypatch, [_esc(N1)])

    class Caido(_Cliente):
        def buscar_escenas(self, *a):
            raise RuntimeError("M2M scene-search: HTTP 503")
    monkeypatch.setattr(nl.time, "sleep", lambda s: None)
    rc = nl.correr(nl.cargar_config(), "2026-11-01", "2026-12-24", tmp_path, Caido([]),
                   dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc))
    e = json.loads((tmp_path / nl.SALIDA / "estado.json").read_text(encoding="utf-8"))
    s = json.loads((tmp_path / nl.SALIDA / "serie.json").read_text(encoding="utf-8"))
    assert rc == 1 and e["revisado_utc"] == "2026-12-23T12:00:00Z" and e["corrida_utc"] == "2026-12-24T12:00:00Z"
    assert "503" in e["error"] and len(s["tomas"]) == 1


def test_sólo_escribe_en_su_carpeta(tmp_path, monkeypatch):
    _arbol(tmp_path)
    foto = lambda: {p.relative_to(tmp_path).as_posix(): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    antes = foto(); _correr(tmp_path, monkeypatch, [_esc(N1)]); despues = foto()
    nuevos = {k for k in despues if antes.get(k) != despues[k]}
    assert nuevos and all(k.startswith("data/laboratorio_noche/") for k in nuevos) and set(antes) <= set(despues)


def test_no_importa_la_deteccion():
    arbol = ast.parse((RAIZ / "swir" / "noche_landsat.py").read_text(encoding="utf-8"))
    mods = {n.module for n in ast.walk(arbol) if isinstance(n, ast.ImportFrom) and n.module}
    mods |= {a.name for n in ast.walk(arbol) if isinstance(n, ast.Import) for a in n.names}
    assert not any(m.split(".")[0] == "pipeline" for m in mods), mods


def test_png_de_paleta_conserva_tamaño_y_se_ve_igual():
    b7, _ = _escena([(0, 0, 40.0)])
    png = nl.png_noche(b7[200:267, 200:267])
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and int.from_bytes(png[16:20], "big") == 67
    idx = nl.indice_color(np.array([0.0, 0.01, 0.55, 30.0, 99.0, np.nan]))
    assert idx[0] == idx[1] == idx[5] == 0 and idx[3] == idx[4] == 255 and 100 < idx[2] < 155


# ── Flujo ──
def test_flujo_noche_despues_de_la_serie_y_solo_su_carpeta():
    wf = yaml.safe_load(WF.read_text(encoding="utf-8")); j = wf["jobs"]["noche"]
    # POR QUÉ: la cuenta de USGS M2M es una sola; dos cargas a la vez dan RATE_LIMIT_USER_AUTH (S231).
    assert "serie" in j["needs"] and j["if"].replace(" ", "") == "${{!cancelled()&&needs.lista.result!='skipped'}}"   # S241
    assert "noche" in wf["jobs"]["aviso"]["needs"]
    pasos = j["steps"]; runs = [str(p.get("run", "")) for p in pasos]
    adds = [l.strip() for r in runs for l in r.splitlines() if l.strip().startswith("git add")]
    assert adds == ["git add data/laboratorio_noche"]
    g = next(i for i, r in enumerate(runs) if "fuera de data/laboratorio_noche" in r)
    c = next(i for i, r in enumerate(runs) if "git commit" in r)
    assert g < c and f"steps.{pasos[g]['id']}.outcome == 'success'" in pasos[c]["if"] and "always()" in pasos[c]["if"]
    con = [p for p in pasos if "secrets." in str(p.get("env", ""))]
    assert len(con) == 1 and "swir.noche_landsat" in con[0]["run"]
    sparse = next(p for p in pasos if "checkout" in str(p.get("uses", "")))["with"]["sparse-checkout"].split()
    assert {"swir", "config", "data/laboratorio_noche", "data/mirova_equivalent"} <= set(sparse)
    assert "pipeline" not in sparse


# ── Página ──
def _pagina():
    return (FRONT / "noche.html").read_text(encoding="utf-8"), (FRONT / "noche.js").read_text(encoding="utf-8")


def test_pagina_enlazada_y_rotulada():
    html, js = _pagina()
    assert 'href="noche.html"' in (FRONT / "index.html").read_text(encoding="utf-8")
    assert "No es MIROVA ni una alerta" in html
    # Los límites van en la página, no plegados: el veredicto sellado y sus cifras.
    lim = re.search(r'<section id="limites".*?</section>', html, re.S).group(0)
    assert "<details" not in lim
    for t in ("no pasó", "66 de 67", "4 de 25", "una de cada cuatro"):
        assert t in lim, t


def test_textos_de_la_pagina_prohibidos():
    for t in _pagina():
        assert "\u2014" not in t and "\u2013" not in t
        bajo = t.lower()
        assert "sin actividad" not in bajo and not re.search(r"\bpicos?\b", bajo)


node = pytest.mark.skipif(shutil.which("node") is None, reason="sin node")


def _js(expr):
    cod = f"const M = require({json.dumps(str(FRONT / 'noche.js'))}); console.log(JSON.stringify({expr}));"
    return json.loads(subprocess.run(["node", "-e", cod], capture_output=True, text=True, check=True, encoding="utf-8").stdout)


def _ficha(respuesta, mw=2.0, toma=True, **k):
    f = {"noche": "2026-11-27", "respuesta": respuesta, "toma": "a" if toma else None, "dif_min": -149, "otra": None,
         "aviso": {"t": "2026-11-27 05:54", "mw": mw, "fuente": "MIROVA", "sensor": "VIIRS375"} if mw else None,
         "antes": ["b", 3], "despues": None, **k}
    t = {"id": "a", "fecha_utc": "2026-11-27T03:25:10Z", "foco": {"dist_m": 23, "rumbo": "este", "v": 5.0, "n_px": 2}}
    return f, t


@node
@pytest.mark.parametrize("respuesta,titulo", [
    ("luz", "El calor está en el cráter"), ("luz_nube", "El calor está en el cráter, visto con nube"),
    ("sin_luz", "El cráter estaba despejado y no brillaba"), ("tapado", "No se pudo ver: el cráter estaba tapado"),
    ("revisar", "Hay brillo, pero no se puede ubicar"), ("sin_toma", "No hay toma de esa noche")])
def test_las_seis_respuestas(respuesta, titulo):
    f, t = _ficha(respuesta, toma=respuesta != "sin_toma")
    b = {"id": "b", "fecha_utc": "2026-11-24T03:25:10Z"}
    r = _js(f"M.textos({json.dumps(f)}, {json.dumps(t if f['toma'] else None)}, {json.dumps({'a': t, 'b': b})}, "
            f"{json.dumps({'revisado_utc': '2026-12-23T12:00:00Z'})})")
    assert r["titulo"] == titulo
    texto = (r["titulo"] + " " + r["texto"]).lower()
    assert "sin actividad" not in texto and " frío" not in texto
    if respuesta in ("luz", "luz_nube"):
        assert "23 m al este" in r["texto"] and "2,5 horas antes" in r["texto"]
    if respuesta == "sin_toma":
        assert "24 de noviembre" in r["texto"] and "no para confirmar" in r["texto"]


@node
def test_no_respuestas_se_dicen_como_tales():
    est = json.dumps({"revisado_utc": "2026-12-23T12:00:00Z"})
    for resp in ("sin_leer", "sin_datos"):
        f, t = _ficha(resp)
        r = _js(f"M.textos({json.dumps(f)}, null, {{}}, {est})")
        assert r["titulo"] == "Todavía sin respuesta" and "no hay toma" not in r["texto"].lower()
    # Un aviso más nuevo que la última revisión del catálogo tampoco puede decir «no hay toma».
    f, _ = _ficha("sin_toma", toma=False); f["aviso"]["t"] = "2026-12-23 13:00"
    assert _js(f"M.textos({json.dumps(f)}, null, {{}}, {est})")["titulo"] == "Todavía sin respuesta"


@node
def test_sin_datos_dice_su_causa_y_si_se_vuelve_a_leer():
    f, t = _ficha("sin_datos")
    t = {"id": "a", "fecha_utc": t["fecha_utc"], "estado": "sin_datos", "n_controles": 20, "faltan": ["controles"]}
    r = lambda t, rev: _js(f"M.textos({json.dumps(f)}, {json.dumps(t)}, {{}}, {json.dumps({'revisado_utc': rev})})")
    x = r(t, "2026-11-28T12:00:00Z")
    assert x["titulo"] == "Todavía sin respuesta" and "20 de los 21 círculos de control" in x["texto"]
    assert "vuelve a leer" in x["texto"] and "El aviso sigue en pie" in x["texto"]
    assert "vuelve a leer" not in r(t, "2027-01-15T12:00:00Z")["texto"], "fuera de los 30 días ya no se reintenta"
    x = r({**t, "n_controles": 21, "faltan": ["termico", "corona"]}, "2026-11-28T12:00:00Z")["texto"]
    assert "corona" in x and "térmica" in x and "círculos" not in x
    for y in (x, r(t, "2026-11-28T12:00:00Z")["texto"]):
        assert "brillaba" not in y and "despejado" not in y
    assert _js("M.NOM.sin_datos") == "toma sin datos"


@node
def test_controles_con_dato_en_los_datos_tecnicos():
    assert "21 de 21" in _js("M.controles({n_controles: 21})")
    assert "no quedó guardado" in _js("M.controles({})").lower()


@node
def test_toma_con_luz_sin_aviso_lo_dice():
    f, t = _ficha("luz", mw=None)
    r = _js(f"M.textos({json.dumps(f)}, {json.dumps(t)}, {{}}, {{}})")
    assert "no hay calor publicado" in r["texto"].lower() and "aviso" not in r["texto"].split(".")[0]


@node
def test_avisos_de_frescura_separan_a_usgs_de_una_falla_propia():
    s = json.dumps({"max_dias_sin_toma": 24, "max_horas_sin_revisar": 60, "tomas": [{"fecha_utc": "2026-12-05T03:24:00Z"}]})
    f = lambda rev, ahora: _js(f"M.frescura({s}, {json.dumps({'revisado_utc': rev})}, Date.parse('{ahora}'))")
    assert f("2026-12-23T12:00:00Z", "2026-12-23T14:00:00Z") == []
    usgs = f("2026-12-30T12:00:00Z", "2026-12-30T14:00:00Z")
    assert len(usgs) == 1 and "USGS" in usgs[0] and "5 de diciembre" in usgs[0]
    propia = f("2026-12-20T12:00:00Z", "2026-12-23T14:00:00Z")
    assert len(propia) == 1 and "no se ha revisado" in propia[0]


@node
def test_ventana_de_90_dias_no_pasa_del_ultimo_dato():
    r = _js("[M.ventana('2026-12-20','2026-12-23'), M.ventana('2025-06-15','2026-12-23')]")
    assert r[0] == ["2026-09-25", "2026-12-23"] and r[1] == ["2025-05-02", "2025-07-30"]


@node
def test_nombre_del_sensor_en_las_tres_fuentes():
    r = _js("['VIIRS_NOAA20','VIIRS_SNPP_750','MODIS_AQUA','VIIRS375','VIIRS','MODIS','375 m','750 m','1000 m'].map(M.sensor)")
    assert r == ["VIIRS, 375 m", "VIIRS, 750 m", "MODIS, 1 km"] * 3


# ── Bordes que el verificador de S234 mutó sin que ninguna prueba cayera ──
def test_bordes_de_la_regla():
    assert _estado(corona=-5.5) == "tapado", "la corona corta en 5 grados"
    assert _estado([(0, 0, 1.0), (400, 0, 2.0)]) == "revisar", "ubica sólo a 300 m o menos"
    x, y = GEO.controles[0]
    assert _estado([(0, 0, 0.2), (x - GEO.cx, y - GEO.cy, 0.2)]) == "sin_luz", "empatar con un control no es superarlo"


def test_bordes_del_cruce():
    vrp = {"vrp_chile": _vrp(("2026-11-27 05:54", 1.0, "A")), "mirova_tabla": _vrp(("2026-11-27 05:54", 1.0, "B"))}
    f = nl.armar_fichas(vrp, [_toma("a", "2026-11-26T17:50:00Z")], [])
    assert [x["respuesta"] for x in f if x["aviso"]] == ["sin_toma"], "12 h y 4 min ya no es la misma noche"
    assert next(x for x in f if x["aviso"])["aviso"]["fuente"] == "VRP Chile", "a igual valor, primero el propio"
    dos = [_toma("sd", "2026-11-27T05:00:00Z", "sin_datos"), _toma("ok", "2026-11-27T03:25:00Z", "luz")]
    f = nl.armar_fichas(vrp, dos, [])
    assert len(f) == 1 and f[0]["toma"] == "ok", "la segunda toma no abre una ficha que diga «sin calor publicado»"


def test_osf_filtra_fecha_noche_y_distancia(tmp_path):
    c = nl.cargar_config(); cab = "timeUTC,Dayflag,Resolution,VRP,LAT,LON,Volc_Name\n"
    fila = lambda t, dia="0", lat=c["lat"], v="Villarrica": f"{t},{dia},375,1500000,{lat},{c['lon']},{v}\n"
    (tmp_path / "o.csv").write_text(cab + fila("01/09/2022 05:36") + fila("02/09/2022 05:36") + fila("03/09/2022 05:36", "1")
                                    + fila("04/09/2022 05:36", lat=c["lat"] + 0.1) + fila("05/09/2022 18:00")
                                    + fila("06/09/2022 05:36", v="Llaima"), encoding="utf-8")
    assert nl.vrp_osf(tmp_path / "o.csv", c) == [["2022-09-02 05:36", 1.5, "375 m"]]


def test_falla_parcial_no_es_roja_salvo_si_envejece(tmp_path, monkeypatch):
    _arbol(tmp_path)

    def media(item, cliente, geo):
        if item["id_escena"] == N1:
            raise RuntimeError("rota")
        return (*_escena(), "2026-11-26T03:31:00Z")
    rc, s, _, _ = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(N2)], media, "2026-11-28T12:00:00")
    assert rc == 0 and [p["id"] for p in s["pendientes"]] == [N1]
    # Ocho días después sigue sin leerse: la corrida queda roja y abre el issue, aunque no haya otra toma nueva.
    pedido = []

    class Cli(_Cliente):
        def buscar_escenas(self, *a):
            pedido.append(a[4]); return []
    rc = nl.correr(nl.cargar_config(), "2026-12-20", "2026-12-23", tmp_path, Cli([]), dt.datetime(2026, 12, 23, 12, tzinfo=dt.timezone.utc))
    assert rc == 1 and pedido == ["2026-11-27"], "la búsqueda vuelve hasta la pendiente más vieja"


def test_otra_preliminar_del_mismo_paso_no_se_relee(tmp_path, monkeypatch):
    _arbol(tmp_path); _correr(tmp_path, monkeypatch, [_esc(N1)])
    _, s, _, leidas = _correr(tmp_path, monkeypatch, [_esc(N1), _esc(N1.replace("120157", "120158"))])
    assert leidas == [] and [t["id"] for t in s["tomas"]] == [N1]


def test_lector_rechaza_escena_de_dia_y_banda_vacia(monkeypatch):
    from swir import lector_landsat as ll
    mtl = lambda sol: "\n".join([f'LANDSAT_PRODUCT_ID = "{N1}"', f"SUN_ELEVATION = {sol}", "DATE_ACQUIRED = 2026-11-27",
        'SCENE_CENTER_TIME = "03:25:10.1Z"', "RADIANCE_MULT_BAND_7 = 0.001", "RADIANCE_ADD_BAND_7 = -5", "RADIANCE_MULT_BAND_10 = 0.0003",
        "RADIANCE_ADD_BAND_10 = 0.1", "K1_CONSTANT_BAND_10 = 774.9", "K2_CONSTANT_BAND_10 = 1321.1"])

    class C:
        def urls(self, *a):
            return {"b7": "u7", "b10": "u10", "mtl": "um"}
    dn = {"B7": np.full((4, 4), 5100), "B10": np.full((4, 4), 20000)}
    monkeypatch.setattr(nl, "_leer_banda", lambda u, n, g: dn[n])
    item = {"id_escena": N1, "entity_id": "E"}
    monkeypatch.setattr(ll, "_bajar_mtl", lambda *a: mtl(-40))
    b7, tb, f = nl.leer_escena(item, C(), GEO)
    assert b7[0, 0] == pytest.approx(0.1, abs=1e-4) and f == "2026-11-27T03:25:10Z" and -40 < tb[0, 0] < 40
    dn["B10"] = np.zeros((4, 4), int)
    with pytest.raises(RuntimeError, match="lectura rota"):
        nl.leer_escena(item, C(), GEO)
    monkeypatch.setattr(ll, "_bajar_mtl", lambda *a: mtl(40))
    with pytest.raises(ValueError, match="nocturna"):
        nl.leer_escena(item, C(), GEO)


@node
def test_una_toma_sin_leer_no_se_anuncia_como_falta_de_tomas():
    s = {"max_dias_sin_toma": 24, "max_horas_sin_revisar": 60, "tomas": [{"fecha_utc": "2026-12-05T03:24:00Z"}],
         "pendientes": [{"id": "p", "fecha": "2026-12-21"}]}
    r = _js(f"M.frescura({json.dumps(s)}, {{revisado_utc: '2026-12-30T12:00:00Z'}}, Date.parse('2026-12-30T14:00:00Z'))")
    assert len(r) == 1 and "no hemos podido leer" in r[0] and "21 de diciembre" in r[0] and "faltan las tomas" not in r[0]


# ── S238: la ficha dice qué escena se usó y por qué, en palabras corrientes ──
# POR QUÉ. Una misma noche puede tener dos escenas vecinas con el mismo cráter. Quien lee tiene que saber cuál se miró; y si
# ninguna sirvió, que esa noche no se midió, que no es lo mismo que un cráter apagado.
def _frase(f, t=None, pend=()):
    return _js(f"M.escena({json.dumps(f)}, {json.dumps(t)}, {json.dumps(list(pend))})")


@node
def test_escena_la_elegida():
    t = _toma(N1D, "2026-11-27T03:25:10Z")
    assert _frase({"noche": "2026-11-27", "respuesta": "luz", "toma": N1D}, t) == "Se usó la escena de la fila 157, la elegida de esa noche."
    js = _pagina()[1]
    assert 'usada = escena(f, t, datos.serie.pendientes)' in js and '<p class="usada">${usada}</p>' in js, "la página la muestra"


@node
@pytest.mark.parametrize("causa,dicho", [
    ("no se pudo leer B7 (RasterioIOError)", "no se pudo leer"), ("TimeoutError", "no se pudo leer"), ("<b>x</b>", "no se pudo leer"),
    (N1D + ": USGS no entregó ['b7']", "no fue entregada por USGS"),
    ("M2M download-options: RATE_LIMIT_USER_AUTH", "quedó sin leer porque USGS limitó las descargas"),
    ("corrida detenida por el límite de USGS", "quedó sin leer porque USGS limitó las descargas"),
    ("llegó incompleta (crater, controles)", "llegó incompleta")])
def test_escena_la_otra_y_la_causa_en_palabras(causa, dicho):
    t = {**_toma(N1V, "2026-11-27T03:25:10Z"), "en_lugar_de": [{"id": N1D, "causa": causa}]}
    r = _frase({"noche": "2026-11-27", "respuesta": "luz", "toma": N1V}, t)
    assert r == (f"Se usó la escena de la fila 158, porque la de la fila 157 {dicho}. "
                 "Son de la misma pasada del satélite e incluyen el cráter.")


@node
def test_escena_preliminar_y_definitiva_se_distinguen():
    t = {**_toma(N1, "2026-11-27T03:25:10Z", cat="RT"),
         "en_lugar_de": [{"id": N1D, "causa": "TimeoutError"}, {"id": N1V, "causa": "llegó incompleta (corona)"}]}
    r = _frase({"noche": "2026-11-27", "respuesta": "luz", "toma": N1}, t)
    assert r.startswith("Se usó la escena de la fila 157 (versión preliminar), porque la de la fila 157 (versión definitiva) no se pudo "
                        "leer y la de la fila 158 (versión definitiva) llegó incompleta.")


@node
def test_escena_ninguna_es_no_medido():
    pend = [{"id": N1D, "fecha": "2026-11-27", "motivo": "TimeoutError"}, {"id": N1V, "fecha": "2026-11-27", "motivo": "TimeoutError"},
            {"id": N2, "fecha": "2026-11-26", "motivo": "TimeoutError"}]
    r = _frase({"noche": "2026-11-27", "respuesta": "sin_leer", "toma": None}, None, pend)
    assert r == "Esa noche quedó sin medir: la escena de la fila 157 no se pudo leer y la de la fila 158 no se pudo leer."
    t = {**_toma(N1V, "2026-11-27T03:25:10Z", "sin_datos"), "faltan": ["controles"], "n_controles": 20,
         "en_lugar_de": [{"id": N1D, "causa": "TimeoutError"}]}
    r = _frase({"noche": "2026-11-27", "respuesta": "sin_datos", "toma": N1V}, t)
    assert r == "Esa noche quedó sin medir: la escena de la fila 157 no se pudo leer y la de la fila 158 llegó incompleta."


@node
def test_escena_sin_toma_no_dice_nada_y_la_serie_publicada_tiene_frase():
    assert _frase({"noche": "2026-11-27", "respuesta": "sin_toma", "toma": None}, None, []) is None
    ruta = RAIZ / nl.SALIDA / "serie.json"
    if not ruta.exists():
        pytest.skip("sin la serie en este árbol")
    malas = _js(f"""(() => {{ const s = JSON.parse(require('fs').readFileSync({json.dumps(str(ruta))}, 'utf8'));
      const p = Object.fromEntries(s.tomas.map((t) => [t.id, t]));
      return s.fichas.filter((f) => {{ const r = M.escena(f, f.toma ? p[f.toma] : null, s.pendientes);
        return f.respuesta === 'sin_toma' ? r !== null : !/^(Se usó la escena|Esa noche quedó sin medir)/.test(r) || /undefined|NaN|null/.test(r); }}).map((f) => f.noche); }})()""")
    assert malas == []


@node
def test_aviso_reciente_dice_que_la_toma_puede_llegar_despues():
    f, _ = _ficha("sin_toma", toma=False); b = {"b": {"id": "b", "fecha_utc": "2026-11-24T03:25:10Z"}}
    t = lambda rev: _js(f"M.textos({json.dumps(f)}, null, {json.dumps(b)}, {{revisado_utc: '{rev}'}})")["texto"]
    assert "puede publicarla después" in t("2026-11-28T12:00:00Z") and "puede publicarla después" not in t("2027-02-01T12:00:00Z")


def test_datos_publicados():
    ruta = RAIZ / "data" / "laboratorio_noche" / "villarrica" / "serie.json"
    if not ruta.exists():
        pytest.skip("sin data/laboratorio_noche en este checkout (sparse)")
    s = json.loads(ruta.read_text(encoding="utf-8"))
    assert s["esquema"] == nl.ESQUEMA
    ids = [t["id"] for t in s["tomas"]]; assert len(ids) == len(set(ids))
    assert len({(t["fecha_utc"][:10], t["plataforma"]) for t in s["tomas"]}) == len(ids), "una toma contada dos veces"
    for t in s["tomas"]:
        assert t["estado"] in nl.ESTADOS_TOMA
        for suf in ("", "_10km"):
            # Una toma sin datos no lleva imagen: un hueco se vería igual que un terreno oscuro.
            assert (ruta.parent / "recortes" / f"{t['id']}{suf}.png").exists() == (t["estado"] != "sin_datos")
    for f in s["fichas"]:
        assert f["respuesta"] in nl.ESTADOS_TOMA + ("sin_toma", "sin_leer") and (f["toma"] is None or f["toma"] in ids)
        assert f["aviso"] or f["toma"] or f["respuesta"] == "sin_leer"
    assert "mw" not in json.dumps(s["tomas"]).lower(), "Landsat no da potencia"
