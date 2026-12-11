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
        return [i if isinstance(i, dict) else {"id_escena": i} for i in self.items]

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


def test_falla_de_lectura_no_detiene_se_cuenta_y_queda_como_sin_dato(tmp_path):
    # POR QUÉ (verificador de #1265, H9): si la escena que falla no se registra, al salir de la ventana desaparece sin
    # rastro. Se registra como «sin dato» con el motivo (sin URL) y se sigue reintentando mientras esté en la ventana.
    otro = "S2C_MSIL1C_20261205T143741_N0513_R096_T19KFQ_20261205T161637"
    lector = LectorFalso([{"id_escena": otro, "fecha_utc": "2026-12-05T14:50:00Z", "plataforma": "Sentinel-2C"},
                          S2_ID], falla_leer=[otro])
    res = C.correr(lector, [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    assert res["fallas"] == 1 and res["nuevas"] == 1
    esc = {e["id_escena"]: e for e in R.cargar("Lascar", base=tmp_path)["escenas"]}
    assert set(esc) == {otro, S2_ID}
    assert esc[otro]["piso_a"] is None and "<url>" in esc[otro]["error"] and "https://" not in esc[otro]["error"]
    assert esc[otro]["fecha_utc"] == "2026-12-05T14:50:00Z"
    assert not R.ya_registrada(R.cargar("Lascar", base=tmp_path), otro)  # se reintenta
    # al día siguiente se lee bien: el sin dato se reemplaza por el dato
    lector2 = LectorFalso([otro])
    C.correr(lector2, [VOLCAN], "2026-12-01", "2026-12-10", base=tmp_path, ahora="2026-12-11T04:40:00Z")
    esc = {e["id_escena"]: e for e in R.cargar("Lascar", base=tmp_path)["escenas"]}
    assert esc[otro]["piso_a"] is not None and esc[otro]["error"] is None


def test_metadato_s2_moderno_sin_offset_queda_como_escena_sin_dato(tmp_path):
    """R15FAC-111: fallar en voz alta es una escena con `error` y el flujo en rojo, no una corrida caída."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from swir.lector_s2 import parsear_metadato_producto
    from test_swir_lectores_s216 import _xml_producto

    class LectorTruncado(LectorFalso):
        def leer(self, item, volcan):
            if item["id_escena"] == S2_ID:
                parsear_metadato_producto(_xml_producto(offset=None, baseline="05.13"))
            return super().leer(item, volcan)

    lector = LectorTruncado([S2_ID, L8_T1], {L8_T1: _escena(L8_T1, sensor="OLI")})
    res = C.correr(lector, [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    assert res["fallas"] == 1 and res["nuevas"] == 1  # la otra escena sí se procesa
    esc = {e["id_escena"]: e for e in R.cargar("Lascar", base=tmp_path)["escenas"]}
    assert esc[S2_ID]["piso_a"] is None and "RADIO_ADD_OFFSET" in esc[S2_ID]["error"]
    assert esc[L8_T1]["error"] is None and esc[L8_T1]["piso_a"] is not None


def test_falla_de_lectura_landsat_sin_hora_usa_la_fecha_del_id(tmp_path):
    lector = LectorFalso([{"id_escena": L8_T1, "fecha": "20261204", "plataforma": "Landsat-9", "sensor": "OLI",
                           "nivel": "L1TP", "categoria": "T1"}], falla_leer=[L8_T1])
    C.correr(lector, [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    (e,) = R.cargar("Lascar", base=tmp_path)["escenas"]
    assert e["fecha_utc"].startswith("2026-12-04T") and e["sensor"] == "OLI" and e["piso_a"] is None


def test_archivo_corrupto_de_un_volcan_no_detiene_a_los_demas(tmp_path):
    # POR QUÉ (verificador de #1265, H3): un JSON dañado de un volcán abortaba la corrida entera.
    isluga = {"nombre": "Isluga", "lat": -19.15, "lon": -68.83, "semilado_km": 5}
    (tmp_path / "Isluga").mkdir()
    (tmp_path / "Isluga" / "escenas.json").write_text("{roto", encoding="utf-8")
    res = C.correr(LectorFalso([S2_ID]), [isluga, VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path,
                   ahora="2026-12-10T04:40:00Z")
    assert res["fallas"] == 1 and res["nuevas"] == 1
    assert (tmp_path / "Isluga" / "escenas.json").read_text(encoding="utf-8") == "{roto"  # no se pisa


def test_cero_escenas_en_todos_los_volcanes_es_falla(tmp_path):
    # POR QUÉ (verificador de #1265, H5): con revisita de días, una ventana sin ninguna escena en ningún volcán es un
    # catálogo caído o una búsqueda rota, no «no hubo nada»; el flujo no puede quedar verde.
    res = C.correr(LectorFalso([]), [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    assert res["fallas"] == 1 and "ninguna escena" in " ".join(res["mensajes"])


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


def test_produccion_no_enciende_el_descarte_de_planck(tmp_path, monkeypatch):
    # S217 (verificador de conjunto de la capa SWIR, H1): la prueba de Planck del piso B marca y no descarta, porque
    # sobre fondo nevado descartaba calor real (re-verificación de #1261). El descarte existe como parámetro apagado;
    # esta prueba fija que el flujo diario no lo encienda (antes, `descartar_planck=True` en swir/correr.py
    # sobrevivía a las 63 pruebas del piso B y del orquestador).
    llamadas = []
    medir_real = C.detector_piso_b.medir

    def espia(*args, **kwargs):
        llamadas.append(kwargs)
        return medir_real(*args, **kwargs)

    monkeypatch.setattr(C.detector_piso_b, "medir", espia)
    C.correr(LectorFalso([S2_ID]), [VOLCAN], "2026-12-01", "2026-12-09", base=tmp_path, ahora="2026-12-10T04:40:00Z")
    assert len(llamadas) == 1, "control: el piso B tiene que haberse medido una vez"
    assert not llamadas[0].get("descartar_planck", False)


# ---------------------------------------------------------------------------------------------------- S217, ronda 14
# POR QUÉ (R14FAB-104, decisión 3 del acta de la ronda 14): con 1 a 12 píxeles nublados de 251.001 válidos, redondear
# la fracción de nube a 4 decimales daba 0,0 y la página rotulaba el cero como «despejado» («miramos y no hay calor»).
# Con nube encima la verdad es «no se pudo descartar»: una fracción mayor que cero nunca se publica como cero.

def _calidad_con(n_nube, lado=501):
    valido = np.ones((lado, lado), bool)
    nube = np.zeros((lado, lado), bool)
    nube.flat[:n_nube] = True
    z = np.zeros((lado, lado), bool)
    esc = SimpleNamespace(valido=valido, nube=nube, saturado_nir=z, saturado_swir1=z, saturado_swir2=z,
                          meta={"metodo_nube": "prueba"})
    return C._calidad(esc)


@pytest.mark.parametrize("n_nube", [1, 2, 6, 12])
def test_fraccion_de_nube_chica_no_se_redondea_a_cero(n_nube):
    c = _calidad_con(n_nube)
    assert c["pix_validos"] == 251001
    assert c["frac_nube_caja"] > 0
    # redondeo hacia arriba a 4 decimales: una caja con nube nunca dice menos nube de la que tiene
    assert c["frac_nube_caja"] == 0.0001


def test_fraccion_de_nube_se_redondea_hacia_arriba_y_cero_sigue_siendo_cero():
    assert _calidad_con(0)["frac_nube_caja"] == 0.0
    # 13 / 251001 = 0,0000518: el redondeo común daba 0,0001; hacia arriba también
    assert _calidad_con(13)["frac_nube_caja"] == 0.0001
    # 26 / 251001 = 0,000103...: hacia arriba 0,0002 (el redondeo común daba 0,0001)
    assert _calidad_con(26)["frac_nube_caja"] == 0.0002
    # una fracción exacta no sube: 1 de 4 es 0,25
    assert _calidad_con(1, lado=2)["frac_nube_caja"] == 0.25
    assert _calidad_con(4, lado=2)["frac_nube_caja"] == 1.0


# POR QUÉ (R14FAB-105, decisión 4 del acta de la ronda 14; Nicolás, 2026-12-10: «sí, el cirro cuenta como nube»): el
# rótulo de la caja cuenta el cirro como nube, pero el piso B sigue midiendo con la máscara de antes (en Landsat, sólo
# la nube del bit 3). Si la escena trae `nube_rotulo`, la calidad la usa; el piso B no la lee.

def test_rotulo_cuenta_nube_rotulo_y_el_piso_b_no_la_lee(tmp_path):
    e0 = _escena(L8_T1, caliente=False, sensor="OLI")
    cirro = np.zeros_like(e0.valido)
    cirro[0, 0:3] = True
    e1 = _escena(L8_T1, caliente=False, sensor="OLI")
    e1.nube_rotulo = cirro
    r0, r1 = C.procesar(e0, VOLCAN), C.procesar(e1, VOLCAN)
    assert r0["calidad"]["frac_nube_caja"] == 0.0
    assert r1["calidad"]["frac_nube_caja"] == 0.0069  # 3 / 441 = 0,00680..., hacia arriba
    assert r1["piso_b"] == r0["piso_b"]  # el piso B no cambia
    assert "nube" not in r1["piso_b"]["advertencias"]


def test_sin_nube_rotulo_la_calidad_usa_la_nube():
    e = _escena(S2_ID, caliente=False)
    e.nube[0, 0] = True
    assert C.procesar(e, VOLCAN)["calidad"]["frac_nube_caja"] == 0.0023  # 1 / 441 = 0,00227
