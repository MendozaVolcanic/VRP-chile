# -*- coding: utf-8 -*-
"""S220: una escena registrada con otra caja se vuelve a procesar con la caja de hoy.

POR QUÉ. El registro de la capa SWIR salta toda escena ya registrada con dato (`registro.ya_registrada`). Cuando la
caja de un volcán cambia (Cordón Caulle pasó a centrarse en el cráter de 2011 en #1309), las escenas viejas quedaban
para siempre con la caja anterior y la serie mezclaba dos cajas que no se comparan. Reproceso de las 14 escenas de
Cordón Caulle aprobado por Nicolás el 2026-12-12. Regla: si la caja guardada (centro y semilado; la grilla UTM no,
porque dos filas WRS de la misma toma la cambian) no es la que hoy arma swir/volcanes.py, la escena cuenta como no
registrada y la nueva reemplaza a la vieja. Una escena con la caja de hoy se sigue saltando, así que los otros
volcanes no se tocan.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría sin el arreglo? La escena de caja vieja se saltaba y no se leía:
las pruebas exigen que se lea y que quede la nueva. (2) ¿Y si reprocesara todo? Se exige que la escena con la caja de
hoy no se lea y que una versión más vieja (RT) no pise a una más nueva (T1) aunque tenga la caja nueva.
"""
from types import SimpleNamespace

import numpy as np

from swir import correr as C
from swir import registro as R

S2 = "S2B_MSIL1C_20261130T142719_N0513_R053_T19GBR_20261130T174233"
L8_RT = "LC08_L1TP_232088_20261205_20261205_02_RT"
L8_T1 = "LC08_L1TP_232088_20261205_20261215_02_T1"
VIEJA = {"centro_lat": -40.59, "centro_lon": -72.117, "semilado_km": 5}
NUEVA = {"centro_lat": -40.525499, "centro_lon": -72.146137, "semilado_km": 5}
VOLCAN = {"nombre": "PuyehueCordonCaulle", "lat": NUEVA["centro_lat"], "lon": NUEVA["centro_lon"], "semilado_km": 5}


def _reg(id_escena, caja, n=0):
    landsat = id_escena.startswith("LC")
    return {
        "id_escena": id_escena, "plataforma": "Landsat-8" if landsat else "Sentinel-2B",
        "sensor": "OLI" if landsat else "MSI", "fuente": "usgs-m2m" if landsat else "earth-search",
        "nivel": "L1TP" if landsat else "L1C", "categoria": id_escena.rsplit("_", 1)[-1] if landsat else None,
        "fecha_utc": "2026-11-30T14:44:11Z", "pixel_m": 30 if landsat else 20,
        "caja": {"crs": "EPSG:32719", **caja},
        "calidad": {"pix_total": 100, "pix_validos": 100, "pix_saturados": 0, "frac_nube_caja": 0.0, "metodo_nube": None},
        "piso_a": {"metodo": "massimetti2020", "version": 1, "n_pix_paso1": n, "n_pix_alerta": n,
                   "n_cumulos": 1 if n else 0, "pixeles": []},
        "piso_b": None, "error": None,
    }


def test_ya_registrada_con_otra_caja_pide_reproceso_y_con_la_misma_no():
    doc = {"escenas": [_reg(S2, VIEJA)]}
    assert R.ya_registrada(doc, S2)  # sin caja de referencia, como antes
    assert not R.ya_registrada(doc, S2, caja=NUEVA)
    assert R.ya_registrada(doc, S2, caja=VIEJA)
    # la grilla UTM no cuenta (otra fila WRS de la misma toma cambia el CRS, no la caja)
    assert R.ya_registrada({"escenas": [_reg(S2, NUEVA) | {"caja": {"crs": "EPSG:32718", **NUEVA}}]}, S2, caja=NUEVA)
    # el semilado sí cuenta
    assert not R.ya_registrada(doc, S2, caja=VIEJA | {"semilado_km": 6})


def test_version_vieja_no_se_reprocesa_contra_una_mas_nueva_de_otra_caja():
    doc = {"escenas": [_reg(L8_T1, VIEJA)]}
    assert R.ya_registrada(doc, L8_RT, caja=NUEVA)      # la RT no vale la pena: la T1 se reprocesa igual
    assert not R.ya_registrada(doc, L8_T1, caja=NUEVA)


def test_agregar_reemplaza_la_escena_de_otra_caja_y_no_pisa_una_version_mas_nueva():
    doc = {"escenas": [_reg(S2, VIEJA, n=0)]}
    assert R.agregar(doc, _reg(S2, NUEVA, n=4))
    assert len(doc["escenas"]) == 1 and doc["escenas"][0]["caja"]["centro_lat"] == NUEVA["centro_lat"]
    assert doc["escenas"][0]["piso_a"]["n_pix_alerta"] == 4
    # con la misma caja y la misma versión, nada cambia (como antes)
    assert not R.agregar(doc, _reg(S2, NUEVA, n=9))
    # una RT con la caja nueva no pisa una T1 con la caja vieja
    doc2 = {"escenas": [_reg(L8_T1, VIEJA)]}
    assert not R.agregar(doc2, _reg(L8_RT, NUEVA)) and doc2["escenas"][0]["id_escena"] == L8_T1
    # una falla de lectura (sin dato) no borra el dato viejo aunque tenga otra caja
    falla = _reg(S2, NUEVA) | {"piso_a": None, "error": "no se pudo leer"}
    doc3 = {"escenas": [_reg(S2, VIEJA, n=2)]}
    assert not R.agregar(doc3, falla) and doc3["escenas"][0]["piso_a"]["n_pix_alerta"] == 2


def _escena(id_escena):
    n = 21
    z = np.full((n, n), 0.15, dtype=np.float32)
    return SimpleNamespace(
        id_escena=id_escena, plataforma="Sentinel-2B", sensor="MSI", fuente="earth-search", nivel="L1C",
        categoria=None, fecha_utc="2026-11-30T14:44:11Z", volcan=VOLCAN["nombre"], crs="EPSG:32719",
        transform=(200000.0, 20.0, 0.0, 5520000.0, 0.0, -20.0), pixel_m=20.0, nir=z, swir1=z, swir2=z * 0.9,
        rad_nir=z * 80, rad_swir1=z * 80, rad_swir2=z * 72, tir_rad=None, tir_tb_k=None,
        saturado_nir=np.zeros((n, n), bool), saturado_swir1=np.zeros((n, n), bool),
        saturado_swir2=np.zeros((n, n), bool), nube=np.zeros((n, n), bool), valido=np.ones((n, n), bool),
        meta={"metodo_nube": "prueba"}, pixel_a_latlon=lambda f, c: (VOLCAN["lat"], VOLCAN["lon"]))


class _Lector:
    def __init__(self, ids):
        self.ids, self.leidas = ids, []

    def buscar(self, volcan, desde, hasta):
        return [{"id_escena": i} for i in self.ids]

    def leer(self, item, volcan):
        self.leidas.append(item["id_escena"])
        return _escena(item["id_escena"])


def test_correr_reprocesa_la_escena_de_caja_vieja_y_salta_la_de_caja_nueva(tmp_path):
    otra = "S2B_MSIL1C_20261210T142719_N0513_R053_T19GBR_20261210T174232"
    doc = R.vacio(VOLCAN["nombre"])
    doc["escenas"] = [_reg(S2, VIEJA, n=0), _reg(otra, NUEVA, n=0) | {"fecha_utc": "2026-12-10T14:44:10Z"}]
    R.guardar(doc, base=tmp_path, generado_utc="2026-12-11T04:40:00Z")
    lector = _Lector([S2, otra])
    C.correr(lector, [VOLCAN], "2026-11-29", "2026-12-12", base=tmp_path, ahora="2026-12-12T12:00:00Z")
    assert lector.leidas == [S2]
    cajas = {e["id_escena"]: e["caja"] for e in R.cargar(VOLCAN["nombre"], base=tmp_path)["escenas"]}
    assert all(c["centro_lat"] == NUEVA["centro_lat"] and c["centro_lon"] == NUEVA["centro_lon"] for c in cajas.values())
    # segunda corrida: ya no queda nada que reprocesar
    lector2 = _Lector([S2, otra])
    C.correr(lector2, [VOLCAN], "2026-11-29", "2026-12-12", base=tmp_path, ahora="2026-12-12T13:00:00Z")
    assert lector2.leidas == []
