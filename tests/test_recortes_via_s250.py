# -*- coding: utf-8 -*-
"""S250: el reproceso guarda el recorte de cada pasada (scripts/recortes_via.py).

POR QUÉ. Si el recorte no devolviera la misma cifra, la próxima regla se mediría sobre otra imagen y la diferencia parecería
del volcán. Y guardar no puede cambiar ni botar la medición que se está haciendo."""
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
for d in (REPO, REPO / "tests"):
    sys.path.insert(0, str(d))
import pipeline.mirova_v750_codigo as MV  # noqa: E402
import scripts.recortes_via as RV  # noqa: E402
import test_reglas_mirova_s250 as T  # noqa: E402

FOCOS = ((0.0, 0.0, 340.0), (1.0, 0.5, 330.0), (-1.5, 2.0, 335.0))


def _grande(familia, sol):
    """El gránulo sintético con suelo de más alrededor, para que haya algo que recortar."""
    rad, la, lo, ang = T.granulo(familia, focos=FOCOS, sol=sol)
    n = 60
    LA = np.pad(la, n, mode="reflect", reflect_type="odd")
    LO = np.pad(lo, n, mode="reflect", reflect_type="odd")
    return {k: np.pad(v, n, mode="reflect") for k, v in rad.items()}, LA, LO, {k: np.pad(v, n, mode="edge") for k, v in ang.items()}


def _medir(familia, gr, linea0=0):
    v = T.V["Villarrica"]
    return MV.calcular_vrp_granulo(*gr, "Villarrica", v.get("vent_lat", v["lat"]), v.get("vent_lon", v["lon"]), v["inner_radius_km"], "X",
                                   familia=familia, linea0=linea0)


@pytest.mark.parametrize("familia", ["VIIRS750", "VIIRS375", "MODIS"])
@pytest.mark.parametrize("sol", [T.NOCHE, T.DIA], ids=["noche", "dia"])
def test_el_recorte_devuelve_el_mismo_record(tmp_path, monkeypatch, familia, sol):
    gr = _grande(familia, sol)
    gr = ({k: v.astype("f4") if v.dtype != bool else v for k, v in gr[0].items()}, gr[1].astype("f4"), gr[2].astype("f4"), {k: v.astype("f4") for k, v in gr[3].items()})
    monkeypatch.setattr(MV, "leer_radiancia_l1b", lambda ruta, bandas=None: gr[0])
    monkeypatch.setattr(MV, "leer_radiancia_modis", lambda ruta: gr[0])
    with RV.guardando(tmp_path) as cuenta:
        (MV.leer_radiancia_modis if familia == "MODIS" else MV.leer_radiancia_l1b)("C:/x/GRANULO.A2026.nc")
        entero = _medir(familia, gr)
    assert dict(cuenta) == {"guardados": 1} and entero["n_anomalous_pixels"] > 0
    f, = (tmp_path / "Villarrica").iterdir()
    assert f.name == f"{familia}__GRANULO.A2026.nc.npz"
    with np.load(f) as z:
        assert z["lat"].size < gr[1].size / 1.5                              # de verdad recorta
        assert int(z["linea0"]) > 0 and np.array_equal(z["lat"][0], gr[1][int(z["linea0"]), int(z["col0"]):][:z["lat"].shape[1]])
        assert all(z[k].dtype.kind in "fib" for k in z.files)                # sólo números: se publica sin tachar
        if familia == "MODIS":
            assert "rad_TIR32" in z.files
    assert RV.medir(f, T.V["Villarrica"], "X") == entero


def test_las_filas_repetidas_de_modis_se_reconocen_igual_en_el_recorte(tmp_path, monkeypatch):
    monkeypatch.setattr(T.PERFIL, "ENABLE_MODIS_FILAS_GRADOS_FONDO", True)
    vistos, orig = [], MV.filas_repetidas_modis
    monkeypatch.setattr(MV, "filas_repetidas_modis", lambda la, l0=0: vistos.append((orig(la, l0), l0)) or vistos[-1][0])
    rad, la, lo, ang = _grande("MODIS", T.NOCHE)
    la = la.copy()
    for f in range(10, la.shape[0], 10):                                     # cada barrido vuelve 2 filas atrás
        la[f:f + 10] = la[f:f + 10] + 2 * (la[0, 0] - la[1, 0])
    z = RV.recortar(rad, la, lo, ang, "Villarrica", "MODIS")
    np.savez(tmp_path / "MODIS__g.npz", **z)
    _medir("MODIS", (rad, la, lo, ang))
    RV.medir(tmp_path / "MODIS__g.npz", T.V["Villarrica"], "X")
    (a, _), (b, l0) = vistos
    n = RV.MARGEN_FILAS
    assert l0 == int(z["linea0"]) > 0 and a.any()
    ancho = min(a.shape[1], b.shape[1])
    assert a.shape[1] == b.shape[1] == ancho
    assert np.array_equal(a[l0 + n:l0 + b.shape[0] - n], b[n:-n])


def test_guardar_no_cambia_lo_que_recibe_ni_lo_que_entrega_el_detector(tmp_path, monkeypatch):
    gr = _grande("VIIRS375", T.NOCHE)
    antes = _medir("VIIRS375", gr)
    monkeypatch.setattr(MV, "leer_radiancia_l1b", lambda ruta, bandas=None: gr[0])
    previo = MV.calcular_vrp_granulo
    with RV.guardando(tmp_path):
        MV.leer_radiancia_l1b("g.nc")
        assert _medir("VIIRS375", gr) == antes
    assert MV.calcular_vrp_granulo is previo                                 # al salir todo queda como estaba


def test_un_recorte_que_no_se_puede_guardar_no_bota_la_medicion(tmp_path, monkeypatch, capsys):
    gr = _grande("VIIRS375", T.NOCHE)
    monkeypatch.setattr(MV, "leer_radiancia_l1b", lambda ruta, bandas=None: gr[0])
    monkeypatch.setattr(np, "savez_compressed", lambda *a, **k: (_ for _ in ()).throw(OSError("disco lleno")))
    with RV.guardando(tmp_path) as cuenta:
        MV.leer_radiancia_l1b("g.nc")
        assert _medir("VIIRS375", gr)["n_anomalous_pixels"] > 0
    assert cuenta["fallidos"] == 1 and "disco lleno" in capsys.readouterr().out


def test_una_imagen_que_no_cubre_el_volcan_no_deja_archivo(tmp_path, monkeypatch):
    rad, la, lo, ang = _grande("VIIRS750", T.NOCHE)
    monkeypatch.setattr(MV, "leer_radiancia_l1b", lambda ruta, bandas=None: rad)
    with RV.guardando(tmp_path) as cuenta:
        MV.leer_radiancia_l1b("g.nc")
        assert _medir("VIIRS750", (rad, la + 5, lo, ang)) is None
    assert dict(cuenta) == {"sin_cubrir": 1} and not list(tmp_path.iterdir())
