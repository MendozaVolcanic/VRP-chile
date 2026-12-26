# -*- coding: utf-8 -*-
"""S219: dos sesgos de lectura de la guardia K de MODIS (auditoría de lectura S218, hallazgos F1-304 y F1-306).

POR QUÉ FÍSICO.
- F1-304. El MxD021KM trae la posición de uno de cada 5 píxeles (líneas y frames 3, 8, 13... en base 1) y K la
  estiraba de extremo a extremo con `_interp_geo`, como si el primer punto fuera el píxel 0, y a través del borde de
  cada escaneo. Contra el MxD03 del mismo gránulo eso corre cada píxel 1,8 km de mediana y hasta 13 km en el borde
  del barrido (verificador VK de S218). La guardia vigila a producción comparando qué publica cada una; si ubica mal
  el cráter, puede cambiar de lado un foco que está cerca del radio interior. La vía de producción ya ubica con el
  MxD03: la guardia pasa a leer la misma posición (flag `enable_modis_geo_mxd03`, sólo en su perfil).
- F1-306. La banda 21 (ganancia baja) llega válida hasta el máximo de la escala del archivo (SI 32767, unos 514,5 K
  en los gránulos de Aqua medidos), y K dejaba sin dato todo píxel sobre un tope fijo de 500 K: en una erupción
  grande borraba justo el píxel más caliente y la guardia callaba. El tope pasa a salir del rango válido del propio
  archivo: lo que el archivo declara válido no se borra, y un valor fuera de su escala (un sentinela que escapara
  del filtro de `calibrate`) sigue borrado.

QUÉ CAMBIA EN PRODUCCIÓN. La vía no cambia: no pasa por el tope (devuelve antes) y lee la radiancia con
`read_modis_l1b`, cuyas bandas no cambian. Producción (perfil mirova_equivalent) sigue con `enable_modis_geo_mxd03`
apagado, así que su K de respaldo (pasadas sin grilla de MIROVA o con MxD03 ilegible) no cambia de posición. Pero el
tope nuevo vale en todo K, también en ese respaldo: un píxel cuya banda MIR de origen esté entre unos 499 y 514,5 K
(banda 21 con la 22 saturada), que antes quedaba sin dato, ahora entra. Hoy ningún record publicado de K está en ese
tramo (verificador de #1297, H1; medido en S219 sobre origin/main: 518 records MODIS de K en data/mirova_equivalent,
t_max_k máximo 286,55 K, 0 sobre 495 K).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline import process_modis as pm  # noqa: E402

WF = ROOT / ".github" / "workflows" / "_archive" / "guardia-k-modis.yml"
CLAT, CLON = -36.86, -71.38
N = 61
SPAN_KM = 30.0
T_FONDO = 275.0
T_TIR = 275.5
# Techo de la banda 21 como lo dan los gránulos Aqua medidos en S218 (SI 32767 con scale 0,0034669 y offset 2480,60
# da 105,0 W m-2 sr-1 um-1). En la prueba sólo importa que salga del dato y no de una constante del código.
TECHO_B21 = 105.0


def _escena(t_b21, techo_b21=TECHO_B21):
    """Fondo frío y un píxel del cráter con la banda 22 saturada (NaN, como la deja calibrate) y la banda 21 a
    `t_b21` K. La radiancia se fabrica con la λ de la banda 22 (la ventana es una; S157)."""
    rng = np.random.default_rng(7)
    lam22, lam31 = pm.BAND22_LAMBDA, pm.BAND31_LAMBDA
    t_mir = T_FONDO + rng.normal(0.0, 0.05, size=(N, N))
    rad = pm.bt_to_radiance(t_mir, lam22).astype(np.float32)
    band21, band22 = rad.copy(), rad.copy()
    band31 = pm.bt_to_radiance(np.full((N, N), T_TIR), lam31).astype(np.float32)
    c = N // 2
    p = (c, c)
    band21[p] = pm.bt_to_radiance(t_b21, lam22)
    band22[p] = np.nan
    dlat = SPAN_KM / 111.0
    dlon = SPAN_KM / (111.0 * np.cos(np.radians(CLAT)))
    lat, lon = np.meshgrid(np.linspace(CLAT - dlat, CLAT + dlat, N),
                           np.linspace(CLON - dlon, CLON + dlon, N), indexing="ij")
    data = {"band21": band21, "band22": band22, "band31": band31,
            "lat": lat.astype(np.float32), "lon": lon.astype(np.float32), "angles": {},
            "rad_techo": {"band21": float(techo_b21),
                          "band22": float(pm.bt_to_radiance(334.0, lam22))}}
    return data, p


def _correr(data):
    with patch.object(pm, "read_modis_l1b", return_value=data), \
         patch.object(pm, "ENABLE_MODIS_CODIGO_MIROVA", False), \
         patch.object(pm, "ENABLE_MODIS_B22_PRIMARY", True), \
         patch.object(pm, "ENABLE_BT_SAT_SECONDARY_GUARD", True):
        return pm.calculate_vrp(
            hdf_path=Path("MYD021KM.A2026333.0810.061.fake.hdf"), geo_path=None,
            volcano_lat=CLAT, volcano_lon=CLON, radius_km=25.0,
            vent_lat=CLAT, vent_lon=CLON, inner_radius_km=5.0)


def _bt_del_pixel(rec, data, p):
    """bt_k con que K escribe el píxel `p`; None si no quedó en el record. Un píxel que el tope deja sin dato puede
    seguir alertado por el NTI (el tope sólo borra su temperatura), así que lo observable es su bt_k."""
    lat, lon = round(float(data["lat"][p]), 5), round(float(data["lon"][p]), 5)
    a = [a for a in (rec.get("anomaly_pixels") or []) if a["lat"] == lat and a["lon"] == lon]
    return a[0]["bt_k"] if a else None


def _sin_dato(bt):
    return bt is None or not np.isfinite(bt)


# ------------------------------------------------------------------------------------------- F1-306, el tope
def test_k_conserva_un_pixel_valido_de_la_banda_21_sobre_500_k():
    """505 K está dentro de la escala del archivo (techo 105,0, unos 514,5 K): es dato, no saturación."""
    data, p = _escena(505.0)
    rec = _correr(data)
    bt = _bt_del_pixel(rec, data, p)
    assert not _sin_dato(bt), "el píxel de 505 K, válido en el archivo, quedó sin dato"
    assert bt > 500.0 and rec["t_max_k"] > 500.0


def test_el_tope_sale_del_rango_valido_del_archivo_y_no_de_un_numero_fijo():
    """Un archivo cuya escala termina en 450 K: un valor de 470 K está fuera de su rango válido y se borra, aunque
    quede bajo 500 K. Si el tope fuera un número del código, este píxel sobreviviría."""
    data, p = _escena(470.0, techo_b21=pm.bt_to_radiance(450.0, pm.BAND22_LAMBDA))
    rec = _correr(data)
    assert _sin_dato(_bt_del_pixel(rec, data, p))
    assert rec["t_max_k"] is None or rec["t_max_k"] < 450.0


def test_el_ultimo_valor_valido_de_la_escala_no_se_borra():
    """El SI 32767 es dato válido (UG C7 §5.6, «[0, 32767]»): un píxel exactamente en el techo del archivo queda."""
    techo = float(np.float32(pm.bt_to_radiance(510.0, pm.BAND22_LAMBDA)))
    data, p = _escena(510.0, techo_b21=techo)
    assert float(data["band21"][p]) == techo
    bt = _bt_del_pixel(_correr(data), data, p)
    assert not _sin_dato(bt) and bt > 500.0


def _escena_dos_bandas(t_b21, t_b22):
    """El píxel del cráter con las DOS bandas válidas: con la banda 22 primaria, `bt_mir` sale de la 22, y el techo
    que manda es el de la 22 (verificador de #1297, H2)."""
    data, p = _escena(t_b21)
    data["band22"][p] = pm.bt_to_radiance(t_b22, pm.BAND22_LAMBDA)
    return data, p


def test_con_las_dos_bandas_validas_el_techo_es_el_de_la_banda_22():
    """B22 a 300 K (bajo su techo de 334 K) y B21 a 420 K (bajo el suyo): el píxel queda, con la BT de la 22. Si el
    guard comparara la radiancia de la 21 contra el techo de la 22, lo borraría."""
    data, p = _escena_dos_bandas(420.0, 300.0)
    bt = _bt_del_pixel(_correr(data), data, p)
    assert not _sin_dato(bt) and bt == pytest.approx(300.0, abs=0.5)


def test_b22_sobre_su_techo_se_borra_aunque_la_21_sea_valida():
    """B22 a 340 K (sobre su techo de 334 K: un valor fuera de escala que escapara de calibrate) y B21 a 300 K: el
    píxel queda sin dato, porque `bt_mir` sale de la 22. Si el guard mirara la 21, lo dejaría pasar."""
    data, p = _escena_dos_bandas(300.0, 340.0)
    assert _sin_dato(_bt_del_pixel(_correr(data), data, p))


def test_control_un_valor_sobre_la_escala_sigue_borrado():
    """Control (A110): la defensa de F2.8 sigue viva. 575 K (el BT del sentinela 65533 del caso PP 2026-03-18) está
    sobre el techo del archivo y no entra."""
    data, p = _escena(575.0)
    rec = _correr(data)
    assert _sin_dato(_bt_del_pixel(rec, data, p))


class _SDS:
    def __init__(self, arr, attrs=None):
        self._a, self._at = arr, attrs or {}

    def get(self):
        return self._a

    def attributes(self):
        return self._at

    def endaccess(self):
        pass


class _SD:
    """Un MxD021KM mínimo: 16 bandas emisivas de 10 x 10 y la grilla de 5 km de 2 x 2."""
    ESC = np.linspace(0.001, 0.016, 16)
    OFF = np.linspace(1000.0, 2600.0, 16)

    def __init__(self, *_a, **_k):
        em = np.full((16, 10, 10), 3000, dtype=np.uint16)
        em[:, 4, 4] = 32767      # el último valor válido de la escala
        em[:, 5, 5] = 65533      # saturado
        self._sds = {"EV_1KM_Emissive": _SDS(em, {"radiance_scales": list(self.ESC),
                                                  "radiance_offsets": list(self.OFF)}),
                     "Latitude": _SDS(np.full((2, 2), -36.86, np.float32)),
                     "Longitude": _SDS(np.full((2, 2), -71.38, np.float32))}

    def select(self, nombre):
        if nombre not in self._sds:
            raise KeyError(nombre)
        return self._sds[nombre]

    def end(self):
        pass


def test_el_lector_entrega_el_techo_de_cada_banda_con_la_misma_cuenta_que_calibrate():
    with patch.object(pm, "HDF4_AVAILABLE", True), patch.object(pm, "SD", _SD, create=True), \
            patch.object(pm, "SDC", type("SDC", (), {"READ": 1}), create=True):
        d = pm.read_modis_l1b(Path("fake.hdf"))
    for banda, idx in (("band21", pm.BAND21_IDX), ("band22", pm.BAND22_IDX)):
        techo = d["rad_techo"][banda]
        # el píxel con SI 32767 es el techo exacto (misma aritmética que calibrate) y no queda sin dato
        assert d[banda][4, 4] == techo, banda
        assert techo == pytest.approx((32767 - _SD.OFF[idx]) * _SD.ESC[idx], rel=1e-6)
        assert np.isnan(d[banda][5, 5])
    # las bandas no cambian: la vía las lee con este mismo lector
    assert d["band21"][0, 0] == pytest.approx((3000 - _SD.OFF[pm.BAND21_IDX]) * _SD.ESC[pm.BAND21_IDX], rel=1e-6)


# ---------------------------------------------------------------------------------- F1-304, la posición
def _resuelto(perfil, nombres):
    env = dict(os.environ, VRP_PROFILE=perfil, PYTHONIOENCODING="utf-8")
    codigo = ("import pipeline.profile as p, pipeline.process_modis as pm; "
              f"print([(getattr(p, n), getattr(pm, n)) for n in {nombres!r}])")
    r = subprocess.run([sys.executable, "-c", codigo], cwd=ROOT, env=env, capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0, r.stderr[-3000:]
    return dict(zip(nombres, eval(r.stdout.strip().splitlines()[-1])))  # noqa: S307 (salida propia)


MXD03 = ("ENABLE_MODIS_GEO_MXD03", "ENABLE_MODIS_CRATER_SIN_DATO", "ENABLE_MODIS_DIST_DESDE_CRATER")


def test_la_guardia_ubica_con_el_mxd03_y_solo_eso():
    """A89: como lo lee el código. Sólo la posición; la regla de sin dato y la distancia desde el cráter son otras
    decisiones y siguen apagadas."""
    g = _resuelto("guardia_k_modis", MXD03)
    assert g["ENABLE_MODIS_GEO_MXD03"] == (True, True)
    assert g["ENABLE_MODIS_CRATER_SIN_DATO"] == (False, False)
    assert g["ENABLE_MODIS_DIST_DESDE_CRATER"] == (False, False)


def test_produccion_no_cambia_de_posicion():
    """A118: el flag vive en el perfil de la guardia; producción (y su K de respaldo) sigue como estaba."""
    for perfil in ("mirova_equivalent", "experimental"):
        assert set(_resuelto(perfil, MXD03).values()) == {(False, False)}, perfil


def test_el_workflow_de_la_guardia_exige_la_posicion_del_mxd03():
    """El workflow afirma el perfil antes de correr. La aserción tiene que pedir el MxD03 encendido (si no, una
    herencia que lo apagara pasaría callada) y tiene que pasar contra el perfil de hoy."""
    texto = WF.read_text(encoding="utf-8")
    m = re.search(r'VRP_PROFILE=guardia_k_modis python -c "([^"]+)"', texto)
    assert m, "no encontré la aserción del perfil en el workflow"
    codigo = m.group(1)
    assert "assert p.ENABLE_MODIS_GEO_MXD03" in codigo
    env = dict(os.environ, VRP_PROFILE="guardia_k_modis", PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-c", codigo], cwd=ROOT, env=env, capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0, r.stderr[-2000:]
