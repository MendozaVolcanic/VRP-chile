"""Orquestador diario de la capa SWIR (`swir/correr.py`, S216), probado con un lector falso y sin red.

POR QUÉ. El workflow diario es la única pieza que junta lectores, piso A, piso B y registro. Lo que tiene que
garantizar: (1) incremental (no vuelve a bajar lo que ya está), (2) una falla de red en una escena o un volcán no
borra lo que ya estaba ni detiene a los demás, pero el proceso termina con código distinto de 0 para que el workflow
falle en voz alta, (3) el piso B parte de la máscara final del piso A (divergencia declarada de Layana 2020), y (4)
ningún mensaje de error que se publique lleva una URL (las de USGS vienen firmadas).
"""
import json
from types import SimpleNamespace

import numpy as np
import pytest

from swir import correr as C
from swir import registro as R

VOLCAN = {"nombre": "Lascar", "lat": -23.369, "lon": -67.732, "semilado_km": 5}
S2_ID = "S2C_MSIL1C_20261208T143741_N0513_R096_T19KFQ_20261208T161637"
L8_RT = "LC09_L1TP_233076_20261204_20261205_02_RT"
L8_T1 = "LC09_L1TP_233076_20261204_20261215_02_T1"


def _escena(id_escena, caliente=True, sin_validos=False, sensor="MSI"):
    n = 21
    nir = np.full((n, n), 0.15, dtype=np.float32)
    s1 = np.full((n, n), 0.15, dtype=np.float32)
    s2 = np.full((n, n), 0.14, dtype=np.float32)
    if caliente:  # un píxel que cumple α (Massimetti 2020, Ec. 1): ρ12/ρ11 >= 1,4, ρ12/ρ8a >= 1,2, ρ12 >= 0,15
        s2[10, 10], s1[10, 10], nir[10, 10] = 0.40, 0.20, 0.15
    valido = np.zeros((n, n), bool) if sin_validos else np.ones((n, n), bool)
    landsat = sensor == "OLI"
    rad = lambda r: r * 80.0
    return SimpleNamespace(
        id_escena=id_escena, plataforma="Landsat-9" if landsat else "Sentinel-2C", sensor=sensor,
        fuente="usgs-m2m" if landsat else "earth-search", nivel="L1TP" if landsat else "L1C",
        categoria=id_escena.rsplit("_", 1)[-1] if landsat else None,
        fecha_utc="2026-12-08T14:37:41Z", volcan="Lascar", crs="EPSG:32719",
        transform=(600000.0, 20.0, 0.0, 7420000.0, 0.0, -20.0), pixel_m=30.0 if landsat else 20.0,
        nir=nir, swir1=s1, swir2=s2, rad_nir=rad(nir), rad_swir1=rad(s1), rad_swir2=rad(s2),
        tir_rad=None, tir_tb_k=None,
        saturado_nir=np.zeros((n, n), bool), saturado_swir1=np.zeros((n, n), bool),
        saturado_swir2=np.zeros((n, n), bool), nube=np.zeros((n, n), bool), valido=valido,
        meta={"metodo_nube": "prueba"},
        pixel_a_latlon=lambda f, c: (-23.369 - 0.0002 * (float(f) - 10), -67.732 + 0.0002 * (float(c) - 10)))


class LectorFalso:
    def __init__(self, items, escenas=None, falla_buscar=False, falla_leer=()):
        self.items, self.escenas = items, escenas or {}
        self.falla_buscar, self.falla_leer = falla_buscar, set(falla_leer)
        self.leidas = []

    def buscar(self, volcan, desde, hasta):
        if self.falla_buscar:
            raise ConnectionError("https://m2m.cr.usgs.gov/api?token=SECRETO timeout")
        return [{"id_escena": i} for i in self.items]

    def leer(self, item, volcan):
        self.leidas.append(item["id_escena"])
        if item["id_escena"] in self.falla_leer:
            raise OSError("no se pudo leer https://ers.cr.usgs.gov/descarga?firma=XYZ")
        return self.escenas.get(item["id_escena"]) or _escena(item["id_escena"])


def test_registra_escena_con_piso_a_y_piso_b(tmp_path):
    lector = LectorFalso([S2_ID])
    res = C.correr(lector, [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    assert res["nuevas"] == 1 and res["fallas"] == 0
    doc = R.cargar("Lascar", base=tmp_path)
    (e,) = doc["escenas"]
    assert e["id_escena"] == S2_ID and e["error"] is None
    assert e["piso_a"]["n_pix_alerta"] == 1
    assert e["piso_b"]["experimental"] is True and e["piso_b"]["rotulo"] == "No es MIROVA"
    assert e["piso_b"]["mascara_partida"] == "piso_a"
    # el piso B mide sobre los píxeles finales del piso A, con el resto de la caja como fondo
    assert e["piso_b"]["swir2"]["n_pix"] == 1 and e["piso_b"]["swir2"]["mu"] is not None
    assert "sin_fondo" not in e["piso_b"]["advertencias"]
    assert e["caja"] == {"crs": "EPSG:32719", "semilado_km": 5, "centro_lat": -23.369, "centro_lon": -67.732}
    assert e["calidad"]["pix_total"] == 441 and e["calidad"]["pix_validos"] == 441
    assert e["calidad"]["frac_nube_caja"] == 0.0 and e["calidad"]["metodo_nube"] == "prueba"
    assert doc["generado_utc"] == "2026-12-10T04:40:00Z"


def test_escena_fria_queda_con_cero_no_con_none(tmp_path):
    lector = LectorFalso([S2_ID], {S2_ID: _escena(S2_ID, caliente=False)})
    C.correr(lector, [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    (e,) = R.cargar("Lascar", base=tmp_path)["escenas"]
    assert e["piso_a"]["n_pix_alerta"] == 0 and e["error"] is None


def test_caja_sin_datos_validos_es_sin_dato_con_error(tmp_path):
    lector = LectorFalso([S2_ID], {S2_ID: _escena(S2_ID, sin_validos=True)})
    C.correr(lector, [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    (e,) = R.cargar("Lascar", base=tmp_path)["escenas"]
    assert e["piso_a"] is None and e["piso_b"] is None and e["error"]


def test_incremental_no_vuelve_a_leer(tmp_path):
    C.correr(LectorFalso([S2_ID]), [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    lector = LectorFalso([S2_ID])
    res = C.correr(lector, [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-11T04:40:00Z")
    assert lector.leidas == [] and res["nuevas"] == 0
    # sin cambios no se reescribe el archivo (el commit diario queda vacío)
    assert R.cargar("Lascar", base=tmp_path)["generado_utc"] == "2026-12-10T04:40:00Z"


def test_t1_reemplaza_a_la_rt_ya_registrada(tmp_path):
    esc_rt = _escena(L8_RT, sensor="OLI")
    C.correr(LectorFalso([L8_RT], {L8_RT: esc_rt}), [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path,
             ahora="2026-12-10T04:40:00Z")
    lector = LectorFalso([L8_RT, L8_T1], {L8_T1: _escena(L8_T1, sensor="OLI")})
    C.correr(lector, [VOLCAN], "2026-12-01", "2026-12-20", base=tmp_path, ahora="2026-12-21T04:40:00Z")
    assert lector.leidas == [L8_T1]
    assert [e["id_escena"] for e in R.cargar("Lascar", base=tmp_path)["escenas"]] == [L8_T1]


def test_falla_de_lectura_no_detiene_y_se_cuenta(tmp_path):
    otro = "S2C_MSIL1C_20261205T143741_N0513_R096_T19KFQ_20261205T161637"
    lector = LectorFalso([otro, S2_ID], falla_leer=[otro])
    res = C.correr(lector, [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    assert res["fallas"] == 1 and res["nuevas"] == 1
    ids = [e["id_escena"] for e in R.cargar("Lascar", base=tmp_path)["escenas"]]
    assert ids == [S2_ID]  # la que falló no se registra: se reintenta mañana


def test_falla_de_busqueda_en_un_volcan_no_detiene_a_los_demas(tmp_path):
    class PorVolcan(LectorFalso):
        def buscar(self, volcan, desde, hasta):
            if volcan["nombre"] == "Isluga":
                raise ConnectionError("caido")
            return super().buscar(volcan, desde, hasta)
    isluga = {"nombre": "Isluga", "lat": -19.15, "lon": -68.83, "semilado_km": 5}
    res = C.correr(PorVolcan([S2_ID]), [isluga, VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path,
                   ahora="2026-12-10T04:40:00Z")
    assert res["fallas"] == 1 and res["nuevas"] == 1
    assert not (tmp_path / "Isluga" / "escenas.json").exists()


def test_los_mensajes_no_llevan_urls_ni_tokens(tmp_path, capsys):
    lector = LectorFalso([S2_ID], falla_leer=[S2_ID])
    res = C.correr(lector, [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    res2 = C.correr(LectorFalso([], falla_buscar=True), [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path,
                    ahora="2026-12-10T04:40:00Z")
    salida = capsys.readouterr()
    todo = salida.out + salida.err + json.dumps(res) + json.dumps(res2)
    assert "https://" not in todo and "SECRETO" not in todo and "firma=" not in todo
    assert "<url>" in todo


def test_main_devuelve_1_si_hubo_fallas(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "_lector", lambda sensor: LectorFalso([S2_ID], falla_leer=[S2_ID]))
    monkeypatch.setattr(C, "_volcanes", lambda nombre=None: [VOLCAN])
    assert C.main(["--sensor", "s2", "--dias", "3", "--base", str(tmp_path)]) == 1
    monkeypatch.setattr(C, "_lector", lambda sensor: LectorFalso([S2_ID]))
    assert C.main(["--sensor", "s2", "--dias", "3", "--base", str(tmp_path)]) == 0


def test_ventana_de_dias():
    assert C.ventana(10, hoy="2026-12-10") == ("2026-11-30", "2026-12-10")
    with pytest.raises(ValueError):
        C.ventana(0, hoy="2026-12-10")
