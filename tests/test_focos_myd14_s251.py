# -*- coding: utf-8 -*-
"""S251: la tabla de focos definitivos de Aqua (scripts/focos_myd14.py) y su flujo a pedido (.github/workflows/focos-myd14.yml).

POR QUÉ. El permiso de NASA es el mismo del monitoreo en vivo. Lo peor que puede hacer este flujo no es fallar: es insistir con un
permiso rechazado y dejar ciego al tablero, o mandar el permiso a otro servidor."""
import csv
import gzip
import json
import re
import sys
from pathlib import Path

import pytest
import requests
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "experiments" / "_s249_compartida")]
import otra_corrida as OC  # noqa: E402
import scripts.focos_myd14 as F  # noqa: E402

WF = REPO / ".github" / "workflows" / "focos-myd14.yml"
LISTA = REPO / "experiments" / "_s251_aqua_myd14" / "granulos.txt"
G1, G2, G3 = "A2026307.0800", "A2026307.0805", "A2026308.0700"
N = {g: f"MYD14.{g}.061.2026308101112.hdf" for g in (G1, G2, G3)}
TOKEN = "secreto-de-prueba"


class Resp:
    def __init__(self, codigo=200, cuerpo=b"", destino=None):
        self.status_code, self.content, self.headers = codigo, cuerpo, {"Location": destino} if destino else {}
        self.is_redirect = destino is not None


class Sesion:
    """NASA de mentira: responde según la dirección y anota qué se le pidió y con qué cabecera."""

    def __init__(self, archivo=lambda url, veces: Resp(cuerpo=F.HDF4 + b"x")):
        self.archivo, self.pedidos = archivo, []

    def get(self, url, headers=None, timeout=None, allow_redirects=True):
        assert allow_redirects is False and timeout
        self.pedidos.append((url, (headers or {}).get("Authorization")))
        if url.endswith(".csv"):
            assert not headers
            return Resp(cuerpo="".join(f"{n},2026-11-04 01:00,1,1,,,File,x\n" for g, n in N.items() if url.endswith(g[5:8] + ".csv")).encode())
        return self.archivo(url, sum(u == url for u, _ in self.pedidos))


def correr(tmp_path, sesion, lista=(G1, G2, G3), leer=lambda f, g: [dict.fromkeys(F.CAMPOS, 1) | {"granulo": f"MYD14.{g}"}], **k):
    esperas = []
    c = F.bajar(list(lista), tmp_path / "s", TOKEN, sesion, dormir=esperas.append, leer=leer, **k)
    res = json.loads((tmp_path / "s" / "resumen.json").read_text(encoding="utf-8"))
    with gzip.open(tmp_path / "s" / "focos_myd14.csv.gz", "rt", encoding="utf-8") as f:
        return c, res, list(csv.DictReader(f)), esperas


def archivos(s):
    return [u for u, _ in s.pedidos if u.endswith(".hdf")]


def test_todo_bien_deja_la_tabla_y_ningun_archivo_de_nasa(tmp_path):
    s = Sesion()
    c, res, filas, esperas = correr(tmp_path, s)
    assert c == 0 and res["listos"] == 3 and len(filas) == 3 and res["corte"] is None
    assert sorted(p.name for p in (tmp_path / "s").iterdir()) == ["focos_myd14.csv.gz", "resumen.json"]
    assert len(s.pedidos) == 5 and len(esperas) == 5 and min(esperas) >= 2       # dos listados, tres archivos, pausa antes de cada uno
    assert TOKEN not in (tmp_path / "s" / "resumen.json").read_text(encoding="utf-8")


@pytest.mark.parametrize("mala", (Resp(401), Resp(403), Resp(429), Resp(302, destino="https://urs.earthdata.nasa.gov/oauth/authorize?x"),
                                  Resp(cuerpo=b"<!DOCTYPE html><html>Login")))
def test_al_primer_rechazo_no_pide_nada_mas(tmp_path, mala):
    s = Sesion(lambda url, v: mala if N[G2] in url else Resp(cuerpo=F.HDF4))
    c, res, filas, _ = correr(tmp_path, s)
    assert c == 2 and "rechaz" in res["corte"]
    assert len(archivos(s)) == 2 and len(filas) == 1             # el bueno se entrega; el rechazado se pidió una sola vez
    assert res["granulos"][G2]["estado"] == res["granulos"][G3]["estado"] == "sin_intentar"


def test_el_permiso_no_viaja_a_otro_servidor(tmp_path):
    otro = "https://archivos.ejemplo.net/firmado"
    s = Sesion(lambda url, v: Resp(cuerpo=F.HDF4) if url == otro else Resp(302, destino=otro))
    assert correr(tmp_path, s, [G1])[0] == 0
    assert {u: a for u, a in s.pedidos}[otro] is None
    assert all(a is None or u.startswith("https://ladsweb.modaps.eosdis.nasa.gov/") for u, a in s.pedidos)


def test_un_error_pasajero_se_reintenta_y_uno_porfiado_queda_como_falta(tmp_path):
    def nasa(url, v):
        if N[G1] in url:
            return Resp(503) if v < 3 else Resp(cuerpo=F.HDF4)
        if N[G2] in url:
            raise requests.ConnectTimeout("https://dir?token=" + TOKEN)
        return Resp(cuerpo=F.HDF4)
    s = Sesion(nasa)
    c, res, filas, _ = correr(tmp_path, s)
    assert c == 3 and [res["granulos"][g]["estado"] for g in (G1, G2, G3)] == ["listo", "falta", "listo"]
    assert len(archivos(s)) == 3 + 3 + 1 and TOKEN not in json.dumps(res)


def test_nasa_caida_corta_en_vez_de_recorrer_la_lista(tmp_path):
    s = Sesion(lambda url, v: Resp(503))
    c, res, _, _ = correr(tmp_path, s, max_fallas=2)
    assert c == 3 and "seguidos" in res["corte"] and res["granulos"][G3]["estado"] == "sin_intentar"


def test_se_detiene_solo_antes_de_que_lo_maten_y_entrega(tmp_path):
    horas = iter([0, 0, 86 * 60])
    c, res, filas, _ = correr(tmp_path, Sesion(), reloj=lambda: next(horas))
    assert c == 3 and "tiempo" in res["corte"] and len(filas) == 1 and res["granulos"][G2]["estado"] == "sin_intentar"


def test_un_archivo_danado_no_pasa_por_un_granulo_sin_focos(tmp_path):
    def leer(f, g):
        raise OSError("SD")
    c, res, _, _ = correr(tmp_path, Sesion(), [G1], leer=leer)
    assert c == 3 and res["granulos"][G1]["estado"] == "falta"


def test_toma_la_version_mas_nueva_del_listado():
    d = {("2026", "307"): f"MYD14.{G1}.061.2026308101112.hdf,a\nMYD14.{G1}.061.2026310000000.hdf,a\n"}
    assert F.nombre_del_dia(None, G1, d, None).endswith("2026310000000.hdf")


def test_lee_los_focos_y_su_hora(monkeypatch):
    """La hora sale de la línea: cada vuelta del espejo son diez líneas."""
    import types
    datos = {"FP_latitude": [-10.123456, 1], "FP_longitude": [-60.5, 2], "FP_power": [12.3456, 3], "FP_confidence": [80, 9],
             "FP_line": [1015, 0], "FP_sample": [7, 0]}

    class SD:
        def __init__(self, *a):
            pass

        def datasets(self):
            return datos

        def select(self, k):
            import numpy as np
            return np.array(datos[k])

        def end(self):
            pass
    m = types.ModuleType("pyhdf.SD")
    m.SD, m.SDC = SD, types.SimpleNamespace(READ=1)
    monkeypatch.setitem(sys.modules, "pyhdf", types.ModuleType("pyhdf"))
    monkeypatch.setitem(sys.modules, "pyhdf.SD", m)
    a, b = F.leer_focos("x", G1)
    assert (a["lat"], a["frp_mw"], a["hora_utc"], a["granulo"]) == ("-10.12346", "12.346", "2026-11-03T08:02:29", "MYD14." + G1)
    assert b["hora_utc"] == "2026-11-03T08:00:00"
    datos.pop("FP_latitude")
    assert F.leer_focos("x", G1) == []


def test_sin_permiso_no_pide_nada(monkeypatch, tmp_path):
    monkeypatch.setenv("EARTHDATA_TOKEN", " ")
    monkeypatch.setattr(requests, "Session", lambda: pytest.fail("abrió una sesión"))
    assert F.main(["--lista", str(LISTA), "--salida", str(tmp_path)]) == 1


def test_la_lista_es_valida_y_parte_por_lo_que_mas_sirve():
    g = F.leer_lista(LISTA)
    assert len(g) == 458 and {G1, G2} <= set(g[:160])


# ------------------------------------------------------------------------------------------------------------------ el flujo
def test_el_flujo_es_a_pedido_solo_lectura_y_de_a_uno():
    t = WF.read_text(encoding="utf-8")
    y = yaml.safe_load(t)
    assert set(y["on"]) == {"workflow_dispatch"} and y["permissions"] == {"contents": "read"}
    assert "git push" not in t and "matrix" not in t and "USERNAME" not in t
    assert y["concurrency"]["cancel-in-progress"] is False
    j, = y["jobs"].values()
    p = {x.get("name"): x for x in j["steps"]}
    nombres = list(p)
    assert nombres.index("Rehusarse si hay un reproceso de la historia") < nombres.index("Bajar y leer los focos") < nombres.index("Tachar el permiso")
    assert "reproc-compartido.yml" in p["Rehusarse si hay un reproceso de la historia"]["run"]
    subir, = [x for x in j["steps"] if "upload-artifact" in str(x.get("uses"))]
    assert "steps.tachar.outcome == 'success'" in subir["if"] and ".hdf" not in subir["with"]["path"]
    con_permiso = [x["name"] for x in j["steps"] if "EARTHDATA_TOKEN" in (x.get("env") or {})]
    assert con_permiso == ["Bajar y leer los focos", "Tachar el permiso"]


def test_se_rehusa_tambien_con_el_reproceso_compartido():
    vistos = []

    def gh(orden, text):
        vistos.append(orden[orden.index("--workflow") + 1])
        return json.dumps([{"databaseId": 7, "status": "in_progress"}] if vistos[-1] == "reproc-compartido.yml" else [])
    assert OC.main("a/b", gh, ("reproc-compartido.yml",)) == 1
    assert OC.main("a/b", gh) == 0 and set(vistos) == {"reproc-compartido.yml", *OC.OTROS}
