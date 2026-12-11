# -*- coding: utf-8 -*-
"""Prueba sintética de la vara de t3_juzgar.py (preregistro S220, secciones 5.2, 5.4 y 7).

POR QUÉ: la vara de S219 contaba el área del disco con píxel fijo de 20 m (Sentinel-2). Con Landsat (30 m) un disco
entero y despejado daría 44 % de dato válido y nunca quedaría limpio: toda alerta mirada sólo por Landsat saldría SIN
DATO en vez de FALSA. Esta prueba arma escenas sintéticas (máscaras como las que guarda t5_swir_puntos.py), corre
t3_juzgar.py como proceso aparte y exige cada etiqueta: CONFIRMADA, FALSA con Landsat, CONF_VOLC y CONF_OTRA en
lejanas, SIN DATO por borde (menos de 95 % válido) y SIN DATO por escena fuera de la fecha; y la regla R3.

Uso: python -m pytest --noconftest -p no:cacheprovider experiments/_s220_dia42_v2/test_vara_s220.py
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml
from pyproj import Transformer

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
T3 = AQUI / "t3_juzgar.py"
CRS = "EPSG:32719"
CAT = {v["name"]: v for v in yaml.safe_load((RAIZ / "volcanoes.yaml").read_text(encoding="utf-8"))["volcanoes"]}


def _km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def _escena(carpeta, nombre, lat, lon, px, caliente_centro=False, frac_valida=1.0):
    """Caja de 4 km de semilado centrada en (lat, lon), píxel px; válida en la fracción izquierda de las columnas."""
    x, y = Transformer.from_crs("EPSG:4326", CRS, always_xy=True).transform(lon, lat)
    n = int(round(8000 / px))
    t = np.array([x - 4000, px, 0.0, y + 4000, 0.0, -px])
    valido = np.zeros((n, n), bool)
    valido[:, : int(round(n * frac_valida))] = True
    caliente = np.zeros((n, n), bool)
    if caliente_centro:
        caliente[n // 2, n // 2] = True
    np.savez_compressed(carpeta / nombre, valido=valido, caliente=caliente, nube=np.zeros((n, n), bool), transform=t)
    return {"ok": True, "crs": CRS, "npz": nombre, "con_nube": True, "pixel_m": px}


def _correr(tmp_path):
    sw = tmp_path / "swir"
    sw.mkdir()
    sp = CAT["SanPedro"]
    lat0, lon0 = float(sp["lat"]), float(sp["lon"])
    # Lejana lejos de todo volcán del catálogo: se busca un punto a 15 km al este u oeste que lo cumpla.
    lejos = next((lat0, lon0 + s * 15 / 103.0) for s in (1, -1)
                 if min(_km(float(v["lat"]), float(v["lon"]), lat0, lon0 + s * 15 / 103.0) for v in CAT.values()) > 6)
    ol = CAT["Ollague"]
    al = [
        ("a0", lat0, lon0, "CERCANA"), ("a1", lat0, lon0, "CERCANA"), ("a2", lejos[0], lejos[1], "LEJANA"),
        ("a3", float(ol["lat"]), float(ol["lon"]), "LEJANA"), ("a4", lat0, lon0, "CERCANA"), ("a5", lat0, lon0, "CERCANA"),
    ]
    s2, ls = {}, {}
    s2["a0"] = {"busqueda_ok": True, "escenas": {"S2_a0": dict(_escena(sw, "s2__a0.npz", lat0, lon0, 20, True), fecha_utc="2026-11-20T14:40:00Z")}}
    ls["a1"] = {"busqueda_ok": True, "escenas": {"LC_a1": dict(_escena(sw, "landsat__a1.npz", lat0, lon0, 30), fecha_utc="2026-11-21T14:30:00Z")}}
    s2["a2"] = {"busqueda_ok": True, "escenas": {"S2_a2": dict(_escena(sw, "s2__a2.npz", *lejos, 20, True), fecha_utc="2026-11-20T14:40:00Z")}}
    s2["a3"] = {"busqueda_ok": True, "escenas": {"S2_a3": dict(_escena(sw, "s2__a3.npz", float(ol["lat"]), float(ol["lon"]), 20, True), fecha_utc="2026-11-20T14:40:00Z")}}
    s2["a4"] = {"busqueda_ok": True, "escenas": {"S2_a4": dict(_escena(sw, "s2__a4.npz", lat0, lon0, 20, False, 0.6), fecha_utc="2026-11-20T14:40:00Z")}}
    s2["a5"] = {"busqueda_ok": True, "escenas": {"S2_a5": dict(_escena(sw, "s2__a5.npz", lat0, lon0, 20, False), fecha_utc="2026-11-22T14:40:00Z")}}
    chillan = []
    ch = CAT["NevadosDeChillan"]
    for i in range(5):
        pid = f"c{i:04d}"
        s2[pid] = {"busqueda_ok": True, "escenas": {f"S2_{pid}": dict(_escena(sw, f"s2__{pid}.npz", float(ch["lat"]), float(ch["lon"]), 20, True), fecha_utc="2026-11-20T14:40:00Z")}}
        chillan.append({"id": pid, "volcan": "NevadosDeChillan", "sensor": "VIIRS_NOAA20", "datetime_utc": "2026-11-20 18:00",
                        "vrp_mw": 5.0, "lat": float(ch["lat"]), "lon": float(ch["lon"])})
    (sw / "indice_s2_0.json").write_text(json.dumps(s2), encoding="utf-8")
    (sw / "indice_landsat_0.json").write_text(json.dumps(ls), encoding="utf-8")
    alertas = [{"id": i, "volcan": "SanPedro", "semana": "W1", "sensor": "VIIRS_NOAA21", "datetime_utc": "2026-11-20 18:18",
                "vrp_mw": 0.8, "lat": la, "lon": lo, "dist_km": 0.0, "estrato": e, "terra": False} for i, la, lo, e in al]
    (tmp_path / "alertas_diurnas.json").write_text(json.dumps({"alertas_diurnas": alertas, "chillan_alertas_publicadas": chillan,
                                                               "control_chillan": {"pasa": True}}), encoding="utf-8")
    r = subprocess.run([sys.executable, "-I", str(T3), str(RAIZ)], cwd=tmp_path, capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads((tmp_path / "juicio.json").read_text(encoding="utf-8"))


def test_etiquetas_y_regla(tmp_path):
    j = _correr(tmp_path)
    et = {a["id"]: (a["etiqueta"], a["causa_sin_dato"]) for a in j["alertas"]}
    assert et["a0"] == ("CONFIRMADA", None)           # píxel caliente en el disco
    assert et["a1"] == ("FALSA", None)                # Landsat 30 m, disco entero y despejado: limpio
    assert et["a2"] == ("CONF_OTRA", None)            # lejana con calor, a más de 3 km de todo volcán
    assert et["a3"] == ("CONF_VOLC", None)            # lejana con calor en el centro de otro volcán del catálogo
    assert et["a4"] == ("SIN DATO", "nube_o_borde")   # 60 % de la caja válida: el disco no llega a 95 %
    assert et["a5"] == ("SIN DATO", "sin_escena")     # escena dos días después: no cuenta
    assert j["J_ch"] == 5 and j["sensibilidad"] == 1.0
    assert j["regla"] == "R3"                         # 2 cercanas juzgadas, menos de 5
