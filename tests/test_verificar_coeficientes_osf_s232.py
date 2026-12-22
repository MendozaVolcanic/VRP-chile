"""El script que respalda la cifra de la portada compara de verdad: acierta con la formula y ve un error."""
import pandas as pd

from scripts.verificar_coeficientes_osf import comparar


def _fila(metros, vrp):
    return {"Resolution": metros, "Tot_Lmir_hot": 0.373917, "Tot_Lmir_bk": 0.312025, "VRP": vrp}


def test_fila_real_del_archivo_viirs375_calza():
    # Agung, 2012-02-05 16:42, primera fila del archivo v2.5 de MIROVA (radiancias redondeadas a 6 decimales).
    r = comparar(pd.DataFrame([_fila(375, 156664.713)]))
    assert r[0]["sensor"] == "VIIRS 375 m" and r[0]["dentro_pct"] == 100


def test_ve_una_potencia_distinta():
    r = comparar(pd.DataFrame([_fila(375, 156664.713), _fila(375, 156664.713 * 1.1)]))
    assert r[0]["dentro_pct"] == 50 and 9 < r[0]["maximo_pct"] < 10
