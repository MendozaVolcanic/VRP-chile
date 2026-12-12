# -*- coding: utf-8 -*-
"""Prueba sintética de la vara y de las reglas de t3_juzgar.py (preregistro S220, secciones 5.2, 5.4 y 7).

POR QUÉ: la vara de S219 contaba el área del disco con píxel fijo de 20 m (Sentinel-2). Con Landsat (30 m) un disco
entero y despejado daría 44 % de dato válido y nunca quedaría limpio: toda alerta mirada sólo por Landsat saldría SIN
DATO en vez de FALSA. Esta prueba arma escenas sintéticas (máscaras como las que guarda t5_swir_puntos.py), corre
t3_juzgar.py como proceso aparte y exige cada etiqueta (CONFIRMADA, FALSA con Landsat, CONF_VOLC y CONF_OTRA en
lejanas, SIN DATO por borde, por nube y por fecha) y cada regla en su escenario: R0 (control de Chillán que no pasa),
R1 (vara insensible), R3, R4, R5, R6 y la prueba de fragilidad (SIN DATO por nube contadas como FALSAS cambian la
regla). El verificador de #1306 encontró que las reglas distintas de R3 no tenían prueba.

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
SP = (float(CAT["SanPedro"]["lat"]), float(CAT["SanPedro"]["lon"]))
OL = (float(CAT["Ollague"]["lat"]), float(CAT["Ollague"]["lon"]))
CH = (float(CAT["NevadosDeChillan"]["lat"]), float(CAT["NevadosDeChillan"]["lon"]))


def _km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


# Lejana lejos de todo volcán del catálogo: un punto a 15 km al este u oeste de San Pedro que lo cumpla.
LEJOS = next((SP[0], SP[1] + s * 15 / 103.0) for s in (1, -1)
             if min(_km(float(v["lat"]), float(v["lon"]), SP[0], SP[1] + s * 15 / 103.0) for v in CAT.values()) > 6)


def _escena(carpeta, nombre, pos, px=20, hot=False, frac_valida=1.0, nube_derecha=0.0):
    """Caja de 4 km de semilado centrada en pos, píxel px; válida en la fracción izquierda de las columnas y con nube
    en la fracción derecha."""
    x, y = Transformer.from_crs("EPSG:4326", CRS, always_xy=True).transform(pos[1], pos[0])
    n = int(round(8000 / px))
    valido = np.zeros((n, n), bool)
    valido[:, : int(round(n * frac_valida))] = True
    nube = np.zeros((n, n), bool)
    if nube_derecha:
        nube[:, n - int(round(n * nube_derecha)):] = True
    caliente = np.zeros((n, n), bool)
    if hot:
        caliente[n // 2, n // 2] = True
    np.savez_compressed(carpeta / nombre, valido=valido, caliente=caliente, nube=nube,
                        transform=np.array([x - 4000, px, 0.0, y + 4000, 0.0, -px]))
    return {"ok": True, "crs": CRS, "npz": nombre, "con_nube": True, "pixel_m": px}


def _caso(tmp_path, alertas, chillan=None, control=True):
    """alertas: lista de (id, estrato, pos, escena) con escena = None (sin escena) o dict de _escena más 'sensor' y
    'fecha'. chillan: lista igual para las alertas publicadas de Chillán (por defecto 5 confirmadas)."""
    sw = tmp_path / "swir"
    sw.mkdir()
    if chillan is None:
        chillan = [(f"c{i}", None, CH, {"hot": True}) for i in range(5)]
    idx = {"s2": {}, "landsat": {}}

    def registrar(pid, pos, esc):
        if esc is None:
            idx["s2"][pid] = {"busqueda_ok": True, "escenas": {}}
            return
        esc = dict(esc)
        sensor = esc.pop("sensor", "s2")
        fecha = esc.pop("fecha", "2026-11-20T14:40:00Z")
        reg = dict(_escena(sw, f"{sensor}__{pid}.npz", pos, **esc), fecha_utc=fecha)
        idx[sensor][pid] = {"busqueda_ok": True, "escenas": {f"E_{pid}": reg}}

    for pid, _, pos, esc in alertas + chillan:
        registrar(pid, pos, esc)
    for s, d in idx.items():
        (sw / f"indice_{s}_0.json").write_text(json.dumps(d), encoding="utf-8")
    al = [{"id": pid, "volcan": "SanPedro", "semana": "W1", "sensor": "VIIRS_NOAA21", "datetime_utc": "2026-11-20 18:18",
           "vrp_mw": 0.8, "lat": pos[0], "lon": pos[1], "dist_km": 0.0, "estrato": e, "terra": False}
          for pid, e, pos, _ in alertas]
    ch = [{"id": pid, "volcan": "NevadosDeChillan", "sensor": "VIIRS_NOAA20", "datetime_utc": "2026-11-20 18:00",
           "vrp_mw": 5.0, "lat": pos[0], "lon": pos[1]} for pid, _, pos, _ in chillan]
    (tmp_path / "alertas_diurnas.json").write_text(json.dumps({"alertas_diurnas": al, "chillan_alertas_publicadas": ch,
                                                               "control_chillan": {"pasa": control}}), encoding="utf-8")
    r = subprocess.run([sys.executable, "-I", str(T3), str(RAIZ)], cwd=tmp_path, capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads((tmp_path / "juicio.json").read_text(encoding="utf-8"))


def _n(prefijo, k, estrato, pos, esc):
    return [(f"{prefijo}{i}", estrato, pos, esc) for i in range(k)]


CONF = {"hot": True}
LIMPIA = {}
NUBLADA = {"nube_derecha": 0.5}   # disco entero válido, la mitad con nube: no limpio con MAX_NUBE 0,10


def test_etiquetas_y_regla_r3(tmp_path):
    j = _caso(tmp_path, [
        ("a0", "CERCANA", SP, CONF),
        ("a1", "CERCANA", SP, {"sensor": "landsat", "px": 30, "fecha": "2026-11-21T14:30:00Z"}),
        ("a2", "LEJANA", LEJOS, CONF),
        ("a3", "LEJANA", OL, CONF),
        ("a4", "CERCANA", SP, {"frac_valida": 0.6}),
        ("a5", "CERCANA", SP, {"fecha": "2026-11-22T14:40:00Z"}),
        ("a6", "CERCANA", SP, NUBLADA),
        ("a7", "CERCANA", SP, None),
    ])
    et = {a["id"]: (a["etiqueta"], a["causa_sin_dato"]) for a in j["alertas"]}
    assert et["a0"] == ("CONFIRMADA", None)           # píxel caliente en el disco
    assert et["a1"] == ("FALSA", None)                # Landsat 30 m, disco entero y despejado: limpio
    assert et["a2"] == ("CONF_OTRA", None)            # lejana con calor, a más de 3 km de todo volcán
    assert et["a3"] == ("CONF_VOLC", None)            # lejana con calor en el centro de otro volcán del catálogo
    assert et["a4"] == ("SIN DATO", "nube_o_borde")   # 60 % de la caja válida: el disco no llega a 95 %
    assert et["a5"] == ("SIN DATO", "sin_escena")     # escena dos días después: no cuenta
    assert et["a6"] == ("SIN DATO", "nube_o_borde")   # disco con más de 10 % de nube
    assert et["a7"] == ("SIN DATO", "sin_escena")
    assert j["J_ch"] == 5 and j["sensibilidad"] == 1.0
    assert j["regla"] == "R3"                         # 2 cercanas juzgadas, menos de 5


def test_r0_control_que_no_pasa(tmp_path):
    j = _caso(tmp_path, _n("n", 5, "CERCANA", SP, CONF), control=False)
    assert j["regla"] == "R0"


def test_r1_vara_insensible(tmp_path):
    j = _caso(tmp_path, _n("n", 5, "CERCANA", SP, CONF), chillan=_n("c", 5, None, CH, LIMPIA))
    assert j["sensibilidad"] == 0.0 and j["regla"] == "R1"


def test_r4_cercanas_mayoria_falsas(tmp_path):
    j = _caso(tmp_path, _n("n", 2, "CERCANA", SP, CONF) + _n("f", 3, "CERCANA", SP, LIMPIA))
    assert j["estadisticos"]["pn"] == 0.4 and j["regla"] == "R4"


def test_r5_cercanas_y_lejanas_pasan(tmp_path):
    j = _caso(tmp_path, _n("n", 3, "CERCANA", SP, CONF) + _n("f", 2, "CERCANA", SP, LIMPIA)
              + _n("v", 5, "LEJANA", OL, CONF))
    assert j["regla"] == "R5"


def test_r6_lejanas_que_no_pasan(tmp_path):
    j = _caso(tmp_path, _n("n", 3, "CERCANA", SP, CONF) + _n("f", 2, "CERCANA", SP, LIMPIA)
              + _n("o", 5, "LEJANA", LEJOS, CONF))
    assert j["estadisticos"]["Co"] == 5 and j["regla"] == "R6"


def test_fragilidad_cambia_la_regla(tmp_path):
    # Base: 3 confirmadas y 2 falsas cercanas (pn 0,6) más 5 lejanas volcánicas: R5. Con las 2 cercanas nubladas
    # contadas como FALSAS, pn = 3/7: R4. La recomendación debe salir frágil.
    j = _caso(tmp_path, _n("n", 3, "CERCANA", SP, CONF) + _n("f", 2, "CERCANA", SP, LIMPIA)
              + _n("u", 2, "CERCANA", SP, NUBLADA) + _n("v", 5, "LEJANA", OL, CONF))
    assert j["regla"] == "R5" and j["regla_fragilidad"] == "R4"
