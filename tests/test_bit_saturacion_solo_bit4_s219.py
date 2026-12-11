"""La máscara de saturación de VIIRS mira sólo el bit 4 de <banda>_quality_flags (acta r15, R15FAC-104 y V15-704).

POR QUÉ: con enable_v375_saturadas_al_techo, toda muestra I04 marcada como saturada entra al VRP con el techo del canal;
una máscara que además contara otro bit (2 «Out_of_Range», 1 «Substitute_Cal», 8 «Temp_not_Nominal», 128) llevaría
al techo muestras que no saturaron e inflaría la potencia. La guía VIIRS L1B (Aug 2021, Tabla C.1, pág. 40) da el bit 4
como «Saturation». Las 30 pruebas del techo no mataban una máscara con un bit de más (Codex r15): el recorte real de
Chillán sólo trae los bits 4 y 0. El insumo C3a de la auditoría S218 trae 477 píxeles reales con el bit 2; aquí va un
caso sintético con cada bit por separado, para que no dependa de un gránulo descargado.

Línea base: con BIT_SATURACION_VIIRS = 0b100 pasa; los mutantes aditivos 0b110, 0b101, 0b1100 y 0b10000100 y los que
reemplazan, 0b10 y 0b1000, fallan (ver la salida en D:/vrp-trabajo/temporales/s219/r15_104/).
"""
from __future__ import annotations

import h5py
import numpy as np
import pytest

from pipeline import mirova_v750_codigo as MV

# valor de quality_flags -> ¿saturada?
CASOS = [(0, False), (1, False), (2, False), (4, True), (8, False), (16, False), (128, False), (256, False),
         (4 | 2, True), (4 | 256, True), (2 | 8 | 128, False)]


def _l1b(tmp_path):
    q = np.array([[v for v, _ in CASOS]], dtype=np.uint16)
    dn = np.full(q.shape, 30000, dtype=np.uint16)
    ruta = tmp_path / "l1b.nc"
    with h5py.File(ruta, "w") as f:
        obs = f.create_group("observation_data")
        for b in ("I04", "I05"):
            obs.create_dataset(b, data=dn)
            obs[b].attrs["scale_factor"] = np.array(6.104e-5, np.float64)
            obs[b].attrs["add_offset"] = np.array(0.00167, np.float64)
            obs[b].attrs["valid_max"] = np.array(65527, np.uint16)
        obs.create_dataset("I04_quality_flags", data=q)
        obs.create_dataset("I05_quality_flags", data=np.zeros_like(q))
    return ruta


def test_solo_el_bit_4_marca_saturada(tmp_path):
    out = MV.leer_radiancia_l1b(_l1b(tmp_path), bandas=("I04", "I05"))
    assert out["saturado_mir"].ravel().tolist() == [s for _, s in CASOS]


@pytest.mark.parametrize("mascara", [0b110, 0b101, 0b1100, 0b10000100, 0b10, 0b1000])
def test_control_cada_mutante_de_la_mascara_cambia_la_respuesta(tmp_path, monkeypatch, mascara):
    """Control del instrumento (A110): con cada máscara mutante la prueba de arriba tendría que fallar."""
    monkeypatch.setattr(MV, "BIT_SATURACION_VIIRS", mascara)
    out = MV.leer_radiancia_l1b(_l1b(tmp_path), bandas=("I04", "I05"))
    assert out["saturado_mir"].ravel().tolist() != [s for _, s in CASOS]
