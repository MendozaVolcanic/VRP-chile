# -*- coding: utf-8 -*-
"""S250: la banda 32 de las pasadas rápidas de Aqua rescatadas sale de la versión definitiva de la misma pasada.

POR QUÉ. NASA borró la versión rápida y se guardó sin la banda 32. La imagen es la misma en las dos versiones; si se alinearan
mal, cada píxel tomaría el térmico de su vecino y el error parecería del volcán."""
import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "_s249_historia"))
_env, _argv = os.environ.get("VRP_PROFILE"), sys.argv      # el guion elige el perfil al importarse: que no se lo deje a otras pruebas
sys.argv = ["rapidas_aqua.py"]
import rapidas_aqua as RA  # noqa: E402

sys.argv = _argv
os.environ.pop("VRP_PROFILE") if _env is None else os.environ.update(VRP_PROFILE=_env)

G = np.random.default_rng(1)
B31, B32 = G.uniform(5, 9, (400, 300)).astype("f4"), G.uniform(4, 8, (400, 300)).astype("f4")
PASADA = "2026355.2055"


class Z(dict):
    files = property(lambda s: list(s))


def _rapida(f=100, c=50, n=119, m=92, **k):
    return Z(b31=B31[f:f + n, c:c + m], linea=np.arange(f, f + n)[:, None] * np.ones((1, m), int), col0=np.int64(c), **k)


def _definitiva(base, f=90, c=60, n=110, m=70, b31=None):
    d = base / "x" / "Lascar"
    d.mkdir(parents=True)
    np.savez(d / f"MODIS__MYD021KM.A{PASADA}.061.1.hdf.npz", rad_TIR=(B31 if b31 is None else b31)[f:f + n, c:c + m], rad_TIR32=B32[f:f + n, c:c + m],
             linea0=np.int32(f), col0=np.int32(c))


def test_cada_pixel_recibe_su_propia_banda_32(tmp_path):
    _definitiva(tmp_path)
    b = RA.banda32(_rapida(), "Lascar", PASADA, tmp_path)
    assert b.shape == (119, 92)
    assert np.array_equal(b[:100, 10:80], B32[100:200, 60:130]) and np.isnan(b[100:]).all() and np.isnan(b[:, :10]).all() and np.isnan(b[:, 80:]).all()


def test_se_detiene_si_las_dos_versiones_no_son_la_misma_imagen(tmp_path):
    _definitiva(tmp_path, b31=np.roll(B31, 1, axis=1))
    with pytest.raises(SystemExit, match="misma imagen"):
        RA.banda32(_rapida(), "Lascar", PASADA, tmp_path)


def test_se_detiene_si_los_recortes_no_se_tocan(tmp_path):
    _definitiva(tmp_path, f=250, n=100)
    with pytest.raises(SystemExit, match="no se tocan"):
        RA.banda32(_rapida(), "Lascar", PASADA, tmp_path)


def test_sin_recorte_no_inventa_y_con_banda_propia_la_usa(tmp_path):
    assert RA.banda32(_rapida(), "Lascar", PASADA, tmp_path) is None and RA.banda32(_rapida(), "Lascar", PASADA, None) is None
    propia = np.ones((119, 92))
    assert RA.banda32(_rapida(b32=propia), "Lascar", PASADA, tmp_path) is propia
